from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from extensions import db
from services.time_utils import utc_now


class TimestampMixin:
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now, index=True)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=utc_now, onupdate=utc_now
    )


class User(UserMixin, TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user", index=True)
    city = db.Column(db.String(100), nullable=False, default="Bengaluru")
    bio = db.Column(db.String(500))
    favourites = db.relationship("Favourite", back_populates="user", cascade="all, delete-orphan")
    notifications = db.relationship(
        "Notification", back_populates="user", cascade="all, delete-orphan"
    )
    reviews = db.relationship("Review", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == "admin"


class Category(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    slug = db.Column(db.String(90), unique=True, nullable=False, index=True)
    icon = db.Column(db.String(50), nullable=False, default="sparkles")
    color = db.Column(db.String(20), nullable=False, default="#7255d9")
    events = db.relationship("Event", back_populates="category")


class Organizer(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(40))
    website = db.Column(db.String(500))
    events = db.relationship("Event", back_populates="organizer")


class Event(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False, index=True)
    slug = db.Column(db.String(200), unique=True, nullable=False, index=True)
    summary = db.Column(db.String(320), nullable=False)
    description = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String(500))
    category_id = db.Column(db.Integer, db.ForeignKey("category.id"), nullable=False, index=True)
    organizer_id = db.Column(db.Integer, db.ForeignKey("organizer.id"), index=True)
    starts_at = db.Column(db.DateTime, nullable=False, index=True)
    ends_at = db.Column(db.DateTime, nullable=False, index=True)
    venue = db.Column(db.String(180), nullable=False, index=True)
    city = db.Column(db.String(100), nullable=False, index=True)
    address = db.Column(db.String(300))
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    entry_fee = db.Column(db.Float, nullable=False, default=0)
    currency = db.Column(db.String(3), nullable=False, default="INR")
    official_url = db.Column(db.String(500))
    source_url = db.Column(db.String(500))
    source_name = db.Column(db.String(120))
    source_verified = db.Column(db.Boolean, nullable=False, default=False)
    is_sample = db.Column(db.Boolean, nullable=False, default=False)
    is_featured = db.Column(db.Boolean, nullable=False, default=False, index=True)
    status = db.Column(db.String(20), nullable=False, default="upcoming", index=True)
    approval_status = db.Column(db.String(20), nullable=False, default="approved", index=True)
    important_info = db.Column(db.Text)
    schedule = db.Column(db.Text)
    submitted_by_id = db.Column(db.Integer, db.ForeignKey("user.id"), index=True)
    view_count = db.Column(db.Integer, nullable=False, default=0, index=True)
    category = db.relationship("Category", back_populates="events")
    organizer = db.relationship("Organizer", back_populates="events")
    favourites = db.relationship("Favourite", back_populates="event", cascade="all, delete-orphan")
    reviews = db.relationship("Review", back_populates="event", cascade="all, delete-orphan")

    @property
    def event_status(self):
        now = utc_now()
        if self.status == "cancelled":
            return "Cancelled"
        if self.ends_at < now:
            return "Completed"
        if self.starts_at <= now <= self.ends_at:
            return "Ongoing"
        return "Upcoming"

    @property
    def is_free(self):
        return self.entry_fee == 0


class Festival(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False, index=True)
    slug = db.Column(db.String(180), unique=True, nullable=False, index=True)
    image_url = db.Column(db.String(500))
    summary = db.Column(db.String(320), nullable=False)
    description = db.Column(db.Text, nullable=False)
    significance = db.Column(db.Text)
    celebrations = db.Column(db.Text)
    state = db.Column(db.String(100), nullable=False, default="Karnataka", index=True)
    city = db.Column(db.String(100), index=True)
    next_date = db.Column(db.Date)
    duration_days = db.Column(db.Integer, nullable=False, default=1)
    source_url = db.Column(db.String(500))
    date_is_approximate = db.Column(db.Boolean, nullable=False, default=True)
    is_sample = db.Column(db.Boolean, nullable=False, default=True)
    is_featured = db.Column(db.Boolean, nullable=False, default=False)


class Favourite(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    event_id = db.Column(db.Integer, db.ForeignKey("event.id"), nullable=False, index=True)
    user = db.relationship("User", back_populates="favourites")
    event = db.relationship("Event", back_populates="favourites")
    __table_args__ = (db.UniqueConstraint("user_id", "event_id", name="uq_favourite_user_event"),)


class Notification(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    url = db.Column(db.String(500))
    read_at = db.Column(db.DateTime)
    user = db.relationship("User", back_populates="notifications")


class FestivalFavourite(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    festival_id = db.Column(db.Integer, db.ForeignKey("festival.id"), nullable=False, index=True)
    festival = db.relationship("Festival")
    __table_args__ = (
        db.UniqueConstraint("user_id", "festival_id", name="uq_festival_favourite_user"),
    )


class EventReminder(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    event_id = db.Column(db.Integer, db.ForeignKey("event.id"), nullable=False, index=True)
    reminder_at = db.Column(db.DateTime, nullable=False, index=True)
    delivered_at = db.Column(db.DateTime)
    event = db.relationship("Event")
    user = db.relationship("User")
    __table_args__ = (
        db.UniqueConstraint("user_id", "event_id", name="uq_event_reminder_user"),
    )


class NewsletterSubscriber(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)


class ContactMessage(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), nullable=False, index=True)
    subject = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="new", index=True)


class EventSubmission(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("event.id"), nullable=False, unique=True)
    submitter_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    review_note = db.Column(db.String(500))
    event = db.relationship("Event")
    submitter = db.relationship("User")


class Review(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    event_id = db.Column(db.Integer, db.ForeignKey("event.id"), nullable=False, index=True)
    rating = db.Column(db.Integer, nullable=False)
    body = db.Column(db.String(1000), nullable=False)
    user = db.relationship("User", back_populates="reviews")
    event = db.relationship("Event", back_populates="reviews")
    __table_args__ = (db.UniqueConstraint("user_id", "event_id", name="uq_review_user_event"),)
