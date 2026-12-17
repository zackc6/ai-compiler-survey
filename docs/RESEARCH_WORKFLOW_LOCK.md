# Research workflow lock — maintainer ruling, 17 December 2026

## Fixed invariants, extensible reviewer roster

```mermaid
flowchart TD
  C[Claude] --> CI[Independent search and primary-evidence verification]
  X[ChatGPT / Codex] --> XI[Independent search and primary-evidence verification]
  G[Gemini] --> GI[Independent search and primary-evidence verification]
  N[Future maintainer-approved independent reviewers] -.-> NI[Independent search and primary-evidence verification]
  CI --> D[Cross-verification and debate]
  XI --> D
  GI --> D
  NI -.-> D
  D --> U{Author and every active reviewer agree on the same SHA?}
  U -- No or pending --> D
  U -- Yes --> V[Existing validation and publication gates]
  V --> M[Squash merge]
```

Every agent must be able to choose its own queries, retrieve primary sources, follow up on new leads and test claims. A shared discovery ledger is a lead list, not a substitute for independent research. Precomputed evidence packets, shared conclusions or another agent's digest cannot stand in for that agent's own search or verification. Search failures and inaccessible evidence are UNVERIFIED, not agreement.

**Current active participants:** Claude, ChatGPT/Codex, Gemini. This is a roster, not a fixed quorum. A future independent reviewer may be proposed and admitted by Zack's manual review of a dedicated PR. Once admitted, that reviewer must be counted in every applicable merge gate; all active reviewers and the author must agree at the same reviewed SHA. No majority vote, silent opt-out, disabled reviewer, stale approval or automated exception. A maintainer ruling can resolve a dispute and request re-review; it does not count as a reviewer vote. Existing scheduled discovery, reviewer handoffs, validation and squash publication remain unchanged.

## Change control

| Change | Allowed |
|---|---|
| Normal research, independently verified source digests, STATUS entries | Existing review process |
| Tool capability repair that preserves independent research | Propose; protected config/workflow files require a dedicated human-reviewed PR |
| Add or replace an independent reviewer | Dedicated PR; Zack manually reviews roster, independent capabilities and updated unanimity checks |
| Change research architecture, evidence responsibilities, reviewer roster, approval threshold, dispatch/merge rules, or governance protection | Dedicated PR; Zack manually reviews and performs merge |
| Automated approvals of protected changes | Never sufficient |

Protected paths include AGENTS.md, this lock, survey skill/rules, GitHub workflow/configuration files, CODEOWNERS and the merge guard/tests. Any semantic governance change outside these paths is protected by policy too; do not relocate code to evade protection. An agent may prepare a PR but must not merge it or push protected changes directly to main, even with owner credentials. No agent may mark its own action as a human approval. This applies to changes of this document and the protection itself.

The existing GitHub Action installs a pre-push guard from the base checkout before Claude runs. It rejects automatic main pushes whose final diff touches protected paths. Existing STATUS-only and ordinary evidence updates remain permitted by this guard, subject to their usual rules. CODEOWNERS requests Zack on protected PRs. These are defense in depth, not server-enforced path restrictions: local hooks can be bypassed and an admin-authenticated API is not distinguishable from a manual owner action. Do not use either to evade the lock. A branch-wide mandatory PR rule would also affect existing direct status updates and is not enabled by this change.
