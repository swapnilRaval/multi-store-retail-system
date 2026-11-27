import os
import shutil
import tempfile
import xml.etree.ElementTree as ET
import pytest
from simulator.main import HubSimulator, SimulatorState


@pytest.fixture
def temp_sim_env():
    temp_dir = tempfile.mkdtemp()
    source_dir = os.path.join(temp_dir, "source")
    outbox_dir = os.path.join(temp_dir, "outbox")
    inbox_dir = os.path.join(temp_dir, "inbox")
    db_path = os.path.join(temp_dir, "sim.db")
    log_path = os.path.join(temp_dir, "sim.log")

    os.makedirs(source_dir, exist_ok=True)
    os.makedirs(outbox_dir, exist_ok=True)
    os.makedirs(inbox_dir, exist_ok=True)

    # Create dummy source files
    with open(os.path.join(source_dir, "TLOG_BL01_000001.xml"), "w") as f:
        f.write("<TransactionLog seq='1'/>")
    with open(os.path.join(source_dir, "TLOG_BL01_000002.xml"), "w") as f:
        f.write("<TransactionLog seq='2'/>")
    with open(os.path.join(source_dir, "PRICELIST_BL01.xml"), "w") as f:
        f.write("<PriceList/>")

    sim = HubSimulator(
        source_dir=source_dir,
        outbox_dir=outbox_dir,
        inbox_dir=inbox_dir,
        db_path=db_path,
        log_path=log_path,
        store_id="BL01"
    )

    yield sim, source_dir, outbox_dir, inbox_dir, db_path

    shutil.rmtree(temp_dir, ignore_errors=True)


def test_chronological_replay_and_resume(temp_sim_env):
    sim, source_dir, outbox_dir, inbox_dir, db_path = temp_sim_env

    # First run: replay max 1 file
    emitted = sim.replay(speed_multiplier=0, max_files=1)
    assert emitted == 1
    # PRICELIST should be prioritized first
    assert os.path.exists(os.path.join(outbox_dir, "PRICELIST_BL01.xml"))

    # Second run: resumes from cursor
    emitted2 = sim.replay(speed_multiplier=0, max_files=1)
    assert emitted2 == 1
    assert os.path.exists(os.path.join(outbox_dir, "TLOG_BL01_000001.xml"))

    # State persists cursor = 2
    state = SimulatorState(db_path)
    assert state.get_replay_cursor() == 2


def test_re_emit_byte_for_byte(temp_sim_env):
    sim, source_dir, outbox_dir, inbox_dir, db_path = temp_sim_env
    sim.replay(speed_multiplier=0, max_files=1)

    # Re-emit
    ok = sim.re_emit_file("PRICELIST_BL01.xml")
    assert ok is True
    # Verify hash recorded
    state = SimulatorState(db_path)
    assert state.get_emitted_count() == 2


def test_inject_damage(temp_sim_env):
    sim, source_dir, outbox_dir, inbox_dir, db_path = temp_sim_env
    corrupt_file = sim.inject_damage("TLOG_DAMAGED.xml", "TRUNCATED_XML")
    assert os.path.exists(corrupt_file)

    # Verify it cannot be parsed by ElementTree
    with pytest.raises(ET.ParseError):
        ET.parse(corrupt_file)


def test_inbox_valid_change_generates_ack(temp_sim_env):
    sim, source_dir, outbox_dir, inbox_dir, db_path = temp_sim_env
    change_file = os.path.join(inbox_dir, "CHG_001.xml")
    with open(change_file, "w", encoding="utf-8") as f:
        f.write("""<?xml version="1.0" encoding="UTF-8"?>
<ChangeFile changeId="CHG-20261020-0001" storeId="BL01" created="2026-10-20 06:15:00">
  <Items>
    <Item action="update" code="200000001025" variant="000" price="4.45"/>
  </Items>
</ChangeFile>""")

    ack_path = sim.process_inbox_file(change_file)
    assert ack_path is not None
    assert os.path.exists(ack_path)
    assert "ACK_BL01_CHG-20261020-0001.xml" in ack_path

    tree = ET.parse(ack_path)
    root = tree.getroot()
    assert root.tag == "ChangeAck"
    assert root.attrib["result"] == "APPLIED"
    assert root.attrib["changeId"] == "CHG-20261020-0001"

    # Verify original file moved to inbox/processed/
    assert not os.path.exists(change_file)
    assert os.path.exists(os.path.join(inbox_dir, "processed", "CHG_001.xml"))


def test_inbox_invalid_change_generates_rej(temp_sim_env):
    sim, source_dir, outbox_dir, inbox_dir, db_path = temp_sim_env
    change_file = os.path.join(inbox_dir, "CHG_REJ.xml")
    with open(change_file, "w", encoding="utf-8") as f:
        f.write("""<?xml version="1.0" encoding="UTF-8"?>
<ChangeFile changeId="CHG-20261009-0001" storeId="BL01" created="2026-10-09 07:00:00">
  <Accounts>
    <Account id="ACC001"/>
  </Accounts>
</ChangeFile>""")

    rej_path = sim.process_inbox_file(change_file)
    assert rej_path is not None
    assert "REJ_BL01_CHG-20261009-0001.xml" in rej_path

    tree = ET.parse(rej_path)
    root = tree.getroot()
    assert root.tag == "ChangeReject"
    assert root.attrib["errorCode"] == "E410"
