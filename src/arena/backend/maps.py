from io import BytesIO
from PIL import Image, ImageOps, ImageDraw
from .services.auto_grid import analyze as analyze

FORMATS = {"image/png": "PNG", "image/jpeg": "JPEG", "image/webp": "WEBP"}
LIMIT = 12 * 1024 * 1024


def decode(raw, mime=None):
    if not raw or len(raw) > LIMIT or (mime and mime not in FORMATS):
        raise ValueError("image")
    try:
        with Image.open(
            BytesIO(raw), formats=[FORMATS[mime]] if mime else list(FORMATS.values())
        ) as im:
            if (
                max(im.size) > 8192
                or im.width * im.height > 16000000
                or getattr(im, "is_animated", False)
            ):
                raise ValueError("dimensions")
            return ImageOps.exif_transpose(im).convert("RGB")
    except (OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValueError("image") from exc


def render(raw, box, polygons=None):
    image = decode(raw)
    if polygons is not None:
        mask = Image.new("L", image.size, 0)
        pen = ImageDraw.Draw(mask)
        for polygon in polygons:
            pen.polygon([(p.x, p.y) for p in polygon], fill=255)
        image = Image.composite(image, Image.new("RGB", image.size), mask)
    if box:
        if box.right > image.width or box.bottom > image.height:
            raise ValueError("crop")
        image = image.crop((box.left, box.top, box.right, box.bottom))
    output = BytesIO()
    image.save(output, "WEBP", quality=88, method=3)
    return output.getvalue()
