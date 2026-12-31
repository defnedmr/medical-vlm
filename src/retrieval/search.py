"""Similar-case search over exam embeddings (agent_plani.md §5).

Exact cosine search with numpy: the ranking FAISS IndexFlatIP gives on normalized vectors, which is
enough for a few thousand cases. The encoder is passed in; none is connected yet.
"""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Literal, TypedDict

import numpy as np

from src.agent.run import file_hash
from src.agent.state import Image

CONFIG = Path(__file__).parents[2] / "configs" / "retrieval.json"

# One vector per exam. The same function must embed the indexed cases and the query.
Encoder = Callable[[list[Image]], np.ndarray]


class Case(TypedDict):
    case_id: str
    patient_id: str
    split: Literal["train", "validation", "test"]
    image_hashes: list[str]  # file_hash of each image of the exam
    vector: np.ndarray
    report: dict


def _unit(vector: np.ndarray) -> np.ndarray:
    vector = np.asarray(vector, dtype=np.float32)
    norm = np.linalg.norm(vector)
    if vector.ndim != 1 or not np.isfinite(norm) or norm == 0:
        raise ValueError("an embedding must be one finite, non-zero vector")
    return vector / norm


class VectorRetriever:
    """Top-k training cases by cosine similarity, never the query patient's own.

    Give it the cases of every split: it indexes train only, and refuses a split that shares a
    patient with train.
    """

    def __init__(self, encode: Encoder | None, cases: list[Case], top_k: int | None = None):
        train = [case for case in cases if case["split"] == "train"]
        held_out = {case["patient_id"] for case in cases if case["split"] != "train"}
        leaked = held_out & {case["patient_id"] for case in train}
        if leaked:  # no identifiers in the message: it may be logged
            raise ValueError(f"{len(leaked)} patient(s) are in train and in another split")
        self.encode, self.cases = encode, train
        self.vectors = np.array([_unit(case["vector"]) for case in train])
        self.top_k = json.loads(CONFIG.read_text())["top_k"] if top_k is None else top_k

    def rank(self, vector: np.ndarray, exclude: set[str] = frozenset()) -> list[tuple[Case, float]]:
        """Every indexed case with its similarity, closest first, without the excluded patients."""
        scores = self.vectors @ _unit(vector)
        return [
            (self.cases[i], float(scores[i]))
            for i in np.argsort(-scores, kind="stable")
            if self.cases[i]["patient_id"] not in exclude
        ]

    def retrieve(self, exam_id: str, images: list[Image]) -> list[dict]:
        if not self.cases:
            return []
        # shortcut: the patient is recognised only by an identical image file, not from a
        # follow-up exam or a re-export; pass a patient id from the interface once it has one.
        query = {file_hash(image["path"]) for image in images}
        own = {case["patient_id"] for case in self.cases if query & set(case["image_hashes"])}
        return [
            {"case_id": case["case_id"], "score": score, "report": case["report"]}
            for case, score in self.rank(self.encode(images), own)[: self.top_k]
        ]
