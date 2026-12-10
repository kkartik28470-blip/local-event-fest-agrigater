import re
import uuid
from io import BytesIO
from math import isfinite
from datetime import datetime

from flask import current_app
from PIL import Image, UnidentifiedImageError
from werkzeug.utils import secure_filename

from extensions import db
from models import Category, Event, Organizer
from services.time_utils import india_to_utc
from services.validators import valid_email, valid_url


def parse_datetime(value):
    return india_to_utc(datetime.strptime(value, "%Y-%m-%dT%H:%M"))


def save_event_image(file):
    if not file or not file.filename:
        return None
    filename = secure_filename(file.filename)
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]:
        raise ValueError("Choose a JPG, PNG or WebP image.")
    content = file.read()
    try:
        image = Image.open(BytesIO(content))
        formats = {"JPEG": {"jpg", "jpeg"}, "PNG": {"png"}, "WEBP": {"webp"}}
        if image.format not in formats or extension not in formats[image.format]:
            raise ValueError("The uploaded file is not a supported image.")
        image.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ValueError("The uploaded file is not a valid image.")
    target_name = f"{uuid.uuid4().hex}.{extension}"
    (current_app.config["UPLOAD_FOLDER"] / target_name).write_bytes(content)
    return f"/static/uploads/{target_name}"


def event_from_form(form, files, submitter=None, pending=False, existing=None):
    required = ("title", "summary", "description", "category_id", "starts_at", "ends_at", "venue", "city", "organizer_name", "organizer_email")
    values = {key: form.get(key, "").strip() for key in required}
    if any(not value for value in values.values()):
        raise ValueError("Fill in all required fields.")
    if len(values["title"]) > 180 or len(values["summary"]) > 320:
        raise ValueError("The title or summary is too long.")
    if not valid_email(values["organizer_email"]):
        raise ValueError("Enter a valid organizer contact email.")
    if (
        len(values["description"]) > 20000
        or len(values["venue"]) > 180
        or len(values["city"]) > 100
        or len(values["organizer_name"]) > 120
    ):
        raise ValueError("One or more event details exceed the allowed length.")
    try:
        starts_at, ends_at = parse_datetime(values["starts_at"]), parse_datetime(values["ends_at"])
        category_id = int(values["category_id"])
        fee = float(form.get("entry_fee", "0") or 0)
    except (ValueError, TypeError):
        raise ValueError("Enter valid dates, category and entry fee.")
    if starts_at >= ends_at or not isfinite(fee) or fee < 0:
        raise ValueError("The end time must be after the start time and entry fee cannot be negative.")
    try:
        latitude_text = form.get("latitude", "").strip()
        longitude_text = form.get("longitude", "").strip()
        latitude = float(latitude_text) if latitude_text else None
        longitude = float(longitude_text) if longitude_text else None
    except ValueError:
        raise ValueError("Enter valid map coordinates.")
    if (latitude is None) != (longitude is None) or (
        latitude is not None and not (-90 <= latitude <= 90 and -180 <= longitude <= 180)
    ):
        raise ValueError("Enter both valid latitude and longitude coordinates.")
    category = db.session.get(Category, category_id)
    if not category:
        raise ValueError("Choose a valid event category.")
    official_url, source_url = form.get("official_url", "").strip(), form.get("source_url", "").strip()
    if not valid_url(official_url) or not valid_url(source_url):
        raise ValueError("Website links must begin with https:// or http://.")
    organizer = existing.organizer if existing and existing.organizer else Organizer(
        name=values["organizer_name"], email=values["organizer_email"]
    )
    organizer.name, organizer.email = values["organizer_name"], values["organizer_email"]
    organizer.phone, organizer.website = form.get("organizer_phone", "").strip(), official_url
    db.session.add(organizer)
    if existing is None:
        slug = re.sub(r"[^a-z0-9]+", "-", values["title"].lower()).strip("-") or "event"
        unique_slug, suffix = slug, 2
        while Event.query.filter_by(slug=unique_slug).first():
            unique_slug = f"{slug}-{suffix}"
            suffix += 1
        existing = Event(slug=unique_slug, submitted_by_id=submitter.id if submitter else None)
    existing.title, existing.summary, existing.description = values["title"], values["summary"], values["description"]
    existing.category_id, existing.organizer = category.id, organizer
    existing.starts_at, existing.ends_at = starts_at, ends_at
    existing.venue, existing.city = values["venue"], values["city"]
    existing.address = form.get("address", "").strip()
    existing.latitude, existing.longitude = latitude, longitude
    existing.entry_fee = fee
    existing.official_url = official_url or None
    existing.source_url = source_url or None
    existing.source_name = form.get("source_name", "").strip() or None
    existing.important_info = form.get("important_info", "").strip()
    existing.schedule = form.get("schedule", "").strip()
    if pending:
        existing.approval_status = "pending"
    image = save_event_image(files.get("image"))
    if image:
        existing.image_url = image
    db.session.add(existing)
    return existing
