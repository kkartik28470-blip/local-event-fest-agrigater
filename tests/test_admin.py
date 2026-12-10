from extensions import db
from models import User


def test_admin_routes_reject_regular_users(client, records):
    client.post("/login", data={"email": "asha@example.com", "password": "a-safe-test-password"})
    assert client.get("/admin/").status_code == 403


def test_admin_can_review_submission_and_manage_catalog(client, app, records):
    with app.app_context():
        user = db.session.get(User, records["user"])
        user.role = "admin"
        db.session.commit()
    client.post("/login", data={"email": "asha@example.com", "password": "a-safe-test-password"})
    assert client.get("/admin/").status_code == 200
    assert client.get("/admin/events?q=Freedom").status_code == 200
    assert client.get("/admin/categories").status_code == 200
    assert client.get("/admin/festivals").status_code == 200


def test_admin_event_creation_and_category_constraints(client, app, records):
    with app.app_context():
        user = db.session.get(User, records["user"])
        user.role = "admin"
        db.session.commit()
    client.post("/login", data={"email": "asha@example.com", "password": "a-safe-test-password"})
    form = {
        "title": "A Fresh Local Workshop",
        "summary": "A practical workshop for the city.",
        "description": "Full event details for people attending.",
        "category_id": str(records["category"]),
        "starts_at": "2030-07-10T10:00",
        "ends_at": "2030-07-10T13:00",
        "venue": "Studio One",
        "city": "Bengaluru",
        "organizer_name": "Event Team",
        "organizer_email": "events@example.com",
        "entry_fee": "0",
        "approval_status": "approved",
        "status": "upcoming",
    }
    response = client.post("/admin/events/new", data=form)
    assert response.status_code == 302
    assert b"A Fresh Local Workshop" in client.get("/events").data


def test_contact_message_is_saved_for_admin_follow_up(client, app, records):
    response = client.post("/contact", data={
        "name": "Community Member",
        "email": "member@example.com",
        "subject": "A local idea",
        "message": "Please add our neighbourhood art walk.",
    }, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        user = db.session.get(User, records["user"])
        user.role = "admin"
        db.session.commit()
    client.post("/login", data={"email": "asha@example.com", "password": "a-safe-test-password"})
    assert b"A local idea" in client.get("/admin/contact").data
