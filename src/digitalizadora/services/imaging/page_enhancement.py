import math
from collections.abc import Callable
from functools import partial

from PIL import Image, ImageFilter

from digitalizadora.domain.imaging.pdf_enhancement import MAXIMUM_LEVEL, MINIMUM_LEVEL, PdfEnhancement

GREY_MODE = "L"
LUMINANCE_AND_CHROMA_MODE = "YCbCr"
COLOUR_MODE = "RGB"
# The darkest and the lightest share of the pixels that do not set the range being stretched: a speck of dust or a
# shadow at the edge of the glass must not decide how white the paper comes out.
CONTRAST_CUTOFF_PERCENT = 1
# The stretch never takes fewer levels than this. A page with very little ink has its darkest 1 % inside the paper, and
# stretching that sliver would blow the noise of the paper up into black and white speckle.
MINIMUM_STRETCHED_LEVEL_SPAN = 64
HIGHEST_LEVEL = 255
# The S-curve that follows the stretch: at the highest level the middle tones are pushed hard to white or to black, so
# a faint print and a light pencil line come out solid. It is the logistic function; this is how steep it is at 100.
HIGHEST_CURVE_STEEPNESS = 10
CURVE_MIDPOINT = 0.5
# The unsharp mask at the highest level; below it the edges of letters are steepened less, with fewer halos.
HIGHEST_SHARPENING_PERCENT = 400
# Differences smaller than this are the grain of the sensor, not an edge, and are left alone.
SHARPENING_THRESHOLD = 2
# The same physical blur radius at any resolution: one pixel at 300 dpi, four at 1200 dpi.
SHARPENING_RADIUS_INCHES = 1 / 300
MINIMUM_SHARPENING_RADIUS_PIXELS = 0.5
# A scanner JPEG without a density still has to be enhanced; the sharpening radius then assumes the usual 300 dpi.
FALLBACK_DOTS_PER_INCH = 300

LuminanceStep = Callable[[Image.Image], Image.Image]


def _first_level_beyond_cutoff(histogram: list[int]) -> int:
    pixels_to_ignore = sum(histogram) * CONTRAST_CUTOFF_PERCENT / 100
    ignored_pixels = 0
    for level, pixel_count in enumerate(histogram):
        ignored_pixels += pixel_count
        if ignored_pixels > pixels_to_ignore:
            return level
    return HIGHEST_LEVEL


def _find_levels_to_stretch(histogram: list[int]) -> tuple[int, int]:
    """The level that becomes black and the one that becomes white. The white one is the paper; the black one is
    pulled down when the page has so little ink that its darkest 1 % is still paper."""
    lightest_level = HIGHEST_LEVEL - _first_level_beyond_cutoff(histogram[::-1])
    white_level = max(lightest_level, MINIMUM_STRETCHED_LEVEL_SPAN)
    black_level = min(_first_level_beyond_cutoff(histogram), white_level - MINIMUM_STRETCHED_LEVEL_SPAN)
    return black_level, white_level


def _logistic(position: float) -> float:
    return 1 / (1 + math.exp(-position))


def _curve_position(position: float, steepness: float) -> float:
    """The S-curve, rescaled so 0 stays 0 and 1 stays 1; flat (the identity) when `steepness` is 0."""
    if steepness == 0:
        return position
    lowest = _logistic(-steepness * CURVE_MIDPOINT)
    highest = _logistic(steepness * CURVE_MIDPOINT)
    return (_logistic(steepness * (position - CURVE_MIDPOINT)) - lowest) / (highest - lowest)


def _build_contrast_table(contrast_level: int, histogram: list[int]) -> list[int]:
    """The lower the level, the less the black and white levels move toward the extremes and the flatter the curve."""
    strength = contrast_level / MAXIMUM_LEVEL
    full_black_level, full_white_level = _find_levels_to_stretch(histogram)
    black_level = round(full_black_level * strength)
    white_level = HIGHEST_LEVEL - round((HIGHEST_LEVEL - full_white_level) * strength)
    level_span = white_level - black_level
    steepness = HIGHEST_CURVE_STEEPNESS * strength
    return [
        round(HIGHEST_LEVEL * _curve_position(min(1.0, max(0.0, (level - black_level) / level_span)), steepness))
        for level in range(HIGHEST_LEVEL + 1)
    ]


def _stretch_contrast(contrast_level: int, luminance: Image.Image) -> Image.Image:
    return luminance.point(_build_contrast_table(contrast_level, luminance.histogram()))


def _sharpen(dots_per_inch: int, sharpness_level: int, luminance: Image.Image) -> Image.Image:
    radius = max(dots_per_inch * SHARPENING_RADIUS_INCHES, MINIMUM_SHARPENING_RADIUS_PIXELS)
    percent = round(HIGHEST_SHARPENING_PERCENT * sharpness_level / MAXIMUM_LEVEL)
    unsharp_mask = ImageFilter.UnsharpMask(radius=radius, percent=percent, threshold=SHARPENING_THRESHOLD)
    return luminance.filter(unsharp_mask)


def _choose_steps(enhancement: PdfEnhancement, dots_per_inch: int) -> list[LuminanceStep]:
    steps: list[LuminanceStep] = []
    if enhancement.contrast_level > MINIMUM_LEVEL:
        steps.append(partial(_stretch_contrast, enhancement.contrast_level))
    if enhancement.sharpness_level > MINIMUM_LEVEL:
        steps.append(partial(_sharpen, dots_per_inch, enhancement.sharpness_level))
    return steps


def _run_steps(luminance: Image.Image, steps: list[LuminanceStep]) -> Image.Image:
    """Never closes `luminance`; closes every image it makes itself as soon as the next step has replaced it."""
    current = luminance
    for step in steps:
        following = step(current)
        if current is not luminance:
            current.close()
        current = following
    return current


def _enhance_colour(image: Image.Image, steps: list[LuminanceStep]) -> Image.Image:
    """Only the luminance is touched, so the colours keep their hue and no coloured fringe appears at the edges."""
    with image.convert(LUMINANCE_AND_CHROMA_MODE) as converted:
        luminance, blue_chroma, red_chroma = converted.split()
    enhanced_luminance = _run_steps(luminance, steps)
    luminance.close()
    with Image.merge(LUMINANCE_AND_CHROMA_MODE, (enhanced_luminance, blue_chroma, red_chroma)) as merged:
        enhanced_luminance.close()
        blue_chroma.close()
        red_chroma.close()
        return merged.convert(COLOUR_MODE)


def enhance_page(image: Image.Image, enhancement: PdfEnhancement, dots_per_inch: int) -> Image.Image:
    """A new image with the chosen enhancements, or `image` itself when none is chosen. `image` is never closed.

    The contrast comes first so the sharpening works on the levels the page will have. Both act on the luminance,
    each as much as its level says.
    """
    if not enhancement.is_active:
        return image
    steps = _choose_steps(enhancement, dots_per_inch)
    if image.mode == GREY_MODE:
        return _run_steps(image, steps)
    return _enhance_colour(image, steps)
