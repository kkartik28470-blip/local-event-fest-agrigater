from datetime import datetime, timedelta

import pytest

from app import create_app
from extensions import db
from models import Category, Event, Organizer, User
from services.time_utils import utc_now


@pytest.fixture()
def app():
    application = create_app({
        "TESTING": True,
        "SECRET_KEY": "test-key-not-for-production",
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "WTF_CSRF_ENABLED": False,
        "UPLOAD_FOLDER": __import__("pathlib").Path(__file__).parent / "uploads",
    })
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def records(app):
    with app.app_context():
        category = Category(name="Music", slug="music")
        organizer = Organizer(name="Local Collective", email="organizer@example.com")
        user = User(name="Asha Rao", email="asha@example.com")
        user.set_password("a-safe-test-password")
        db.session.add_all([category, organizer, user])
        db.session.flush()
        starts = utc_now() + timedelta(days=5)
        event = Event(
            title="Bengaluru Live Sessions",
            slug="bengaluru-live-sessions",
            summary="Independent live music in the city.",
            description="A longer event description.",
            category=category,
            organizer=organizer,
            starts_at=starts,
            ends_at=starts + timedelta(hours=3),
            venue="Freedom Park",
            city="Bengaluru",
            entry_fee=0,
            approval_status="approved",
        )
        pending = Event(
            title="Pending Community Music",
            slug="pending-community-music",
            summary="A pending event listing.",
            description="Waiting for administrator review.",
            category=category,
            organizer=organizer,
            starts_at=starts,
            ends_at=starts + timedelta(hours=2),
            venue="Community Hall",
            city="Mysuru",
            entry_fee=200,
            approval_status="pending",
        )
        db.session.add_all([event, pending])
        db.session.commit()
        return {"category": category.id, "user": user.id, "event": event.id, "pending": pending.id}
