import dataclasses

import pytest

from digitalizadora.domain.imaging.pdf_enhancement import (
    MAXIMUM_LEVEL,
    MINIMUM_LEVEL,
    NO_PDF_ENHANCEMENT,
    PdfEnhancement,
)


def test_nothing_is_enhanced_by_default():
    assert not PdfEnhancement().is_active


def test_the_default_levels_are_the_lowest():
    assert (NO_PDF_ENHANCEMENT.contrast_level, NO_PDF_ENHANCEMENT.sharpness_level) == (MINIMUM_LEVEL, MINIMUM_LEVEL)


def test_a_contrast_level_alone_makes_it_active():
    assert PdfEnhancement(contrast_level=1).is_active


def test_a_sharpness_level_alone_makes_it_active():
    assert PdfEnhancement(sharpness_level=1).is_active


def test_the_levels_are_independent():
    enhancement = PdfEnhancement(contrast_level=40)

    assert enhancement.sharpness_level == MINIMUM_LEVEL


def test_the_highest_level_is_accepted():
    assert PdfEnhancement(contrast_level=MAXIMUM_LEVEL, sharpness_level=MAXIMUM_LEVEL).is_active


@pytest.mark.parametrize("level", [MINIMUM_LEVEL - 1, MAXIMUM_LEVEL + 1])
def test_a_contrast_level_out_of_range_is_refused(level):
    with pytest.raises(ValueError):
        PdfEnhancement(contrast_level=level)


@pytest.mark.parametrize("level", [MINIMUM_LEVEL - 1, MAXIMUM_LEVEL + 1])
def test_a_sharpness_level_out_of_range_is_refused(level):
    with pytest.raises(ValueError):
        PdfEnhancement(sharpness_level=level)


def test_an_enhancement_cannot_be_changed_after_it_is_made():
    with pytest.raises(dataclasses.FrozenInstanceError):
        NO_PDF_ENHANCEMENT.contrast_level = 10  # type: ignore[misc]
