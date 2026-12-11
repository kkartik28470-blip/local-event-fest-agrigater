import click
import os
from datetime import timedelta
from pathlib import Path

from flask import Flask, current_app, jsonify, render_template, request
from flask_mail import Mail, Message
from flask_login import current_user
from config import Config
from extensions import csrf, db, login_manager
from services.time_utils import utc_now


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    if os.getenv("APP_ENV") == "production" and app.config["SECRET_KEY"] == "local-development-key-change-before-deploy":
        raise RuntimeError("Set SECRET_KEY in the production environment.")

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail = Mail(app) if app.config.get("MAIL_SERVER") else None
    if mail:
        class Mailer:
            @staticmethod
            def send_reset(user, token):
                reset_url = app.url_for("auth.reset_password", token=token, _external=True)
                message = Message(
                    subject="Reset your EventHub password",
                    recipients=[user.email],
                    body=f"Use this link within one hour to reset your password:\n\n{reset_url}",
                )
                mail.send(message)
        app.extensions["eventhub_mailer"] = Mailer

    from routes.admin import bp as admin_bp
    from routes.auth import bp as auth_bp
    from routes.contact import bp as contact_bp
    from routes.events import bp as events_bp
    from routes.festivals import bp as festivals_bp
    from routes.main import bp as main_bp
    from routes.submissions import bp as submissions_bp
    from routes.users import bp as users_bp

    for blueprint in (main_bp, auth_bp, contact_bp, events_bp, festivals_bp, submissions_bp, users_bp, admin_bp):
        app.register_blueprint(blueprint)

    @app.context_processor
    def global_template_values():
        from models import Notification

        unread = 0
        if current_user.is_authenticated:
            unread = Notification.query.filter_by(user_id=current_user.id, read_at=None).count()
        from services.time_utils import format_event_time

        return {
            "unread_notifications": unread,
            "current_year": utc_now().year,
            "format_event_time": format_event_time,
        }

    @app.errorhandler(413)
    def too_large(_error):
        return render_template("error.html", code=413, message="That upload is larger than 5 MB."), 413

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", code=403, message="You don't have access to this page."), 403

    @app.errorhandler(404)
    def not_found(_error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Not found"}), 404
        return render_template("error.html", code=404, message="We couldn't find that page."), 404

    @app.errorhandler(500)
    def internal_error(error):
        current_app.logger.error(
            "Unhandled server error: %s",
            error,
            exc_info=getattr(error, "original_exception", None) or error,
        )
        db.session.rollback()
        if request.path.startswith("/api/"):
            return jsonify({"error": "An unexpected error occurred."}), 500
        return render_template("error.html", code=500, message="Something went wrong. Please try again."), 500

    @app.cli.command("init-db")
    def init_db():
        """Create database tables."""
        db.create_all()
        click.echo("Database tables created.")

    @app.cli.command("seed")
    def seed_db():
        """Insert clearly marked demonstration data."""
        from models import Category, Event, Festival, Organizer

        categories = [
            ("Cultural festivals", "cultural-festivals", "sparkles", "#df7c45"),
            ("College events", "college-events", "graduation-cap", "#7357dc"),
            ("Music & entertainment", "music-entertainment", "music", "#ec6684"),
            ("Workshops", "workshops", "lightbulb", "#4786c9"),
            ("Technology", "technology", "cpu", "#2c9b88"),
            ("Art & exhibitions", "art-exhibitions", "palette", "#aa65bc"),
            ("Community", "community", "users", "#d18c31"),
            ("Food & culture", "food-culture", "utensils", "#dd6570"),
        ]
        for name, slug, icon, color in categories:
            if not Category.query.filter_by(slug=slug).first():
                db.session.add(Category(name=name, slug=slug, icon=icon, color=color))
        db.session.flush()
        category_by_slug = {item.slug: item for item in Category.query.all()}
        showcase = Organizer.query.filter_by(email="hello@eventhub.example").first()
        if not showcase:
            showcase = Organizer(name="EventHub Community", email="hello@eventhub.example")
            db.session.add(showcase)
            db.session.flush()
        event_examples = [
            ("A Bengaluru Evening: Live in the Garden City", "A sample showcase of local live music, independent artists and Bengaluru's creative energy.", "music-entertainment", 4, "Freedom Park", "Bengaluru", 450, "Music"),
            ("Mysuru Makers & Design Weekend", "A sample community gathering for thoughtful design, local makers and hands-on ideas.", "art-exhibitions", 8, "Kalamandira", "Mysuru", 0, "Design"),
            ("Build for Bharat: Student Tech Meetup", "A sample student-led technology meetup with short talks, demos and collaborative sessions.", "technology", 12, "Hubballi Innovation Centre", "Hubballi", 199, "Technology"),
            ("Coastal Kitchen: A Food Stories Workshop", "A sample cooking and storytelling session inspired by Karnataka's coastal food traditions.", "food-culture", 17, "Kadri Community Hall", "Mangaluru", 299, "Food"),
            ("Creative Careers: Portfolio Lab", "A sample practical workshop for creative students building their first professional portfolio.", "workshops", 23, "Church Street Studio", "Bengaluru", 0, "Workshop"),
        ]
        event_images = [
            "https://images.unsplash.com/photo-1501386761578-eac5c94b800a?auto=format&fit=crop&w=1000&q=80",
            "https://images.unsplash.com/photo-1494438639946-1ebd1d20bf85?auto=format&fit=crop&w=1000&q=80",
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=1000&q=80",
            "https://images.unsplash.com/photo-1556911220-bff31c812dba?auto=format&fit=crop&w=1000&q=80",
            "https://images.unsplash.com/photo-1516321318423-f06f85e504b3?auto=format&fit=crop&w=1000&q=80",
        ]
        for example_index, (title, summary, category_slug, days, venue, city, fee, theme) in enumerate(event_examples):
            slug = title.lower().replace(":", "").replace(" ", "-")
            if Event.query.filter_by(slug=slug).first():
                continue
            starts = utc_now() + timedelta(days=days)
            db.session.add(Event(
                title=title, slug=slug, summary=summary, description=(
                    f"Demonstration listing for EventHub. This sample {theme.lower()} experience "
                    "shows how organizers can share schedules, venue details and practical information. "
                    "This is not a real-world event announcement; check back after organizers publish verified listings."
                ), category=category_by_slug[category_slug], organizer=showcase,
                starts_at=starts, ends_at=starts + timedelta(hours=4), venue=venue, city=city,
                address=venue + ", " + city, entry_fee=fee, image_url=event_images[example_index],
                is_featured=days in {4, 12}, is_sample=True, approval_status="approved",
                latitude=None, longitude=None, source_name="EventHub demonstration data",
            ))
        festival_examples = [
            ("Ugadi", "A new year, welcomed with fresh beginnings", "Ugadi marks the traditional new year across parts of southern India. Customs and calendar dates vary by region and year.", "Karnataka"),
            ("Mysuru Dasara", "Ten days of heritage, art and public celebration", "Mysuru Dasara is a major cultural celebration associated with the city's royal and artistic heritage. Dates follow the lunar calendar and official annual schedules.", "Karnataka"),
            ("Karaga", "A historic Bengaluru community procession", "Bengaluru Karaga is a traditional city festival connected to the Thigala community. Event schedules are announced locally and can change each year.", "Karnataka"),
        ]
        for name, summary, description, state in festival_examples:
            slug = name.lower().replace(" ", "-")
            if not Festival.query.filter_by(slug=slug).first():
                image_url = {
                    "Ugadi": "https://images.unsplash.com/photo-1518005020951-eccb494ad742?auto=format&fit=crop&w=1000&q=80",
                    "Mysuru Dasara": "https://images.unsplash.com/photo-1518709268805-4e9042af9f23?auto=format&fit=crop&w=1000&q=80",
                    "Karaga": "https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=1000&q=80",
                }[name]
                db.session.add(Festival(
                    name=name, slug=slug, summary=summary, description=description,
                    significance="Sample cultural background. Consult official local and tourism sources for current details.",
                    state=state, city="Mysuru" if name == "Mysuru Dasara" else "Bengaluru",
                    next_date=None, duration_days=1, source_url=None,
                    date_is_approximate=True, is_sample=True, is_featured=True, image_url=image_url,
                ))
        db.session.commit()
        click.echo("Sample categories, events and festivals added. Sample listings are explicitly labelled.")

    @app.cli.command("create-admin")
    @click.option("--email", prompt=True)
    @click.option("--name", prompt="Display name")
    @click.password_option()
    def create_admin(email, name, password):
        """Create or promote an administrator account."""
        from models import User

        user = User.query.filter_by(email=email.strip().lower()).first()
        if user is None:
            user = User(name=name.strip(), email=email.strip().lower())
            user.set_password(password)
            db.session.add(user)
        user.role = "admin"
        db.session.commit()
        click.echo(f"Administrator access enabled for {user.email}.")

    @app.cli.command("send-due-reminders")
    def send_due_reminders():
        """Create in-app notifications for due event reminders."""
        from models import EventReminder, Notification

        reminders = EventReminder.query.filter(
            EventReminder.reminder_at <= utc_now(), EventReminder.delivered_at.is_(None)
        ).all()
        for reminder in reminders:
            db.session.add(Notification(
                user_id=reminder.user_id,
                title="Your event is coming up",
                message=f"{reminder.event.title} starts soon at {reminder.event.venue}, {reminder.event.city}.",
                url=f"/events/{reminder.event.slug}",
            ))
            reminder.delivered_at = utc_now()
        db.session.commit()
        click.echo(f"Created {len(reminders)} in-app reminder(s).")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(app.config.get("PORT", 5000)), debug=app.config.get("DEBUG", False))
