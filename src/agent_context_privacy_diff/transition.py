"""Review effective privacy weakening on an unchanged bounded context snapshot."""

from .diff import flatten
from .policy import PrivacyPolicy
from .redaction import safe_path

PROFILE = "privacy-policy-transition-v1"


def evaluate_transition(payload: dict) -> dict:
    """Flag category removals and newly approved sensitive paths without values.

    This evaluates only paths present in the supplied snapshot. It does not
    prove policy equivalence over possible future contexts or detect value PII.
    Public-key declarations never relax this profile's fully masked reporting.
    """
    if (
        set(payload)
        != {"schema_version", "review_profile", "context", "policy_before", "policy_after"}
        or type(payload["schema_version"]) is not int
        or payload["schema_version"] != 2
        or payload["review_profile"] != PROFILE
    ):
        raise ValueError("unsupported privacy transition envelope")
    before = PrivacyPolicy.parse(payload["policy_before"])
    after = PrivacyPolicy.parse(payload["policy_after"])
    masked = PrivacyPolicy.parse({})
    changes = []
    nodes = flatten(payload["context"])
    for path, node in sorted(nodes.items()):
        old_categories, _ = before.classify(path)
        new_categories, _ = after.classify(path)
        old_approved = path in before.allowed_paths
        new_approved = path in after.allowed_paths
        removed = sorted(set(old_categories) - set(new_categories))
        added = sorted(set(new_categories) - set(old_categories))
        approval_changed = old_approved != new_approved and bool(old_categories or new_categories)
        if not removed and not added and not approval_changed:
            continue
        reasons = []
        if removed:
            reasons.append("sensitivity_removed")
        if new_approved and not old_approved and (old_categories or new_categories):
            reasons.append("sensitive_path_approval_added")
        changes.append(
            {
                "path": safe_path(node, masked),
                "categories_removed": removed,
                "categories_added": added,
                "approved_before": old_approved,
                "approved_after": new_approved,
                "requires_review": bool(reasons),
                "reasons": reasons,
            }
        )
    blocked = sum(row["requires_review"] for row in changes)
    return {
        "profile": PROFILE,
        "passed": blocked == 0,
        "blocked_changes": blocked,
        "changes": changes,
        "nodes_reviewed": len(nodes),
        "path_mode": "always-masked",
        "payload_values_emitted": False,
        "scope": "supplied-context-paths-only",
    }
