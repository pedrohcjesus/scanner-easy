import io
from datetime import datetime
from typing import BinaryIO

import pikepdf
import pytest

from digitalizadora.domain.imaging.page_framing import UNFRAMED, PageFraming
from digitalizadora.domain.imaging.pdf_enhancement import NO_PDF_ENHANCEMENT, PdfEnhancement
from digitalizadora.domain.output.output_format import OutputFormat
from digitalizadora.services.imaging.page_framing_renderer import FrameRenderRequest, PageFramingRenderer
from digitalizadora.services.imaging.thumbnail_service import ThumbnailService
from digitalizadora.services.output.jpeg_resolution_service import JpegResolutionService
from digitalizadora.services.output.pdf_assembly_service import PdfAssemblyService
from digitalizadora.services.output.scan_encoder import OutputIdentity, ScanEncoder
from digitalizadora.services.quick_scan.quick_scan_output_renderer import OutputsRequest, QuickScanOutputRenderer
from tests.fakes.faded_pages import build_faded_page_jpeg
from tests.fakes.page_crops import rectangle
from tests.fakes.pdf_enhancements import BOTH_ENHANCEMENTS, CONTRAST_ONLY

DOTS_PER_INCH = 300
SCANNED_AT = datetime(2026, 11, 4, 9, 30)
FADED_PAGE = build_faded_page_jpeg((100, 50), dpi=(DOTS_PER_INCH, DOTS_PER_INCH))
TWO_CROPS = PageFraming(crops=(rectangle((0.0, 0.0, 0.5, 1.0)), rectangle((0.5, 0.0, 1.0, 1.0))))


class RecordingPageRenderer(PageFramingRenderer):
    def __init__(self) -> None:
        self.requests: list[FrameRenderRequest] = []

    def render_jpeg(self, master: BinaryIO, request: FrameRenderRequest) -> bytes:
        self.requests.append(request)
        return super().render_jpeg(master, request)


def build_renderer(page_renderer: PageFramingRenderer | None = None) -> QuickScanOutputRenderer:
    scan_encoder = ScanEncoder(JpegResolutionService(), PdfAssemblyService(), ThumbnailService())
    return QuickScanOutputRenderer(page_renderer or PageFramingRenderer(), scan_encoder)


def build_request(
    output_format: OutputFormat, framing: PageFraming, enhancement: PdfEnhancement = NO_PDF_ENHANCEMENT
) -> OutputsRequest:
    return OutputsRequest(framing, OutputIdentity(SCANNED_AT, DOTS_PER_INCH, output_format), enhancement)


def render(request: OutputsRequest) -> tuple[bytes, ...]:
    outputs = build_renderer().render_outputs(io.BytesIO(FADED_PAGE), request)
    return tuple(output.content for output in outputs)


def embedded_jpeg(pdf_content: bytes) -> bytes:
    with pikepdf.open(io.BytesIO(pdf_content)) as pdf:
        return next(iter(pdf.pages[0].get_images().values())).read_raw_bytes()


def test_a_jpg_comes_out_with_the_bytes_of_the_scanner_even_when_an_enhancement_is_chosen():
    (jpeg_content,) = render(build_request(OutputFormat.JPEG, UNFRAMED, BOTH_ENHANCEMENTS))

    assert jpeg_content == FADED_PAGE


def test_a_cropped_jpg_is_not_enhanced_either():
    recording_renderer = RecordingPageRenderer()
    request = build_request(OutputFormat.JPEG, TWO_CROPS, BOTH_ENHANCEMENTS)

    build_renderer(recording_renderer).render_outputs(io.BytesIO(FADED_PAGE), request)

    assert [frame.enhancement.is_active for frame in recording_renderer.requests] == [False, False]


def test_a_pdf_is_enhanced_when_an_enhancement_is_chosen():
    (pdf_content,) = render(build_request(OutputFormat.PDF, UNFRAMED, CONTRAST_ONLY))

    assert embedded_jpeg(pdf_content) != FADED_PAGE


def test_a_pdf_keeps_the_bytes_of_the_scanner_when_nothing_is_chosen():
    (pdf_content,) = render(build_request(OutputFormat.PDF, UNFRAMED))

    assert embedded_jpeg(pdf_content) == FADED_PAGE


def test_each_crop_of_a_pdf_is_rendered_with_the_chosen_enhancement():
    recording_renderer = RecordingPageRenderer()
    request = build_request(OutputFormat.PDF, TWO_CROPS, CONTRAST_ONLY)

    build_renderer(recording_renderer).render_outputs(io.BytesIO(FADED_PAGE), request)

    assert [frame.enhancement for frame in recording_renderer.requests] == [CONTRAST_ONLY, CONTRAST_ONLY]


@pytest.mark.parametrize("output_format", list(OutputFormat))
def test_an_enhancement_does_not_change_how_many_files_are_made(output_format):
    assert len(render(build_request(output_format, TWO_CROPS, BOTH_ENHANCEMENTS))) == 2
