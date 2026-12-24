"""Metrics on made-up cases and vectors."""

from itertools import permutations

import numpy as np
import pytest

from src.evaluation.retrieval_metrics import (
    evaluate,
    random_precision,
    random_reciprocal_rank,
    reciprocal_rank,
)


def kidney(defect=False, uptake="normal"):
    return {"uptake": uptake, "defects": {"present": defect}}


SCAR = kidney(True, "reduced")
UNKNOWN = kidney(None, None)


def case(case_id, vector, left=None, right=None, split="train"):
    return {
        "case_id": case_id,
        "patient_id": f"patient-of-{case_id}",
        "split": split,
        "image_hashes": [],
        "vector": vector,
        "report": {"kidneys": {"left": left or kidney(), "right": right or kidney()}},
    }


def test_scores_of_a_ranking_worked_out_by_hand():
    cases = [
        case("normal", [1, 0]),
        case("same", [1, 0.5], left=SCAR),
        case("scar on both sides", [1, 1], left=SCAR, right=SCAR),
        case("unrelated", [0, 1]),
        case("query", [1, 0], left=SCAR, split="validation"),
    ]
    result = evaluate(cases, top_k=2)
    assert (result["k"], result["queries"], result["skipped"]) == (2, 1, 0)
    assert result["same_findings"] == pytest.approx(
        {"precision": 0.5, "mrr": 0.5, "random_precision": 0.25, "random_mrr": 25 / 48}
    )
    assert result["shared_finding"] == pytest.approx(
        {"precision": 0.5, "mrr": 0.5, "random_precision": 0.5, "random_mrr": 13 / 18}
    )


def test_what_a_report_does_not_say_is_not_taken_as_normal():
    cases = [
        case("says nothing", [1, 0], left=UNKNOWN, right=UNKNOWN),
        case("normal query", [1, 0], split="test"),
        case("empty query", [1, 0], left=UNKNOWN, right=UNKNOWN, split="test"),
    ]
    result = evaluate(cases, split="test")
    assert (result["queries"], result["skipped"]) == (1, 1)
    assert result["same_findings"]["mrr"] == result["shared_finding"]["mrr"] == 0


@pytest.mark.parametrize("total", range(1, 7))
def test_the_random_baseline_is_the_mean_over_every_order(total):
    for relevant in range(total + 1):
        orders = list(permutations([True] * relevant + [False] * (total - relevant)))
        assert random_reciprocal_rank(relevant, total) == pytest.approx(
            np.mean([reciprocal_rank(order) for order in orders])
        )
        assert random_precision(relevant, total, 3) == pytest.approx(
            np.mean([sum(order[:3]) / 3 for order in orders])
        )


def test_random_vectors_score_like_the_random_baseline():
    rng = np.random.default_rng(0)

    def made_up(count, split):
        return [
            case(f"{split}-{n}", rng.normal(size=16), SCAR if rng.random() < 0.3 else None,
                 split=split)
            for n in range(count)
        ]  # fmt: skip

    result = evaluate(made_up(200, "train") + made_up(500, "validation"))
    for name in ("same_findings", "shared_finding"):
        scores = result[name]
        assert scores["precision"] == pytest.approx(scores["random_precision"], abs=0.03)
        assert scores["mrr"] == pytest.approx(scores["random_mrr"], abs=0.04)


@pytest.mark.parametrize("split", ["train", "val"])
def test_a_split_that_cannot_be_evaluated_is_refused(split):
    with pytest.raises(ValueError):
        evaluate([case("a", [1, 0]), case("b", [1, 0], split="validation")], split=split)
