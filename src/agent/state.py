"""Contract between the graph, the model, retrieval and the UI."""

from collections.abc import Callable
from operator import add
from typing import Annotated, Literal, Protocol, TypedDict

Task = Literal["report", "similar", "full"]
Status = Literal["ok", "unvalidated", "failed"]
Verdict = Literal["yes", "no", "possible", "not_reported", "not_in_schema"]

# Returns error messages; empty means the report is valid.
Validator = Callable[[dict], list[str]]


class Image(TypedDict):
    path: str
    view: Literal["ANT", "POST", "pinhole"]
    side: Literal["left", "right"] | None  # None: both kidneys visible


class Answer(TypedDict):
    verdict: Verdict | None  # None: not a yes/no question
    answer: str
    used_fields: list[str]


class State(TypedDict, total=False):
    task: Task
    exam_id: str
    images: list[Image]
    question: str
    raw_report: str
    report: dict | None
    report_errors: list[str]
    attempts: int
    status: Status | None  # None: another generate attempt is due
    similar_cases: list[dict]
    answer: Answer
    answer_flags: list[str]  # why the model's answer was replaced
    trace: Annotated[list[str], add]


class Model(Protocol):
    def generate(self, images: list[Image], errors: list[str]) -> str:
        """Raw model text, possibly cut off. `errors` come from the previous attempt."""

    def answer(self, report: dict, question: str, flags: list[str]) -> Answer:
        """`flags` say why the previous attempt was rejected."""


class Retriever(Protocol):
    def retrieve(self, exam_id: str, images: list[Image]) -> list[dict]:
        """{case_id, score, report} from training-split cases, never the query patient."""
