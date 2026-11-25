"use strict";

// Rules of the two optional PDF enhancements, contrast and sharpness (no DOM, but for the two small helpers at the
// end that tie a slider to its number); application.js and page-frame-editor.js wire them to the page. index.html loads this file after document-page-policy.js, whose
// CAPTURE_MODES it uses.
// Each enhancement has a level from 0 (off) to 100 (the strongest). Both live in the saved settings, so they persist
// between documents and sessions; here is only what to show of them.

const PDF_ENHANCEMENT_FIELDS = Object.freeze({
  CONTRAST: "pdf_contrast_level",
  SHARPNESS: "pdf_sharpness_level",
});
const PDF_ENHANCEMENT_LEVELS = Object.freeze({ OFF: 0, STRONGEST: 100 });
const PDF_OUTPUT_FORMAT = "pdf";
const PDF_ONLY_NOTE_TEXT = "O realce só vale para arquivos PDF. Escolha PDF em Formato do arquivo para usá-lo.";
const ENHANCEMENT_OFF_TEXT = "Desligado";

function does_pdf_enhancement_apply(settings) {
  // The Documento mode always makes a PDF, whatever format the quick mode has saved; the quick mode only with PDF.
  if (settings === null) {
    return false;
  }
  return settings.capture_mode === CAPTURE_MODES.DOCUMENT || settings.output_format === PDF_OUTPUT_FORMAT;
}

function read_saved_enhancement_level(settings, field) {
  // A server from before the levels sends none, and anything that is not a whole number from 0 to 100 means off.
  const saved_level = settings?.[field];
  const is_level =
    Number.isInteger(saved_level) &&
    saved_level >= PDF_ENHANCEMENT_LEVELS.OFF &&
    saved_level <= PDF_ENHANCEMENT_LEVELS.STRONGEST;
  return is_level ? saved_level : PDF_ENHANCEMENT_LEVELS.OFF;
}

function format_enhancement_level(level) {
  return level === PDF_ENHANCEMENT_LEVELS.OFF ? ENHANCEMENT_OFF_TEXT : String(level);
}

function read_enhancement_level_from_slider(slider_value_text) {
  const slider_level = Math.round(Number(slider_value_text));
  if (Number.isNaN(slider_level)) {
    return PDF_ENHANCEMENT_LEVELS.OFF;
  }
  return Math.min(PDF_ENHANCEMENT_LEVELS.STRONGEST, Math.max(PDF_ENHANCEMENT_LEVELS.OFF, slider_level));
}

function describe_pdf_enhancement_controls(settings) {
  // The level of a JPG stays visible but cannot change, like the margin of the crop while the crop is off.
  const are_enabled = does_pdf_enhancement_apply(settings);
  const contrast_level = read_saved_enhancement_level(settings, PDF_ENHANCEMENT_FIELDS.CONTRAST);
  const sharpness_level = read_saved_enhancement_level(settings, PDF_ENHANCEMENT_FIELDS.SHARPNESS);
  return {
    contrast_level,
    sharpness_level,
    contrast_text: format_enhancement_level(contrast_level),
    sharpness_text: format_enhancement_level(sharpness_level),
    are_enabled,
    note_text: are_enabled || settings === null ? null : PDF_ONLY_NOTE_TEXT,
  };
}

function build_pdf_enhancement_query(settings) {
  // What an enlarged view adds to its address to show the page as the PDF will have it. Empty when the page is not
  // going into a PDF, so a JPG is never shown enhanced.
  const controls = describe_pdf_enhancement_controls(settings);
  if (!controls.are_enabled) {
    return "";
  }
  const chosen_levels = [
    [PDF_ENHANCEMENT_FIELDS.CONTRAST, controls.contrast_level],
    [PDF_ENHANCEMENT_FIELDS.SHARPNESS, controls.sharpness_level],
  ].filter(([, level]) => level > PDF_ENHANCEMENT_LEVELS.OFF);
  return chosen_levels.map(([field, level]) => `&${field}=${level}`).join("");
}

function show_enhancement_level(range_element, value_element, level) {
  range_element.value = String(level);
  value_element.textContent = format_enhancement_level(level);
}

function bind_enhancement_slider(range_element, value_element, save_level) {
  // While the thumb is dragged only the number beside the bar follows; the level is saved, and the picture loaded
  // again, when the thumb is let go (change), so a drag does not send a request for every step.
  range_element.addEventListener("input", () => {
    value_element.textContent = format_enhancement_level(read_enhancement_level_from_slider(range_element.value));
  });
  range_element.addEventListener("change", () => save_level(read_enhancement_level_from_slider(range_element.value)));
}
