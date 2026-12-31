import pytest

from src.agent.graph import build_graph
from src.agent.mocks import MockModel, MockRetriever
from src.agent.run import run_exam
from src.validation.report_checks import check_report


def setup(tmp_path, *outputs):
    model = MockModel(*outputs)
    graph = build_graph(model, MockRetriever(), check_report, max_retries=2)

    def image(content, view="POST"):
        path = tmp_path / f"{view}-{content}.png"
        path.write_text(content)
        return [{"path": str(path), "view": view, "side": None}]

    return graph, model, image


def test_report_is_generated_once_per_exam(tmp_path):
    graph, model, image = setup(tmp_path)
    cache = {}
    first = run_exam(graph, cache, "report", image("a"))
    second = run_exam(graph, cache, "full", image("a"), "Is there a scar?")

    assert len(model.errors_seen) == 1
    assert second["report"] == first["report"]
    assert second["answer"] and second["similar_cases"]
    assert second["trace"] == ["report: reused from cache", "retrieve: 1 case(s)", "answer"]


def test_cached_report_alone_runs_no_step(tmp_path):
    graph, model, image = setup(tmp_path)
    cache = {}
    run_exam(graph, cache, "report", image("a"))
    again = run_exam(graph, cache, "report", image("a"))

    assert len(model.errors_seen) == 1
    assert again["status"] == "ok"
    assert again["trace"] == ["report: reused from cache"]


@pytest.mark.parametrize("content, view", [("b", "POST"), ("a", "ANT")])
def test_other_images_or_view_get_their_own_report(tmp_path, content, view):
    graph, model, image = setup(tmp_path)
    cache = {}
    run_exam(graph, cache, "report", image("a"))
    run_exam(graph, cache, "report", image(content, view))

    assert len(model.errors_seen) == 2


def test_unvalidated_report_stays_unvalidated_when_reused(tmp_path):
    graph, model, image = setup(tmp_path, "{}")
    cache = {}
    run_exam(graph, cache, "report", image("a"))
    again = run_exam(graph, cache, "report", image("a"))

    assert len(model.errors_seen) == 3
    assert again["status"] == "unvalidated"
    assert again["report_errors"] == ["missing field: kidneys"]


def test_failed_generation_is_tried_again(tmp_path):
    graph, model, image = setup(tmp_path, "{")
    cache = {}
    run_exam(graph, cache, "report", image("a"))
    run_exam(graph, cache, "report", image("a"))

    assert len(model.errors_seen) == 6
    assert cache == {}
