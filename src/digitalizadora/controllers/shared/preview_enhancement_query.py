from typing import Annotated

from fastapi import Query

from digitalizadora.domain.imaging.pdf_enhancement import MAXIMUM_LEVEL, MINIMUM_LEVEL, PdfEnhancement

PreviewLevel = Annotated[int, Query(ge=MINIMUM_LEVEL, le=MAXIMUM_LEVEL)]


def read_preview_enhancement(
    pdf_contrast_level: PreviewLevel = MINIMUM_LEVEL, pdf_sharpness_level: PreviewLevel = MINIMUM_LEVEL
) -> PdfEnhancement:
    """The enhancement an enlarged view is asked to show, read from the address of the view (a FastAPI dependency).

    The address holds every input of the view, so the browser may keep the answer forever; a missing value is level 0,
    no enhancement, which is how every address of before this option reads. A level that is not a whole number from 0
    to 100 is a 422. A dependency and not a query model: FastAPI does not mix a query model with the other query
    values of a route.
    """
    return PdfEnhancement(contrast_level=pdf_contrast_level, sharpness_level=pdf_sharpness_level)
