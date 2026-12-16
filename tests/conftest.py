import pytest

from app import create_app
from app.extensions import db
from app.models import User


@pytest.fixture
def app(tmp_path):
    database = tmp_path / "test.db"

    app = create_app({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,
        "SECRET_KEY": "test-secret",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database}"
    })

    with app.app_context():
        db.create_all()

        user = User(
            name="Test User",
            email="test@example.com"
        )
        user.set_password("Password123!")

        db.session.add(user)
        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()