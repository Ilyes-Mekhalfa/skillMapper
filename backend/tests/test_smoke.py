import app
import app.ai
from app.db import session
from app.main import app as api_app


def test_app_and_ai_import() -> None:
    assert app is not None
    assert app.ai is not None


def test_main_import_does_not_create_database_engine() -> None:
    assert api_app is not None
    assert session._engine is None
