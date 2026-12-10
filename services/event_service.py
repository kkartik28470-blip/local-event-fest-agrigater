from datetime import datetime, timedelta

from sqlalchemy import or_

from models import Event
from services.time_utils import india_now, india_to_utc, utc_now


def search_events(args, page=1, per_page=9, public_only=True):
    query = Event.query
    if public_only:
        query = query.filter_by(approval_status="approved")
    term = args.get("q", "").strip()
    if term:
        pattern = f"%{term}%"
        query = query.filter(
            or_(
                Event.title.ilike(pattern),
                Event.summary.ilike(pattern),
                Event.venue.ilike(pattern),
                Event.city.ilike(pattern),
            )
        )
    for key, column in (("city", Event.city), ("category", Event.category_id)):
        value = args.get(key, "").strip()
        if value:
            if key == "category":
                query = query.filter(Event.category.has(slug=value))
            else:
                query = query.filter(column.ilike(value))
    if args.get("price") == "free":
        query = query.filter(Event.entry_fee == 0)
    elif args.get("price") == "paid":
        query = query.filter(Event.entry_fee > 0)
    date_filter = args.get("date")
    now = utc_now()
    if date_filter == "upcoming":
        query = query.filter(Event.starts_at >= now, Event.status != "cancelled")
    elif date_filter == "today":
        local_now = india_now()
        local_midnight = local_now.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)
        midnight = india_to_utc(local_midnight)
        query = query.filter(Event.starts_at >= midnight, Event.starts_at < midnight + timedelta(days=1))
    elif date_filter == "weekend":
        local_now = india_now()
        days_until_saturday = (5 - local_now.weekday()) % 7
        saturday_local = local_now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=days_until_saturday)
        saturday = india_to_utc(saturday_local.replace(tzinfo=None))
        query = query.filter(Event.starts_at >= saturday, Event.starts_at < saturday + timedelta(days=2))
    elif date_filter:
        try:
            target_local = datetime.strptime(date_filter, "%Y-%m-%d")
            target = india_to_utc(target_local)
            query = query.filter(Event.starts_at >= target, Event.starts_at < target + timedelta(days=1))
        except ValueError:
            pass
    sort = args.get("sort", "date")
    if sort == "popular":
        query = query.order_by(Event.view_count.desc(), Event.starts_at.asc())
    else:
        query = query.order_by(Event.starts_at.asc())
    return query.paginate(page=page, per_page=per_page, error_out=False)
