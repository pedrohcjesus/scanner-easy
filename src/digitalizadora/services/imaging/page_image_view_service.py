import io

from PIL import Image

from digitalizadora.domain.errors import ScanFailedError
from digitalizadora.domain.imaging.page_rotation import PageRotation
from digitalizadora.domain.imaging.pdf_enhancement import PdfEnhancement
from digitalizadora.services.imaging.jpeg_reencoding import TRANSPOSE_BY_ROTATION
from digitalizadora.services.imaging.page_enhancement import FALLBACK_DOTS_PER_INCH, enhance_page

ENLARGED_VIEW_MAXIMUM_EDGE_PIXELS = 1600
VIEW_JPEG_QUALITY = 85
VIEW_COLOR_MODE = "RGB"


def view_dots_per_inch(master_dots_per_inch: int, master_width: int, view_width: int) -> int:
    """The density of a reduced view: the same sharpening radius in inches then looks as it does on the full page."""
    return max(1, round(master_dots_per_inch * view_width / master_width))


class PageImageViewService:
    """A small JPEG of a page to look at: reduced while decoding, turned as the page is displayed.

    It serves the turned thumbnail, the enlarged view of a draft page and the thumbnail of the last quick scan.
    The page itself is never changed: this is only what the interface shows.
    """

    def build_view(self, jpeg_content: bytes, rotation: PageRotation, maximum_edge_pixels: int) -> bytes:
        edge_limit = (maximum_edge_pixels, maximum_edge_pixels)
        buffer = io.BytesIO()
        try:
            with Image.open(io.BytesIO(jpeg_content)) as image:
                image.draft(VIEW_COLOR_MODE, edge_limit)
                image.thumbnail(edge_limit)
                self._turned(image, rotation).save(buffer, format="JPEG", quality=VIEW_JPEG_QUALITY)
        except (OSError, Image.DecompressionBombError, ValueError) as error:
            raise ScanFailedError("The page could not be decoded for the view") from error
        return buffer.getvalue()

    def build_enhanced_view(self, jpeg_content: bytes, rotation: PageRotation, enhancement: PdfEnhancement) -> bytes:
        """The enlarged view with the enhancement the PDF would get, so the user can judge it before choosing.

        The whole page is enhanced here; in the PDF only the part inside the crop is, so the levels may differ a little.
        """
        if not enhancement.is_active:
            return self.build_view(jpeg_content, rotation, ENLARGED_VIEW_MAXIMUM_EDGE_PIXELS)
        edge_limit = (ENLARGED_VIEW_MAXIMUM_EDGE_PIXELS, ENLARGED_VIEW_MAXIMUM_EDGE_PIXELS)
        buffer = io.BytesIO()
        try:
            with Image.open(io.BytesIO(jpeg_content)) as image:
                master_width = image.width
                master_density = round(image.info.get("dpi", (FALLBACK_DOTS_PER_INCH,))[0])
                image.draft(VIEW_COLOR_MODE, edge_limit)
                image.thumbnail(edge_limit)
                dots_per_inch = view_dots_per_inch(master_density, master_width, image.width)
                with enhance_page(self._turned(image, rotation), enhancement, dots_per_inch) as enhanced:
                    enhanced.save(buffer, format="JPEG", quality=VIEW_JPEG_QUALITY)
        except (OSError, Image.DecompressionBombError, ValueError) as error:
            raise ScanFailedError("The page could not be decoded for the view") from error
        return buffer.getvalue()

    def _turned(self, image: Image.Image, rotation: PageRotation) -> Image.Image:
        if rotation is PageRotation.NONE:
            return image
        return image.transpose(TRANSPOSE_BY_ROTATION[rotation])
