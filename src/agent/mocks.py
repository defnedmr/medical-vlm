"""Stand-ins until LingShu, the report schema and the FAISS index exist."""

import json

from src.agent.state import Answer, Image

# Placeholder shape taken from agent_plani.md §4.5; not checked against the real schema.
SAMPLE_REPORT = {
    "kidneys": {
        "left": {
            "defects": {
                "present": True,
                "sites": [{"pole": "upper", "interpretation": "scar", "certainty": "definite"}],
            }
        }
    }
}


class MockModel:
    """Returns the given raw outputs in order, then keeps repeating the last one."""

    def __init__(self, *outputs: str):
        self.outputs = outputs or (json.dumps(SAMPLE_REPORT),)
        self.errors_seen: list[list[str]] = []  # one entry per generate call

    def generate(self, images: list[Image], errors: list[str]) -> str:
        self.errors_seen.append(errors)
        return self.outputs[min(len(self.errors_seen), len(self.outputs)) - 1]

    def answer(self, report: dict, question: str) -> Answer:
        return {
            "verdict": None,
            "answer": "Mock answer: no model is connected.",
            "used_fields": ["kidneys.left.defects"],
        }


class MockRetriever:
    def retrieve(self, exam_id: str, images: list[Image]) -> list[dict]:
        return [{"case_id": "mock-1", "score": 0.9, "report": SAMPLE_REPORT}]


def mock_check_report(report: dict) -> list[str]:
    """Stand-in for check_report in src/validation/report_checks.py."""
    return [] if "kidneys" in report else ["missing field: kidneys"]
