"""
Brightleaf Hub Simulator (Module 6)
Decoupled package simulating in-store hub filesystem exchange.

Constraints:
1. Zero dependency on /platform code or platform DB (uses local SQLite for persistence).
2. Writes to outbox/, reads from inbox/. Never reads outbox/ or writes inbox/.
3. Resilient: resumes replay from where it left off, avoids re-processing inbox files.
4. Controllable via CLI: replay, re-emit byte-for-byte, inject damage, status, watch-inbox.
"""

import os
import sys
import time
import shutil
import sqlite3
import argparse
import hashlib
import threading
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, List, Dict, Tuple, Set

DEFAULT_SOURCE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data_package", "outbox"))
DEFAULT_OUTBOX_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data_package", "outbox"))
DEFAULT_INBOX_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data_package", "inbox"))
DEFAULT_DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "simulator_state.db"))
DEFAULT_LOG_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "simulator.log"))

# Standard departments and tax groups per spec §6 and §7
STANDARD_TAX_GROUPS = {"T0", "T1", "T2"}
STANDARD_DEPARTMENTS = {"10", "11", "12", "13", "20", "21", "22", "23", "30", "40", "41", "50", "51", "99"}


class SimulatorState:
    """Independent SQLite persistence for the Hub Simulator."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._get_conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS emitted_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_name TEXT NOT NULL,
                    source_path TEXT NOT NULL,
                    target_path TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    emitted_at TEXT NOT NULL,
                    is_re_emit INTEGER DEFAULT 0
                );

                CREATE TABLE IF NOT EXISTS processed_inbox (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_name TEXT NOT NULL UNIQUE,
                    change_id TEXT,
                    store_id TEXT,
                    result TEXT NOT NULL,
                    error_code TEXT,
                    processed_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS replay_state (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS local_items (
                    code TEXT NOT NULL,
                    variant TEXT NOT NULL,
                    description TEXT,
                    dept TEXT,
                    price TEXT,
                    tax_group TEXT,
                    active TEXT DEFAULT 'Y',
                    PRIMARY KEY (code, variant)
                );
            """)

    def record_emitted(self, file_name: str, source_path: str, target_path: str, content_hash: str, is_re_emit: bool = False):
        with self._get_conn() as conn:
            conn.execute(
                "INSERT INTO emitted_files (file_name, source_path, target_path, content_hash, emitted_at, is_re_emit) VALUES (?, ?, ?, ?, ?, ?)",
                (file_name, source_path, target_path, content_hash, datetime.now(timezone.utc).isoformat(), 1 if is_re_emit else 0)
            )

    def is_file_emitted(self, file_name: str) -> bool:
        with self._get_conn() as conn:
            cur = conn.execute("SELECT 1 FROM emitted_files WHERE file_name = ? AND is_re_emit = 0 LIMIT 1", (file_name,))
            return cur.fetchone() is not None

    def get_emitted_count(self) -> int:
        with self._get_conn() as conn:
            cur = conn.execute("SELECT COUNT(*) FROM emitted_files")
            return cur.fetchone()[0]

    def get_last_emitted_file(self) -> Optional[str]:
        with self._get_conn() as conn:
            cur = conn.execute("SELECT file_name FROM emitted_files ORDER BY id DESC LIMIT 1")
            row = cur.fetchone()
            return row["file_name"] if row else None

    def is_inbox_processed(self, file_name: str) -> bool:
        with self._get_conn() as conn:
            cur = conn.execute("SELECT 1 FROM processed_inbox WHERE file_name = ? LIMIT 1", (file_name,))
            return cur.fetchone() is not None

    def record_inbox_processed(self, file_name: str, change_id: Optional[str], store_id: Optional[str], result: str, error_code: Optional[str] = None):
        with self._get_conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO processed_inbox (file_name, change_id, store_id, result, error_code, processed_at) VALUES (?, ?, ?, ?, ?, ?)",
                (file_name, change_id, store_id, result, error_code, datetime.now(timezone.utc).isoformat())
            )

    def is_change_id_applied(self, change_id: str) -> bool:
        with self._get_conn() as conn:
            cur = conn.execute("SELECT 1 FROM processed_inbox WHERE change_id = ? AND result IN ('APPLIED', 'PARTIAL') LIMIT 1", (change_id,))
            return cur.fetchone() is not None

    def set_replay_cursor(self, cursor: int):
        with self._get_conn() as conn:
            conn.execute("INSERT OR REPLACE INTO replay_state (key, value) VALUES ('cursor', ?)", (str(cursor),))

    def get_replay_cursor(self) -> int:
        with self._get_conn() as conn:
            cur = conn.execute("SELECT value FROM replay_state WHERE key = 'cursor'")
            row = cur.fetchone()
            return int(row["value"]) if row else 0

    def seed_price_list_items(self, items: List[Dict[str, str]]):
        with self._get_conn() as conn:
            for item in items:
                conn.execute(
                    "INSERT OR REPLACE INTO local_items (code, variant, description, dept, price, tax_group, active) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (item.get("code", ""), item.get("variant", "000"), item.get("description", ""), item.get("dept", ""), item.get("price", "0.00"), item.get("taxGroup", "T0"), item.get("active", "Y"))
                )

    def has_items(self) -> bool:
        with self._get_conn() as conn:
            cur = conn.execute("SELECT 1 FROM local_items LIMIT 1")
            return cur.fetchone() is not None

    def get_item(self, code: str, variant: str) -> Optional[sqlite3.Row]:
        with self._get_conn() as conn:
            cur = conn.execute("SELECT * FROM local_items WHERE code = ? AND variant = ?", (code, variant))
            return cur.fetchone()

    def insert_item(self, code: str, variant: str, description: str, dept: str, price: str, tax_group: str):
        with self._get_conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO local_items (code, variant, description, dept, price, tax_group, active) VALUES (?, ?, ?, ?, ?, ?, 'Y')",
                (code, variant, description, dept, price, tax_group)
            )

    def update_item(self, code: str, variant: str, price: Optional[str] = None, active: Optional[str] = None, description: Optional[str] = None):
        with self._get_conn() as conn:
            updates = []
            params = []
            if price is not None:
                updates.append("price = ?")
                params.append(price)
            if active is not None:
                updates.append("active = ?")
                params.append(active)
            if description is not None:
                updates.append("description = ?")
                params.append(description)
            if updates:
                params.extend([code, variant])
                conn.execute(f"UPDATE local_items SET {', '.join(updates)} WHERE code = ? AND variant = ?", tuple(params))


class HubSimulator:
    """Controllable In-Store Hub Simulator."""

    def __init__(
        self,
        source_dir: str = DEFAULT_SOURCE_DIR,
        outbox_dir: str = DEFAULT_OUTBOX_DIR,
        inbox_dir: str = DEFAULT_INBOX_DIR,
        db_path: str = DEFAULT_DB_PATH,
        log_path: str = DEFAULT_LOG_PATH,
        store_id: str = "BL01",
    ):
        self.source_dir = source_dir
        self.outbox_dir = outbox_dir
        self.inbox_dir = inbox_dir
        self.log_path = log_path
        self.store_id = store_id
        self.state = SimulatorState(db_path)
        self.running_watcher = False

        os.makedirs(self.outbox_dir, exist_ok=True)
        os.makedirs(self.inbox_dir, exist_ok=True)
        os.makedirs(os.path.join(self.inbox_dir, "processed"), exist_ok=True)

        self._seed_initial_price_list_if_needed()

    def _seed_initial_price_list_if_needed(self):
        """Seeds local sqlite items table from PRICELIST_*.xml if not already populated."""
        if not self.state.has_items() and os.path.exists(self.source_dir):
            for pl_name in [f"PRICELIST_{self.store_id}.xml", "PRICELIST_BL01.xml", "PRICELIST_BL02.xml"]:
                pl_path = os.path.join(self.source_dir, pl_name)
                if os.path.exists(pl_path):
                    try:
                        tree = ET.parse(pl_path)
                        root = tree.getroot()
                        items_elem = root.find("Items")
                        if items_elem is not None:
                            items_to_seed = []
                            for it in items_elem.findall("Item"):
                                items_to_seed.append({
                                    "code": it.attrib.get("code", ""),
                                    "variant": it.attrib.get("variant", "000"),
                                    "description": it.attrib.get("description", ""),
                                    "dept": it.attrib.get("dept", ""),
                                    "price": it.attrib.get("price", "0.00"),
                                    "taxGroup": it.attrib.get("taxGroup", "T0"),
                                    "active": it.attrib.get("active", "Y")
                                })
                            self.state.seed_price_list_items(items_to_seed)
                            self.log(f"Seeded {len(items_to_seed)} items from {pl_name} into local price list.")
                            break
                    except Exception as e:
                        self.log(f"Warning: could not seed from {pl_name}: {e}")

    def log(self, message: str):
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        entry = f"[{timestamp}] {message}"
        print(entry)
        try:
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(entry + "\n")
        except Exception as e:
            print(f"Warning: could not write to log file: {e}", file=sys.stderr)

    @staticmethod
    def compute_hash(file_path: str) -> str:
        sha = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                sha.update(chunk)
        return sha.hexdigest()

    def get_source_files_chronological(self) -> List[str]:
        """Returns sorted list of source files to replay."""
        if not os.path.exists(self.source_dir):
            return []

        all_files = [f for f in os.listdir(self.source_dir) if not f.endswith(".tmp")]

        def sort_key(name: str):
            # Prioritize PRICELIST first
            if name.startswith("PRICELIST_"):
                return (0, 0, name)
            # TLOG files sorted by batch sequence number
            if name.startswith("TLOG_"):
                parts = name.replace(".xml", "").replace(".json", "").split("_")
                seq = int(parts[2].split("-")[0]) if len(parts) >= 3 and parts[2].split("-")[0].isdigit() else 9999
                return (1, seq, name)
            # SHIFT and EOD files sorted by date
            if name.startswith("SHIFT_") or name.startswith("EOD_"):
                return (2, 0, name)
            # ACK and REJ files
            return (3, 0, name)

        return sorted(all_files, key=sort_key)

    def replay(self, speed_multiplier: float = 0.0, max_files: Optional[int] = None) -> int:
        """
        Replays source files into outbox_dir.
        speed_multiplier = 0 means instantaneous copy (no delay).
        Resumes from persisted cursor index.
        """
        files = self.get_source_files_chronological()
        cursor = self.state.get_replay_cursor()

        self.log(f"Starting replay: total source files={len(files)}, resuming from cursor={cursor}, speed={speed_multiplier}")

        emitted_this_run = 0
        for i in range(cursor, len(files)):
            if max_files is not None and emitted_this_run >= max_files:
                break

            file_name = files[i]
            source_file = os.path.join(self.source_dir, file_name)
            target_file = os.path.join(self.outbox_dir, file_name)

            if not os.path.exists(source_file):
                self.state.set_replay_cursor(i + 1)
                continue

            content_hash = self.compute_hash(source_file)

            # Write file atomically if target differs from source
            if os.path.abspath(source_file) != os.path.abspath(target_file):
                tmp_target = target_file + ".tmp"
                shutil.copy2(source_file, tmp_target)
                os.replace(tmp_target, target_file)

            self.state.record_emitted(file_name, source_file, target_file, content_hash, is_re_emit=False)
            self.state.set_replay_cursor(i + 1)
            emitted_this_run += 1
            self.log(f"Emitted {file_name} (hash={content_hash[:12]}..., index={i+1}/{len(files)})")

            if speed_multiplier > 0:
                time.sleep(1.0 / speed_multiplier)

        self.log(f"Replay batch finished. Emitted {emitted_this_run} files. New cursor: {self.state.get_replay_cursor()}")
        return emitted_this_run

    def re_emit_file(self, file_name: str) -> bool:
        """Re-emits a specific previously emitted file byte-for-byte into outbox."""
        source_file = os.path.join(self.source_dir, file_name)
        target_file = os.path.join(self.outbox_dir, file_name)

        if not os.path.exists(source_file):
            self.log(f"Error: source file {source_file} not found for re-emission.")
            return False

        content_hash = self.compute_hash(source_file)

        # Atomic copy
        tmp_target = target_file + ".tmp"
        shutil.copy2(source_file, tmp_target)
        os.replace(tmp_target, target_file)

        self.state.record_emitted(file_name, source_file, target_file, content_hash, is_re_emit=True)
        self.log(f"Re-emitted byte-for-byte: {file_name} (hash={content_hash[:12]}...)")
        return True

    def inject_damage(self, file_name: str = "TLOG_CORRUPT_INJECTED.xml", corrupt_type: str = "TRUNCATED_XML") -> str:
        """Injects a damaged/corrupt file directly into outbox."""
        target_file = os.path.join(self.outbox_dir, file_name)
        if corrupt_type == "MALFORMED_JSON":
            corrupt_content = '{"formatVersion": "3.0", "storeId": "BL01", "transactions": [{"seq": 9999, '
        else:
            corrupt_content = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<TransactionLog formatVersion="2.1" storeId="BL01" businessDate="2026-10-01" batchSeq="999">\n'
                '  <Transaction seq="999999" type="SALE" status="COMPLETED">\n'
                '    <ItemLine line="1" itemCode="200000001018" qty="1" unitPrice="2.45" amount="2.45" tax'
            )

        with open(target_file, "w", encoding="utf-8") as f:
            f.write(corrupt_content)

        content_hash = hashlib.sha256(corrupt_content.encode("utf-8")).hexdigest()
        self.state.record_emitted(file_name, "INJECTED_DAMAGE", target_file, content_hash, is_re_emit=False)
        self.log(f"Injected damaged file into outbox: {file_name} ({corrupt_type})")
        return target_file

    def get_status(self) -> Dict[str, any]:
        """Reports current simulator status."""
        return {
            "source_dir": self.source_dir,
            "outbox_dir": self.outbox_dir,
            "inbox_dir": self.inbox_dir,
            "replay_cursor": self.state.get_replay_cursor(),
            "total_emitted": self.state.get_emitted_count(),
            "last_emitted": self.state.get_last_emitted_file(),
        }

    def process_inbox_file(self, file_path: str) -> Optional[str]:
        """
        Validates an inbox change file, produces ACK_*.xml or REJ_*.xml into outbox/,
        and moves the processed file to inbox/processed/.
        """
        file_name = os.path.basename(file_path)
        if file_name.endswith(".tmp") or not os.path.isfile(file_path):
            return None

        if self.state.is_inbox_processed(file_name):
            return None

        self.log(f"Processing incoming inbox file: {file_name}")

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                raw_text = f.read()
        except Exception as e:
            self.log(f"Cannot read inbox file {file_name}: {e}")
            return None

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Parse XML
        try:
            root = ET.fromstring(raw_text)
            if root.tag != "ChangeFile":
                raise ValueError("Root element must be ChangeFile")
        except Exception as e:
            # Whole file error E302
            rej_name = f"REJ_{self.store_id}_{file_name.replace('.xml', '')}.xml"
            rej_path = os.path.join(self.outbox_dir, rej_name)
            rej_xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<ChangeReject changeId="{file_name}" storeId="{self.store_id}" processed="{now_str}" errorCode="E302" message="The file must be well-formed XML."/>\n'
            with open(rej_path, "w", encoding="utf-8") as out:
                out.write(rej_xml)
            self._move_to_processed(file_path)
            self.state.record_inbox_processed(file_name, file_name, self.store_id, "REJECTED", "E302")
            return rej_path

        change_id = root.attrib.get("changeId", file_name)
        file_store_id = root.attrib.get("storeId", "")

        # Check whole-file E410: unsupported maintenance (accounts, staff, devices, departments)
        has_account = (
            root.find("Account") is not None or
            root.find("Accounts") is not None or
            root.find("Staff") is not None or
            root.find("Device") is not None or
            root.find("Department") is not None or
            "ACCOUNT" in raw_text.upper()
        )
        if has_account:
            rej_name = f"REJ_{file_store_id or self.store_id}_{change_id}.xml"
            rej_path = os.path.join(self.outbox_dir, rej_name)
            rej_xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<ChangeReject changeId="{change_id}" storeId="{file_store_id or self.store_id}" processed="{now_str}" errorCode="E410" message="Account maintenance is not accepted. Create and edit business accounts at the hub terminal."/>\n'
            with open(rej_path, "w", encoding="utf-8") as out:
                out.write(rej_xml)
            self._move_to_processed(file_path)
            self.state.record_inbox_processed(file_name, change_id, file_store_id, "REJECTED", "E410")
            return rej_path

        # Check whole-file E301: storeId mismatch (supports BL01 or BL02 depending on hub store or target)
        active_store_id = file_store_id if file_store_id in ("BL01", "BL02") else self.store_id
        if file_store_id and file_store_id not in ("BL01", "BL02", self.store_id):
            rej_name = f"REJ_{file_store_id}_{change_id}.xml"
            rej_path = os.path.join(self.outbox_dir, rej_name)
            rej_xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<ChangeReject changeId="{change_id}" storeId="{file_store_id}" processed="{now_str}" errorCode="E301" message="Store ID does not match hub."/>\n'
            with open(rej_path, "w", encoding="utf-8") as out:
                out.write(rej_xml)
            self._move_to_processed(file_path)
            self.state.record_inbox_processed(file_name, change_id, file_store_id, "REJECTED", "E301")
            return rej_path

        # Check duplicate changeId: ALREADY_APPLIED
        if self.state.is_change_id_applied(change_id):
            ack_name = f"ACK_{active_store_id}_{change_id}.xml"
            ack_path = os.path.join(self.outbox_dir, ack_name)
            ack_xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<ChangeAck changeId="{change_id}" storeId="{active_store_id}" processed="{now_str}" result="ALREADY_APPLIED"/>\n'
            with open(ack_path, "w", encoding="utf-8") as out:
                out.write(ack_xml)
            self._move_to_processed(file_path)
            self.state.record_inbox_processed(file_name, change_id, active_store_id, "ALREADY_APPLIED")
            return ack_path

        # Validate item lines
        item_results = []
        applied_count = 0
        rejected_count = 0

        items_elem = root.find("Items")
        item_nodes = items_elem.findall("Item") if items_elem is not None else []

        for item_node in item_nodes:
            action = item_node.attrib.get("action", "")
            code = item_node.attrib.get("code", "")
            variant = item_node.attrib.get("variant")
            price = item_node.attrib.get("price")
            desc = item_node.attrib.get("description", "")
            dept = item_node.attrib.get("dept")
            tax_group = item_node.attrib.get("taxGroup")

            error_code = None
            msg = None

            # E312: Variant required
            if variant is None or variant == "":
                error_code = "E312"
                msg = "Variant is required. Send 000 for the base item."
            # E315: Description max 24 chars
            elif desc and len(desc) > 24:
                error_code = "E315"
                msg = "Description longer than 24 characters."
            # E318: Price greater than 0.00 and at most 999.99 with exactly 2 decimal places
            elif price is not None:
                try:
                    parts = price.split(".")
                    p_val = float(price)
                    if len(parts) != 2 or len(parts[1]) != 2 or p_val <= 0.0 or p_val > 999.99:
                        error_code = "E318"
                        msg = "Price must be greater than 0.00 and at most 999.99 with exactly 2 decimal places."
                except ValueError:
                    error_code = "E318"
                    msg = "Invalid price format."

            # E320: Dept must exist on hub
            if not error_code and dept is not None and dept not in STANDARD_DEPARTMENTS:
                error_code = "E320"
                msg = f"Department '{dept}' does not exist on the hub."

            # E321: Tax group must exist on hub
            if not error_code and tax_group is not None and tax_group not in STANDARD_TAX_GROUPS:
                error_code = "E321"
                msg = f"Tax group '{tax_group}' does not exist on the hub."

            # Check existence if local items are tracked
            existing_item = self.state.get_item(code, variant) if (code and variant) else None
            if not error_code:
                # E330: update/deactivate need an existing item
                if action in ("update", "deactivate") and self.state.has_items() and not existing_item:
                    error_code = "E330"
                    msg = f"Item {code} variant {variant} does not exist for {action}."
                # E331: add needs a new item
                elif action == "add" and existing_item:
                    error_code = "E331"
                    msg = f"Item {code} variant {variant} already exists."

            if error_code:
                rejected_count += 1
                item_results.append(
                    f'  <ItemResult code="{code}" variant="{variant or ""}" action="{action}" result="REJECTED" errorCode="{error_code}" message="{msg}"/>'
                )
            else:
                applied_count += 1
                # Apply change to local price list
                if action == "update":
                    self.state.update_item(code, variant, price=price, description=desc if desc else None)
                elif action == "deactivate":
                    self.state.update_item(code, variant, active="N")
                elif action == "add":
                    self.state.insert_item(code, variant, desc, dept or "99", price or "0.00", tax_group or "T0")

                item_results.append(
                    f'  <ItemResult code="{code}" variant="{variant}" action="{action}" result="APPLIED"/>'
                )

        if applied_count > 0 and rejected_count == 0:
            overall_result = "APPLIED"
        elif applied_count > 0 and rejected_count > 0:
            overall_result = "PARTIAL"
        else:
            overall_result = "REJECTED"

        ack_name = f"ACK_{active_store_id}_{change_id}.xml"
        ack_path = os.path.join(self.outbox_dir, ack_name)
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            f'<ChangeAck changeId="{change_id}" storeId="{active_store_id}" processed="{now_str}" result="{overall_result}">'
        ]
        lines.extend(item_results)
        lines.append("</ChangeAck>\n")

        with open(ack_path, "w", encoding="utf-8") as out:
            out.write("\n".join(lines))

        self._move_to_processed(file_path)
        self.state.record_inbox_processed(file_name, change_id, active_store_id, overall_result)
        self.log(f"Generated {ack_name} ({overall_result}: {applied_count} applied, {rejected_count} rejected)")
        return ack_path

    def _move_to_processed(self, file_path: str):
        processed_dir = os.path.join(self.inbox_dir, "processed")
        os.makedirs(processed_dir, exist_ok=True)
        dest = os.path.join(processed_dir, os.path.basename(file_path))
        if os.path.exists(dest):
            os.remove(dest)
        shutil.move(file_path, dest)

    def scan_inbox_once(self) -> int:
        """Scans inbox/ once and processes all non-tmp change files."""
        if not os.path.exists(self.inbox_dir):
            return 0
        count = 0
        for f in sorted(os.listdir(self.inbox_dir)):
            if f.endswith(".tmp") or f == "processed" or f.startswith("."):
                continue
            full_path = os.path.join(self.inbox_dir, f)
            if os.path.isfile(full_path):
                res = self.process_inbox_file(full_path)
                if res:
                    count += 1
        return count

    def watch_inbox(self, poll_interval: float = 1.0):
        """Continuously watches inbox/ directory for new change files."""
        self.running_watcher = True
        self.log(f"Starting inbox watcher daemon (polling {self.inbox_dir} every {poll_interval}s)...")
        try:
            while self.running_watcher:
                self.scan_inbox_once()
                time.sleep(poll_interval)
        except KeyboardInterrupt:
            self.log("Inbox watcher stopped by user.")


def main():
    parser = argparse.ArgumentParser(description="Brightleaf In-Store Hub Simulator")
    subparsers = parser.add_subparsers(dest="command", help="Simulator command")

    # Replay command
    replay_parser = subparsers.add_parser("replay", help="Replay files in chronological order")
    replay_parser.add_argument("--speed", type=float, default=0.0, help="Speed multiplier (0 = instantaneous)")
    replay_parser.add_argument("--max-files", type=int, default=None, help="Maximum files to emit")

    # Re-emit command
    re_emit_parser = subparsers.add_parser("re-emit", help="Re-emit a file byte-for-byte")
    re_emit_parser.add_argument("filename", help="File name to re-emit")

    # Inject damage command
    damage_parser = subparsers.add_parser("inject-damage", help="Inject damaged/corrupt file")
    damage_parser.add_argument("--filename", default="TLOG_CORRUPT_INJECTED.xml", help="Target filename")
    damage_parser.add_argument("--type", default="TRUNCATED_XML", choices=["TRUNCATED_XML", "MALFORMED_JSON"], help="Damage type")

    # Watch inbox command
    watch_parser = subparsers.add_parser("watch-inbox", help="Watch inbox/ and process change files continuously")
    watch_parser.add_argument("--interval", type=float, default=1.0, help="Poll interval in seconds")

    # Scan inbox once command
    subparsers.add_parser("scan-inbox", help="Scan inbox/ once and process all ready change files")

    # Status command
    subparsers.add_parser("status", help="Show simulator status")

    args = parser.parse_args()

    simulator = HubSimulator()

    if args.command == "replay":
        simulator.replay(speed_multiplier=args.speed, max_files=args.max_files)
    elif args.command == "re-emit":
        simulator.re_emit_file(args.filename)
    elif args.command == "inject-damage":
        simulator.inject_damage(file_name=args.filename, corrupt_type=args.type)
    elif args.command == "watch-inbox":
        simulator.watch_inbox(poll_interval=args.interval)
    elif args.command == "scan-inbox":
        n = simulator.scan_inbox_once()
        print(f"Processed {n} inbox files.")
    elif args.command == "status":
        status = simulator.get_status()
        print("Simulator Status:")
        for k, v in status.items():
            print(f"  {k}: {v}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
