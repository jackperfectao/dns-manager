import pytest
import pathlib
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.database import Database


@pytest.fixture
def tmp_dir(tmp_path):
    return tmp_path


@pytest.fixture
def settings(tmp_path):
    db_path = str(tmp_path / "test.db")
    s = Settings(
        db_path=db_path,
        bind9_config_path=str(tmp_path / "named.conf"),
        bind9_zone_dir=str(tmp_path / "zones"),
        bind9_rndc_path="",
        bind9_rndc_config="",
        bind9_named_checkconf="",
        bind9_named_checkzone="",
        auth_enabled=False,
    )
    pathlib.Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / "zones").mkdir(parents=True, exist_ok=True)
    return s


@pytest.fixture
def db(settings):
    database = Database(settings.db_path)
    database.run_migrations()
    return database


@pytest.fixture
def client(settings):
    app = create_app(settings)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def client_with_auth(tmp_path):
    db_path = str(tmp_path / "test.db")
    s = Settings(
        db_path=db_path,
        bind9_config_path=str(tmp_path / "named.conf"),
        bind9_zone_dir=str(tmp_path / "zones"),
        bind9_rndc_path="",
        bind9_rndc_config="",
        bind9_named_checkconf="",
        bind9_named_checkzone="",
        auth_enabled=True,
        auth_admin_key="admin-secret-key",
        auth_read_key="read-secret-key",
    )
    pathlib.Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / "zones").mkdir(parents=True, exist_ok=True)
    app = create_app(s)
    with TestClient(app) as c:
        yield c
