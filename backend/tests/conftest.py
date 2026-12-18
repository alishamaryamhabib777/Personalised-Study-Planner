import pytest
from flask.testing import FlaskClient

from app import create_app
from app.extensions import db as _db
from app.models import User


@pytest.fixture(autouse=True)
def no_outside_services(monkeypatch):
    """Never call a real LLM, TTS or bucket, whatever is in .env."""
    for name in ("LLM_PROVIDER", "TTS_PROVIDER", "AUDIO_BUCKET", "SPEAKING_STT_PROVIDER"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture()
def app(tmp_path):
    app = create_app("test")
    app.instance_path = str(tmp_path)
    with app.app_context():
        _db.create_all()
        # A student for tests that call a module directly, without logging in.
        _db.session.add(User(id="u_1", email="u1@example.com", name="Test Student"))
        _db.session.commit()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app):
    """What another module in the app uses: no login, user_id in the body."""
    return app.test_client()


@pytest.fixture()
def browser(app):
    """What a browser is: every request needs a login token."""
    return FlaskClient(app, app.response_class, use_cookies=True)


def _login(browser, email):
    body = {"email": email, "name": "Ali", "password": "password123"}
    reply = browser.post("/api/auth/register", json=body).get_json()
    return {"Authorization": f"Bearer {reply['access_token']}"}


@pytest.fixture()
def auth_headers(browser):
    return _login(browser, "ali@example.com")


@pytest.fixture()
def other_headers(browser):
    return _login(browser, "sara@example.com")
