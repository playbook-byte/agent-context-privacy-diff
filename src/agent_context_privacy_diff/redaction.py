"""Output-safe structural labels; keys are not hashed or copied implicitly."""

from .diff import Node
from .policy import PrivacyPolicy


def safe_path(node: Node, policy: PrivacyPolicy) -> str:
    """Expose only explicitly declared public names and synthetic typed labels."""
    labels = []
    for raw, masked in zip(node.path, node.labels, strict=True):
        label = (
            "field:" + raw if masked.startswith("key#") and raw in policy.public_keys else masked
        )
        labels.append(label)
    return "/" + "/".join(labels) if labels else ""
