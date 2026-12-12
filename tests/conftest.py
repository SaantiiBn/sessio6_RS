import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    application = create_app(str(tmp_path / "unispaces_app.db"))
    application.config.update(TESTING=True)
    return application
