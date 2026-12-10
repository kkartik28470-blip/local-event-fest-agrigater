from flask import Blueprint, flash, redirect, render_template, request, url_for

from extensions import db
from models import ContactMessage
from services.validators import valid_email

bp = Blueprint("contact", __name__)


@bp.route("/contact", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()
        if not name or len(name) > 100 or not valid_email(email):
            flash("Enter your name and a valid email address.", "error")
        elif not subject or len(subject) > 160 or not message or len(message) > 5000:
            flash("Add a subject and a message under 5,000 characters.", "error")
        else:
            db.session.add(ContactMessage(name=name, email=email, subject=subject, message=message))
            db.session.commit()
            flash("Your message was sent to the EventHub team.", "success")
            return redirect(url_for("contact.index"))
    return render_template("contact.html")
