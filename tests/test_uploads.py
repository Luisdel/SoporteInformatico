from app.uploads import save_upload, UploadError
from pathlib import Path
import io
from PIL import Image

def test_save_valid_png(tmp_path):
    buffer = io.BytesIO()
    Image.new("RGB", (1, 1), (255, 255, 255)).save(buffer, format="PNG")
    data = buffer.getvalue()
    class F:
        filename = "test.png"
        file = io.BytesIO(data)
    f = F()
    s = save_upload(f, tmp_path, max_bytes=5_000_000)
    assert s.mime == "image/png"


def test_rechaza_contenido_png_con_extension_incorrecta(tmp_path):
    class F:
        filename = "test.jpg"
        file = io.BytesIO(b"\x89PNG\r\n\x1a\nfake")
    try:
        save_upload(F(), tmp_path, max_bytes=5_000_000)
        assert False, "debe rechazar"
    except UploadError as exc:
        assert "extensión" in str(exc)


def test_rechaza_pdf_sin_firma(tmp_path):
    class F:
        filename = "test.pdf"
        file = io.BytesIO(b"<html>malicioso</html>")
    try:
        save_upload(F(), tmp_path, max_bytes=5_000_000)
        assert False, "debe rechazar"
    except UploadError as exc:
        assert "firma" in str(exc)

def test_size_exceeded():
    import io
    data = b"\xff\xd8\xff" + b"X" * (6_000_000)
    class F:
        filename = "big.jpg"
        file = io.BytesIO(data)
    f = F()
    try:
        save_upload(f, Path("data/uploads"), max_bytes=5_000_000)
        assert False, "debe rechazar"
    except UploadError as e:
        assert "tamaño" in str(e)
