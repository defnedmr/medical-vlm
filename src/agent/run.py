"""Runs the workflow for one exam, generating its report only once."""

import hashlib
from pathlib import Path

from src.agent.state import Image, State, Task

# What a later run of the same exam needs in order to skip generation.
REPORT_KEYS = ("report", "report_errors", "status")


def file_hash(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def exam_key(images: list[Image]) -> str:
    """Identifies an exam by image content, so a report is never reused for other images."""
    parts = sorted(
        f"{image['view']}/{image['side']}/{file_hash(image['path'])}" for image in images
    )
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


def run_exam(graph, cache: dict, task: Task, images: list[Image], question: str = "") -> State:
    """`cache` maps exam key to report fields. Failed generations are not cached, so they retry."""
    key = exam_key(images)
    state = {"task": task, "exam_id": key, "images": images, "question": question}
    if task != "similar" and key in cache:
        state |= cache[key]
        state["trace"] = ["report: reused from cache"]

    result = graph.invoke(state)
    if result.get("status") in ("ok", "unvalidated"):
        cache[key] = {name: result[name] for name in REPORT_KEYS}
    return result
