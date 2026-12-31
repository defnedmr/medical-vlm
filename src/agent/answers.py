"""Template sentences and checks for answers about a report (agent_plani.md §4.4 and §4.5).

The template is deterministic: it replaces a model answer that fails a check, and serves as the
reference answer in evaluation. A report may be unvalidated, so nothing here trusts its shape.
"""

import json
import re
from collections.abc import Iterator
from typing import get_args

from src.agent.state import Answer, Verdict

SIDES = ("left", "right")
# Fields that only mean something together.
TOPICS = {
    "status": ("status",),
    "position": ("position",),
    "size": ("size", "size_severity"),
    "uptake": ("uptake", "uptake_severity", "uptake_extent"),
    "defects": ("defects",),
}
TOPIC_OF = {field: topic for topic, fields in TOPICS.items() for field in fields}
OTHER_FIELDS = ("impression", "report_meta", "split_function")

ADVERBS = {"mild": "mildly", "moderate": "moderately", "severe": "severely"}
POLES = {"upper": "upper pole", "mid": "middle region", "lower": "lower pole"}
NATURE = {
    "scar": " consistent with scarring",
    "acute_pyelonephritis": " consistent with acute pyelonephritis",
    "indeterminate": " of indeterminate nature",
}
CERTAINTY = {"definite": "A definite", "possible": "A possible"}
NOT_REPORTED = {
    "status": "Whether the {side} kidney is visualized is not reported.",
    "position": "The position of the {side} kidney is not reported.",
    "size": "The size of the {side} kidney is not reported.",
    "uptake": "Uptake in the {side} kidney is not reported.",
    "defects": "Cortical defects in the {side} kidney are not reported.",
}

# Words an answer may use only if a cited field holds the matching value.
TERMS = {
    "visualized": r"\bvisuali[sz]",
    "unvisualized": r"\bunvisuali",
    "ectopic": r"\bectopi",
    "small": r"\bsmall",
    "atrophic": r"\batroph",
    "enlarged": r"\benlarg",
    "reduced": r"\b(reduc|decreas|diminish)",
    "absent": r"\babsent\b",
    "defect": r"\bdefect",
    "scar": r"\bscar",
    "pyelonephritis": r"pyelonephritis",
    "indeterminate": r"\bindeterminate",
    "upper": r"\bupper\b",
    "mid": r"\b(mid|middle|interpolar)\b",
    "lower": r"\blower\b",
    "focal": r"\bfocal",
    "diffuse": r"\bdiffus",
    "mild": r"\bmild",
    "moderate": r"\bmoderate",
    "severe": r"\bsevere",
    # Outside the schema: no field can support these, only quoted report text.
    # shortcut: a fixed list, so a finding it does not name still passes; extend it from the
    # reports and the model's mistakes.
    "other": r"\b(hydronephro|horseshoe|duplex|cyst|calcul|stone|obstruct|tumou?r|mass\b|reflux"
    r"|agenesis|nephrectom|transplant|percent)|%",
}
# The terms that claim a finding, with the topic that must be cited to deny one.
FINDINGS = {
    "visualized": "status",
    "ectopic": "position",
    "small": "size",
    "atrophic": "size",
    "enlarged": "size",
    "reduced": "uptake",
    "absent": "uptake",
    "defect": "defects",
    "scar": "defects",
    "pyelonephritis": "defects",
}
TERM_OF_VALUE = {name: name for name in TERMS} | {
    "not_visualized": "unvisualized",
    "acute_pyelonephritis": "pyelonephritis",
}
ABNORMAL = {"not_visualized", "ectopic", "small", "atrophic", "enlarged", "reduced", "absent", True}
NORMAL = {"visualized", "normal", False}

NEGATION = re.compile(
    r"\b(no|not|without|neither|nor|absence of|free of|negative for|lacks?|lacking|unlikely"
    r"|excluded|ruled out)\b"
)
HEDGE = re.compile(r"\b(possibl|probabl|suspect|likely|may\b|suggest|equivocal)")
SAYS_NOT_REPORTED = re.compile(r"not (reported|available|mentioned|stated|described)|unknown")


def _get(data: object, *keys: str) -> object:
    for key in keys:
        data = data.get(key) if isinstance(data, dict) else None
    return data


def _text(data: object, *keys: str) -> str | None:
    value = _get(data, *keys)
    return value if isinstance(value, str) and value.strip() else None


def _sites(report: dict, side: str) -> list[dict]:
    sites = _get(report, "kidneys", side, "defects", "sites")
    return [s for s in sites if isinstance(s, dict)] if isinstance(sites, list) else []


def _cited(path: object) -> list[tuple[str, str]] | None:
    """(side, topic) pairs a field path points at; [] outside the kidneys; None if unknown."""
    if not isinstance(path, str):
        return None
    head, *rest = path.split(".")
    if head in OTHER_FIELDS:
        return []
    if head != "kidneys" or (rest and rest[0] not in SIDES):
        return None
    if len(rest) > 1 and rest[1] not in TOPIC_OF:
        return None
    topics = [TOPIC_OF[rest[1]]] if len(rest) > 1 else TOPICS
    return [(side, topic) for side in rest[:1] or SIDES for topic in topics]


def _leaves(value: object) -> Iterator[object]:
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            yield from _leaves(item)
    else:
        yield value


def _values(report: dict, path: str) -> list[object]:
    pairs = _cited(path)
    if not pairs:
        return list(_leaves(_get(report, *path.split("."))))
    return list(
        _leaves([_get(report, "kidneys", side, f) for side, topic in pairs for f in TOPICS[topic]])
    )


def _sentences(report: dict, side: str, topic: str) -> list[str]:
    if not isinstance(_get(report, "kidneys", side), dict):
        return [f"The {side} kidney is not reported."]

    def word(field: str) -> str | None:
        return _text(report, "kidneys", side, field)

    def degree(field: str) -> str:
        return f"{ADVERBS[word(field)]} " if word(field) in ADVERBS else ""

    kidney = f"The {side} kidney"
    if topic == "defects":
        present = _get(report, "kidneys", side, "defects", "present")
        sites = _sites(report, side)
        if present is True and not sites:
            return [
                f"A cortical defect is reported in the {side} kidney; its location is not listed."
            ]
        if present is True:
            found = []
            for site in sites:
                pole = POLES.get(_text(site, "pole"))
                where = f"the {pole} of the {side} kidney" if pole else f"the {side} kidney"
                start = CERTAINTY.get(_text(site, "certainty"), "A")
                nature = NATURE.get(_text(site, "interpretation"), "")
                found.append(f"{start} cortical defect{nature} is seen in {where}.")
            return found
        if sites:
            return [f"The report contradicts itself about the {side} kidney."]
        if present is False:
            return [f"No cortical defect is seen in the {side} kidney."]
    else:
        extent = {"focal": " in a focal pattern", "diffuse": " in a diffuse pattern"}
        sentences = {
            "status": {
                "visualized": f"{kidney} is visualized.",
                "not_visualized": f"{kidney} is not visualized.",
            },
            "position": {
                "normal": f"{kidney} is in a normal position.",
                "ectopic": f"{kidney} is ectopic.",
            },
            "size": {"normal": f"{kidney} is of normal size."}
            | {
                size: f"{kidney} is {degree('size_severity')}{size}."
                for size in ("small", "atrophic", "enlarged")
            },
            "uptake": {
                "normal": f"Uptake in the {side} kidney is normal.",
                "reduced": f"Uptake in the {side} kidney is {degree('uptake_severity')}reduced"
                f"{extent.get(word('uptake_extent'), '')}.",
                "absent": f"Uptake is absent in the {side} kidney.",
            },
        }[topic]
        if word(topic) in sentences:
            return [sentences[word(topic)]]
    return [NOT_REPORTED[topic].format(side=side)]


def _other_sentences(report: dict, field: str) -> list[str]:
    if field == "impression":
        text = _text(report, "impression")
        return [f"Impression: {text}" if text else "An impression is not reported."]
    if field == "split_function":
        # The schema keeps it null: a number here is not something to repeat.
        return ["Split function is not reported."]
    suboptimal = _get(report, "report_meta", "technical_notes") == "suboptimal"
    comparison = _text(report, "report_meta", "comparison")
    return [
        "The study quality is noted as suboptimal."
        if suboptimal
        else "Technical notes are not reported."
    ] + ([f"Comparison: {comparison}"] if comparison else [])


def template_answer(report: dict, used_fields: list[str]) -> Answer:
    """The answer the report itself gives for these fields."""
    fields = [f for f in used_fields if _cited(f) is not None]
    sentences = [s for f in fields for pair in _cited(f) for s in _sentences(report, *pair)]
    for head in dict.fromkeys(f.split(".")[0] for f in fields):
        if head in OTHER_FIELDS:
            sentences += _other_sentences(report, head)
    if not sentences:
        return {
            "verdict": None,
            "answer": "No answer could be checked against the report.",
            "used_fields": [],
        }
    empty = all(value is None for f in fields for value in _values(report, f))
    return {
        "verdict": "not_reported" if empty else None,
        "answer": " ".join(dict.fromkeys(sentences)),
        "used_fields": fields,
    }


def _supported(report: dict, pairs: list[tuple[str, str]], side: str) -> set[str]:
    """The terms the cited fields of one side allow."""
    values: list[object] = []
    words = set()
    for cited_side, topic in pairs:
        if cited_side != side:
            continue
        values += [_get(report, "kidneys", side, f) for f in TOPICS[topic] if f != "defects"]
        if topic == "defects":
            if _get(report, "kidneys", side, "defects", "present") is True:
                words.add("defect")
            values += list(_leaves(_sites(report, side)))
    return words | {TERM_OF_VALUE[v] for v in values if isinstance(v, str) and v in TERM_OF_VALUE}


def _reported(report: dict, side: str, topic: str) -> bool:
    fields = [_get(report, "kidneys", side, f) for f in TOPICS[topic]]
    return any(value is not None for value in _leaves(fields))


def _clause_flags(report: dict, pairs: list[tuple[str, str]], clause: str) -> Iterator[str]:
    cited = list(dict.fromkeys(side for side, _ in pairs))
    both = bool(re.search(r"\b(both|bilateral|either|neither)", clause))
    named = list(SIDES) if both else [s for s in SIDES if re.search(rf"\b{s}\b", clause)]
    for side in named:
        if side not in cited:
            yield f"the {side} kidney is not in the cited fields"
    sides = [s for s in named if s in cited] or cited
    negated = bool(NEGATION.search(clause))
    allowed = [_supported(report, pairs, side) for side in sides] or [set()]
    any_side = set().union(*allowed)
    # "Both kidneys" must hold for each side that is named.
    every_side = set.intersection(*allowed) if len(named) > 1 else any_side

    claimed = [term for term, pattern in TERMS.items() if re.search(pattern, clause)]
    not_reported = bool(SAYS_NOT_REPORTED.search(clause))
    for term in claimed:
        if term == "other":
            yield f"'{re.search(TERMS[term], clause).group()}' is not in the report's fields"
        elif not negated and term not in every_side:
            yield f"'{term}' is not supported by the cited fields"
        elif negated and term in FINDINGS:
            topic = FINDINGS[term]
            known = [(s, topic) in pairs and _reported(report, s, topic) for s in sides]
            if not_reported:
                if any(known):
                    yield f"the answer says '{term}' is not reported, but it is"
            elif term in any_side:
                yield f"the answer denies '{term}', which the cited fields report"
            elif not all(known) or not known:
                yield f"the answer denies '{term}', which the cited fields do not cover"

    normal = re.search(r"\b(ab)?normal", clause)
    if normal:
        topics = [t for t in ("size", "position", "uptake") if t in clause]
        values = set()
        for side, topic in pairs:
            if side in sides and (not topics or topic in topics):
                key = ("defects", "present") if topic == "defects" else (topic,)
                value = _get(report, "kidneys", side, *key)
                if isinstance(value, str | bool):
                    values.add(value)
        claims_normal = bool(normal.group(1)) == negated  # "normal" or "no abnormality"
        if claims_normal and (values & ABNORMAL or not values & NORMAL):
            yield "'normal' is not supported by the cited fields"
        if not claims_normal and not values & ABNORMAL:
            yield "'abnormal' is not supported by the cited fields"

    if not negated and {"defect", "scar", "pyelonephritis"} & set(claimed):
        # shortcut: sites are matched by side and pole only; two different findings at one pole
        # can cover for each other.
        poles = [p for p in POLES if p in claimed]
        sites = [
            site
            for side, topic in pairs
            if side in sides and topic == "defects"
            for site in _sites(report, side)
            if not poles or site.get("pole") in poles
        ]
        if (
            sites
            and all(s.get("certainty") == "possible" for s in sites)
            and not HEDGE.search(clause)
        ):
            yield "the report only calls this possible, the answer is definite"


def check_answer(report: dict, answer: Answer) -> list[str]:
    """Why the answer cannot be trusted; empty means no check found a problem, not proof.

    shortcut: keywords clause by clause, so "the right one does too" passes unread. Measure
    against the template answers once a model is connected.
    """
    verdict, used_fields = answer.get("verdict"), answer.get("used_fields") or []
    text = str(answer.get("answer", "")).lower()
    flags = [f"unknown field: {f}" for f in used_fields if _cited(f) is None]
    if verdict is not None and verdict not in get_args(Verdict):
        flags.append(f"unknown verdict: {verdict}")

    if verdict == "not_in_schema":
        if used_fields or any(re.search(p, text) for p in TERMS.values()) or re.search(r"\d", text):
            flags.append("an answer outside the report must not state findings")
        return flags
    fields = [f for f in used_fields if _cited(f) is not None]
    if not fields:
        return flags + ["no report field is cited"]

    pairs = [pair for f in fields for pair in _cited(f)]
    values = [value for f in fields for value in _values(report, f)]
    empty = all(value is None for value in values)
    if empty and not SAYS_NOT_REPORTED.search(text):
        flags.append("the cited fields are not reported, but the answer states a finding")
    if (verdict == "not_reported" and not empty) or (
        verdict in ("yes", "no", "possible") and empty
    ):
        flags.append("the verdict does not match whether the fields are reported")
    if verdict in ("yes", "no") and {topic for _, topic in pairs} == {"defects"}:
        certainty = [s.get("certainty") for side, _ in pairs for s in _sites(report, side)]
        if certainty and all(c == "possible" for c in certainty):
            flags.append("the report only calls this possible, so the verdict must be 'possible'")

    # Text quoted from the report is supported as it stands.
    quotes = {"impression": ("impression",), "report_meta": ("report_meta", "comparison")}
    for field in fields:
        quote = _text(report, *quotes.get(field.split(".")[0], ("",)))
        if quote:
            text = text.replace(quote.lower(), " ")
    for number in re.findall(r"\d+(?:\.\d+)?", text):
        if number not in re.findall(r"\d+(?:\.\d+)?", json.dumps(values)):
            flags.append(f"the number {number} is not in the cited fields")

    # Phrases that state a finding with a negation word are read as the finding itself.
    text = re.sub(r"\b(no|absence of) (tracer |radiotracer )?uptake", "absent uptake", text)
    text = re.sub(r"\bnot (be )?visuali[sz]ed", "unvisualized", text)
    breaks = r"[.;!?]+|\bbut\b|\bwhile\b|\bwhereas\b|\bhowever\b|\band (?=the (?:left|right)\b)"
    for clause in re.split(breaks, text):
        flags += _clause_flags(report, pairs, clause)
    return list(dict.fromkeys(flags))
