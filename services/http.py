from urllib.parse import urlparse

from flask import redirect, request


def redirect_back(default):
    referrer = request.referrer
    if referrer:
        parsed = urlparse(referrer)
        if parsed.netloc == request.host and parsed.scheme in {"http", "https"}:
            return redirect(parsed.path + (("?" + parsed.query) if parsed.query else ""))
        if not parsed.netloc and parsed.path.startswith("/") and not parsed.path.startswith("//"):
            return redirect(parsed.path + (("?" + parsed.query) if parsed.query else ""))
    return redirect(default)
