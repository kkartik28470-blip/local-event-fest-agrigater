from datetime import datetime, timezone
from zoneinfo import ZoneInfo

INDIA_TIME = ZoneInfo("Asia/Kolkata")


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def india_now():
    return datetime.now(INDIA_TIME)


def india_to_utc(value):
    return value.replace(tzinfo=INDIA_TIME).astimezone(timezone.utc).replace(tzinfo=None)


def format_event_time(value, format_string):
    return value.replace(tzinfo=timezone.utc).astimezone(INDIA_TIME).strftime(format_string)
