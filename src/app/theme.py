"""The look of the demo: neutral greys, white cards with hairlines, black wells for the images.

The component shapes and the neutral colour values follow beautifului.dev (MIT). Colour is
used only for the small status marks. The fonts are the system's, so nothing is downloaded.
"""

from urllib.parse import quote

import gradio as gr

# Theme variables point at the CSS tokens below, which switch with the system's dark mode.
COLOURS = {
    "body_background_fill": "var(--ui-page)",
    "body_text_color": "var(--ui-ink)",
    "body_text_color_subdued": "var(--ui-ink-2)",
    "background_fill_primary": "var(--ui-surface)",
    "background_fill_secondary": "var(--ui-canvas)",
    "block_background_fill": "var(--ui-surface)",
    "block_border_color": "var(--ui-line)",
    "block_label_background_fill": "var(--ui-surface)",
    "block_label_text_color": "var(--ui-ink-2)",
    "block_title_text_color": "var(--ui-ink)",
    "border_color_primary": "var(--ui-line)",
    "border_color_accent": "var(--ui-ink-3)",
    "color_accent_soft": "var(--ui-canvas)",
    "button_primary_background_fill": "var(--ui-ink)",
    "button_primary_background_fill_hover": "var(--ui-ink-hover)",
    "button_primary_border_color": "var(--ui-ink)",
    "button_primary_text_color": "var(--ui-surface)",
    "button_secondary_background_fill": "var(--ui-surface)",
    "button_secondary_text_color": "var(--ui-ink)",
    "input_background_fill": "var(--ui-surface)",
    "input_border_color": "var(--ui-line-strong)",
    "input_border_color_focus": "var(--ui-ink-3)",
    "accordion_text_color": "var(--ui-ink)",
    "loader_color": "var(--ui-ink-3)",
}

_FONTS = ["-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"]

THEME = gr.themes.Base(font=_FONTS, font_mono=["ui-monospace", "Menlo", "monospace"]).set(
    color_accent="var(--ui-ink)",  # has no dark variant
    block_radius="12px",
    container_radius="12px",
    input_radius="10px",
    button_large_radius="10px",
    button_medium_radius="10px",
    **COLOURS,
    **{f"{name}_dark": value for name, value in COLOURS.items()},
)

_KIDNEY = (
    "M55 10C20 10 5 45 5 70s18 60 50 60c23 0 35-18 27-35-6-12-20-13-20-25s14-13 20-25"
    "C90 28 78 10 55 10Z"
)


def _well(*sides: str) -> str:
    """CSS url() of the empty-slot drawing: where each kidney belongs in this view."""
    shapes = []
    pair = len(sides) == 2
    for index, side in enumerate(sides):
        x = (62 if index == 0 else 178) if pair else 120
        # The notch of each kidney faces the middle of the body.
        flip = -1 if (index == 1 if pair else side == "R") else 1
        shapes.append(
            f'<path transform="translate({x} 6) scale({flip * 0.9} .9) translate(-48 0)" '
            f'd="{_KIDNEY}" fill="#fff" fill-opacity=".09" stroke="#fff" stroke-opacity=".3"/>'
        )
        letter_x = (10 if index == 0 else 230) if pair else 190
        shapes.append(
            f'<text x="{letter_x}" y="78" fill="#fff" fill-opacity=".75" font-size="22" '
            f'font-family="sans-serif" font-weight="700" text-anchor="middle">{side}</text>'
        )
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 140">{"".join(shapes)}</svg>'
    return f'url("data:image/svg+xml,{quote(svg)}")'


# Posterior view: the patient's left is on the image's left. Anterior view: mirrored.
WELLS = {
    "img-post": _well("L", "R"),
    "img-ant": _well("R", "L"),
    "img-left": _well("L"),
    "img-right": _well("R"),
}

CSS = """
:root {
  --ui-page: oklch(98.5% .001 286); --ui-canvas: oklch(96.1% .002 248); --ui-surface: #fff;
  --ui-ink: oklch(24.7% .006 258); --ui-ink-hover: oklch(36% .008 260);
  --ui-ink-2: oklch(50.6% .01 264); --ui-ink-3: oklch(69.5% .009 265);
  --ui-line: oklch(94.6% .003 265); --ui-line-strong: oklch(91.2% .005 258);
  --ui-green: oklch(60.3% .155 151); --ui-green-tint: oklch(95.8% .017 159);
  --ui-orange: oklch(68.9% .179 50); --ui-orange-tint: oklch(96.4% .021 68);
  --ui-red: oklch(62.1% .192 23); --ui-red-tint: oklch(95.6% .017 17);
  --ui-shadow: 0 0 0 1px var(--ui-line), 0 1px 2px rgb(0 0 0 / .05), 0 3px 10px rgb(0 0 0 / .04);
}
.dark {
  --ui-page: oklch(20.9% .004 264); --ui-canvas: oklch(23.1% .004 264);
  --ui-surface: oklch(26% .006 271);
  --ui-ink: oklch(96.4% .002 248); --ui-ink-hover: oklch(86% .004 250);
  --ui-ink-2: oklch(73.1% .008 261); --ui-ink-3: oklch(54.1% .01 264);
  --ui-line: oklch(30.8% .006 258); --ui-line-strong: oklch(35.6% .007 264);
  --ui-green: oklch(70.5% .154 154); --ui-green-tint: oklch(70.5% .154 154 / .14);
  --ui-orange: oklch(74.6% .156 56); --ui-orange-tint: oklch(74.6% .156 56 / .14);
  --ui-red: oklch(66.6% .18 21); --ui-red-tint: oklch(66.6% .18 21 / .14);
  --ui-shadow: 0 0 0 1px var(--ui-line-strong), 0 2px 8px rgb(0 0 0 / .25);
}

.gradio-container { max-width: 1280px !important; margin: 0 auto !important; }
/* Keeps the tab labels from forcing the page wider than a phone; extra tabs go in a menu.
   Phone only: on a wide screen this shrinks the page and stacks the two columns. */
@media (max-width: 480px) { .tabs { contain: inline-size; } }

.masthead { border-bottom: 1px solid var(--ui-line-strong); padding-bottom: 12px; }
.masthead h1 { font-size: 20px; font-weight: 600; margin: 0; color: var(--ui-ink); }
.masthead p, .heading p { color: var(--ui-ink-2); font-size: 14px; margin: 2px 0 0; }
.heading h2 { font-size: 15px; font-weight: 600; margin: 0; color: var(--ui-ink); }
.notice { display: flex; align-items: center; gap: 10px; background: var(--ui-surface);
  color: var(--ui-ink); box-shadow: var(--ui-shadow); border-radius: 10px; padding: 9px 14px;
  font-size: 13.5px; font-weight: 500; }
.notice::before { content: ""; flex: none; width: 8px; height: 8px; border-radius: 50%;
  background: var(--ui-orange); }

/* Image slots: black, like film. */
.well { background: #000 !important; border-style: solid !important; overflow: hidden; }
.well .image-container, .well .wrap, .well button { background-color: transparent !important; }
.well .wrap { color: #A8ABB2 !important; justify-content: flex-end !important;
  padding-bottom: 14px; font-size: 13.5px; min-height: 100% !important; }
.well .wrap .icon-wrap { display: none; }
.well [data-testid="block-label"] { background: #000 !important; color: #E8E9EB !important;
  border: 0 !important; font-weight: 500; }
.well button[aria-label] .wrap { background-repeat: no-repeat;
  background-position: center 36px; background-size: min(90%, 240px) auto; }
.well .icon-button-wrapper { background: #1F2023 !important; border: 0 !important; }
.well .icon-button-wrapper:not(:has(button)) { display: none; }
.well .icon-button-wrapper button { color: #fff !important; }

/* Segmented control. */
.tab-wrapper { height: auto !important; padding-bottom: 8px !important; }
.tab-container:not(.visually-hidden) { background: var(--ui-canvas); border-radius: 999px;
  padding: 3px; flex: 0 1 auto !important; }
.tab-container { height: auto !important; gap: 2px; }
.tab-container::after, .tab-container button::after { display: none !important; }
.tab-container button { border-radius: 999px !important; padding: 5px 14px !important;
  font-size: 13.5px; font-weight: 500; color: var(--ui-ink-2) !important; }
.tab-container button.selected { background: var(--ui-surface) !important;
  color: var(--ui-ink) !important; box-shadow: var(--ui-shadow); }

button.primary { font-weight: 500; font-size: 14px; box-shadow: 0 1px 2px rgb(0 0 0 / .15); }
button.run { width: fit-content !important; min-width: 0 !important; padding: 8px 16px; }
.promptbar { background: var(--ui-surface); box-shadow: var(--ui-shadow); border-radius: 14px;
  padding: 6px; gap: 6px !important; align-items: center; flex-wrap: nowrap !important; }
.promptbar .block { background: transparent !important; box-shadow: none !important;
  border: 0 !important; min-width: 0 !important; }
.promptbar button.run { flex: 0 0 auto !important; white-space: nowrap; }
.promptbar textarea { border: 0 !important; box-shadow: none !important;
  background: transparent !important; }
button:focus-visible, textarea:focus-visible, summary:focus-visible {
  outline: 2px solid var(--ui-ink) !important; outline-offset: 2px; }
.promptbar:focus-within { box-shadow: 0 0 0 1px var(--ui-ink-3); }

.empty { color: var(--ui-ink-2); background: var(--ui-canvas); border-radius: 12px;
  padding: 26px; text-align: center; font-size: 14px; }
.muted { color: var(--ui-ink-2); font-weight: 400; }

/* Task row: round state mark, title, state pill. */
.status { display: grid; grid-template-columns: auto 1fr auto; gap: 0 12px; align-items: center;
  background: var(--ui-surface); box-shadow: var(--ui-shadow); border-radius: 14px;
  padding: 11px 14px; color: var(--ui-ink); }
.status strong { font-size: 14px; font-weight: 600; }
.status p { margin: 1px 0 0; font-size: 13px; color: var(--ui-ink-2); }
.status ul { margin: 6px 0 0; padding-left: 18px; font-size: 13px; }
.status i, .steps i { font-style: normal; font-weight: 700; display: grid; place-items: center;
  color: #fff; }
.status i { width: 20px; height: 20px; border-radius: 50%; font-size: 12px; }
.status.ok i { background: var(--ui-green); }
.status.ok i::after, .steps li.done i::after { content: ""; width: 4px; height: 8px;
  margin-top: -2px; border: solid currentColor; border-width: 0 2px 2px 0;
  transform: rotate(45deg); }
.status.unvalidated i { background: var(--ui-orange); }
.status.unvalidated i::after { content: "!"; }
.status.failed i { background: var(--ui-red); }
.status.failed i::after { content: "\\00d7"; font-size: 15px; }
.pill { font-size: 12px; font-weight: 500; border-radius: 999px; padding: 2px 10px;
  white-space: nowrap; }
.status.ok .pill { background: var(--ui-green-tint); color: var(--ui-green); }
.status.unvalidated .pill { background: var(--ui-orange-tint); color: var(--ui-orange); }
.status.failed .pill { background: var(--ui-red-tint); color: var(--ui-red); }

/* Cards: a titled header, a hairline, then rows. */
.answer, .case, .report section { background: var(--ui-surface); box-shadow: var(--ui-shadow);
  border-radius: 12px; color: var(--ui-ink); }
.answer, .report, .cases, .steps { margin-top: 14px; }
.answer { padding: 12px 14px; }
.flags { margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--ui-line);
  font-size: 13px; color: var(--ui-ink-2); }
.flags strong { font-weight: 500; color: var(--ui-ink); }
.flags strong::before { content: ""; display: inline-block; width: 8px; height: 8px;
  margin-right: 8px; border-radius: 50%; background: var(--ui-orange); }
.flags ul { margin: 4px 0 0; padding-left: 18px; }
.question { color: var(--ui-ink-2); font-size: 13px; margin: 0 0 4px; }
.reply { font-size: 15.5px; margin: 0 0 8px; }
.report { display: grid; gap: 10px; }
.kidneys { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
  gap: 10px; align-items: start; }
.report section { padding: 0 14px 8px; }
.report h3 { display: flex; align-items: center; gap: 8px; font-size: 13.5px; font-weight: 600;
  margin: 0 -14px 4px; padding: 9px 14px; border-bottom: 1px solid var(--ui-line);
  color: var(--ui-ink); }
.report p { margin: 4px 0; font-size: 13.5px; }
.report h3::before, .case header strong::before { content: ""; width: 11px; height: 9px;
  border-top: 1.5px solid; border-bottom: 1.5px solid;
  background: linear-gradient(currentColor, currentColor) left center / 7px 1.5px no-repeat; }
.report dl, .answer dl { margin: 0; font-size: 13.5px; }
.report dl > div { display: flex; flex-wrap: wrap; justify-content: space-between;
  gap: 0 10px; padding: 4px 0; }
.report dl > div + div, .answer dl > div { border-top: 1px solid var(--ui-line); }
.answer dl > div { display: grid; grid-template-columns: 7em 1fr; gap: 10px; padding: 7px 0 0; }
/* Nested fields go under their label, so the two kidneys fit side by side. */
.report dd:has(> dl, > ul) { flex-basis: 100%; padding-left: 10px; margin-top: 2px;
  border-left: 1px solid var(--ui-line-strong); }
.report dt, .answer dt { color: var(--ui-ink-2); }
.report dd, .answer dd { margin: 0; font-weight: 500; }
.report dd > ul { margin: 0; padding: 0; list-style: none; }
.chip { display: inline-flex; align-items: center; gap: 6px; background: var(--ui-canvas);
  border: 1px solid var(--ui-line-strong); color: var(--ui-ink-2); border-radius: 999px;
  padding: 1px 10px; margin: 0 6px 4px 0; font-size: 12.5px; }
.chip::before { content: ""; width: 7px; height: 9px; border-radius: 2px;
  border: 1.5px solid currentColor; }

/* Context cards. */
.cases h3 { font-size: 13.5px; font-weight: 600; margin: 0 0 8px; color: var(--ui-ink); }
.count { font-size: 12px; font-weight: 500; color: var(--ui-ink-2); background: var(--ui-canvas);
  border-radius: 6px; padding: 1px 7px; margin-left: 6px; }
.case + .case { margin-top: 8px; }
.case header { display: flex; justify-content: space-between; padding: 9px 14px;
  font-size: 13.5px; border-bottom: 1px solid var(--ui-line); }
.case header strong { display: flex; align-items: center; gap: 8px; font-weight: 600; }
.case header span { color: var(--ui-ink-2); font-variant-numeric: tabular-nums; }
.case details { padding: 8px 14px; font-size: 13.5px; }
.case .report { margin-top: 8px; }
.case .report section { box-shadow: 0 0 0 1px var(--ui-line); }

/* Trace of the steps that ran. */
summary { cursor: pointer; color: var(--ui-ink-2); font-size: 13.5px; }
.steps ol { list-style: none; margin: 6px 0 0 6px; padding: 0 0 0 14px;
  border-left: 1px solid var(--ui-line-strong); }
.steps li { display: flex; align-items: center; gap: 10px; padding: 4px 0; font-size: 13.5px;
  color: var(--ui-ink); }
.steps i { width: 14px; height: 14px; border-radius: 50%; font-size: 10px; }
.steps li.done i { color: var(--ui-ink-2); }
.steps li.warn i { background: var(--ui-orange); }
.steps small { color: var(--ui-ink-2); font-size: 12.5px; }
""" + "".join(
    f"#{name} button[aria-label] .wrap {{ background-image: {url}; }}\n"
    for name, url in WELLS.items()
)
