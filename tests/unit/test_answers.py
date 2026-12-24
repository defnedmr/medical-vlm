import copy

import pytest

from src.agent.answers import TOPICS, check_answer, template_answer
from src.agent.graph import build_graph
from src.agent.mocks import SAMPLE_REPORT, MockModel, MockRetriever
from src.validation.report_checks import check_report

FIELDS = [f"kidneys.{side}.{topic}" for side in ("left", "right") for topic in TOPICS]
FIELDS += ["kidneys", "kidneys.left", "impression", "report_meta", "split_function"]


def changed(side="left", **fields):
    report = copy.deepcopy(SAMPLE_REPORT)
    report["kidneys"][side].update(fields)
    return report


def site(pole="upper", interpretation="scar", certainty="definite"):
    return {"pole": pole, "interpretation": interpretation, "certainty": certainty}


def defects(*sites, present=True):
    return {"present": present, "sites": list(sites)}


POSSIBLE = changed(defects=defects(site(certainty="possible")))
REPORTS = [
    SAMPLE_REPORT,
    POSSIBLE,
    changed(defects=defects(site(), site("lower", "indeterminate", "possible"), site(None, None))),
    changed(size="atrophic", size_severity="severe", position="ectopic"),
    changed(uptake="absent", uptake_severity=None, uptake_extent=None),
    changed(status="not_visualized"),
    changed(defects=defects()),  # unvalidated: present without sites
    changed(defects=defects(site(), present=False)),  # unvalidated: sites without present
    {"kidneys": {"right": dict.fromkeys(SAMPLE_REPORT["kidneys"]["right"])}},
    SAMPLE_REPORT | {"report_meta": {"technical_notes": "suboptimal", "comparison": "Since 2 y."}},
    SAMPLE_REPORT | {"impression": "No scar on the right. Function 45%.", "split_function": 45},
    {},
    {"kidneys": []},
    {"kidneys": {"left": {"size": ["x"], "uptake": 3, "defects": {"sites": [1, {"pole": {}}]}}}},
]


@pytest.mark.parametrize("report", REPORTS)
def test_template_passes_its_own_checks(report):
    for fields in [[f] for f in FIELDS] + [FIELDS]:
        answer = template_answer(report, fields)
        assert check_answer(report, answer) == [], answer["answer"]


def test_template_sentence_of_the_plan():
    answer = template_answer(SAMPLE_REPORT, ["kidneys.left.defects"])
    assert answer["answer"] == (
        "A definite cortical defect consistent with scarring is seen "
        "in the upper pole of the left kidney."
    )


@pytest.mark.parametrize(
    "report, fields, verdict, text",
    [
        (SAMPLE_REPORT, ["kidneys.left.defects"], "yes", "Yes, there is a scar in the upper pole."),
        (SAMPLE_REPORT, ["kidneys.right.defects"], "no", "No scar is seen in the right kidney."),
        (SAMPLE_REPORT, ["kidneys.right"], None, "The right kidney shows no abnormality."),
        (SAMPLE_REPORT, ["kidneys.right"], None, "The right kidney is normal."),
        (SAMPLE_REPORT, ["kidneys.left.defects", "kidneys.right.defects"], None,
         "The left kidney has a scar and the right kidney is normal."),
        (POSSIBLE, ["kidneys.left.defects"], "possible", "A scar is possible in the left kidney."),
        (changed(uptake="absent", uptake_severity=None, uptake_extent=None),
         ["kidneys.left.uptake"], "yes", "There is no uptake in the left kidney."),
    ],
)  # fmt: skip
def test_good_answers_pass(report, fields, verdict, text):
    assert check_answer(report, {"verdict": verdict, "answer": text, "used_fields": fields}) == []


LEFT = ["kidneys.left.defects"]
BOTH = ["kidneys.left.defects", "kidneys.right.defects"]


@pytest.mark.parametrize(
    "report, fields, verdict, text, flag",
    [
        (SAMPLE_REPORT, BOTH, None, "A scar is seen in the right kidney.", "'scar' is not"),
        (SAMPLE_REPORT, BOTH, None, "Both kidneys have a scar.", "'scar' is not"),
        (SAMPLE_REPORT, LEFT, None, "A scar is seen in the right kidney.", "right kidney is not"),
        (SAMPLE_REPORT, LEFT, "no", "No scar is seen in the left kidney.", "denies 'scar'"),
        (SAMPLE_REPORT, LEFT, None, "A scar is seen in the lower pole.", "'lower' is not"),
        (SAMPLE_REPORT, LEFT, None, "The left kidney is normal.", "'normal' is not"),
        (SAMPLE_REPORT, ["kidneys.right"], None, "The right kidney is abnormal.", "'abnormal'"),
        (SAMPLE_REPORT, LEFT, None, "A scar is unlikely in the left kidney.", "denies 'scar'"),
        (SAMPLE_REPORT, ["kidneys.left.size"], None, "Normal size, with no scar.", "do not cover"),
        (SAMPLE_REPORT, LEFT, None, "Defects are not reported.", "is not reported, but it is"),
        (SAMPLE_REPORT, LEFT, None, "A scar and hydronephrosis are seen.", "'hydronephro'"),
        (SAMPLE_REPORT, ["split_function"], None, "Forty five percent, not reported.", "'percent'"),
        (SAMPLE_REPORT, LEFT, "no", "There is no cyst.", "'cyst'"),
        (SAMPLE_REPORT, ["split_function"], None, "Split function is 45%.", "number 45"),
        (SAMPLE_REPORT, ["kidneys.left.age"], None, "Unknown.", "unknown field"),
        (SAMPLE_REPORT, [], None, "A scar is seen.", "no report field"),
        (SAMPLE_REPORT, LEFT, "maybe", "A scar is seen.", "unknown verdict"),
        (SAMPLE_REPORT, LEFT, "not_reported", "A scar is seen.", "verdict does not match"),
        (SAMPLE_REPORT, [], "not_in_schema", "The patient has a scar.", "outside the report"),
        (changed(size=None), ["kidneys.left.size"], None, "Its size is fine.", "not reported"),
        (POSSIBLE, LEFT, None, "A scar is seen in the upper pole.", "only calls this possible"),
        (POSSIBLE, LEFT, "yes", "A scar is possible.", "verdict must be 'possible'"),
    ],
)
def test_bad_answers_are_flagged(report, fields, verdict, text, flag):
    flags = check_answer(report, {"verdict": verdict, "answer": text, "used_fields": fields})
    assert any(flag in f for f in flags), flags


class Scripted(MockModel):
    """Gives the listed answer texts about the left kidney's defects, one per call."""

    def __init__(self, *texts):
        super().__init__()
        self.texts = texts
        self.flags_seen: list[list[str]] = []

    def answer(self, report, question, flags):
        self.flags_seen.append(flags)
        text = self.texts[len(self.flags_seen) - 1]
        return {"verdict": None, "answer": text, "used_fields": LEFT}


def ask(model, question="Is there a scar in the left kidney?"):
    graph = build_graph(model, MockRetriever(), check_report)
    images = [{"path": "none.png", "view": "POST", "side": None}]
    return graph.invoke({"task": "full", "exam_id": "x", "images": images, "question": question})


GOOD = "A scar is seen in the upper pole of the left kidney."
BAD = "No scar is seen."


def test_rejected_answer_is_retried_with_the_reasons():
    model = Scripted(BAD, GOOD)
    result = ask(model)
    assert model.flags_seen[0] == [] and "denies 'scar'" in model.flags_seen[1][0]
    assert result["answer"]["answer"] == GOOD
    assert result["answer_flags"] == []
    assert result["trace"][-1] == "answer: passed on retry"


def test_answer_rejected_twice_is_replaced_by_the_template():
    result = ask(Scripted(BAD, BAD))
    assert result["answer"] == template_answer(SAMPLE_REPORT, LEFT)
    assert result["answer_flags"]
    assert result["trace"][-1].endswith("template used")


@pytest.mark.parametrize(
    "question, fields",
    [
        ("Is there a scar in the right kidney?", ["kidneys.right.defects"]),
        ("What size are the kidneys?", ["kidneys.left.size", "kidneys.right.size"]),
        ("How old is the patient?", []),
    ],
)
def test_mock_answers_about_what_was_asked(question, fields):
    result = ask(MockModel(), question)
    assert result["answer"]["used_fields"] == fields
    assert result["answer_flags"] == []
