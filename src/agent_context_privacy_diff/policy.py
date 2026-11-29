"""Explicit sensitivity and allowlist declarations for privacy review."""

import re
from dataclasses import dataclass

DEFAULT_KEYS = frozenset({"api_key", "token", "password", "secret", "email", "authorization"})
CATEGORIES = frozenset({"secret", "pii", "internal"})


def pointer(value: object) -> tuple[str, ...]:
    """Decode an exact JSON pointer; reject ambiguous escape sequences."""
    if not isinstance(value, str) or len(value) > 2048:
        raise ValueError("invalid pointer")
    if value == "":
        return ()
    if not value.startswith("/") or re.search(r"~(?![01])", value):
        raise ValueError("invalid pointer")
    return tuple(s.replace("~1", "/").replace("~0", "~") for s in value[1:].split("/"))


@dataclass(frozen=True)
class Rule:
    """A source-indexed rule; configuration strings are never echoed to reports."""

    path: tuple[str, ...]
    category: str
    recursive: bool
    index: int


@dataclass(frozen=True)
class PrivacyPolicy:
    """Sensitivity declarations, exact approved paths and optional public labels."""

    sensitive_keys: frozenset[str]
    rules: tuple[Rule, ...]
    allowed_paths: tuple[tuple[str, ...], ...]
    public_keys: frozenset[str]

    @classmethod
    def parse(cls, value: object) -> "PrivacyPolicy":
        """Validate declarations before any context comparison occurs."""
        if not isinstance(value, dict) or set(value) - {
            "sensitive_keys",
            "rules",
            "allowlist",
            "public_keys",
        }:
            raise ValueError("unsupported privacy policy")
        keys = value.get("sensitive_keys", [])
        public = value.get("public_keys", [])
        for items in (keys, public):
            if (
                not isinstance(items, list)
                or len(items) > 64
                or any(not isinstance(s, str) or not s or len(s) > 64 for s in items)
            ):
                raise ValueError("invalid key declarations")
        if any(not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", key) for key in public):
            raise ValueError("public labels must be simple explicit field names")
        raw_rules = value.get("rules", [])
        allowed = value.get("allowlist", [])
        if (
            not isinstance(raw_rules, list)
            or len(raw_rules) > 64
            or not isinstance(allowed, list)
            or len(allowed) > 64
        ):
            raise ValueError("too many declarations")
        rules = []
        for index, rule in enumerate(raw_rules):
            if (
                not isinstance(rule, dict)
                or set(rule) - {"path", "category", "recursive"}
                or not {"path", "category"} <= set(rule)
            ):
                raise ValueError("invalid sensitivity rule")
            if rule["category"] not in CATEGORIES or type(rule.get("recursive", False)) is not bool:
                raise ValueError("unsupported sensitivity category")
            rules.append(
                Rule(pointer(rule["path"]), rule["category"], rule.get("recursive", False), index)
            )
        return cls(
            DEFAULT_KEYS | frozenset(s.casefold() for s in keys),
            tuple(rules),
            tuple(pointer(path) for path in allowed),
            frozenset(public),
        )

    def classify(self, path: tuple[str, ...]) -> tuple[list[str], list[dict]]:
        """Return fixed categories and declaration indices, not raw rule content."""
        categories = set()
        provenance = []
        if any(part.casefold() in self.sensitive_keys for part in path):
            categories.add("sensitive_key")
            provenance.append({"source": "key-name-profile"})
        for rule in self.rules:
            if path == rule.path or (rule.recursive and path[: len(rule.path)] == rule.path):
                categories.add(rule.category)
                provenance.append({"source": "policy.rules", "index": rule.index})
        return sorted(categories), provenance
