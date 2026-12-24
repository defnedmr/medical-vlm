"""Three tabs: Generate report, Find similar cases, Full assessment. Runs on mocks for now.

Start with: uv run python -m src.app.ui
"""

import json
import os
from pathlib import Path

import gradio as gr

from src.agent.graph import build_graph
from src.agent.mocks import MockModel, MockRetriever
from src.agent.run import run_exam
from src.agent.state import Image
from src.app import render
from src.app.theme import CSS, THEME
from src.validation.report_checks import check_report

CONFIG = Path(__file__).parents[2] / "configs" / "app.json"

# One upload slot per kind of image: label, view, side (None: both kidneys visible), css id.
SLOTS = [
    ("Posterior (POST)", "POST", None, "img-post"),
    ("Anterior (ANT)", "ANT", None, "img-ant"),
    ("Pinhole, left kidney", "pinhole", "left", "img-left"),
    ("Pinhole, right kidney", "pinhole", "right", "img-right"),
]

MOCK_NOTICE = (
    "Demo mode. No model is connected, so every result is a placeholder and does not "
    "describe your images."
)


def to_images(paths: tuple[str | None, ...]) -> list[Image]:
    images = [
        {"path": path, "view": view, "side": side}
        for path, (_, view, side, _) in zip(paths, SLOTS, strict=True)
        if path
    ]
    if not images:
        raise gr.Error("Add at least one image first.")
    return images


def build_ui(graph, notice: str = "") -> gr.Blocks:
    # shortcut: in memory and lost on restart. If it must persist, write it to an ignored folder
    # and add the model version to the key.
    cache: dict = {}
    ttl = json.loads(CONFIG.read_text())["upload_ttl_seconds"]

    def run(task, paths, question=""):
        return run_exam(graph, cache, task, to_images(paths), question)

    def report(*paths):
        result = run("report", paths)
        html = [
            render.status(result["status"], result["report_errors"]),
            render.report(result["report"]),
            render.steps(result["trace"]),
        ]
        return "".join(html), result["report"]

    def similar(*paths):
        result = run("similar", paths)
        return render.cases(result["similar_cases"]) + render.steps(result["trace"])

    def full(question, *paths):
        result = run("full", paths, question)
        html = [
            render.status(result["status"], result["report_errors"]),
            render.answer(result.get("answer"), question, result.get("answer_flags", [])),
            render.report(result["report"]),
            render.cases(result["similar_cases"]),
            render.steps(result["trace"]),
        ]
        return "".join(html), result["report"]

    def image_slot(label, css_id):
        # image_mode=None passes the file through untouched; otherwise Gradio may convert
        # it to lossy WebP, which changes the count values.
        return gr.Image(
            label=label,
            type="filepath",
            image_mode=None,
            sources=["upload"],
            height=210,
            elem_id=css_id,
            elem_classes="well",
            # Otherwise the prompt follows the browser language; the interface is English.
            placeholder="Drop an image or click to choose",
        )

    with gr.Blocks(title="Renal scan review", delete_cache=(ttl, ttl)) as demo:
        gr.HTML(
            '<div class="masthead"><h1>Renal scan review</h1><p>Draft reports for a physician '
            "to check. This is a research prototype, not a diagnosis.</p></div>"
        )
        if notice:
            gr.HTML(f'<div class="notice">{notice}</div>')

        with gr.Row(equal_height=False):
            with gr.Column(scale=5, min_width=380):
                gr.HTML(
                    '<div class="heading"><h2>Exam images</h2><p>Add the views you have. The '
                    "letters show which side each kidney should be on.</p></div>"
                )
                images = []
                for row in (SLOTS[:2], SLOTS[2:]):
                    with gr.Row():
                        images += [image_slot(label, css_id) for label, _, _, css_id in row]

            with gr.Column(scale=6, min_width=380):
                report_start = render.empty("Add an image, then generate a draft report.")
                similar_start = render.empty("Add an image to look up similar training cases.")
                full_start = render.empty("Add an image. A question is optional.")

                with gr.Tab("Generate report"):
                    report_button = gr.Button(
                        "Generate draft report", variant="primary", elem_classes="run"
                    )
                    report_view = gr.HTML(report_start)
                    with gr.Accordion("Raw report JSON", open=False):
                        report_json = gr.JSON(show_label=False)
                with gr.Tab("Find similar cases"):
                    similar_button = gr.Button(
                        "Find similar cases", variant="primary", elem_classes="run"
                    )
                    similar_view = gr.HTML(similar_start)
                with gr.Tab("Full assessment"):
                    with gr.Row(elem_classes="promptbar", equal_height=False):
                        question = gr.Textbox(
                            label="Question about this exam (optional)",
                            show_label=False,
                            container=False,
                            placeholder="Ask about this exam (optional)",
                            max_lines=3,
                        )
                        full_button = gr.Button(
                            "Run assessment", variant="primary", scale=0, elem_classes="run"
                        )
                    full_view = gr.HTML(full_start)
                    with gr.Accordion("Raw report JSON", open=False):
                        full_json = gr.JSON(show_label=False)

        # One run at a time, so two buttons cannot generate the same exam's report twice.
        one_at_a_time = {"concurrency_id": "model"}
        runs = [
            report_button.click(report, images, [report_view, report_json], **one_at_a_time),
            similar_button.click(similar, images, similar_view, **one_at_a_time),
            gr.on(
                [full_button.click, question.submit],
                full,
                [question, *images],
                [full_view, full_json],
                **one_at_a_time,
            ),
        ]

        # A result must never stay on screen next to another exam's images.
        def clear():
            return report_start, None, similar_start, full_start, None

        for image in images:
            image.change(
                clear,
                outputs=[report_view, report_json, similar_view, full_view, full_json],
                cancels=runs,
            )
    return demo


def main() -> None:
    graph = build_graph(MockModel(), MockRetriever(), check_report)
    auth = os.environ.get("MEDVLM_UI_AUTH")  # "user:password"
    build_ui(graph, MOCK_NOTICE).launch(
        server_name="127.0.0.1",
        share=False,
        auth=tuple(auth.split(":", 1)) if auth else None,
        theme=THEME,
        css=CSS,
        footer_links=[],
    )


if __name__ == "__main__":
    main()
