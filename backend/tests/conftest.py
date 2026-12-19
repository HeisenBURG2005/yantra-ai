import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401
from app.auth_routes import email_limiter, ip_limiter, signup_limiter
from app.database import Base, get_db
from app.main import app


def clear_limiters():
    email_limiter.clear()
    ip_limiter.clear()
    signup_limiter.clear()


@pytest.fixture(autouse=True)
def isolated_database(tmp_path):
    test_engine = create_engine(
        f"sqlite:///{tmp_path / 'api_test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(test_engine)
    TestingSession = sessionmaker(bind=test_engine, autoflush=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    clear_limiters()
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    clear_limiters()
    test_engine.dispose()
