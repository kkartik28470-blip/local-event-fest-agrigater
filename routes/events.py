from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required

from extensions import db
from models import Category, Event, EventReminder, Favourite, Review
from services.event_service import search_events
from services.http import redirect_back
from services.time_utils import utc_now

bp = Blueprint("events", __name__)


@bp.get("/events")
def index():
    page = request.args.get("page", 1, type=int)
    pagination = search_events(request.args, page=page)
    categories = Category.query.order_by(Category.name).all()
    cities = [row[0] for row in db.session.query(Event.city).filter_by(approval_status="approved").distinct().order_by(Event.city)]
    return render_template("events.html", pagination=pagination, events=pagination.items, categories=categories, cities=cities)


@bp.get("/events/<slug>")
def detail(slug):
    event = Event.query.filter_by(slug=slug, approval_status="approved").first_or_404()
    event.view_count += 1
    db.session.commit()
    favourite_ids = {f.event_id for f in current_user.favourites} if current_user.is_authenticated else set()
    history = session.get("recently_viewed", [])
    session["recently_viewed"] = [event.id] + [item for item in history if item != event.id][:7]
    related = Event.query.filter(Event.category_id == event.category_id, Event.id != event.id, Event.approval_status == "approved").order_by(Event.starts_at).limit(3).all()
    reviews = Review.query.filter_by(event_id=event.id).order_by(Review.created_at.desc()).limit(20).all()
    is_favourite = event.id in favourite_ids
    has_reminder = bool(
        current_user.is_authenticated
        and EventReminder.query.filter_by(user_id=current_user.id, event_id=event.id).first()
    )
    return render_template("event_details.html", event=event, related=related, reviews=reviews, is_favourite=is_favourite, has_reminder=has_reminder)


@bp.post("/events/<int:event_id>/favourite")
@login_required
def toggle_favourite(event_id):
    event = Event.query.filter_by(id=event_id, approval_status="approved").first_or_404()
    favourite = Favourite.query.filter_by(user_id=current_user.id, event_id=event.id).first()
    if favourite:
        db.session.delete(favourite)
        db.session.commit()
        saved = False
    else:
        db.session.add(Favourite(user_id=current_user.id, event_id=event.id))
        db.session.commit()
        saved = True
    if request.accept_mimetypes.best == "application/json":
        return jsonify({"saved": saved})
    flash("Event saved." if saved else "Event removed from saved events.", "success")
    return redirect_back(url_for("events.detail", slug=event.slug))


@bp.post("/events/<int:event_id>/review")
@login_required
def review(event_id):
    event = Event.query.filter_by(id=event_id, approval_status="approved").first_or_404()
    rating = request.form.get("rating", type=int)
    body = request.form.get("body", "").strip()
    if not rating or not 1 <= rating <= 5 or not body or len(body) > 1000:
        flash("Add a review and choose a rating from 1 to 5.", "error")
    else:
        item = Review.query.filter_by(user_id=current_user.id, event_id=event.id).first()
        if item:
            item.rating, item.body = rating, body
        else:
            db.session.add(Review(user_id=current_user.id, event_id=event.id, rating=rating, body=body))
        db.session.commit()
        flash("Thanks for sharing your review.", "success")
    return redirect(url_for("events.detail", slug=event.slug))


@bp.post("/events/<int:event_id>/reminder")
@login_required
def toggle_reminder(event_id):
    from datetime import timedelta

    event = Event.query.filter_by(id=event_id, approval_status="approved").first_or_404()
    reminder = EventReminder.query.filter_by(user_id=current_user.id, event_id=event.id).first()
    if reminder:
        db.session.delete(reminder)
        db.session.commit()
        flash("Event reminder removed.", "info")
    elif event.starts_at > utc_now():
        db.session.add(EventReminder(
            user_id=current_user.id,
            event_id=event.id,
            reminder_at=max(utc_now(), event.starts_at - timedelta(days=1)),
        ))
        db.session.commit()
        flash("Reminder saved. It will appear in your EventHub notifications when due.", "success")
    else:
        flash("Reminders are available for upcoming events.", "error")
    return redirect_back(url_for("events.detail", slug=event.slug))


@bp.get("/api/events")
def api_events():
    pagination = search_events(request.args, page=request.args.get("page", 1, type=int), per_page=100)
    return jsonify({"events": [{
        "id": item.id, "title": item.title, "slug": item.slug, "city": item.city,
        "venue": item.venue, "starts_at": item.starts_at.isoformat() + "Z",
        "latitude": item.latitude, "longitude": item.longitude,
        "category": item.category.name, "url": url_for("events.detail", slug=item.slug),
    } for item in pagination.items], "page": pagination.page, "pages": pagination.pages, "total": pagination.total})
