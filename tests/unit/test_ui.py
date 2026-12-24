import gradio as gr
import PIL.Image
import pytest
from gradio.data_classes import ImageData

from src.agent.graph import build_graph
from src.agent.mocks import MockModel, MockRetriever
from src.app import render
from src.app.ui import build_ui
from src.validation.report_checks import check_report


def ui(*outputs):
    graph = build_graph(MockModel(*outputs), MockRetriever(), check_report, max_retries=0)
    demo = build_ui(graph)
    return demo, {handler.fn.__name__: handler for handler in demo.fns.values() if handler.fn}


@pytest.fixture
def png(tmp_path):
    path = tmp_path / "synthetic.png"
    PIL.Image.new("I;16", (4, 4), 1000).save(path)
    return str(path)


@pytest.mark.parametrize("name", ["report", "similar", "full", "clear"])
def test_each_handler_returns_one_value_per_output(png, name):
    _, handlers = ui()
    args = {"report": [None, png, None, None], "clear": []}
    args["similar"] = args["report"]
    args["full"] = ["Is there a scar?", *args["report"]]
    result = handlers[name].fn(*args[name])
    count = len(result) if isinstance(result, tuple) else 1
    assert count == len(handlers[name].outputs)


def test_run_without_images_is_rejected():
    _, handlers = ui()
    with pytest.raises(gr.Error):
        handlers["report"].fn(None, None, None, None)


def test_unreadable_report_is_shown_and_not_answered(png):
    _, handlers = ui("{")
    html, report = handlers["full"].fn("Is there a scar?", None, png, None, None)
    assert "No report" in html
    assert "Not answered" in html
    assert report is None


def test_unvalidated_report_lists_its_errors(png):
    _, handlers = ui("{}")
    html, _ = handlers["report"].fn(None, png, None, None)
    assert "Unvalidated draft" in html
    assert "missing field: kidneys" in html


def test_model_text_cannot_inject_markup():
    attack = "<img src=x onerror=alert(1)>"
    html = "".join(
        [
            render.report({"kidneys": {"left": {attack: attack}}, "impression": [attack]}),
            render.status("unvalidated", [attack]),
            render.answer(
                {"verdict": attack, "answer": attack, "used_fields": [attack]}, attack, [attack]
            ),
            render.cases([{"case_id": attack, "score": 0.5, "report": {attack: attack}}]),
            render.steps([f"{attack}: {attack}"]),
        ]
    )
    assert "<img" not in html.lower()


def test_missing_and_empty_values_are_told_apart():
    html = render.report({"kidneys": {"left": {"size": None, "sites": []}}})
    assert "Not reported" in html
    assert "None listed" in html


def test_empty_severity_is_shown_only_under_an_abnormal_finding():
    normal = render.report({"kidneys": {"left": {"uptake": "normal", "uptake_severity": None}}})
    reduced = render.report({"kidneys": {"left": {"uptake": "reduced", "uptake_severity": None}}})
    assert "Uptake severity" not in normal
    assert "Uptake severity" in reduced


def test_a_replaced_answer_says_so():
    result = {"verdict": None, "answer": "x", "used_fields": []}
    assert "did not pass the checks" in render.answer(result, "q", ["denies 'scar'"])
    assert "did not pass the checks" not in render.answer(result, "q")


def test_uploaded_file_is_not_converted(png):
    demo, _ = ui()
    image = next(block for block in demo.blocks.values() if isinstance(block, gr.Image))
    assert image.preprocess(ImageData(path=png, orig_name="synthetic.png")) == png
