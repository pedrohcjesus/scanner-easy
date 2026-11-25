from digitalizadora.domain.imaging.pdf_enhancement import MAXIMUM_LEVEL, NO_PDF_ENHANCEMENT, PdfEnhancement

CONTRAST_ONLY = PdfEnhancement(contrast_level=MAXIMUM_LEVEL)
SHARPNESS_ONLY = PdfEnhancement(sharpness_level=MAXIMUM_LEVEL)
BOTH_ENHANCEMENTS = PdfEnhancement(contrast_level=MAXIMUM_LEVEL, sharpness_level=MAXIMUM_LEVEL)


def without_enhancement() -> PdfEnhancement:
    return NO_PDF_ENHANCEMENT


class CountingEnhancementProvider:
    """Answers with a fixed enhancement and counts how many times it was asked."""

    def __init__(self, enhancement: PdfEnhancement) -> None:
        self._enhancement = enhancement
        self.call_count = 0

    def __call__(self) -> PdfEnhancement:
        self.call_count += 1
        return self._enhancement
