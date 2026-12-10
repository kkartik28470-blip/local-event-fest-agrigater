from io import BytesIO

import pytest
from PIL import Image
from werkzeug.datastructures import FileStorage

from services.forms import save_event_image


def test_upload_requires_matching_safe_image_content(app, tmp_path):
    app.config["UPLOAD_FOLDER"] = tmp_path
    image_bytes = BytesIO()
    Image.new("RGB", (4, 4), "purple").save(image_bytes, format="PNG")
    upload = FileStorage(stream=BytesIO(image_bytes.getvalue()), filename="cover.png")
    with app.app_context():
        path = save_event_image(upload)
    assert path.startswith("/static/uploads/")
    assert len(list(tmp_path.iterdir())) == 1

    spoofed = FileStorage(stream=BytesIO(image_bytes.getvalue()), filename="cover.jpg")
    with app.app_context(), pytest.raises(ValueError, match="supported image"):
        save_event_image(spoofed)
