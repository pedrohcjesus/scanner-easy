from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import BinaryIO

from digitalizadora.domain.documents.document_draft import DocumentDraft
from digitalizadora.domain.imaging.pdf_enhancement import PdfEnhancement
from digitalizadora.services.documents.rendered_page_source import RenderedPageSource
from digitalizadora.services.imaging.page_framing_renderer import FrameRenderRequest, PageFramingRenderer
from digitalizadora.services.output.pdf_assembly_service import PdfAssemblyService, PdfDocumentMetadata


@dataclass(frozen=True)
class DocumentAssemblyInput:
    """What the PDF is made of: the draft, its checked page files (one per page, in order), and the moment."""

    draft: DocumentDraft
    page_files: Sequence[Path]
    finalized_at: datetime


class DocumentPdfAssembler:
    """Writes the PDF of a draft, rendering each page with its rotation and crops at the moment it is needed.

    A page with two crops gives two pages of the PDF, in the reading order of the crops. The enhancement is the one the
    user has chosen when the PDF is written, asked once so every page of the document gets the same treatment."""

    def __init__(
        self,
        page_renderer: PageFramingRenderer,
        pdf_assembly_service: PdfAssemblyService,
        enhancement_provider: Callable[[], PdfEnhancement],
    ) -> None:
        self._page_renderer = page_renderer
        self._pdf_assembly_service = pdf_assembly_service
        self._enhancement_provider = enhancement_provider

    def write_pdf(
        self, assembly_input: DocumentAssemblyInput, metadata: PdfDocumentMetadata, output_stream: BinaryIO
    ) -> None:
        enhancement = self._enhancement_provider()
        page_sources = []
        for page, page_file in zip(assembly_input.draft.pages, assembly_input.page_files, strict=True):
            for frame_index in range(page.framing.output_count):
                request = FrameRenderRequest(page.framing, frame_index, enhancement)
                page_sources.append(RenderedPageSource(self._page_renderer, page_file, request))
        self._pdf_assembly_service.write_pdf_from_sources(page_sources, metadata, output_stream)
