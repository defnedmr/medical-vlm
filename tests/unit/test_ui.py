import gradio as gr
import PIL.Image
import pytest
from gradio.data_classes import ImageData

from src.agent.graph import build_graph
from src.agent.mocks import MockModel, MockRetriever, mock_check_report
from src.app.ui import build_ui


def ui(*outputs):
    graph = build_graph(MockModel(*outputs), MockRetriever(), mock_check_report, max_retries=0)
    demo = build_ui(graph)
    return demo, {handler.fn.__name__: handler for handler in demo.fns.values() if handler.fn}


@pytest.fixture
def png(tmp_path):
    path = tmp_path / "synthetic.png"
    PIL.Image.new("I;16", (4, 4), 1000).save(path)
    return str(path)


@pytest.mark.parametrize("name", ["report", "similar", "full"])
def test_each_tab_returns_one_value_per_output(png, name):
    _, handlers = ui()
    question = ["Is there a scar?"] if name == "full" else []
    result = handlers[name].fn(*question, None, png, None, None)
    assert len(result) == len(handlers[name].outputs)


def test_run_without_images_is_rejected():
    _, handlers = ui()
    with pytest.raises(gr.Error):
        handlers["report"].fn(None, None, None, None)


def test_unreadable_report_is_shown_and_not_answered(png):
    _, handlers = ui("{")
    status, answer, report, *_ = handlers["full"].fn("Is there a scar?", None, png, None, None)
    assert status.startswith("NO REPORT")
    assert answer.startswith("Not answered")
    assert report is None


def test_unvalidated_report_lists_its_errors(png):
    _, handlers = ui("{}")
    status, *_ = handlers["report"].fn(None, png, None, None)
    assert status.startswith("UNVALIDATED")
    assert "missing field: kidneys" in status


def test_uploaded_file_is_not_converted(png):
    demo, _ = ui()
    image = next(block for block in demo.blocks.values() if isinstance(block, gr.Image))
    assert image.preprocess(ImageData(path=png, orig_name="synthetic.png")) == png
