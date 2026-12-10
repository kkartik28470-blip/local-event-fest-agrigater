from models import Notification


def notify(user_id, title, message, url=None):
    item = Notification(user_id=user_id, title=title, message=message, url=url)
    from extensions import db

    db.session.add(item)
    return item
