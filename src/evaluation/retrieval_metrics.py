"""Precision@k and MRR of similar-case search, next to what a random order would score.

Relevance follows the suggestion in agent_plani.md §5, not yet confirmed by a physician: the same
kidney shows the same defects.present and uptake. The reports of queries and indexed cases must be
reference reports, not generated ones.
"""

import numpy as np

from src.retrieval.search import Case, VectorRetriever

NORMAL = (False, "normal")


def findings(report: dict) -> dict[tuple[str, str], object]:
    """What the report states about each kidney; what it does not mention is left out."""
    stated = {}
    for side, kidney in (report.get("kidneys") or {}).items():
        defects = (kidney.get("defects") or {}).get("present")
        for field, value in (("defects", defects), ("uptake", kidney.get("uptake"))):
            if value is not None:
                stated[side, field] = value
    return stated


def same_findings(query: dict, case: dict) -> bool:
    """The case states every finding of the query the same way."""
    return all(case.get(key) == value for key, value in query.items())


def shared_finding(query: dict, case: dict) -> bool:
    """At least one abnormal finding in common; a normal query needs a normal case."""
    abnormal = [key for key, value in query.items() if value not in NORMAL]
    if not abnormal:
        return same_findings(query, case)
    return any(case.get(key) == query[key] for key in abnormal)


RELEVANCE = {"same_findings": same_findings, "shared_finding": shared_finding}


def reciprocal_rank(hits: list[bool]) -> float:
    return next((1 / rank for rank, hit in enumerate(hits, 1) if hit), 0.0)


def random_precision(relevant: int, total: int, k: int) -> float:
    """Expected precision@k over every order of `total` cases, `relevant` of them relevant."""
    return min(k, total) * relevant / total / k


def random_reciprocal_rank(relevant: int, total: int) -> float:
    """Expected reciprocal rank over every such order."""
    if not relevant:
        return 0.0
    expected, none_yet = 0.0, 1.0
    for rank in range(1, total - relevant + 2):
        here = relevant / (total - rank + 1)  # given that no earlier one was relevant
        expected += none_yet * here / rank
        none_yet *= 1 - here
    return expected


def evaluate(cases: list[Case], split: str = "validation", top_k: int | None = None) -> dict:
    """Mean scores of the `split` cases searched against train, per definition of relevance.

    Takes the cases of every split. Queries whose report states no finding are skipped.
    """
    if split == "train":
        raise ValueError("train cases are in the index: they would find themselves")
    retriever = VectorRetriever(None, cases, top_k)  # queries bring their vectors: no encoder
    k = retriever.top_k
    queries = [case for case in cases if case["split"] == split]
    asked = [(case, findings(case["report"])) for case in queries]
    asked = [(case, wanted) for case, wanted in asked if wanted]
    if not asked or not retriever.cases:
        raise ValueError("nothing to evaluate: no train case, or no query with findings")
    rankings = [
        (wanted, [findings(found["report"]) for found, _ in retriever.rank(case["vector"])])
        for case, wanted in asked
    ]

    results = {"k": k, "queries": len(asked), "skipped": len(queries) - len(asked)}
    for name, relevant in RELEVANCE.items():
        rows = []
        for wanted, ranking in rankings:
            hits = [relevant(wanted, found) for found in ranking]
            rows.append(
                (
                    sum(hits[:k]) / k,
                    reciprocal_rank(hits),
                    random_precision(sum(hits), len(hits), k),
                    random_reciprocal_rank(sum(hits), len(hits)),
                )
            )
        metrics = ("precision", "mrr", "random_precision", "random_mrr")
        results[name] = dict(zip(metrics, np.mean(rows, axis=0).tolist(), strict=True))
    return results
