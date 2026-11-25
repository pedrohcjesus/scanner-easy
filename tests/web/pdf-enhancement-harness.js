"use strict";

// Plays the scenarios of the two PDF enhancements (contrast and sharpness: their sliders in the settings, the same
// two in the enlarged view, and the address of the enlarged view) named on the command line against the real static
// scripts in the fake browser and prints one JSON object with what the page did in each.
// tests/web/test_pdf_enhancement_page.py asserts on it.

const { build_json_response } = require("./fake-browser.js");
const {
  SECOND_PAGE,
  QUICK_SETTINGS,
  DOCUMENT_SETTINGS,
  LAST_SCAN_RESULT,
  build_document_body,
  build_state,
  respond,
  load_page,
} = require("./document-page-fixtures.js");

const STAGE_BOX = Object.freeze({ left: 0, top: 0, width: 500, height: 400 });
const CONTRAST_CHOSEN = Object.freeze({ pdf_contrast_level: 60 });
const SHARPNESS_CHOSEN = Object.freeze({ pdf_sharpness_level: 40 });
const BOTH_CHOSEN = Object.freeze({ ...CONTRAST_CHOSEN, ...SHARPNESS_CHOSEN });
const INVALID_SETTINGS_BODY = { code: "invalid_settings", message: "A resolução escolhida não é aceita." };
const LAST_SCAN_REVISION = 3;
const PAGE_PREVIEW_ADDRESS = `/api/document/pages/${SECOND_PAGE}/preview?rotation_degrees=0`;
const LAST_SCAN_PREVIEW_ADDRESS = `/api/scans/last/preview?scan_identifier=${LAST_SCAN_RESULT.scan_identifier}&rotation_degrees=0`;

function with_choices(settings, choices) {
  return { ...settings, ...choices };
}

function read_settings_controls(page) {
  return {
    contrast_level: page.element("pdf-contrast-range").value,
    sharpness_level: page.element("pdf-sharpness-range").value,
    contrast_text: page.element("pdf-contrast-value").textContent,
    sharpness_text: page.element("pdf-sharpness-value").textContent,
    contrast_disabled: page.element("pdf-contrast-range").disabled,
    sharpness_disabled: page.element("pdf-sharpness-range").disabled,
    note_hidden: page.element("pdf-enhancement-note").hidden,
    note_text: page.element("pdf-enhancement-note").textContent,
  };
}

function read_dialog_controls(page) {
  return {
    contrast_level: page.element("frame-contrast-range").value,
    sharpness_level: page.element("frame-sharpness-range").value,
    contrast_text: page.element("frame-contrast-value").textContent,
    sharpness_text: page.element("frame-sharpness-value").textContent,
    contrast_disabled: page.element("frame-contrast-range").disabled,
    sharpness_disabled: page.element("frame-sharpness-range").disabled,
    note_hidden: page.element("frame-enhancement-note").hidden,
    note_text: page.element("frame-enhancement-note").textContent,
    image_source: page.element("frame-image").src,
  };
}

async function drag_to(page, identifier, level) {
  // The thumb moving (input) and then let go (change), as a browser does for one drag.
  const slider = page.element(identifier);
  slider.value = String(level);
  page.dispatch_simple_event(slider, "input");
  page.dispatch_simple_event(slider, "change");
  await page.flush();
}

async function load_document_page(settings, response_overrides) {
  const page = await load_page({
    "GET /api/settings": respond(settings),
    "GET /api/state": respond(build_state({ revision: 1, page_count: 3, settings })),
    ...response_overrides,
  });
  page.element("frame-stage").box = STAGE_BOX;
  return page;
}

async function open_the_second_page(page) {
  await page.click(page.tile_button(2, "enlarge"));
  page.dispatch_simple_event(page.element("frame-image"), "load");
}

async function load_quick_page_with_a_scan(settings, response_overrides) {
  const state = build_state({
    revision: 0,
    page_count: 0,
    scans_completed: 1,
    last_result: LAST_SCAN_RESULT,
    last_result_revision: LAST_SCAN_REVISION,
    settings,
  });
  const page = await load_page({
    "GET /api/settings": respond(settings),
    "GET /api/state": respond(state),
    "GET /api/document": respond(build_document_body({ revision: 0, page_identifiers: [] })),
    ...response_overrides,
  });
  page.element("frame-stage").box = STAGE_BOX;
  return page;
}

async function open_the_last_scan(page) {
  await page.click(page.element("last-scan-enlarge-button"));
  page.dispatch_simple_event(page.element("frame-image"), "load");
}

const SCENARIOS = {
  async controls_with_nothing_saved() {
    return read_settings_controls(await load_document_page(DOCUMENT_SETTINGS, {}));
  },
  async controls_with_both_choices_saved() {
    return read_settings_controls(await load_document_page(with_choices(DOCUMENT_SETTINGS, BOTH_CHOSEN), {}));
  },
  async controls_after_the_page_is_loaded_again() {
    const saved = with_choices(QUICK_SETTINGS, CONTRAST_CHOSEN);
    const first_visit = await load_document_page(saved, {});
    const second_visit = await load_document_page(saved, {});
    return { first: read_settings_controls(first_visit), second: read_settings_controls(second_visit) };
  },
  async contrast_turned_on() {
    const saved = with_choices(DOCUMENT_SETTINGS, CONTRAST_CHOSEN);
    const page = await load_document_page(DOCUMENT_SETTINGS, { "PUT /api/settings": respond(saved) });
    await drag_to(page, "pdf-contrast-range", 60);
    return { request_body: page.find_request("PUT /api/settings").body, controls: read_settings_controls(page) };
  },
  async sharpness_turned_on_while_the_contrast_stays() {
    const before = with_choices(DOCUMENT_SETTINGS, CONTRAST_CHOSEN);
    const page = await load_document_page(before, {
      "PUT /api/settings": respond(with_choices(DOCUMENT_SETTINGS, BOTH_CHOSEN)),
    });
    await drag_to(page, "pdf-sharpness-range", 40);
    return { request_body: page.find_request("PUT /api/settings").body, controls: read_settings_controls(page) };
  },
  async contrast_turned_off() {
    const before = with_choices(DOCUMENT_SETTINGS, BOTH_CHOSEN);
    const page = await load_document_page(before, {
      "PUT /api/settings": respond(with_choices(DOCUMENT_SETTINGS, SHARPNESS_CHOSEN)),
    });
    await drag_to(page, "pdf-contrast-range", 0);
    return { request_body: page.find_request("PUT /api/settings").body, controls: read_settings_controls(page) };
  },
  async slider_dragged_but_not_let_go() {
    const page = await load_document_page(DOCUMENT_SETTINGS, {});
    const slider = page.element("pdf-contrast-range");
    slider.value = "35";
    page.dispatch_simple_event(slider, "input");
    await page.flush();
    return { controls: read_settings_controls(page), saves: page.count_requests("PUT /api/settings") };
  },
  async dialog_slider_dragged_but_not_let_go() {
    const page = await load_document_page(DOCUMENT_SETTINGS, {});
    await open_the_second_page(page);
    const slider = page.element("frame-sharpness-range");
    slider.value = "70";
    page.dispatch_simple_event(slider, "input");
    await page.flush();
    return { controls: read_dialog_controls(page), saves: page.count_requests("PUT /api/settings") };
  },
  async slider_moved_to_the_strongest() {
    const saved = with_choices(DOCUMENT_SETTINGS, { pdf_contrast_level: 100 });
    const page = await load_document_page(DOCUMENT_SETTINGS, { "PUT /api/settings": respond(saved) });
    await drag_to(page, "pdf-contrast-range", 100);
    return { request_body: page.find_request("PUT /api/settings").body, controls: read_settings_controls(page) };
  },
  async choice_refused_by_the_server() {
    const page = await load_document_page(DOCUMENT_SETTINGS, {
      "PUT /api/settings": build_json_response(422, INVALID_SETTINGS_BODY),
    });
    await drag_to(page, "pdf-contrast-range", 60);
    return read_settings_controls(page);
  },
  async quick_mode_with_jpg_chosen() {
    const settings = with_choices({ ...QUICK_SETTINGS, output_format: "jpg" }, CONTRAST_CHOSEN);
    return read_settings_controls(await load_document_page(settings, {}));
  },
  async document_mode_with_jpg_saved() {
    const settings = { ...DOCUMENT_SETTINGS, output_format: "jpg" };
    return read_settings_controls(await load_document_page(settings, {}));
  },
  async page_dialog_without_a_choice() {
    const page = await load_document_page(DOCUMENT_SETTINGS, {});
    await open_the_second_page(page);
    return read_dialog_controls(page);
  },
  async page_dialog_with_both_choices() {
    const page = await load_document_page(with_choices(DOCUMENT_SETTINGS, BOTH_CHOSEN), {});
    await open_the_second_page(page);
    return read_dialog_controls(page);
  },
  async page_dialog_toggle_changes_the_preview() {
    const saved = with_choices(DOCUMENT_SETTINGS, CONTRAST_CHOSEN);
    const page = await load_document_page(DOCUMENT_SETTINGS, { "PUT /api/settings": respond(saved) });
    await open_the_second_page(page);
    const before = read_dialog_controls(page);
    await drag_to(page, "frame-contrast-range", 60);
    return {
      before,
      after: read_dialog_controls(page),
      request_body: page.find_request("PUT /api/settings").body,
      settings_controls: read_settings_controls(page),
    };
  },
  async page_dialog_toggle_refused() {
    const page = await load_document_page(DOCUMENT_SETTINGS, {
      "PUT /api/settings": build_json_response(422, INVALID_SETTINGS_BODY),
    });
    await open_the_second_page(page);
    await drag_to(page, "frame-sharpness-range", 40);
    return read_dialog_controls(page);
  },
  async last_scan_dialog_without_a_choice() {
    const page = await load_quick_page_with_a_scan(QUICK_SETTINGS, {});
    await open_the_last_scan(page);
    return read_dialog_controls(page);
  },
  async last_scan_dialog_with_a_choice() {
    const page = await load_quick_page_with_a_scan(with_choices(QUICK_SETTINGS, SHARPNESS_CHOSEN), {});
    await open_the_last_scan(page);
    return read_dialog_controls(page);
  },
  async last_scan_dialog_of_a_jpg() {
    const settings = with_choices({ ...QUICK_SETTINGS, output_format: "jpg" }, BOTH_CHOSEN);
    const page = await load_quick_page_with_a_scan(settings, {});
    await open_the_last_scan(page);
    return read_dialog_controls(page);
  },
  async last_scan_dialog_toggle_changes_the_preview() {
    const saved = with_choices(QUICK_SETTINGS, SHARPNESS_CHOSEN);
    const page = await load_quick_page_with_a_scan(QUICK_SETTINGS, { "PUT /api/settings": respond(saved) });
    await open_the_last_scan(page);
    await drag_to(page, "frame-sharpness-range", 40);
    return read_dialog_controls(page);
  },
  constants() {
    return { page_preview_address: PAGE_PREVIEW_ADDRESS, last_scan_preview_address: LAST_SCAN_PREVIEW_ADDRESS };
  },
};

async function main() {
  const results = {};
  for (const scenario_name of process.argv.slice(2)) {
    results[scenario_name] = await SCENARIOS[scenario_name]();
  }
  process.stdout.write(JSON.stringify(results));
}

main().catch((error) => {
  process.stderr.write(`${error.stack}\n`);
  process.exitCode = 1;
});
