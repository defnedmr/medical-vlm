"""Search over made-up vectors; no encoder and no images."""

import numpy as np
import pytest

from src.agent.graph import build_graph
from src.agent.mocks import SAMPLE_REPORT, MockModel
from src.agent.run import file_hash
from src.retrieval.search import VectorRetriever
from src.validation.report_checks import check_report


def case(case_id, vector, patient=None, split="train", image_hashes=()):
    return {
        "case_id": case_id,
        "patient_id": patient or f"patient-of-{case_id}",
        "split": split,
        "image_hashes": list(image_hashes),
        "vector": vector,
        "report": SAMPLE_REPORT,
    }


@pytest.fixture
def images(tmp_path):
    path = tmp_path / "query.png"
    path.write_bytes(b"synthetic query")
    return [{"path": str(path), "view": "POST", "side": None}]


def search(cases, images, query=(1, 0), top_k=5):
    return VectorRetriever(lambda _: np.array(query), cases, top_k).retrieve("exam", images)


def ids(found):
    return [item["case_id"] for item in found]


def test_closest_cases_come_first_by_direction_not_length(images):
    cases = [case("far", [0, 1]), case("near", [9, 1]), case("same", [0.1, 0])]
    found = search(cases, images, top_k=2)
    assert ids(found) == ["same", "near"]
    assert found[0]["score"] == pytest.approx(1)


def test_only_train_cases_are_searched(images):
    cases = [
        case("train", [0, 1]),
        case("validation", [1, 0], split="validation"),
        case("test", [1, 0], split="test"),
    ]
    assert ids(search(cases, images)) == ["train"]


def test_a_patient_in_two_splits_is_refused(images):
    cases = [case("a", [1, 0], "p"), case("b", [1, 0], "p", split="test")]
    with pytest.raises(ValueError, match="1 patient"):
        search(cases, images)


def test_the_query_patient_is_left_out_with_all_their_exams(images):
    own = file_hash(images[0]["path"])
    cases = [
        case("this exam", [1, 0], "p", image_hashes=["another view", own]),
        case("follow-up", [1, 0], "p"),
        case("someone else", [0, 1]),
    ]
    assert ids(search(cases, images)) == ["someone else"]


def test_a_result_carries_no_patient_data(images):
    assert set(search([case("a", [1, 0])], images)[0]) == {"case_id", "score", "report"}


@pytest.mark.parametrize("vector", [[0, 0], [np.nan, 1], [[1, 0]]])
def test_an_unusable_embedding_is_refused(images, vector):
    with pytest.raises(ValueError, match="embedding"):
        search([case("a", [1, 0])], images, query=vector)
    with pytest.raises(ValueError, match="embedding"):
        search([case("a", vector)], images)


def test_nothing_to_search_finds_nothing(images):
    assert search([case("a", [1, 0], split="validation")], images) == []


def test_the_workflow_runs_it_with_k_from_the_config(images):
    cases = [case(str(n), [1, n]) for n in range(8)]
    retriever = VectorRetriever(lambda _: np.array([1.0, 0]), cases)
    graph = build_graph(MockModel(), retriever, check_report)
    result = graph.invoke({"task": "similar", "exam_id": "x", "images": images})
    assert ids(result["similar_cases"]) == ["0", "1", "2", "3", "4"]
    assert result["trace"] == ["retrieve: 5 case(s)"]
