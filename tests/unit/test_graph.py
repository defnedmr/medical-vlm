import json

import pytest

from src.agent.graph import CONFIG, build_graph, parse_report
from src.agent.mocks import SAMPLE_REPORT, MockModel, MockRetriever
from src.validation.report_checks import check_report

VALID = json.dumps(SAMPLE_REPORT)
INCONSISTENT = "{}"
TRUNCATED = VALID[:-10]
EXAM = {"exam_id": "mock-exam", "images": [{"path": "none.png", "view": "POST", "side": None}]}


def run(task, *outputs, question=None, max_retries=2):
    model = MockModel(*outputs)
    graph = build_graph(model, MockRetriever(), check_report, max_retries)
    state = {"task": task, **EXAM}
    if question is not None:
        state["question"] = question
    return graph.invoke(state), model


@pytest.mark.parametrize(
    "outputs, status, attempts",
    [
        ((VALID,), "ok", 1),
        ((INCONSISTENT, VALID), "ok", 2),
        ((TRUNCATED, VALID), "ok", 2),
        ((INCONSISTENT,), "unvalidated", 3),
        ((TRUNCATED,), "failed", 3),
    ],
)
def test_report(outputs, status, attempts):
    result, _ = run("report", *outputs)
    assert (result["status"], result["attempts"]) == (status, attempts)
    assert (result["report"] is None) == (status == "failed")
    assert "similar_cases" not in result


def test_retry_gets_previous_errors():
    _, model = run("report", INCONSISTENT, VALID)
    assert model.errors_seen == [[], ["missing field: kidneys"]]


def test_retry_limit_comes_from_config_by_default():
    result, _ = run("report", INCONSISTENT, max_retries=None)
    assert result["attempts"] == 1 + json.loads(CONFIG.read_text())["max_retries"]


def test_similar_does_not_generate():
    result, model = run("similar", question="Is there a scar?")
    assert model.errors_seen == []
    assert result["similar_cases"]
    assert "answer" not in result


@pytest.mark.parametrize(
    "output, question, answered",
    [
        (VALID, "Is there a scar?", True),
        (VALID, None, False),
        (VALID, "   ", False),
        (INCONSISTENT, "Is there a scar?", True),
        (TRUNCATED, "Is there a scar?", False),
    ],
)
def test_full_assessment(output, question, answered):
    result, _ = run("full", output, question=question)
    assert result["similar_cases"]
    assert ("answer" in result) == answered


@pytest.mark.parametrize("bad", [{"task": "reprot"}, {"images": []}])
def test_rejects_bad_input(bad):
    graph = build_graph(MockModel(), MockRetriever(), check_report)
    with pytest.raises(ValueError):
        graph.invoke({"task": "report", **EXAM, **bad})


@pytest.mark.parametrize(
    "raw, parsed",
    [('```json\n{"a": 1}\n```', {"a": 1}), ("[1]", None), ('{"a": ', None)],
)
def test_parse_report(raw, parsed):
    assert parse_report(raw) == parsed
