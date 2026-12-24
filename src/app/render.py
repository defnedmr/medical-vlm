"""Turns workflow results into the HTML the interface shows.

Report, case and answer values come from a model or a data file: escape every one of them.
"""

from html import escape

# state: title, pill, explanation
STATUS = {
    "ok": (
        "Draft report ready",
        "Passed",
        "It passed the automatic checks. A physician still needs to review it.",
    ),
    "unvalidated": (
        "Unvalidated draft",
        "Not passed",
        "It did not pass the checks. Do not rely on it.",
    ),
    "failed": ("No report", "Failed", "The model output could not be read. Run it again."),
}
STEPS = {
    "generate": "Draft the report",
    "validate": "Check the draft",
    "retrieve": "Find similar cases",
    "answer": "Answer the question",
    "report": "Reuse the report",
}
NOT_REPORTED = '<span class="muted">Not reported</span>'
VERDICTS = {"not_in_schema": "Not covered by the report"}


def empty(text: str) -> str:
    return f'<p class="empty">{escape(text)}</p>'


def _label(key: object) -> str:
    return escape(str(key).replace("_", " ").capitalize())


def _value(value: object) -> str:
    # "Not reported" (null) and an empty list mean different things in a report.
    if value is None:
        return NOT_REPORTED
    if value is True or value is False:
        return "Yes" if value else "No"
    if value in ({}, []):
        return '<span class="muted">None listed</span>'
    if isinstance(value, dict):
        return _fields(value)
    if isinstance(value, list):
        return "<ul>" + "".join(f"<li>{_value(item)}</li>" for item in value) + "</ul>"
    text = str(value)
    # Enum values such as not_visualized read as words; sentences are left alone.
    return escape(text if " " in text else text.replace("_", " "))


def _not_applicable(data: dict, key: str) -> bool:
    """An empty severity or extent under a finding that is not abnormal says nothing."""
    if data[key] is not None:
        return False
    if key == "size_severity":
        return data.get("size") in (None, "normal")
    if key in ("uptake_severity", "uptake_extent"):
        return data.get("uptake") != "reduced"
    return False


def _fields(data: dict) -> str:
    rows = "".join(
        f"<div><dt>{_label(k)}</dt><dd>{_value(v)}</dd></div>"
        for k, v in data.items()
        if not _not_applicable(data, k)
    )
    return f"<dl>{rows}</dl>"


def report(data: dict | None) -> str:
    """The two kidneys side by side, then whatever else the report holds."""
    if data is None:
        return ""
    parts = []
    kidneys = data.get("kidneys")
    if isinstance(kidneys, dict):
        columns = "".join(
            f"<section><h3>{side.capitalize()} kidney</h3>{_value(kidneys.get(side))}</section>"
            for side in ("left", "right")
        )
        parts.append(f'<div class="kidneys">{columns}</div>')
    if "impression" in data:
        parts.append(f"<section><h3>Impression</h3><p>{_value(data['impression'])}</p></section>")
    shown = {"impression"} | ({"kidneys"} if isinstance(kidneys, dict) else set())
    rest = {k: v for k, v in data.items() if k not in shown}
    if rest:
        parts.append(f"<section><h3>Other findings</h3>{_fields(rest)}</section>")
    return f'<div class="report">{"".join(parts)}</div>'


def status(state: str, errors: list[str]) -> str:
    title, pill, detail = STATUS[state]
    items = "".join(f"<li>{escape(error)}</li>" for error in errors)
    listed = f"<ul>{items}</ul>" if items else ""
    return (
        f'<div class="status {state}" role="status"><i aria-hidden="true"></i>'
        f"<div><strong>{title}</strong><p>{detail}</p>{listed}</div>"
        f'<span class="pill">{pill}</span></div>'
    )


def answer(result: dict | None, question: str, flags: list[str] = ()) -> str:
    if not question.strip():
        return ""
    head = f'<p class="question">{escape(question)}</p>'
    if result is None:
        return f'<div class="answer">{head}<p>Not answered: there is no readable report.</p></div>'
    facts = []
    if result["verdict"]:
        verdict = VERDICTS.get(result["verdict"]) or _label(result["verdict"])
        facts.append(f"<div><dt>Verdict</dt><dd>{verdict}</dd></div>")
    if result["used_fields"]:
        chips = "".join(
            f'<span class="chip">{" / ".join(_label(part) for part in field.split("."))}</span>'
            for field in result["used_fields"]
        )
        facts.append(f"<div><dt>Read from</dt><dd>{chips}</dd></div>")
    replaced = ""
    if flags:
        reasons = "".join(f"<li>{escape(flag)}</li>" for flag in flags)
        replaced = (
            '<div class="flags" role="status"><strong>The model\'s answer did not pass the checks. '
            f"This one is built from the report.</strong><ul>{reasons}</ul></div>"
        )
    return (
        f'<div class="answer">{head}<p class="reply">{escape(result["answer"])}</p>'
        f"<dl>{''.join(facts)}</dl>{replaced}</div>"
    )


def cases(found: list[dict]) -> str:
    if not found:
        return empty("No similar cases found.")
    cards = "".join(
        f'<article class="case"><header><strong>{escape(str(case["case_id"]))}</strong>'
        f"<span>Similarity {case['score']:.2f}</span></header>"
        f"<details><summary>Its report</summary>{report(case.get('report'))}</details></article>"
        for case in found
    )
    heading = f'<h3>Similar training cases<span class="count">{len(found)}</span></h3>'
    return f'<div class="cases">{heading}{cards}</div>'


def steps(trace: list[str]) -> str:
    rows = []
    for entry in trace:
        name, _, detail = entry.partition(": ")
        warn = any(word in detail for word in ("retry", "unvalidated", "failed", "template"))
        mark, meaning = ("!", "needs attention") if warn else ("", "done")  # tick drawn by CSS
        rows.append(
            f'<li class="{"warn" if warn else "done"}"><i aria-label="{meaning}">{mark}</i>'
            f"<span>{STEPS.get(name, escape(name))}</span><small>{escape(detail)}</small></li>"
        )
    count = f"Ran {len(rows)} step" + ("" if len(rows) == 1 else "s")
    return f'<details class="steps"><summary>{count}</summary><ol>{"".join(rows)}</ol></details>'
