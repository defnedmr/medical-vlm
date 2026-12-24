import copy

import pytest

from src.agent.mocks import SAMPLE_REPORT
from src.validation.report_checks import check_report


def changed(side="left", **fields):
    report = copy.deepcopy(SAMPLE_REPORT)
    report["kidneys"][side].update(fields)
    return report


def test_every_field_filled_is_valid():
    """Also walks every part of the schema, so an unchecked keyword would raise here."""
    report = copy.deepcopy(SAMPLE_REPORT) | {
        "case_id": "mock-1",
        "report_meta": {"technical_notes": "suboptimal", "comparison": None},
        "split_function": None,
        "evidence": ["x"],
        "unmapped": [],
    }
    assert check_report(report) == []


def test_pinhole_report_holds_one_kidney_and_no_impression():
    assert check_report({"kidneys": {"left": SAMPLE_REPORT["kidneys"]["left"]}}) == []


def test_kidney_that_is_not_visualized():
    empty = dict.fromkeys(SAMPLE_REPORT["kidneys"]["left"])
    absent = empty | {"status": "not_visualized", "defects": {"present": None, "sites": []}}
    assert check_report({"kidneys": {"left": absent}}) == []


@pytest.mark.parametrize(
    "report, message",
    [
        ({}, "missing field: kidneys"),
        ({"kidneys": {}}, "kidneys: needs at least 1 field(s)"),
        ({"kidneys": {"left": {}}}, "kidneys.left: missing field: status"),
        (changed(colour="red"), "kidneys.left: unknown field: colour"),
        (changed(uptake="low"), 'kidneys.left.uptake: "low" is not one of'),
        (changed(defects=[]), "kidneys.left.defects: must be object"),
        (SAMPLE_REPORT | {"split_function": 45}, "split_function: must be null"),
        (changed(defects={"present": True, "sites": []}), "left: defects.present is true"),
        (
            changed(
                defects={
                    "present": False,
                    "sites": [dict.fromkeys(["pole", "interpretation", "certainty"])],
                }
            ),
            "left: sites are listed",
        ),
        (changed("right", uptake_severity="mild"), "right: uptake_severity and uptake_extent"),
        (changed("right", size_severity="mild"), "right: size_severity is only"),
        (changed(status="not_visualized"), "left: a kidney that is not visualized"),
    ],
)
def test_broken_reports_are_explained(report, message):
    assert any(message in error for error in check_report(report))
