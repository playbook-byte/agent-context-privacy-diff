"""Bounded structural differences; raw values never enter public report objects."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Node:
    """An internal typed value and path; neither is directly serialized."""

    path: tuple[str, ...]
    labels: tuple[str, ...]
    kind: str
    value: object


def flatten(value: object) -> dict[tuple[str, ...], Node]:
    """Preserve container, null and scalar types with safe display labels.

    Object keys become sibling indices by default. Array indices remain indices.
    This reveals structure, not raw keys or values; no reversible key hash is used.
    """
    nodes = {}

    def walk(item, path, labels, depth):
        if depth > 64 or len(nodes) >= 20000:
            raise ValueError("context structural limit exceeded")
        if isinstance(item, dict):
            if any(not isinstance(key, str) for key in item):
                raise ValueError("object keys must be strings")
            nodes[path] = Node(path, labels, "object", None)
            for index, key in enumerate(sorted(item)):
                walk(item[key], path + (key,), labels + (f"key#{index}",), depth + 1)
        elif isinstance(item, list):
            nodes[path] = Node(path, labels, "array", None)
            for index, child in enumerate(item):
                walk(child, path + (str(index),), labels + (f"index#{index}",), depth + 1)
        else:
            if type(item) not in (str, int, float, bool, type(None)) or (
                type(item) is float and not math.isfinite(item)
            ):
                raise ValueError("context must be finite JSON")
            nodes[path] = Node(path, labels, type(item).__name__, item)

    walk(value, (), (), 0)
    return nodes
