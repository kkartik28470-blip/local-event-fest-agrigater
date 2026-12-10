from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from extensions import db
from models import Category, ContactMessage, Event, EventSubmission, Festival, User
from services.forms import event_from_form
from services.notification_service import notify
from services.time_utils import utc_now
from services.validators import valid_url

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.before_request
@login_required
def require_admin():
    if not current_user.is_admin:
        abort(403)


@bp.get("/")
def dashboard():
    total_events = Event.query.count()
    stats = {
        "total_events": total_events,
        "upcoming": Event.query.filter(Event.starts_at >= utc_now(), Event.approval_status == "approved").count(),
        "completed": Event.query.filter(Event.ends_at < utc_now(), Event.approval_status == "approved").count(),
        "users": User.query.count(),
        "festivals": Festival.query.count(),
        "pending": Event.query.filter_by(approval_status="pending").count(),
    }
    categories = [
        (name, count)
        for name, count in db.session.query(Category.name, func.count(Event.id)).outerjoin(Event).group_by(Category.id).all()
    ]
    events = Event.query.order_by(Event.created_at.desc()).limit(12).all()
    return render_template("admin_dashboard.html", stats=stats, categories=categories, events=events)


@bp.get("/events")
def events():
    query = Event.query
    term = request.args.get("q", "").strip()
    if term:
        query = query.filter(Event.title.ilike(f"%{term}%") | Event.city.ilike(f"%{term}%") | Event.venue.ilike(f"%{term}%"))
    page = request.args.get("page", 1, type=int)
    pagination = query.order_by(Event.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    return render_template("admin_events.html", pagination=pagination)


@bp.route("/events/new", methods=["GET", "POST"])
@bp.route("/events/<int:event_id>/edit", methods=["GET", "POST"])
def event_form(event_id=None):
    event = db.get_or_404(Event, event_id) if event_id else None
    categories = Category.query.order_by(Category.name).all()
    if request.method == "POST":
        try:
            event = event_from_form(request.form, request.files, existing=event)
            event.approval_status = request.form.get("approval_status", "approved") if request.form.get("approval_status") in {"approved", "pending", "rejected"} else "approved"
            event.status = request.form.get("status", "upcoming") if request.form.get("status") in {"upcoming", "cancelled"} else "upcoming"
            event.is_featured = bool(request.form.get("is_featured"))
            event.source_verified = bool(request.form.get("source_verified")) and bool(event.source_url)
            db.session.commit()
            flash("Event saved.", "success")
            return redirect(url_for("admin.dashboard"))
        except ValueError as error:
            db.session.rollback()
            flash(str(error), "error")
    return render_template("admin_event_form.html", event=event, categories=categories)


@bp.post("/events/<int:event_id>/delete")
def delete_event(event_id):
    event = db.get_or_404(Event, event_id)
    EventSubmission.query.filter_by(event_id=event.id).delete()
    from models import EventReminder
    EventReminder.query.filter_by(event_id=event.id).delete()
    db.session.delete(event)
    db.session.commit()
    flash("Event deleted.", "success")
    return redirect(url_for("admin.dashboard"))


@bp.get("/submissions")
def submissions():
    items = EventSubmission.query.order_by(EventSubmission.created_at.asc()).all()
    return render_template("admin_submissions.html", submissions=items)


@bp.post("/submissions/<int:submission_id>/<decision>")
def review_submission(submission_id, decision):
    if decision not in {"approve", "reject"}:
        abort(404)
    submission = db.get_or_404(EventSubmission, submission_id)
    event = submission.event
    event.approval_status = "approved" if decision == "approve" else "rejected"
    event.source_verified = decision == "approve" and bool(event.source_url)
    submission.review_note = request.form.get("review_note", "").strip() or None
    notify(submission.submitter_id, f"Event {event.approval_status}", f"Your event “{event.title}” was {event.approval_status}.", url_for("users.dashboard"))
    db.session.commit()
    flash(f"Submission {event.approval_status}.", "success")
    return redirect(url_for("admin.submissions"))


@bp.route("/categories", methods=["GET", "POST"])
def categories():
    if request.method == "POST":
        import re
        name = request.form.get("name", "").strip()
        if not name or len(name) > 80:
            flash("Enter a category name under 80 characters.", "error")
        else:
            slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
            if Category.query.filter((Category.name.ilike(name)) | (Category.slug == slug)).first():
                flash("That category already exists.", "error")
            else:
                db.session.add(Category(name=name, slug=slug, icon="sparkles"))
                db.session.commit()
                flash("Category added.", "success")
        return redirect(url_for("admin.categories"))
    return render_template("admin_categories.html", categories=Category.query.order_by(Category.name).all())


@bp.post("/categories/<int:category_id>/delete")
def delete_category(category_id):
    category = db.get_or_404(Category, category_id)
    if category.events:
        flash("Move or delete this category's events before deleting the category.", "error")
    else:
        db.session.delete(category)
        db.session.commit()
        flash("Category deleted.", "success")
    return redirect(url_for("admin.categories"))


@bp.get("/users")
def users():
    people = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin_users.html", people=people)


@bp.get("/contact")
def contact_messages():
    messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    return render_template("admin_contacts.html", messages=messages)


@bp.post("/contact/<int:message_id>/handled")
def mark_contact_handled(message_id):
    message = db.get_or_404(ContactMessage, message_id)
    message.status = "handled"
    db.session.commit()
    flash("Message marked as handled.", "success")
    return redirect(url_for("admin.contact_messages"))


@bp.post("/users/<int:user_id>/role")
def user_role(user_id):
    person = db.get_or_404(User, user_id)
    role = request.form.get("role")
    if person.id == current_user.id:
        flash("You cannot change your own admin role.", "error")
    elif role not in {"user", "admin"}:
        abort(400)
    else:
        person.role = role
        db.session.commit()
        flash("User access updated.", "success")
    return redirect(url_for("admin.users"))


@bp.route("/festivals", methods=["GET", "POST"])
def festivals():
    if request.method == "POST":
        from datetime import date
        import re
        name = request.form.get("name", "").strip()
        summary = request.form.get("summary", "").strip()
        description = request.form.get("description", "").strip()
        state = request.form.get("state", "").strip()
        try:
            next_date = date.fromisoformat(request.form.get("next_date", "")) if request.form.get("next_date") else None
            duration = int(request.form.get("duration_days", "1"))
        except ValueError:
            next_date, duration = None, 0
        if not name or not summary or not description or not state or not 1 <= duration <= 60:
            flash("Enter the required festival details and a valid duration.", "error")
        else:
            slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
            if Festival.query.filter_by(slug=slug).first():
                slug = f"{slug}-{int(utc_now().timestamp())}"
            source_url = request.form.get("source_url", "").strip()
            image_url = request.form.get("image_url", "").strip()
            if not valid_url(source_url) or not valid_url(image_url):
                flash("Source links must begin with https:// or http://.", "error")
                return redirect(url_for("admin.festivals"))
            festival = Festival(name=name, slug=slug, summary=summary, description=description, state=state,
                city=request.form.get("city", "").strip() or None, next_date=next_date, duration_days=duration,
                significance=request.form.get("significance", "").strip(), celebrations=request.form.get("celebrations", "").strip(),
                source_url=source_url or None, image_url=image_url or None,
                is_sample=False, date_is_approximate=bool(request.form.get("date_is_approximate")))
            db.session.add(festival)
            db.session.commit()
            flash("Festival added.", "success")
        return redirect(url_for("admin.festivals"))
    return render_template("admin_festivals.html", festivals=Festival.query.order_by(Festival.name).all())


@bp.route("/festivals/<int:festival_id>/edit", methods=["GET", "POST"])
def edit_festival(festival_id):
    from datetime import date
    festival = db.get_or_404(Festival, festival_id)
    if request.method == "POST":
        name, summary = request.form.get("name", "").strip(), request.form.get("summary", "").strip()
        description, state = request.form.get("description", "").strip(), request.form.get("state", "").strip()
        source_url = request.form.get("source_url", "").strip()
        image_url = request.form.get("image_url", "").strip()
        try:
            next_date = date.fromisoformat(request.form.get("next_date", "")) if request.form.get("next_date") else None
            duration = int(request.form.get("duration_days", "1"))
        except ValueError:
            next_date, duration = None, 0
        if not name or not summary or not description or not state or not 1 <= duration <= 60:
            flash("Enter the required festival details and a valid duration.", "error")
        elif not valid_url(source_url) or not valid_url(image_url):
            flash("Source links must begin with https:// or http://.", "error")
        else:
            festival.name, festival.summary, festival.description, festival.state = name, summary, description, state
            festival.city = request.form.get("city", "").strip() or None
            festival.next_date, festival.duration_days = next_date, duration
            festival.significance = request.form.get("significance", "").strip()
            festival.celebrations = request.form.get("celebrations", "").strip()
            festival.source_url = source_url or None
            festival.image_url = image_url or None
            festival.date_is_approximate = bool(request.form.get("date_is_approximate"))
            festival.is_featured = bool(request.form.get("is_featured"))
            db.session.commit()
            flash("Festival guide updated.", "success")
            return redirect(url_for("admin.festivals"))
    return render_template("admin_festival_form.html", festival=festival)


@bp.post("/festivals/<int:festival_id>/delete")
def delete_festival(festival_id):
    from models import FestivalFavourite
    festival = db.get_or_404(Festival, festival_id)
    FestivalFavourite.query.filter_by(festival_id=festival.id).delete()
    db.session.delete(festival)
    db.session.commit()
    flash("Festival guide deleted.", "success")
    return redirect(url_for("admin.festivals"))
