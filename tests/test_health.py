from src.api.main import app


def test_app_title() -> None:
    """Simple smoke test to verify the FastAPI app can be imported."""
    assert app.title == "NeuralRetail API"

