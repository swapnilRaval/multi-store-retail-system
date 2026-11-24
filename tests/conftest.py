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

from platform.db.session import SessionLocal, engine
from platform.db.models import Base
from platform.db.seed_master import seed_master_data
from platform.worker.ingest import IngestionService


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    """Ensure database schema is created and master data is seeded."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        # Clear operational tables
        db.execute(Base.metadata.tables["quarantined_files"].delete())
        db.execute(Base.metadata.tables["import_log"].delete())
        db.execute(Base.metadata.tables["transactions"].delete())
        db.execute(Base.metadata.tables["processed_files"].delete())
        db.execute(Base.metadata.tables["shift_summaries"].delete())
        db.execute(Base.metadata.tables["eod_summaries"].delete())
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
