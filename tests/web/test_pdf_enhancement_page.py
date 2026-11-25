from pathlib import Path

import pytest

from tests.web.panel_scenario_runner import NODE_EXECUTABLE, run_harness_scenarios

HARNESS_PATH = Path(__file__).resolve().parent / "pdf-enhancement-harness.js"
PDF_ONLY_NOTE = "O realce só vale para arquivos PDF. Escolha PDF em Formato do arquivo para usá-lo."
PAGE_PREVIEW_ADDRESS = "/api/document/pages/0000000000000002/preview?rotation_degrees=0"
LAST_SCAN_PREVIEW_ADDRESS = "/api/scans/last/preview?scan_identifier=9f3c1d2e4b5a6978&rotation_degrees=0"
CONTRAST_QUERY = "&pdf_contrast_level=60"
SHARPNESS_QUERY = "&pdf_sharpness_level=40"
SCENARIO_NAMES = (
    "controls_with_nothing_saved",
    "controls_with_both_choices_saved",
    "controls_after_the_page_is_loaded_again",
    "contrast_turned_on",
    "sharpness_turned_on_while_the_contrast_stays",
    "contrast_turned_off",
    "slider_dragged_but_not_let_go",
    "dialog_slider_dragged_but_not_let_go",
    "slider_moved_to_the_strongest",
    "choice_refused_by_the_server",
    "quick_mode_with_jpg_chosen",
    "document_mode_with_jpg_saved",
    "page_dialog_without_a_choice",
    "page_dialog_with_both_choices",
    "page_dialog_toggle_changes_the_preview",
    "page_dialog_toggle_refused",
    "last_scan_dialog_without_a_choice",
    "last_scan_dialog_with_a_choice",
    "last_scan_dialog_of_a_jpg",
    "last_scan_dialog_toggle_changes_the_preview",
)

pytestmark = pytest.mark.skipif(
    NODE_EXECUTABLE is None, reason="Node.js is not installed, so the enhancement controls cannot be exercised"
)


@pytest.fixture(scope="module")
def results() -> dict:
    return run_harness_scenarios(HARNESS_PATH, SCENARIO_NAMES)


def chosen_levels(controls: dict) -> tuple[str, str]:
    return controls["contrast_level"], controls["sharpness_level"]


def disabled_choices(controls: dict) -> tuple[bool, bool]:
    return controls["contrast_disabled"], controls["sharpness_disabled"]


def test_nothing_is_chosen_until_the_user_chooses(results):
    assert chosen_levels(results["controls_with_nothing_saved"]) == ("0", "0")


def test_the_controls_are_usable_for_a_pdf(results):
    assert disabled_choices(results["controls_with_nothing_saved"]) == (False, False)


def test_there_is_no_note_while_the_enhancement_applies(results):
    assert results["controls_with_nothing_saved"]["note_hidden"] is True


def test_the_saved_choices_are_shown_when_the_page_opens(results):
    assert chosen_levels(results["controls_with_both_choices_saved"]) == ("60", "40")


def test_a_choice_made_before_is_there_on_every_visit_to_the_page(results):
    visits = results["controls_after_the_page_is_loaded_again"]

    assert (chosen_levels(visits["first"]), chosen_levels(visits["second"])) == (("60", "0"), ("60", "0"))


def test_turning_the_contrast_on_saves_it(results):
    assert results["contrast_turned_on"]["request_body"]["pdf_contrast_level"] == 60


def test_the_contrast_stays_on_once_the_server_has_saved_it(results):
    assert chosen_levels(results["contrast_turned_on"]["controls"]) == ("60", "0")


def test_turning_the_sharpness_on_sends_the_contrast_that_was_already_chosen(results):
    body = results["sharpness_turned_on_while_the_contrast_stays"]["request_body"]

    assert (body["pdf_contrast_level"], body["pdf_sharpness_level"]) == (60, 40)


def test_both_stay_on_after_the_sharpness_is_saved(results):
    assert chosen_levels(results["sharpness_turned_on_while_the_contrast_stays"]["controls"]) == ("60", "40")


def test_turning_the_contrast_off_keeps_the_sharpness(results):
    body = results["contrast_turned_off"]["request_body"]

    assert (body["pdf_contrast_level"], body["pdf_sharpness_level"]) == (0, 40)


def test_a_choice_the_server_refuses_goes_back(results):
    assert chosen_levels(results["choice_refused_by_the_server"]) == ("0", "0")


def test_a_jpg_of_the_quick_mode_cannot_be_enhanced(results):
    assert disabled_choices(results["quick_mode_with_jpg_chosen"]) == (True, True)


def test_a_jpg_of_the_quick_mode_says_why(results):
    controls = results["quick_mode_with_jpg_chosen"]

    assert (controls["note_hidden"], controls["note_text"]) == (False, PDF_ONLY_NOTE)


def test_a_choice_made_for_pdf_is_kept_while_the_format_is_jpg(results):
    assert chosen_levels(results["quick_mode_with_jpg_chosen"]) == ("60", "0")


def test_the_document_mode_is_enhanceable_whatever_format_the_quick_mode_has_saved(results):
    controls = results["document_mode_with_jpg_saved"]

    assert (disabled_choices(controls), controls["note_hidden"]) == ((False, False), True)


def test_the_enlarged_page_is_shown_as_it_is_when_nothing_is_chosen(results):
    assert results["page_dialog_without_a_choice"]["image_source"] == PAGE_PREVIEW_ADDRESS


def test_the_enlarged_page_has_the_same_two_choices(results):
    controls = results["page_dialog_without_a_choice"]

    assert (chosen_levels(controls), disabled_choices(controls)) == (("0", "0"), (False, False))


def test_the_enlarged_page_is_shown_with_the_chosen_enhancement(results):
    source = results["page_dialog_with_both_choices"]["image_source"]

    assert source == PAGE_PREVIEW_ADDRESS + CONTRAST_QUERY + SHARPNESS_QUERY


def test_the_enlarged_page_shows_the_saved_choices(results):
    assert chosen_levels(results["page_dialog_with_both_choices"]) == ("60", "40")


def test_choosing_in_the_enlarged_page_shows_its_effect(results):
    toggled = results["page_dialog_toggle_changes_the_preview"]

    assert (toggled["before"]["image_source"], toggled["after"]["image_source"]) == (
        PAGE_PREVIEW_ADDRESS,
        PAGE_PREVIEW_ADDRESS + CONTRAST_QUERY,
    )


def test_choosing_in_the_enlarged_page_saves_the_choice(results):
    assert results["page_dialog_toggle_changes_the_preview"]["request_body"]["pdf_contrast_level"] == 60


def test_choosing_in_the_enlarged_page_updates_the_settings_of_the_page(results):
    assert chosen_levels(results["page_dialog_toggle_changes_the_preview"]["settings_controls"]) == ("60", "0")


def test_a_choice_refused_in_the_enlarged_page_goes_back_and_keeps_the_picture(results):
    refused = results["page_dialog_toggle_refused"]

    assert (chosen_levels(refused), refused["image_source"]) == (("0", "0"), PAGE_PREVIEW_ADDRESS)


def test_the_enlarged_last_scan_is_shown_as_it_is_when_nothing_is_chosen(results):
    assert results["last_scan_dialog_without_a_choice"]["image_source"] == LAST_SCAN_PREVIEW_ADDRESS


def test_the_enlarged_last_scan_is_shown_with_the_chosen_enhancement(results):
    source = results["last_scan_dialog_with_a_choice"]["image_source"]

    assert source == LAST_SCAN_PREVIEW_ADDRESS + SHARPNESS_QUERY


def test_the_enlarged_last_scan_of_a_jpg_is_never_shown_enhanced(results):
    assert results["last_scan_dialog_of_a_jpg"]["image_source"] == LAST_SCAN_PREVIEW_ADDRESS


def test_the_enlarged_last_scan_of_a_jpg_says_why_the_choices_are_off(results):
    controls = results["last_scan_dialog_of_a_jpg"]

    assert (disabled_choices(controls), controls["note_hidden"]) == ((True, True), False)


def test_choosing_in_the_enlarged_last_scan_shows_its_effect(results):
    source = results["last_scan_dialog_toggle_changes_the_preview"]["image_source"]

    assert source == LAST_SCAN_PREVIEW_ADDRESS + SHARPNESS_QUERY


def test_dragging_a_slider_shows_the_number_beside_it(results):
    assert results["slider_dragged_but_not_let_go"]["controls"]["contrast_text"] == "35"


def test_dragging_a_slider_saves_nothing_until_it_is_let_go(results):
    assert results["slider_dragged_but_not_let_go"]["saves"] == 0


def test_a_slider_at_zero_says_it_is_off(results):
    assert results["controls_with_nothing_saved"]["contrast_text"] == "Desligado"


def test_the_saved_level_is_the_number_shown_beside_the_slider(results):
    controls = results["controls_with_both_choices_saved"]

    assert (controls["contrast_text"], controls["sharpness_text"]) == ("60", "40")


def test_dragging_a_slider_in_the_enlarged_view_does_not_reload_the_picture(results):
    dragged = results["dialog_slider_dragged_but_not_let_go"]

    assert (dragged["controls"]["image_source"], dragged["saves"]) == (PAGE_PREVIEW_ADDRESS, 0)


def test_dragging_a_slider_in_the_enlarged_view_shows_its_number(results):
    assert results["dialog_slider_dragged_but_not_let_go"]["controls"]["sharpness_text"] == "70"


def test_the_strongest_level_is_saved_as_one_hundred(results):
    assert results["slider_moved_to_the_strongest"]["request_body"]["pdf_contrast_level"] == 100
