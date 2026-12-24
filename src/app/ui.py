"""Three tabs: Generate report, Find similar cases, Full assessment. Runs on mocks for now.

Start with: uv run python -m src.app.ui
"""

import json
import os
from pathlib import Path

import gradio as gr

from src.agent.graph import build_graph
from src.agent.mocks import MockModel, MockRetriever, mock_check_report
from src.agent.run import run_exam
from src.agent.state import Image, State

CONFIG = Path(__file__).parents[2] / "configs" / "app.json"

# One upload slot per kind of image: label, view, side (None: both kidneys visible).
SLOTS = [
    ("Anterior (ANT)", "ANT", None),
    ("Posterior (POST)", "POST", None),
    ("Pinhole, left kidney", "pinhole", "left"),
    ("Pinhole, right kidney", "pinhole", "right"),
]

MOCK_NOTICE = (
    "**Demo mode: no model is connected. Results are placeholders and do not describe "
    "your images.**"
)

STATUS_TEXT = {
    "ok": "Draft passed the automatic checks. It still needs review by a physician.",
    "unvalidated": "UNVALIDATED DRAFT: it did not pass the checks below. Do not rely on it.",
    "failed": "NO REPORT: the model output could not be read.",
}


def to_images(paths: tuple[str | None, ...]) -> list[Image]:
    images = [
        {"path": path, "view": view, "side": side}
        for path, (_, view, side) in zip(paths, SLOTS, strict=True)
        if path
    ]
    if not images:
        raise gr.Error("Upload at least one image.")
    return images


def status_text(result: State) -> str:
    errors = [f"- {error}" for error in result["report_errors"]]
    return "\n".join([STATUS_TEXT[result["status"]], *errors])


def answer_text(result: State, question: str) -> str:
    if not question.strip():
        return ""
    answer = result.get("answer")
    if answer is None:
        return "Not answered: there is no readable report."
    return "\n".join(
        [
            f"Question: {question}",
            f"Answer: {answer['answer']}",
            f"Verdict: {answer['verdict'] or '-'}",
            f"Report fields used: {', '.join(answer['used_fields']) or '-'}",
        ]
    )


def build_ui(graph, notice: str = "") -> gr.Blocks:
    # shortcut: in memory and lost on restart. If it must persist, write it to an ignored folder
    # and add the model version to the key.
    cache: dict = {}
    ttl = json.loads(CONFIG.read_text())["upload_ttl_seconds"]

    def run(task, paths, question=""):
        return run_exam(graph, cache, task, to_images(paths), question)

    def report(*paths):
        result = run("report", paths)
        return status_text(result), result["report"], "\n".join(result["trace"])

    def similar(*paths):
        result = run("similar", paths)
        return result["similar_cases"], "\n".join(result["trace"])

    def full(question, *paths):
        result = run("full", paths, question)
        return (
            status_text(result),
            answer_text(result, question),
            result["report"],
            result["similar_cases"],
            "\n".join(result["trace"]),
        )

    with gr.Blocks(title="Renal imaging assistant", delete_cache=(ttl, ttl)) as demo:
        gr.Markdown(
            "# Renal imaging assistant\n"
            "Research prototype. Not a diagnosis: every draft must be reviewed by a qualified "
            "physician."
        )
        if notice:
            gr.Markdown(notice)

        # image_mode=None passes the file through untouched; otherwise Gradio may convert
        # it to lossy WebP, which changes the count values.
        with gr.Row():
            images = [
                gr.Image(
                    label=label,
                    type="filepath",
                    image_mode=None,
                    sources=["upload"],
                    height=220,
                    # Otherwise the prompt follows the browser language; the interface is English.
                    placeholder="Drop an image or click to upload",
                )
                for label, _, _ in SLOTS
            ]

        with gr.Tab("Generate report"):
            report_button = gr.Button("Generate report", variant="primary")
            report_outputs = [
                gr.Textbox(label="Status"),
                gr.JSON(label="Draft report"),
                gr.Textbox(label="Trace"),
            ]
        with gr.Tab("Find similar cases"):
            similar_button = gr.Button("Find similar cases", variant="primary")
            similar_outputs = [
                gr.JSON(label="Similar training cases"),
                gr.Textbox(label="Trace"),
            ]
        with gr.Tab("Full assessment"):
            question = gr.Textbox(
                label="Question (optional)", placeholder="Is there a scar in the left kidney?"
            )
            full_button = gr.Button("Run full assessment", variant="primary")
            full_outputs = [
                gr.Textbox(label="Status"),
                gr.Textbox(label="Answer"),
                gr.JSON(label="Draft report"),
                gr.JSON(label="Similar training cases"),
                gr.Textbox(label="Trace"),
            ]

        # One run at a time, so two buttons cannot generate the same exam's report twice.
        one_at_a_time = {"concurrency_id": "model"}
        runs = [
            report_button.click(report, images, report_outputs, **one_at_a_time),
            similar_button.click(similar, images, similar_outputs, **one_at_a_time),
            full_button.click(full, [question, *images], full_outputs, **one_at_a_time),
        ]

        # A result must never stay on screen next to another exam's images.
        outputs = [*report_outputs, *similar_outputs, *full_outputs]
        for image in images:
            image.change(lambda: [None] * len(outputs), outputs=outputs, cancels=runs)
    return demo


def main() -> None:
    graph = build_graph(MockModel(), MockRetriever(), mock_check_report)
    auth = os.environ.get("MEDVLM_UI_AUTH")  # "user:password"
    build_ui(graph, MOCK_NOTICE).launch(
        server_name="127.0.0.1",
        share=False,
        auth=tuple(auth.split(":", 1)) if auth else None,
    )


if __name__ == "__main__":
    main()
