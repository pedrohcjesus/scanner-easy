from PIL import Image, ImageDraw, ImageFilter

from digitalizadora.domain.imaging.pdf_enhancement import MAXIMUM_LEVEL, NO_PDF_ENHANCEMENT, PdfEnhancement
from digitalizadora.services.imaging.page_enhancement import enhance_page

PAGE_SIZE = (120, 80)
DOTS_PER_INCH = 300
HIGH_RESOLUTION_DOTS_PER_INCH = 1200
PAPER_RGB = (190, 190, 190)
INK_RGB = (110, 110, 110)
TINTED_PAPER_RGB = (200, 170, 170)
TINTED_INK_RGB = (120, 90, 90)
PAPER_LEVEL = 190
INK_LEVEL = 110
INK_BAND = (0, 30, PAGE_SIZE[0], 50)
WHITE_FLOOR = 240
BLACK_CEILING = 15
EDGE_COLUMN = PAGE_SIZE[0] // 2
DARK_SIDE_LEVEL = 60
LIGHT_SIDE_LEVEL = 200
SOFT_EDGE_BLUR = 1
WIDE_EDGE_BLUR = 6
EDGE_PROBE_DISTANCE = 2
FAR_PROBE_DISTANCE = 10
ROW = PAGE_SIZE[1] // 2
CONTRAST_ONLY = PdfEnhancement(contrast_level=MAXIMUM_LEVEL)
SHARPNESS_ONLY = PdfEnhancement(sharpness_level=MAXIMUM_LEVEL)
BOTH = PdfEnhancement(contrast_level=MAXIMUM_LEVEL, sharpness_level=MAXIMUM_LEVEL)
GENTLE_LEVEL = 10
MIDDLE_LEVEL = 50
SHADE_RGB = (130, 130, 130)
SHADE_BAND = (0, 55, PAGE_SIZE[0], 75)
LINEAR_STRETCH_OF_SHADE = 64
DARKEST_ACCEPTABLE_SHADE = 40
BARELY_CHANGED_PAPER_CEILING = 205


def faded_page(mode: str = "RGB", paper=PAPER_RGB, ink=INK_RGB) -> Image.Image:
    page = Image.new("RGB", PAGE_SIZE, paper)
    ImageDraw.Draw(page).rectangle(INK_BAND, fill=ink)
    return page.convert(mode)


def soft_edge_page(blur_radius: float, mode: str = "L") -> Image.Image:
    page = Image.new("L", PAGE_SIZE, DARK_SIDE_LEVEL)
    ImageDraw.Draw(page).rectangle((EDGE_COLUMN, 0, PAGE_SIZE[0], PAGE_SIZE[1]), fill=LIGHT_SIDE_LEVEL)
    return page.filter(ImageFilter.GaussianBlur(blur_radius)).convert(mode)


def luminance_at(image: Image.Image, column: int, row: int = ROW) -> int:
    return image.convert("L").getpixel((column, row))


def edge_step(image: Image.Image, distance: int) -> int:
    """How far apart the two sides of the edge are, read the same number of pixels away from it."""
    return luminance_at(image, EDGE_COLUMN + distance) - luminance_at(image, EDGE_COLUMN - distance)


def test_without_enhancement_the_page_is_left_as_it_is():
    page = faded_page()

    assert enhance_page(page, NO_PDF_ENHANCEMENT, DOTS_PER_INCH) is page


def test_the_contrast_turns_the_paper_nearly_white():
    enhanced = enhance_page(faded_page(), CONTRAST_ONLY, DOTS_PER_INCH)

    assert luminance_at(enhanced, 5, 5) >= WHITE_FLOOR


def test_the_contrast_turns_the_ink_nearly_black():
    enhanced = enhance_page(faded_page(), CONTRAST_ONLY, DOTS_PER_INCH)

    assert luminance_at(enhanced, 5, 40) <= BLACK_CEILING


def test_the_contrast_keeps_the_tint_of_a_coloured_page():
    enhanced = enhance_page(faded_page(paper=TINTED_PAPER_RGB, ink=TINTED_INK_RGB), CONTRAST_ONLY, DOTS_PER_INCH)

    red, green, _ = enhanced.getpixel((5, 5))
    assert red > green


def test_the_contrast_works_on_a_grey_page():
    enhanced = enhance_page(faded_page(mode="L"), CONTRAST_ONLY, DOTS_PER_INCH)

    assert (enhanced.mode, luminance_at(enhanced, 5, 5)) == ("L", 255)


def test_the_contrast_keeps_the_size_and_the_mode():
    enhanced = enhance_page(faded_page(), CONTRAST_ONLY, DOTS_PER_INCH)

    assert (enhanced.size, enhanced.mode) == (PAGE_SIZE, "RGB")


def test_the_sharpness_steepens_a_soft_edge():
    page = soft_edge_page(SOFT_EDGE_BLUR)
    enhanced = enhance_page(page, SHARPNESS_ONLY, DOTS_PER_INCH)

    assert edge_step(enhanced, EDGE_PROBE_DISTANCE) > edge_step(page, EDGE_PROBE_DISTANCE)


def test_the_sharpness_alone_leaves_the_levels_of_a_flat_page_alone():
    enhanced = enhance_page(faded_page(), SHARPNESS_ONLY, DOTS_PER_INCH)

    assert (luminance_at(enhanced, 5, 5), luminance_at(enhanced, 5, 40)) == (PAPER_LEVEL, INK_LEVEL)


def test_the_sharpness_does_not_touch_a_perfectly_flat_area():
    flat_page = Image.new("L", PAGE_SIZE, PAPER_LEVEL)

    enhanced = enhance_page(flat_page, SHARPNESS_ONLY, DOTS_PER_INCH)

    assert enhanced.getextrema() == (PAPER_LEVEL, PAPER_LEVEL)


def test_the_sharpness_keeps_the_tint_of_a_coloured_page():
    enhanced = enhance_page(faded_page(paper=TINTED_PAPER_RGB, ink=TINTED_INK_RGB), SHARPNESS_ONLY, DOTS_PER_INCH)

    red, green, _ = enhanced.getpixel((5, 5))
    assert red > green


def test_the_sharpness_reaches_farther_when_the_resolution_is_higher():
    wide_edge = soft_edge_page(WIDE_EDGE_BLUR)
    at_normal = enhance_page(wide_edge, SHARPNESS_ONLY, DOTS_PER_INCH)
    at_high = enhance_page(wide_edge, SHARPNESS_ONLY, HIGH_RESOLUTION_DOTS_PER_INCH)

    assert edge_step(at_high, FAR_PROBE_DISTANCE) > edge_step(at_normal, FAR_PROBE_DISTANCE)


def test_the_two_enhancements_together_whiten_the_paper_and_sharpen_the_edge():
    enhanced = enhance_page(soft_edge_page(SOFT_EDGE_BLUR), BOTH, DOTS_PER_INCH)

    assert luminance_at(enhanced, EDGE_COLUMN + FAR_PROBE_DISTANCE) == 255
    assert luminance_at(enhanced, EDGE_COLUMN - FAR_PROBE_DISTANCE) == 0


NOISY_PAPER_BASE_LEVEL = 241
NOISY_PAPER_NOISE_LEVELS = 5
SPARSE_INK_LEVEL = 30
SPARSE_INK_BLOCK = (10, 10, 15, 14)
LOWEST_ACCEPTABLE_PAPER_LEVEL = 180


def sparse_page_with_noisy_paper() -> Image.Image:
    """Paper whose levels wobble between 241 and 245, like a real scan, with ink on a quarter of one percent of it."""
    page = Image.new("L", PAGE_SIZE)
    page.putdata(
        [
            NOISY_PAPER_BASE_LEVEL + (column + row) % NOISY_PAPER_NOISE_LEVELS
            for row in range(PAGE_SIZE[1])
            for column in range(PAGE_SIZE[0])
        ]
    )
    ImageDraw.Draw(page).rectangle(SPARSE_INK_BLOCK, fill=SPARSE_INK_LEVEL)
    return page


def lowest_paper_level(page: Image.Image) -> int:
    ink_left, ink_top, ink_right, ink_bottom = SPARSE_INK_BLOCK
    return min(
        page.getpixel((column, row))
        for row in range(PAGE_SIZE[1])
        for column in range(PAGE_SIZE[0])
        if not (ink_left <= column <= ink_right and ink_top <= row <= ink_bottom)
    )


def test_the_contrast_does_not_turn_the_noise_of_the_paper_dark_when_there_is_very_little_ink():
    enhanced = enhance_page(sparse_page_with_noisy_paper(), CONTRAST_ONLY, DOTS_PER_INCH)

    assert lowest_paper_level(enhanced) >= LOWEST_ACCEPTABLE_PAPER_LEVEL


def test_the_contrast_still_turns_the_little_ink_there_is_black():
    enhanced = enhance_page(sparse_page_with_noisy_paper(), CONTRAST_ONLY, DOTS_PER_INCH)

    assert luminance_at(enhanced, 12, 12) <= BLACK_CEILING


def test_the_contrast_does_not_turn_a_blank_noisy_page_into_noise():
    blank_page = sparse_page_with_noisy_paper()
    ImageDraw.Draw(blank_page).rectangle(SPARSE_INK_BLOCK, fill=NOISY_PAPER_BASE_LEVEL)

    enhanced = enhance_page(blank_page, CONTRAST_ONLY, DOTS_PER_INCH)

    assert enhanced.getextrema()[0] >= LOWEST_ACCEPTABLE_PAPER_LEVEL


def three_tone_page() -> Image.Image:
    """Paper, a band of ink and a band of light shading in between, like pencil or a stamp."""
    page = faded_page()
    ImageDraw.Draw(page).rectangle(SHADE_BAND, fill=SHADE_RGB)
    return page


def paper_level_after(contrast_level: int) -> int:
    enhanced = enhance_page(faded_page(), PdfEnhancement(contrast_level=contrast_level), DOTS_PER_INCH)
    return luminance_at(enhanced, 5, 5)


def edge_step_after(sharpness_level: int) -> int:
    enhanced = enhance_page(
        soft_edge_page(SOFT_EDGE_BLUR), PdfEnhancement(sharpness_level=sharpness_level), DOTS_PER_INCH
    )
    return edge_step(enhanced, EDGE_PROBE_DISTANCE)


def test_the_full_contrast_pushes_a_light_shade_toward_black_beyond_the_plain_stretch():
    enhanced = enhance_page(three_tone_page(), CONTRAST_ONLY, DOTS_PER_INCH)

    assert luminance_at(enhanced, 5, 65) < DARKEST_ACCEPTABLE_SHADE < LINEAR_STRETCH_OF_SHADE


def test_a_gentle_contrast_hardly_moves_the_paper():
    assert paper_level_after(GENTLE_LEVEL) <= BARELY_CHANGED_PAPER_CEILING


def test_a_higher_contrast_level_makes_the_paper_whiter():
    assert paper_level_after(GENTLE_LEVEL) < paper_level_after(MIDDLE_LEVEL) < paper_level_after(MAXIMUM_LEVEL)


def test_a_higher_contrast_level_makes_the_ink_darker():
    ink_levels = [
        luminance_at(enhance_page(faded_page(), PdfEnhancement(contrast_level=level), DOTS_PER_INCH), 5, 40)
        for level in (GENTLE_LEVEL, MIDDLE_LEVEL, MAXIMUM_LEVEL)
    ]

    assert ink_levels == sorted(ink_levels, reverse=True)
    assert ink_levels[0] > ink_levels[-1]


def test_a_higher_sharpness_level_steepens_the_edge_more():
    assert edge_step_after(GENTLE_LEVEL) < edge_step_after(MIDDLE_LEVEL) < edge_step_after(MAXIMUM_LEVEL)


def test_the_gentlest_levels_still_do_something_without_failing():
    enhanced = enhance_page(faded_page(), PdfEnhancement(contrast_level=1, sharpness_level=1), DOTS_PER_INCH)

    assert enhanced.size == PAGE_SIZE
