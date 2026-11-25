import io

from PIL import Image, ImageDraw

PAPER_RGB = (190, 190, 190)
INK_RGB = (110, 110, 110)
BLACK_RGB = (0, 0, 0)
JPEG_QUALITY = 100


def _encode(page: Image.Image, dpi: tuple[int, int] | None) -> bytes:
    save_options: dict[str, object] = {"quality": JPEG_QUALITY}
    if dpi is not None:
        save_options["dpi"] = dpi
    buffer = io.BytesIO()
    page.save(buffer, format="JPEG", **save_options)
    return buffer.getvalue()


def _draw_ink_band(page: Image.Image, columns: tuple[int, int]) -> None:
    height = page.size[1]
    ImageDraw.Draw(page).rectangle((columns[0], height * 2 // 5, columns[1], height * 3 // 5), fill=INK_RGB)


def build_faded_page_jpeg(size: tuple[int, int], dpi: tuple[int, int] | None = None) -> bytes:
    """Grey paper with a darker band across the middle: little contrast, like a faded print."""
    page = Image.new("RGB", size, PAPER_RGB)
    _draw_ink_band(page, (0, size[0]))
    return _encode(page, dpi)


def build_faded_page_beside_black_jpeg(size: tuple[int, int], dpi: tuple[int, int] | None = None) -> bytes:
    """The faded page on the left half and the black lid of the scanner on the right half."""
    page = Image.new("RGB", size, BLACK_RGB)
    half_width = size[0] // 2
    ImageDraw.Draw(page).rectangle((0, 0, half_width - 1, size[1]), fill=PAPER_RGB)
    _draw_ink_band(page, (0, half_width - 1))
    return _encode(page, dpi)
