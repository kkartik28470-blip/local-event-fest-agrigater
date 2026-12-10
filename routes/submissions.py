from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models import Category, EventSubmission
from services.forms import event_from_form
from services.notification_service import notify

bp = Blueprint("submissions", __name__)


@bp.route("/submit-event", methods=["GET", "POST"])
@login_required
def submit_event():
    categories = Category.query.order_by(Category.name).all()
    if not categories:
        flash("Event categories are not available yet.", "error")
        return redirect(url_for("main.index"))
    if request.method == "POST":
        try:
            event = event_from_form(request.form, request.files, submitter=current_user, pending=True)
            db.session.flush()
            db.session.add(EventSubmission(event=event, submitter=current_user))
            notify(current_user.id, "Submission received", f"We'll review “{event.title}” and let you know when it's approved.", url_for("users.dashboard"))
            db.session.commit()
            flash("Your event is in the review queue. Thanks for sharing it!", "success")
            return redirect(url_for("users.dashboard"))
        except ValueError as error:
            db.session.rollback()
            flash(str(error), "error")
    return render_template("submit_event.html", categories=categories)
