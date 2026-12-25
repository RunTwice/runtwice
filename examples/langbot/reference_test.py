"""Independent pytest comparison for one supplied LangBot subject."""

import importlib.util
import os
from pathlib import Path
import sys

import pytest


@pytest.fixture(scope="module")
def subject():
    path = Path(os.environ["SUBJECT_ROOT"]) / "src/langbot/pkg/workflow/interaction.py"
    if not path.is_file():
        raise FileNotFoundError(path)
    spec = importlib.util.spec_from_file_location("_reference_form_subject", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


FULL_ORDER = ["fullwidth_comma", "form_fields_returned"]
ASCII_ORDER = ["ascii_comma", "form_fields_returned"]
EXPECTED = [
    {"label": "red", "value": "red"},
    {"label": "green", "value": "green"},
    {"label": "blue", "value": "blue"},
]


def observe(subject, text):
    events = []
    if "，" in text:
        events.append("fullwidth_comma")
    if "," in text:
        events.append("ascii_comma")
    fields = subject.form_fields([{"type": "choice", "key": "color", "options": text}])
    events.append("form_fields_returned")
    assert isinstance(fields, list) and len(fields) == 1
    assert fields[0]["type"] == "select"
    options = fields[0]["options"]
    assert isinstance(options, list)
    return events, [{"label": item["label"], "value": item["value"]} for item in options]


def test_target(subject):
    events, options = observe(subject, "red，green，blue")
    assert events == FULL_ORDER
    if options != EXPECTED:
        assert options == [{"label": "red，green，blue", "value": "red，green，blue"}], (
            "unexpected target result"
        )
    assert options == EXPECTED


def test_control(subject):
    events, options = observe(subject, "red,green,blue")
    assert events == ASCII_ORDER
    assert options == EXPECTED


def test_missed(subject):
    events, options = observe(subject, "red,green,blue")
    assert events == ASCII_ORDER
    assert options == EXPECTED
    assert FULL_ORDER[0] not in events
    pytest.skip("inconclusive because the input lacks a full-width comma")
