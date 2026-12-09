# Privacy policy transitions

Use `review_profile: "privacy-policy-transition-v1"`, schema version 2, `context`, `policy_before` and `policy_after`. Run `python -m agent_context_privacy_diff --input examples/day6.json`; the negative example exits 1.

The supplied snapshot stays unchanged. Every present node is classified under both policies. Removed sensitivity categories or newly approved sensitive paths require review. Added categories and revoked approvals are reported without blocking. Exact path approvals never propagate to children. Defaults remain sensitive.

Paths are always masked, including when either policy declares public labels. No context values or rule paths are emitted. Output retains only category enums, booleans and ordinal paths. This is conservative review, not a conclusion that exposure occurred. It covers supplied paths only, not future contexts, whole-policy equivalence or automatic value recognition. Existing context-diff and recorded-adapter profiles retain their output.
