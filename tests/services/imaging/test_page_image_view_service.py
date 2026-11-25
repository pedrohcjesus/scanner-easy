import io

import pytest
from PIL import Image, JpegImagePlugin

from digitalizadora.domain.errors import ScanFailedError
from digitalizadora.domain.imaging.page_rotation import PageRotation
from digitalizadora.domain.imaging.pdf_enhancement import NO_PDF_ENHANCEMENT
from digitalizadora.services.imaging.page_image_view_service import (
    ENLARGED_VIEW_MAXIMUM_EDGE_PIXELS,
    VIEW_JPEG_QUALITY,
    PageImageViewService,
    view_dots_per_inch,
)
from tests.fakes.faded_pages import build_faded_page_jpeg
from tests.fakes.pdf_enhancements import BOTH_ENHANCEMENTS, CONTRAST_ONLY
from tests.fakes.synthetic_scans import build_marked_scan_jpeg, find_marker_corner, read_jpeg_size

PAGE_SIZE = (100, 200)
MAXIMUM_EDGE_PIXELS = 480


@pytest.fixture
def service() -> PageImageViewService:
    return PageImageViewService()


@pytest.fixture
def marked_page() -> bytes:
    return build_marked_scan_jpeg(PAGE_SIZE)


def test_the_enlarged_view_is_limited_to_sixteen_hundred_pixels():
    assert ENLARGED_VIEW_MAXIMUM_EDGE_PIXELS == 1600


def test_a_page_smaller_than_the_limit_keeps_its_size(service, marked_page):
    view = service.build_view(marked_page, PageRotation.NONE, MAXIMUM_EDGE_PIXELS)

    assert read_jpeg_size(view) == PAGE_SIZE


def test_a_page_larger_than_the_limit_is_reduced_to_it(service):
    large_page = build_marked_scan_jpeg((1200, 1600))

    view = service.build_view(large_page, PageRotation.NONE, MAXIMUM_EDGE_PIXELS)

    assert max(read_jpeg_size(view)) == MAXIMUM_EDGE_PIXELS


def test_the_reduction_keeps_the_proportions(service):
    large_page = build_marked_scan_jpeg((1200, 1600))

    width, height = read_jpeg_size(service.build_view(large_page, PageRotation.NONE, MAXIMUM_EDGE_PIXELS))

    assert width / height == pytest.approx(0.75, abs=0.01)


def test_a_quarter_turn_swaps_the_dimensions(service, marked_page):
    view = service.build_view(marked_page, PageRotation.CLOCKWISE_90, MAXIMUM_EDGE_PIXELS)

    assert read_jpeg_size(view) == PAGE_SIZE[::-1]


@pytest.mark.parametrize(
    ("rotation", "expected_corner"),
    [
        (PageRotation.NONE, "top-left"),
        (PageRotation.CLOCKWISE_90, "top-right"),
        (PageRotation.HALF_TURN, "bottom-right"),
        (PageRotation.COUNTERCLOCKWISE_90, "bottom-left"),
    ],
)
def test_the_view_is_turned_clockwise(service, marked_page, rotation, expected_corner):
    view = service.build_view(marked_page, rotation, MAXIMUM_EDGE_PIXELS)

    assert find_marker_corner(view) == expected_corner


def test_a_large_page_is_reduced_and_turned(service):
    large_page = build_marked_scan_jpeg((1200, 1600))

    view = service.build_view(large_page, PageRotation.CLOCKWISE_90, MAXIMUM_EDGE_PIXELS)

    assert (read_jpeg_size(view), find_marker_corner(view)) == ((MAXIMUM_EDGE_PIXELS, 360), "top-right")


def test_the_view_is_a_jpeg(service, marked_page):
    assert service.build_view(marked_page, PageRotation.NONE, MAXIMUM_EDGE_PIXELS).startswith(b"\xff\xd8")


def test_the_view_is_encoded_at_the_view_quality(service, marked_page):
    view = service.build_view(marked_page, PageRotation.NONE, MAXIMUM_EDGE_PIXELS)

    with Image.open(io.BytesIO(view)) as image:
        reference = io.BytesIO()
        Image.new("RGB", (8, 8)).save(reference, format="JPEG", quality=VIEW_JPEG_QUALITY)
        assert image.quantization[0][0] == Image.open(io.BytesIO(reference.getvalue())).quantization[0][0]


def test_a_grayscale_page_stays_grayscale(service):
    buffer = io.BytesIO()
    Image.new("L", PAGE_SIZE, 128).save(buffer, format="JPEG")

    view = service.build_view(buffer.getvalue(), PageRotation.NONE, MAXIMUM_EDGE_PIXELS)

    with Image.open(io.BytesIO(view)) as image:
        assert image.mode == "L"


def test_bytes_that_are_not_an_image_raise_scan_failed(service):
    with pytest.raises(ScanFailedError):
        service.build_view(b"not a jpeg", PageRotation.NONE, MAXIMUM_EDGE_PIXELS)


def test_a_truncated_jpeg_raises_scan_failed(service, marked_page):
    with pytest.raises(ScanFailedError):
        service.build_view(marked_page[: len(marked_page) // 2], PageRotation.NONE, MAXIMUM_EDGE_PIXELS)


def test_a_decompression_bomb_raises_scan_failed(service, marked_page, monkeypatch):
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 1)

    with pytest.raises(ScanFailedError):
        service.build_view(marked_page, PageRotation.NONE, MAXIMUM_EDGE_PIXELS)


def test_the_jpeg_is_decoded_reduced_not_in_full(service, monkeypatch):
    requested_sizes = []
    original_draft = JpegImagePlugin.JpegImageFile.draft

    def recording_draft(image, mode, size):
        requested_sizes.append(size)
        return original_draft(image, mode, size)

    monkeypatch.setattr(JpegImagePlugin.JpegImageFile, "draft", recording_draft)

    service.build_view(build_marked_scan_jpeg((800, 1000)), PageRotation.NONE, MAXIMUM_EDGE_PIXELS)

    assert requested_sizes[0] == (MAXIMUM_EDGE_PIXELS, MAXIMUM_EDGE_PIXELS)


FADED_PAGE_SIZE = (100, 50)
PAPER_CORNER = (2, 2)
INK_CENTRE = (50, 25)
WHITE_FLOOR = 240
BLACK_CEILING = 15
LARGE_FADED_PAGE_SIZE = (3200, 2000)
SCANNER_DOTS_PER_INCH = 1200


def luminance_at(jpeg_content: bytes, position: tuple[int, int]) -> int:
    with Image.open(io.BytesIO(jpeg_content)) as image:
        return image.convert("L").getpixel(position)


def test_an_enlarged_view_without_enhancement_is_the_plain_enlarged_view(service):
    faded_page = build_faded_page_jpeg(FADED_PAGE_SIZE)

    enhanced_view = service.build_enhanced_view(faded_page, PageRotation.NONE, NO_PDF_ENHANCEMENT)

    assert enhanced_view == service.build_view(faded_page, PageRotation.NONE, ENLARGED_VIEW_MAXIMUM_EDGE_PIXELS)


def test_the_enhanced_view_shows_the_paper_whiter(service):
    faded_page = build_faded_page_jpeg(FADED_PAGE_SIZE)

    enhanced_view = service.build_enhanced_view(faded_page, PageRotation.NONE, CONTRAST_ONLY)

    assert luminance_at(enhanced_view, PAPER_CORNER) >= WHITE_FLOOR


def test_the_enhanced_view_shows_the_ink_darker(service):
    faded_page = build_faded_page_jpeg(FADED_PAGE_SIZE)

    enhanced_view = service.build_enhanced_view(faded_page, PageRotation.NONE, CONTRAST_ONLY)

    assert luminance_at(enhanced_view, INK_CENTRE) <= BLACK_CEILING


def test_the_enhanced_view_is_turned_like_the_plain_one(service):
    enhanced_view = service.build_enhanced_view(
        build_faded_page_jpeg(FADED_PAGE_SIZE), PageRotation.CLOCKWISE_90, BOTH_ENHANCEMENTS
    )

    assert read_jpeg_size(enhanced_view) == FADED_PAGE_SIZE[::-1]


def test_the_enhanced_view_of_a_large_page_is_reduced_to_the_limit(service):
    large_page = build_faded_page_jpeg(LARGE_FADED_PAGE_SIZE, dpi=(SCANNER_DOTS_PER_INCH, SCANNER_DOTS_PER_INCH))

    enhanced_view = service.build_enhanced_view(large_page, PageRotation.NONE, BOTH_ENHANCEMENTS)

    assert max(read_jpeg_size(enhanced_view)) == ENLARGED_VIEW_MAXIMUM_EDGE_PIXELS


def test_the_enhanced_view_of_a_page_without_density_is_made_all_the_same(service):
    faded_page = build_faded_page_jpeg(FADED_PAGE_SIZE)

    enhanced_view = service.build_enhanced_view(faded_page, PageRotation.NONE, BOTH_ENHANCEMENTS)

    assert read_jpeg_size(enhanced_view) == FADED_PAGE_SIZE


def test_an_unreadable_page_cannot_be_given_an_enhanced_view(service):
    with pytest.raises(ScanFailedError):
        service.build_enhanced_view(b"not a jpeg", PageRotation.NONE, BOTH_ENHANCEMENTS)


def test_a_view_reduced_by_half_has_half_the_density():
    assert view_dots_per_inch(SCANNER_DOTS_PER_INCH, master_width=3200, view_width=1600) == SCANNER_DOTS_PER_INCH // 2


def test_a_view_that_is_not_reduced_keeps_the_density():
    assert view_dots_per_inch(300, master_width=1000, view_width=1000) == 300


def test_a_density_is_never_reduced_to_nothing():
    assert view_dots_per_inch(75, master_width=100000, view_width=100) >= 1
