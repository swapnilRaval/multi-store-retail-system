import os
import sys
import time
import signal
import threading
from typing import Set

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileCreatedEvent, FileModifiedEvent

from platform.db.session import SessionLocal
from platform.worker.ingest import IngestionService

OUTBOX_DIR = os.getenv("HUB_OUTBOX_DIR", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data_package", "outbox")))
SCAN_INTERVAL_SECONDS = int(os.getenv("SCAN_INTERVAL_SECONDS", "5"))

running = True


def signal_handler(sig, frame):
    global running
    print(f"\n[WORKER] Caught signal {sig}, gracefully stopping worker...")
    running = False


class OutboxEventHandler(FileSystemEventHandler):
    def __init__(self, service: IngestionService):
        self.service = service
        self.lock = threading.Lock()

    def on_created(self, event):
        if not event.is_directory:
            self._handle_file(event.src_path)

    def on_modified(self, event):
        if not event.is_directory:
            self._handle_file(event.src_path)

    def _handle_file(self, file_path: str):
        with self.lock:
            # Let half-written files settle if needed
            if file_path.endswith(".tmp"):
                return
            time.sleep(0.05)
            try:
                log = self.service.process_file(file_path)
                if log:
                    print(f"[WATCHDOG] Processed {os.path.basename(file_path)}: accepted={log.records_accepted}, dup={log.records_duplicate}, flagged={log.records_flagged}")
            except Exception as e:
                print(f"[WATCHDOG ERROR] {file_path}: {e}")


def scan_directory(service: IngestionService, outbox_dir: str):
    """Safety periodic reconciliation scan that catches any missed filesystem events."""
    if not os.path.exists(outbox_dir):
        return

    try:
        files = sorted(os.listdir(outbox_dir))
    except Exception as e:
        print(f"[SCANNER ERROR] Failed reading directory {outbox_dir}: {e}")
        return

    for file_name in files:
        if file_name.endswith(".tmp"):
            continue
        full_path = os.path.join(outbox_dir, file_name)
        if os.path.isfile(full_path):
            try:
                log = service.process_file(full_path)
                if log:
                    print(f"[SCANNER] Processed {file_name}: accepted={log.records_accepted}, dup={log.records_duplicate}, flagged={log.records_flagged}")
            except Exception as e:
                print(f"[SCANNER ERROR] {file_name}: {e}")


def run_worker():
    global running
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    print("==================================================")
    print("Brightleaf Hub Outbox Ingestion Daemon Starting...")
    print(f"Monitoring folder: {OUTBOX_DIR}")
    print(f"Periodic scan interval: {SCAN_INTERVAL_SECONDS}s")
    print("==================================================")

    db = SessionLocal()
    service = IngestionService(db)

    # Initial scan to catch up on any existing files
    print("[INITIAL SCAN] Performing initial catch-up scan...")
    scan_directory(service, OUTBOX_DIR)
    print("[INITIAL SCAN] Initial catch-up scan complete.")

    # Start Watchdog observer
    event_handler = OutboxEventHandler(service)
    observer = Observer()
    observer.schedule(event_handler, path=OUTBOX_DIR, recursive=False)
    observer.start()
    print("[WATCHDOG] Real-time filesystem observer started.")

    last_scan = time.time()
    try:
        while running:
            time.sleep(0.5)
            # Periodic scan safety net
            now = time.time()
            if now - last_scan >= SCAN_INTERVAL_SECONDS:
                scan_directory(service, OUTBOX_DIR)
                last_scan = now
    finally:
        observer.stop()
        observer.join()
        db.close()
        print("[WORKER] Worker stopped cleanly.")


if __name__ == "__main__":
    run_worker()
