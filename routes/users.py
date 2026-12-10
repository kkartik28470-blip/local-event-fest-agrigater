from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required
from extensions import db
from models import Event, EventReminder, FestivalFavourite, Favourite, Notification
from services.http import redirect_back
from services.time_utils import utc_now

bp = Blueprint("users", __name__)


@bp.get("/dashboard")
@login_required
def dashboard():
    event_favourites = Favourite.query.filter_by(user_id=current_user.id).order_by(Favourite.created_at.desc()).all()
    festival_favourites = FestivalFavourite.query.filter_by(user_id=current_user.id).order_by(FestivalFavourite.created_at.desc()).all()
    history_ids = session.get("recently_viewed", [])
    history = Event.query.filter(Event.id.in_(history_ids), Event.approval_status == "approved").all() if history_ids else []
    history.sort(key=lambda event: history_ids.index(event.id))
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).limit(12).all()
    reminders = EventReminder.query.filter_by(user_id=current_user.id).order_by(EventReminder.reminder_at).all()
    submissions = Event.query.filter_by(submitted_by_id=current_user.id).order_by(Event.created_at.desc()).all()
    return render_template("dashboard.html", event_favourites=event_favourites, festival_favourites=festival_favourites, history=history, notifications=notifications, reminders=reminders, submissions=submissions)


@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name, city, bio = request.form.get("name", "").strip(), request.form.get("city", "").strip(), request.form.get("bio", "").strip()
        if not name or len(name) > 100 or not city or len(city) > 100 or len(bio) > 500:
            flash("Check your name, city and bio lengths.", "error")
        elif request.form.get("password"):
            password = request.form.get("password")
            if len(password) < 10 or not current_user.check_password(request.form.get("current_password", "")):
                flash("Enter your current password and a new password of at least 10 characters.", "error")
            else:
                current_user.set_password(password)
                current_user.name, current_user.city, current_user.bio = name, city, bio
                db.session.commit()
                flash("Profile and password updated.", "success")
        else:
            current_user.name, current_user.city, current_user.bio = name, city, bio
            db.session.commit()
            flash("Profile updated.", "success")
    return render_template("profile.html")


@bp.post("/notifications/<int:notification_id>/read")
@login_required
def mark_notification_read(notification_id):
    notification = Notification.query.filter_by(id=notification_id, user_id=current_user.id).first_or_404()
    notification.read_at = utc_now()
    db.session.commit()
    return redirect_back(url_for("users.dashboard"))
