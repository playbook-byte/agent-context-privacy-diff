"""File-based CLI with stable output and explicit evaluation exit codes."""

import argparse
import json
import math
import os
import sys
import tempfile
from pathlib import Path

from .core import evaluate


def reject_constant(value):
    """Reject JSON extensions such as NaN rather than silently normalizing them."""
    raise ValueError("nonfinite JSON numbers are unsupported")


def finite_float(value):
    """Reject finite-looking JSON literals that overflow Python floats."""
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("nonfinite JSON numbers are unsupported")
    return number


def unique_object(pairs):
    """Reject duplicate object keys before profile validation can lose evidence."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object keys are unsupported")
        result[key] = value
    return result


def main():
    """Validate input, evaluate offline, and publish a report atomically."""
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--input", type=Path)
    source.add_argument("--before", type=Path)
    parser.add_argument("--after", type=Path)
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        if args.input and (args.after or args.policy):
            raise ValueError("snapshot options require --before")
        if args.before and (args.after is None or args.policy is None):
            raise ValueError("all snapshot sources are required")
        sources = [args.input] if args.input else [args.before, args.after, args.policy]
        if args.output and any(path.resolve() == args.output.resolve() for path in sources):
            raise ValueError("input and output paths must differ")
        values = []
        remaining = 2 * 1024 * 1024
        for path in sources:
            with path.open("rb") as source:
                raw = source.read(remaining + 1)
            remaining -= len(raw)
            if remaining < 0:
                raise ValueError("combined input exceeds the supported size limit")
            values.append(
                json.loads(
                    raw.decode("utf-8"),
                    parse_constant=reject_constant,
                    parse_float=finite_float,
                    object_pairs_hook=unique_object,
                )
            )
        payload = (
            values[0]
            if args.input
            else {"schema_version": 2, "before": values[0], "after": values[1], "policy": values[2]}
        )
        if not isinstance(payload, dict):
            raise ValueError("the input root must be an object")
        report = evaluate(payload)
        encoded = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="w", encoding="utf-8", dir=args.output.parent, delete=False
                ) as handle:
                    temporary = Path(handle.name)
                    handle.write(encoded)
                os.replace(temporary, args.output)
            finally:
                if temporary and temporary.exists():
                    temporary.unlink()
        else:
            sys.stdout.write(encoded)
        return 0 if report["passed"] else 1
    except (ValueError, TypeError, KeyError, OSError, UnicodeError, RecursionError):
        sys.stderr.write("Input or output validation failed. Check the documented local profile.\n")
        return 2
