"""Observe LangBot's form conversion at the public function boundary."""

import argparse
from contextlib import redirect_stdout
import importlib.util
import json
from pathlib import Path
import sys


def load_subject(root):
    path = root / "src/langbot/pkg/workflow/interaction.py"
    if not path.is_file():
        raise FileNotFoundError(path)
    spec = importlib.util.spec_from_file_location("_form_subject", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def probe(module, text):
    events = []
    if "，" in text:
        events.append("fullwidth_comma")
    if "," in text:
        events.append("ascii_comma")
    fields = module.form_fields([{"type": "choice", "key": "color", "options": text}])
    events.append("form_fields_returned")
    if not isinstance(fields, list) or any(
        not isinstance(field["options"], list) for field in fields
    ):
        raise TypeError("expected a list of fields with option lists")
    observed = {
        "fields": [
            {
                "type": field["type"],
                "options": [
                    {"label": option["label"], "value": option["value"]}
                    for option in field["options"]
                ],
            }
            for field in fields
        ]
    }
    return {"events": events, "observed": observed}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--subject", type=Path, required=True)
    args = parser.parse_args()
    batch = json.load(sys.stdin.buffer)
    cases = ("target", "control", "missed")
    if not isinstance(batch, dict) or set(batch) != set(cases):
        parser.error("expected target, control and missed inputs")
    with redirect_stdout(sys.stderr):
        module = load_subject(args.subject)
        results = {name: probe(module, batch[name]["text"]) for name in cases}
    print(json.dumps(results, allow_nan=False))


if __name__ == "__main__":
    main()
