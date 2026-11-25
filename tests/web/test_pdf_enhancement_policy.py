import pytest

from tests.web.policy_expression_runner import NODE_EXECUTABLE, evaluate_policy_expressions

pytestmark = pytest.mark.skipif(
    NODE_EXECUTABLE is None, reason="Node.js is not installed, so pdf-enhancement-policy.js cannot be exercised"
)

PDF_ONLY_NOTE = "O realce só vale para arquivos PDF. Escolha PDF em Formato do arquivo para usá-lo."
QUICK_PDF = "{capture_mode: 'single', output_format: 'pdf'}"
QUICK_JPG = "{capture_mode: 'single', output_format: 'jpg'}"
DOCUMENT_WITH_JPG_SAVED = "{capture_mode: 'document', output_format: 'jpg'}"
CONTRAST_60 = "pdf_contrast_level: 60"
SHARPNESS_40 = "pdf_sharpness_level: 40"
OFF = {"contrast_level": 0, "sharpness_level": 0, "contrast_text": "Desligado", "sharpness_text": "Desligado"}
ENABLED = {"are_enabled": True, "note_text": None}


def settings(base: str, *extra: str) -> str:
    return "{..." + base + ", " + ", ".join(extra) + "}" if extra else base


CONTROLS_CASES = [
    pytest.param(f"describe_pdf_enhancement_controls({QUICK_PDF})", {**OFF, **ENABLED}, id="nothing-chosen-by-default"),
    pytest.param(
        f"describe_pdf_enhancement_controls({settings(QUICK_PDF, CONTRAST_60)})",
        {**OFF, "contrast_level": 60, "contrast_text": "60", **ENABLED},
        id="contrast-level",
    ),
    pytest.param(
        f"describe_pdf_enhancement_controls({settings(QUICK_PDF, SHARPNESS_40)})",
        {**OFF, "sharpness_level": 40, "sharpness_text": "40", **ENABLED},
        id="sharpness-level",
    ),
    pytest.param(
        f"describe_pdf_enhancement_controls({settings(QUICK_PDF, CONTRAST_60, SHARPNESS_40)})",
        {"contrast_level": 60, "sharpness_level": 40, "contrast_text": "60", "sharpness_text": "40", **ENABLED},
        id="both-levels",
    ),
    pytest.param(
        f"describe_pdf_enhancement_controls({settings(QUICK_PDF, 'pdf_contrast_level: 100')})",
        {**OFF, "contrast_level": 100, "contrast_text": "100", **ENABLED},
        id="the-highest-level",
    ),
    pytest.param(
        f"describe_pdf_enhancement_controls({settings(QUICK_JPG, CONTRAST_60)})",
        {**OFF, "contrast_level": 60, "contrast_text": "60", "are_enabled": False, "note_text": PDF_ONLY_NOTE},
        id="quick-mode-with-jpg-keeps-the-level-but-disables-it",
    ),
    pytest.param(
        f"describe_pdf_enhancement_controls({DOCUMENT_WITH_JPG_SAVED})",
        {**OFF, **ENABLED},
        id="document-mode-is-always-pdf",
    ),
    pytest.param(
        "describe_pdf_enhancement_controls({output_format: 'pdf', pdf_contrast_level: '60', pdf_sharpness_level: 1.5})",
        {**OFF, **ENABLED},
        id="only-whole-numbers-count-as-levels",
    ),
    pytest.param(
        "describe_pdf_enhancement_controls({output_format: 'pdf', pdf_contrast_level: 101, pdf_sharpness_level: -5})",
        {**OFF, **ENABLED},
        id="levels-out-of-range-count-as-off",
    ),
    pytest.param(
        "describe_pdf_enhancement_controls({capture_mode: 'single', output_format: 'pdf'})",
        {**OFF, **ENABLED},
        id="server-without-the-enhancement",
    ),
    pytest.param(
        "describe_pdf_enhancement_controls(null)",
        {**OFF, "are_enabled": False, "note_text": None},
        id="settings-not-loaded-yet",
    ),
]

QUERY_CASES = [
    pytest.param(f"build_pdf_enhancement_query({QUICK_PDF})", "", id="nothing-chosen"),
    pytest.param(
        f"build_pdf_enhancement_query({settings(QUICK_PDF, CONTRAST_60)})",
        "&pdf_contrast_level=60",
        id="contrast-only",
    ),
    pytest.param(
        f"build_pdf_enhancement_query({settings(QUICK_PDF, SHARPNESS_40)})",
        "&pdf_sharpness_level=40",
        id="sharpness-only",
    ),
    pytest.param(
        f"build_pdf_enhancement_query({settings(QUICK_PDF, CONTRAST_60, SHARPNESS_40)})",
        "&pdf_contrast_level=60&pdf_sharpness_level=40",
        id="both",
    ),
    pytest.param(
        f"build_pdf_enhancement_query({settings(QUICK_JPG, CONTRAST_60, SHARPNESS_40)})",
        "",
        id="a-jpg-is-never-shown-enhanced",
    ),
    pytest.param(
        f"build_pdf_enhancement_query({settings(DOCUMENT_WITH_JPG_SAVED, CONTRAST_60)})",
        "&pdf_contrast_level=60",
        id="document-mode-is-shown-enhanced-whatever-the-saved-format",
    ),
    pytest.param("build_pdf_enhancement_query(null)", "", id="settings-not-loaded-yet"),
]

LEVEL_CASES = [
    pytest.param("format_enhancement_level(0)", "Desligado", id="level-zero-is-off"),
    pytest.param("format_enhancement_level(35)", "35", id="a-level-is-its-number"),
    pytest.param("read_enhancement_level_from_slider('45')", 45, id="the-slider-gives-text"),
    pytest.param("read_enhancement_level_from_slider('0')", 0, id="the-slider-at-the-start"),
    pytest.param("read_enhancement_level_from_slider('abc')", 0, id="a-slider-value-that-is-no-number-is-off"),
    pytest.param("read_enhancement_level_from_slider('250')", 100, id="a-slider-value-above-the-top-is-the-top"),
]

ADDRESS_CASES = [
    pytest.param(
        "build_page_preview_address('abc', 90, '&pdf_contrast_level=60')",
        "/api/document/pages/abc/preview?rotation_degrees=90&pdf_contrast_level=60",
        id="page-with-enhancement",
    ),
    pytest.param(
        "build_page_preview_address('abc', 90)",
        "/api/document/pages/abc/preview?rotation_degrees=90",
        id="page-without-enhancement",
    ),
    pytest.param(
        "build_last_scan_preview_address('9f3c', 0, '&pdf_sharpness_level=40')",
        "/api/scans/last/preview?scan_identifier=9f3c&rotation_degrees=0&pdf_sharpness_level=40",
        id="last-scan-with-enhancement",
    ),
    pytest.param(
        "build_last_scan_preview_address('9f3c', 0)",
        "/api/scans/last/preview?scan_identifier=9f3c&rotation_degrees=0",
        id="last-scan-without-enhancement",
    ),
]

ALL_CASES = CONTROLS_CASES + QUERY_CASES + LEVEL_CASES + ADDRESS_CASES


@pytest.fixture(scope="module")
def policy_results() -> dict:
    return evaluate_policy_expressions([case.values[0] for case in ALL_CASES])


@pytest.mark.parametrize(("expression", "expected"), ALL_CASES)
def test_pdf_enhancement_rule(policy_results: dict, expression: str, expected: object) -> None:
    assert policy_results[expression] == expected
