from flask import Blueprint, flash, redirect, render_template, request, url_for

from extensions import db
from models import Category, Event, Festival, NewsletterSubscriber
from services.http import redirect_back
from services.validators import valid_email

bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    featured = Event.query.filter_by(approval_status="approved").order_by(Event.is_featured.desc(), Event.starts_at).limit(4).all()
    festivals = Festival.query.order_by(Festival.is_featured.desc(), Festival.next_date).limit(3).all()
    categories = Category.query.order_by(Category.name).all()
    return render_template("index.html", featured=featured, festivals=festivals, categories=categories)


@bp.post("/newsletter")
def newsletter():
    email = request.form.get("email", "").strip().lower()
    if not valid_email(email):
        flash("Enter a valid email address.", "error")
    elif NewsletterSubscriber.query.filter_by(email=email).first():
        flash("You are already on the list.", "info")
    else:
        db.session.add(NewsletterSubscriber(email=email))
        db.session.commit()
        flash("Your interest is saved. We'll announce local updates when newsletter delivery is available.", "success")
    return redirect_back(url_for("main.index"))
