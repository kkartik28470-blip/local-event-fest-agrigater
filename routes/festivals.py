from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models import Festival, FestivalFavourite
from services.http import redirect_back

bp = Blueprint("festivals", __name__)


@bp.get("/festivals")
def index():
    query = Festival.query
    search = request.args.get("q", "").strip()
    if search:
        query = query.filter(Festival.name.ilike(f"%{search}%"))
    state = request.args.get("state", "").strip()
    if state:
        query = query.filter(Festival.state.ilike(state))
    festivals = query.order_by(Festival.next_date.is_(None), Festival.next_date, Festival.name).all()
    states = [row[0] for row in db.session.query(Festival.state).distinct().order_by(Festival.state)]
    return render_template("festivals.html", festivals=festivals, states=states)


@bp.get("/festivals/<slug>")
def detail(slug):
    festival = Festival.query.filter_by(slug=slug).first_or_404()
    saved = bool(current_user.is_authenticated and FestivalFavourite.query.filter_by(user_id=current_user.id, festival_id=festival.id).first())
    return render_template("festival_details.html", festival=festival, saved=saved)


@bp.post("/festivals/<int:festival_id>/favourite")
@login_required
def toggle_favourite(festival_id):
    festival = db.get_or_404(Festival, festival_id)
    item = FestivalFavourite.query.filter_by(user_id=current_user.id, festival_id=festival.id).first()
    if item:
        db.session.delete(item)
        flash("Festival removed from your saved list.", "info")
    else:
        db.session.add(FestivalFavourite(user_id=current_user.id, festival_id=festival.id))
        flash("Festival saved to your list.", "success")
    db.session.commit()
    return redirect_back(url_for("festivals.detail", slug=festival.slug))
