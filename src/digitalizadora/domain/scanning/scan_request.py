from dataclasses import dataclass

from digitalizadora.domain.imaging.image_adjustment import NO_ADJUSTMENT, ImageAdjustment
from digitalizadora.domain.imaging.pdf_enhancement import NO_PDF_ENHANCEMENT, PdfEnhancement
from digitalizadora.domain.output.output_format import OutputFormat
from digitalizadora.domain.scanning.scan_settings import ScanSettings


@dataclass(frozen=True)
class ScanRequest:
    settings: ScanSettings
    output_format: OutputFormat
    # Last fields with a default: every two-argument construction keeps working and means no adjustment, no enhancement.
    adjustment: ImageAdjustment = NO_ADJUSTMENT
    pdf_enhancement: PdfEnhancement = NO_PDF_ENHANCEMENT
