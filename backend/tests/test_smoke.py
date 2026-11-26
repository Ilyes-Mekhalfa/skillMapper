import app
import app.ai


def test_app_and_ai_import() -> None:
    assert app is not None
    assert app.ai is not None
