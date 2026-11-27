import os
import sys
import pytest

# Ensure project root is in sys.path
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

# Ensure local platform package is loaded rather than un-forwarded stdlib
if "platform" in sys.modules and not hasattr(sys.modules["platform"], "db"):
    del sys.modules["platform"]

from sqlalchemy import text
from platform.db.session import SessionLocal, engine
from platform.db.models import Base
from platform.db.seed_master import seed_master_data
from platform.worker.ingest import IngestionService


@pytest.fixture(autouse=True)
def clean_database():
    """Ensure database schema is created and operational tables are clean before each test."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Clear operational tables with CASCADE to safely handle all foreign keys
        db.execute(text(
            "TRUNCATE TABLE quarantined_files, import_log, transaction_lines, transaction_taxes, "
            "tenders, transactions, cash_drops, shift_summaries, eod_summaries, price_changes, processed_files CASCADE;"
        ))
        db.commit()
        seed_master_data(db)
    finally:
        db.close()


@pytest.fixture
def db_session():
    """Provides a transactional database session that rolls back after test if needed."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def ingestion_service(db_session):
    return IngestionService(db_session)
