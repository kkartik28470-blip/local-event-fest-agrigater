from datetime import timedelta

from extensions import db
from models import Event, EventReminder, Favourite, Notification
from services.time_utils import utc_now
from services.forms import parse_datetime


def test_public_search_filters_out_pending_and_supports_city_price(client, records):
    response = client.get("/events?city=Bengaluru&price=free&q=Live")
    assert response.status_code == 200
    assert b"Bengaluru Live Sessions" in response.data
    assert b"Pending Community Music" not in response.data
    response = client.get("/events?city=Mysuru&price=free")
    assert b"Pending Community Music" not in response.data


def test_event_detail_favourites_and_review(client, app, records):
    client.post("/login", data={"email": "asha@example.com", "password": "a-safe-test-password"})
    response = client.get("/events/bengaluru-live-sessions")
    assert response.status_code == 200
    assert b"About this event" in response.data
    response = client.post(f"/events/{records['event']}/favourite")
    assert response.status_code == 302
    with app.app_context():
        assert Favourite.query.filter_by(user_id=records["user"], event_id=records["event"]).count() == 1
    response = client.post(f"/events/{records['event']}/review", data={"rating": "5", "body": "A lovely evening."})
    assert response.status_code == 302


def test_submission_is_pending_until_admin_approval(client, records):
    client.post("/login", data={"email": "asha@example.com", "password": "a-safe-test-password"})
    starts = (utc_now() + timedelta(days=10)).strftime("%Y-%m-%dT%H:%M")
    ends = (utc_now() + timedelta(days=10, hours=2)).strftime("%Y-%m-%dT%H:%M")
    response = client.post("/submit-event", data={
        "title": "Neighbourhood Poetry",
        "summary": "A local poetry evening.",
        "description": "Open mic for local writers.",
        "category_id": str(records["category"]),
        "starts_at": starts,
        "ends_at": ends,
        "venue": "Library Room",
        "city": "Bengaluru",
        "organizer_name": "Asha",
        "organizer_email": "asha@example.com",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"review queue" in response.data.lower()
    assert b"Neighbourhood Poetry" not in client.get("/events").data


def test_event_input_uses_india_time_and_api_marks_utc(records, client):
    assert parse_datetime("2027-01-01T10:00").strftime("%H:%M") == "04:30"
    payload = client.get("/api/events?city=Bengaluru").get_json()
    assert len(payload["events"]) == 1
    assert payload["events"][0]["starts_at"].endswith("Z")


def test_reminders_become_in_app_notifications(app, client, records):
    client.post("/login", data={"email": "asha@example.com", "password": "a-safe-test-password"})
    client.post(f"/events/{records['event']}/reminder")
    with app.app_context():
        reminder = EventReminder.query.filter_by(user_id=records["user"], event_id=records["event"]).first()
        assert reminder is not None
        reminder.reminder_at = utc_now()
        db.session.commit()
        result = app.test_cli_runner().invoke(args=["send-due-reminders"])
        assert result.exit_code == 0
        assert Notification.query.filter_by(user_id=records["user"], title="Your event is coming up").count() == 1
