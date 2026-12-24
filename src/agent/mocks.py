"""Stand-ins until LingShu and the FAISS index exist."""

import json

from src.agent.answers import template_answer
from src.agent.state import Answer, Image


def _kidney(**findings) -> dict:
    normal = {
        "status": "visualized",
        "position": "normal",
        "size": "normal",
        "size_severity": None,
        "uptake": "normal",
        "uptake_severity": None,
        "uptake_extent": None,
        "defects": {"present": False, "sites": []},
    }
    return normal | findings


# Invented values that follow src/data/schemas/dmsa_report.schema.json.
SAMPLE_REPORT = {
    "kidneys": {
        "left": _kidney(
            uptake="reduced",
            uptake_severity="mild",
            uptake_extent="focal",
            defects={
                "present": True,
                "sites": [{"pole": "upper", "interpretation": "scar", "certainty": "definite"}],
            },
        ),
        "right": _kidney(),
    },
    "impression": "Mock impression: cortical scar in the upper pole of the left kidney.",
}


def _asked_fields(question: str) -> list[str]:
    """A crude keyword pick so the demo answers about what was asked; LingShu replaces it."""
    text = question.lower()
    if "impression" in text:
        return ["impression"]
    keywords = {
        "defects": ("scar", "defect"),
        "size": ("size", "small", "atroph", "enlarg"),
        "uptake": ("uptake",),
        "position": ("position", "ectopic"),
    }
    sides = [side for side in ("left", "right") if side in text] or ["left", "right"]
    return [
        f"kidneys.{side}.{topic}"
        for topic, words in keywords.items()
        if any(word in text for word in words)
        for side in sides
    ]


class MockModel:
    """Returns the given raw outputs in order, then keeps repeating the last one."""

    def __init__(self, *outputs: str):
        self.outputs = outputs or (json.dumps(SAMPLE_REPORT),)
        self.errors_seen: list[list[str]] = []  # one entry per generate call

    def generate(self, images: list[Image], errors: list[str]) -> str:
        self.errors_seen.append(errors)
        return self.outputs[min(len(self.errors_seen), len(self.outputs)) - 1]

    def answer(self, report: dict, question: str, flags: list[str]) -> Answer:
        fields = _asked_fields(question)
        if not fields:
            return {
                "verdict": "not_in_schema",
                "answer": "Not available in the report.",
                "used_fields": [],
            }
        return template_answer(report, fields)


class MockRetriever:
    def retrieve(self, exam_id: str, images: list[Image]) -> list[dict]:
        return [{"case_id": "mock-1", "score": 0.9, "report": SAMPLE_REPORT}]
