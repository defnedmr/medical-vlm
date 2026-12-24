"""Fixed-edge workflow: generate -> validate (retry) -> retrieve -> answer."""

import json
from pathlib import Path
from typing import get_args

from langgraph.graph import END, START, StateGraph

from src.agent.answers import check_answer, template_answer
from src.agent.state import Model, Retriever, State, Task, Validator

CONFIG = Path(__file__).parents[2] / "configs" / "agent.json"


def parse_report(raw: str) -> dict | None:
    """None if the text is not one complete JSON object, e.g. cut off by max_new_tokens."""
    text = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
    try:
        report = json.loads(text)
    except json.JSONDecodeError:
        return None
    return report if isinstance(report, dict) else None


def route_task(state: State) -> str:
    if state.get("task") not in get_args(Task):
        raise ValueError(f"unknown task: {state.get('task')!r}")
    if not state.get("images"):
        raise ValueError("no images")
    if state["task"] == "similar":
        return "retrieve"
    if state.get("status"):  # report passed in from an earlier run
        return END if state["task"] == "report" else "retrieve"
    return "generate"


def after_validate(state: State) -> str:
    if state["status"] is None:
        return "generate"
    return END if state["task"] == "report" else "retrieve"


def after_retrieve(state: State) -> str:
    ask = (
        state["task"] == "full"
        and (state.get("question") or "").strip()
        and state["status"] != "failed"
    )
    return "answer_question" if ask else END


def build_graph(
    model: Model,
    retriever: Retriever,
    check_report: Validator,
    max_retries: int | None = None,
):
    """Invoke with task, exam_id, images and optionally question.

    Passing report, report_errors and status from an earlier run of the same exam skips generation.
    Nothing else from an earlier result may be passed back.
    """
    config = json.loads(CONFIG.read_text())
    if max_retries is None:
        max_retries = config["max_retries"]

    # Trace entries are shown in the UI and may be logged: no report content in them.
    def generate(state: State) -> dict:
        attempts = state.get("attempts", 0) + 1
        raw = model.generate(state["images"], state.get("report_errors", []))
        return {"raw_report": raw, "attempts": attempts, "trace": [f"generate: attempt {attempts}"]}

    def validate(state: State) -> dict:
        report = parse_report(state["raw_report"])
        if report is None:
            errors = ["output is not a complete JSON object"]
        else:
            errors = check_report(report)

        if not errors:
            status = "ok"
        elif state["attempts"] <= max_retries:
            status = None
        else:
            status = "failed" if report is None else "unvalidated"

        return {
            "report": report,
            "report_errors": errors,
            "status": status,
            "trace": [f"validate: {len(errors)} error(s), {status or 'retry'}"],
        }

    def retrieve(state: State) -> dict:
        cases = retriever.retrieve(state["exam_id"], state["images"])
        return {"similar_cases": cases, "trace": [f"retrieve: {len(cases)} case(s)"]}

    # Not named "answer": LangGraph rejects a node that shares a name with a state key.
    def answer_question(state: State) -> dict:
        report, flags = state["report"], []
        for attempt in range(config["max_answer_retries"] + 1):
            answer = model.answer(report, state["question"], flags)
            flags = check_answer(report, answer)
            if not flags:
                note = "answer: passed on retry" if attempt else "answer"
                return {"answer": answer, "answer_flags": [], "trace": [note]}
        return {
            "answer": template_answer(report, answer.get("used_fields") or []),
            "answer_flags": flags,
            "trace": [f"answer: {len(flags)} flag(s), template used"],
        }

    graph = StateGraph(State)
    for node in (generate, validate, retrieve, answer_question):
        graph.add_node(node.__name__, node)
    graph.add_conditional_edges(START, route_task, ["generate", "retrieve", END])
    graph.add_edge("generate", "validate")
    graph.add_conditional_edges("validate", after_validate, ["generate", "retrieve", END])
    graph.add_conditional_edges("retrieve", after_retrieve, ["answer_question", END])
    graph.add_edge("answer_question", END)
    return graph.compile()
