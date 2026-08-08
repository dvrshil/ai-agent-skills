# Review, Verification, and Release Operations

Use this reference when defining slice evidence, reviewing implementation, changing data or external systems, preparing a release, or making a completion claim.

## Contents

1. Verification model
2. Evidence tiers
3. Slice evidence contract
4. Review topology
5. Maintainability review
6. Final-candidate verification
7. Rollout and rollback
8. External side effects
9. Production proof boundaries
10. Completion contract

## 1. Verification model

Treat verification as several complementary views of the same change:

- **Behavior:** Does the requested outcome occur, including failure paths?
- **Regression:** Did existing behavior remain intact?
- **Structure:** Does the implementation preserve clear boundaries and local reasoning?
- **Operations:** Can the change be configured, observed, rolled out, stopped, and recovered?
- **Security and privacy:** Are trust boundaries, authorization, sensitive data, and abuse cases handled?
- **Human comprehension:** Can a reviewer explain the change, its invariants, and its risks from the diff and artifacts?

Tests are necessary evidence, not a maintainability oracle. A green suite cannot by itself prove that the code is well-factored, that a migration is deployable, that an external side effect is reversible, or that production configuration is correct.

## 2. Evidence tiers

Select the smallest tier that covers the task's risk. Escalate when evidence exposes additional risk.

| Tier | Applies to | Required evidence |
|---|---|---|
| E0 — inspection | Read-only research or documentation | Source paths, commands/queries used, dated facts, assumptions labeled |
| E1 — local behavior | Fast-lane code or a low-risk slice | Focused test with expected failure when applicable, passing focused test, relevant static check, diff inspection |
| E2 — integrated behavior | Standard-lane work or boundary changes | E1 plus integration/contract test, observable demonstration (`curl`, browser, CLI, fixture), affected-suite run |
| E3 — release candidate | Full-factory work or high-risk changes | E2 plus independent review, full required checks on final candidate, migration/compatibility evidence, security/failure-mode checks, rollout and rollback rehearsal |
| E4 — production observed | Deployment or externally mutable operations | E3 plus deployment identity, configuration check, canary result, telemetry/health observation over an exact UTC start/end interval, claim-specific outcome, operator, and timestamp |

Never collapse these states. “Locally verified,” “release candidate,” “deployed,” and “observed healthy in production” are distinct claims.

Evidence tiers attach to claims and boundaries, not mechanically to every intermediate slice. A low-risk internal slice may close with E1 when the integrated Standard candidate will satisfy E2. A slice that itself crosses an interface or external boundary must satisfy E2 or higher at that boundary. Full work may use E1/E2 feedback during implementation but cannot become a release candidate until the integrated candidate satisfies E3.

## 3. Slice evidence contract

Before implementing a slice, record:

- Observable outcome.
- Invariant or behavior being introduced.
- Preconditions and fixtures.
- Focused verification commands and expected signals.
- Relevant existing regression command.
- Files or boundaries expected to change.
- Rollback or disable mechanism.
- Evidence tier.

At slice completion, append:

```markdown
## Slice <N> evidence — <name>

- Candidate identity: <commit, diff base/head, or workspace snapshot>
- Behavior demonstrated: <what was observed>
- RED evidence: `<command>` → <expected pre-change failure or N/A with reason>
- GREEN evidence: `<command>` → <exit code and concise result>
- Regression evidence: `<command>` → <exit code and concise result>
- Static checks: `<command>` → <result>
- Manual/observable check: <curl/browser/CLI/fixture result or N/A>
- Diff reviewed: <base..head or changed-file list>
- Rollback checked: <how>
- Remaining uncertainty: <none or explicit list>
- Evidence captured at: <UTC timestamp>
```

Every path placed directly in `factory-state.json`'s `evidence` arrays is a structured evidence record, not a raw log. It uses the exact machine-readable fields in `artifact-contracts.md`: `Candidate`, `Evidence level`, `Observed at`, `Command or source`, and `Outcome`. An E4 record additionally names `Environment`, `Deployment`, `Configuration`, `Canary or rollout`, `Observation window`, and `Operator`. Write the interval exactly as `start=<ISO-UTC>; end=<ISO-UTC>`, keep `Observed at` at or after the end, and use `Outcome: contained` only for containment or `Outcome: observed` for staged/deployed/production-observed claims. If break glass was used, the record also binds the exact state `Action` and `Break-glass authorization` ID. Link raw command output from that record rather than listing an unstructured or empty file as proof.

For behavior changes and bug fixes, prefer a test that fails against the pre-change behavior for the intended reason. If test-first is impossible because the work is generated code, configuration, or a throwaway prototype, record the exception and alternate evidence in the approval envelope.

Do not weaken, delete, skip, over-mock, or rewrite an existing assertion merely to make the implementation pass. A changed test must be justified as a changed contract or a defective test, with the old and new expectation recorded.

### Slow-suite strategy

Use feedback tiers deliberately:

1. Run a clean baseline before risky work when the suite is affordable or current baseline status is unknown.
2. During a slice, run the narrowest checks that cover the changed behavior.
3. Run affected integration suites at boundary completion.
4. Run the required full suite on the integrated final candidate.
5. If that candidate changes afterward, rerun every check whose evidence is invalidated.

Do not repeatedly spend a 20-minute suite where a focused 10-second test gives the same feedback. Do not infer final-suite success from focused checks.

## 4. Review topology

Review serves two different questions:

1. **Spec review:** Did the change implement the approved product, architecture, program design, and slice contract—nothing material missing or silently added?
2. **Engineering review:** Is the implementation correct, secure, readable, idiomatic, and maintainable in the current codebase?

Keep these verdicts separate. A clean implementation of the wrong behavior fails spec review; a complete feature implemented as tangled code fails engineering review.

### Review cadence

- **Fast lane:** controller diff review; independent review when risk is non-trivial.
- **Standard lane:** review each meaningful slice or one approved batch of 1–3 tightly related small slices; final integrated review. Inside a batch, an evidenced predecessor may be `review-pending` so its dependent can execute, but neither may become `verified`, satisfy integrated verification, or escape the batch until a clean `slice-batch:<id>,<id>` review (or clean individual reviews) covers them.
- **Full factory:** independent review at load-bearing slices and a fresh whole-change review before release readiness.
- **Incident lane:** obtain the fastest available qualified human/operator review of the exact mitigation, evidence, abort signal, and rollback before a production mutation. Skip only when an existing break-glass runbook and authority explicitly permit it and delay creates greater imminent harm; record the reason, actor/approver, exact candidate/action, and require immediate post-containment review and debt follow-up. Automated review is not a substitute.

An emergency containment action does not need unrelated Full-factory ceremony, but its minimum packet still names the observed harm/invariant, exact code/config/action, available failure-path evidence, production authority, rollback/abort signal, and observation window. If these are absent and no break-glass contract applies, production mutation remains blocked. Full and Incident slice/code review is non-implementer review; an implementer cannot independently approve their own candidate. The durable repair still requires the normal evidence tier.

Pass reviewers a bounded package rather than chat history:

- Approved requirements and decisions.
- Base/head candidate identity or full diff artifact.
- Changed files and claimed behavior.
- Verification commands and results.
- Known risks, deferred findings, and relevant invariants.

The reviewer must inspect source/diff directly. Implementer summaries are navigation aids, not evidence.

“Independent” means independent of the thing being judged: the reviewer did not author or integrate the candidate for code review, and did not author the load-bearing decision for decision review. Give the reviewer raw artifacts and no desired conclusion. One qualified non-implementing accountable human may satisfy both the independent-review and human-diff-review requirements when the artifact records both roles, exact candidate, timestamp, and `attested:<approval-id>`. That ID must name a later approval whose scope includes `human_diff_review` and whose immutable artifact set contains the exact review file and hash. The helper checks that structural binding; the preserved user/change-request provenance establishes the external actor. Otherwise they are separate reviews. An agent review never satisfies the accountable-human requirement.

A review supports an integrated release claim only when its structured contract is exact: `Scope: whole-change`; `Candidate/base/head` parses to the current candidate rather than merely containing its text; reviewer relationship is `non-implementer`; review type is engineering or release; all applicable verdicts are `pass`; and Critical, blocking, and unresolved finding summaries are `none`. `cannot verify`, `not in scope`, a substring candidate match, or an open/blocking finding does not become a pass because the file is referenced by state.

### Finding handling

Classify findings by consequence:

- **Critical:** exploitable security/privacy issue, data loss/corruption, money error, production outage risk, or fundamental spec violation. Stop the affected work.
- **Important:** correctness, maintainability, observability, test-integrity, or rollout defect that should be fixed before proceeding.
- **Minor:** non-blocking local improvement with no load-bearing downstream impact.
- **Question:** insufficient evidence or an ambiguity requiring a decision.

For each finding, record disposition: fixed with evidence, rejected with technical rationale, deferred with owner/trigger, or blocking. Reconcile the finding bodies with the Critical, Important, blocking, and unresolved summaries; a clean summary cannot hide an open finding in the body. A silent discard is not a disposition.

Use scoped re-review after a fix. Bound fix/re-review rounds as defined in `execution-and-recovery.md`; repeated failure is a signal to change context, implementer, task shape, or design—not to run the same loop indefinitely.

## 5. Maintainability review

Review the qualities that fast deterministic checks cannot establish:

### Change locality

- Does one business decision live in one authoritative place?
- Would a future variation require edits in many unrelated modules?
- Did the change introduce shotgun surgery or duplicate policy?

### Boundaries and dependencies

- Are domain decisions separated from framework, transport, and persistence details where practical?
- Are dependencies explicit and replaceable at the boundary?
- Do public interfaces expose the smallest stable contract?

### Control flow and invariants

- Can a reviewer follow the happy path and failure paths without reconstructing hidden state?
- Are authorization, idempotency, ordering, retry, and consistency invariants enforced at the correct boundary?
- Are errors descriptive and intentionally mapped at service/job boundaries?

### Scope and deletion

- Is every new abstraction justified by current requirements?
- Did the agent add speculative options, generic helpers, compatibility layers, or comments instead of simplifying code?
- Can code be removed or folded into an existing cohesive module?

### Tests as design feedback

- Do tests assert real behavior rather than mock choreography?
- Would the regression test fail if the production change were reverted?
- Are difficult test setups revealing excessive coupling or an unclear interface?

### Human code contact

For standard and full work, a responsible human must retain a reviewable path through the code. Optimize the artifact for review—small slices, clear file-tree diff, call-stack changes, and explicit invariants. Automated reviewers supplement; they do not erase the need for accountable human judgment on maintainability.

## 6. Final-candidate verification

Freeze a candidate identity before final verification: commit SHA, patch checksum, or explicit base/head plus dirty-state inventory.

Then run, as applicable:

1. Focused behavioral and regression tests.
2. Type checking, linting, formatting verification, and build.
3. Affected integration/contract/end-to-end suites.
4. Full required CI-equivalent checks.
5. Security and privacy checks for changed trust boundaries.
6. Migration compatibility and rollback rehearsal.
7. Observable product demonstration.
8. Independent whole-change review.
9. Documentation and runbook checks.

Read the complete outputs and exit codes. Record failures honestly. If fixes change the candidate, identify which evidence became stale and rerun it.

### Requirements reconciliation

Before calling work complete, map each approved requirement and non-goal to one of:

- Implemented and evidenced.
- Intentionally excluded by the approved scope.
- Blocked with reason and owner.
- Deferred with explicit approval and follow-up trigger.

Passing tests without this reconciliation does not establish scope completion.

## 7. Rollout and rollback

Design release operations during architecture, not after implementation.

### Rollout contract

Record:

- Release owner and required approver.
- Deployment order and compatibility window.
- Configuration and secret names, never values.
- Feature flag owner, default, scope, expiry/removal trigger.
- Canary population and expansion steps.
- Health metrics, logs/traces, business invariants, and observation window.
- Abort thresholds and exact action.
- Support/on-call communication when applicable.

Prefer an expand/contract sequence for schemas and public contracts:

1. Add backward-compatible capability.
2. Deploy readers/writers that tolerate old and new forms.
3. Backfill or migrate with bounded, observable work.
4. Switch traffic or behavior gradually.
5. Remove the old path only after the compatibility window and evidence permit it.

### Rollback contract

Record separately:

- How to stop new effects immediately.
- Which application version/configuration can be restored.
- Whether old code remains compatible with new data.
- What data or external effects cannot be reversed automatically.
- Reconciliation or compensating actions.
- Who may authorize those actions.
- How rollback success is observed.

“Revert the commit” is not a rollback plan when the change affects schemas, queues, caches, money, email, webhooks, third-party APIs, or user-visible state.

## 8. External side effects

Classify each side effect:

- **Reversible:** can be undone deterministically without loss.
- **Disable-only:** future effects can stop, but completed effects remain.
- **Compensatable:** cannot be undone; requires a new explicit action such as refund, correction, or notification.
- **Irreversible:** deletion, disclosure, or physical/external effect cannot be recovered.

For retried work, define stable idempotency scope, deduplication storage, atomicity boundary, retry response, expiration, and concurrency behavior. For webhooks and queues, assume duplicates, delays, reordering, partial processing, and poison messages unless the provider contract proves otherwise.

External mutation requires explicit authority. Researching documentation or reading configuration does not authorize sending email, charging money, deploying, merging, deleting data, enabling flags, or modifying production. Encode each environment as `{authorized: <boolean>, scope: <bounded description>}` in the current approval envelope; prose containing the word “approved” is not a machine authorization bit. Authority is temporal: for ordinary staging/production action, the current envelope approval and any required human review/attestation must precede the E4 `Action at`. A later approval cannot retroactively authorize a mutation.

### Queue containment and replay

Before pausing, seeking, restarting, redriving, purging, acknowledging, or replaying queue work, record:

- broker/service, topic/queue, consumer group, partitions/shards, and exact environment;
- producer and consumer deployment/config identities;
- acknowledgement/visibility semantics, retry policy, DLQ/redrive policy, retention, ordering, and in-flight behavior;
- starting offsets/receipt handles, backlog count/age, in-flight estimate, and a timestamped inventory hash when available;
- containment action, owner, expected signal, and proof it will not acknowledge, reorder, or auto-replay suspect work;
- quarantine namespace, access owner, retention/expiry, and reconciliation responsibility.

Replay requires a separately approved plan naming the fixed candidate, stable idempotency scope, deduplication ledger and its integrity check, event cutoff/inclusion rule, dry-run inventory, batch/concurrency limits, checkpoints, success/abort signals, and observation window. Preserve an append-only record of every replayed event/batch and outcome under `evidence/replays/<execution-id>.jsonl` or the repository's existing immutable operations ledger, and link it from `05-release.md`. If any message's prior effect is unknown, reconcile it before replay or keep it quarantined; do not assume a retry is safe because the handler is intended to be idempotent.

### Migration execution and restart

For every backfill or migration execution, maintain an append-only ledger under `evidence/migrations/<execution-id>.jsonl` or the repository's existing migration system, link it from `05-release.md`, and include:

- execution ID; code, schema, and configuration versions; environment; operator; approval;
- exact tenant/partition/range scope and exclusion rule;
- transaction/commit boundary, batch order/concurrency, checkpoint format, resume token, and code version that can consume it;
- idempotency/deduplication invariant and integrity check;
- dry-run counts/checksums/samples and expected before/after invariants;
- each completed batch, timestamps, counts/checksums, retries, failures, and unknown partial effects;
- abort threshold, stop mechanism, rollback or compensation, and reconciliation owner;
- restart proof: why completed work will not repeat incorrectly, how partial work is detected, and how the resume point is verified against durable state.

Never resume solely from a process-local counter, log line, or operator memory. If checkpoint or dedupe integrity is uncertain, stop and reconcile before another write.

### Generic data ownership and contamination reconciliation

For cross-tenant writes, corrupted ownership, or any migration whose prior effects are uncertain, keep `evidence/data-reconciliation/<execution-id>.jsonl` (or the existing audited data-repair system) and link it from the incident/release artifact. Each row records a scrubbed record/range identifier, expected tenant/owner and observed tenant/owner, source and target version, evidence used to classify the row, correction/compensation decision, approver, mutation idempotency key or repair batch, actor/timestamps, verification result, and notification/privacy/legal owner when applicable. Unknown rows stay open and block unsafe restart; aggregate counts do not prove that every contaminated row was found or repaired.

### Money-like effects and reconciliation

For charges, refunds, payouts, credits, quotas, or entitlements, distinguish requested, authorized, captured/committed, settled, reversed, and failed states. Reconcile the application's ledger against the provider/system of record using stable operation and provider IDs. A compensating action needs its own idempotency key, authorization, audit record, retry policy, and outcome verification. Name the financial approver, reconciliation owner, customer/support communication owner, and any compliance escalation; do not infer that a code rollback reverses completed effects.

Keep an append-only record under `evidence/reconciliation/<execution-id>.jsonl` or the existing audited finance/ledger system, and link it from the incident/release artifact. Each entry records a scrubbed logical operation ID, internal ledger state/version, provider/system ID and observed state, discrepancy classification, intended compensation, compensation idempotency key, approver, actor, timestamps, result, and verification evidence. Never place PANs, bank details, secrets, or unnecessary PII in the workflow artifact. Unknown or disputed rows remain open; do not batch-refund or mark reconciliation complete from aggregate counts alone.

### Operational-obligation closure

Represent queue replay, migration, data reconciliation, and money reconciliation in the canonical `operational_obligations` registry even when the answer is “not applicable.” Before `release-candidate`, each entry is either `not-applicable` with a concrete task-specific rationale or `complete` with its real, non-empty append-only ledger linked from `05-release.md` or the Incident artifact. A ledger uses the exact header/entry/summary JSONL contract in `artifact-contracts.md`; an empty file, prose stub, or aggregate without per-entry disposition cannot close an obligation. During containment, an obligation may remain `blocked` only with a named owner and active blocker; unknown prior effects never become `not-applicable` to make the release state advance.

## 9. Production proof boundaries

State exactly which environment was verified:

- Local implementation with mocks or fixtures.
- Provider sandbox/test mode.
- Staging or ephemeral environment.
- Deployed production candidate.
- Production behavior observed after enablement.

If production access is unavailable, produce the highest honest local artifact and an operator checklist. Call Full/Incident work a `release-candidate` only after candidate-matched E3 is complete (Standard requires its candidate-matched E2 boundary); otherwise label it `planning`, `unmitigated`, `contained`, or `local-candidate`. Do not claim that secrets, provider dashboards, live data variants, deployment order, canary behavior, alerts, or rollback were verified. `production-observed` requires current production authorization, exact Execution/Release candidate/base/head lineage, a non-empty candidate-matched E4 record with concrete identities, `Action at`, an exact interval, and `Outcome: observed`, closed operational obligations, and accountable-human review; a path to an empty file, `unavailable` identity, unrelated deployment, or self-asserted evidence is not proof. Incident-mode history covers the E4 action and complete observation interval under ordinary or break-glass authority. If break glass was used, that same E4 record also binds its exact authorization ID and action, and the action plus observation interval fall inside the authorization window; post-containment human review is complete by `post_review_due_at` before `production-observed` can be claimed.

When another person must complete the proof, give a sendable checklist with expected signals and abort criteria. Compare the honest `release_state` to `requested_release_state`. If the requested boundary has not been reached, keep the `release` phase `blocked`, add an `active_blocker` naming the required operator action, and keep the current honest `release_state`; do not invent an `awaiting-operator` phase status or mark the workflow `complete` at a weaker boundary.

## 10. Completion contract

Completion requires all applicable conditions:

- Approved scope reconciled line by line.
- Final candidate identified and unchanged since required checks.
- Required evidence tier satisfied with fresh results.
- Critical and Important findings resolved or explicitly blocking.
- Deferred items have owner and trigger.
- User-owned worktree changes reconciled and untouched unless authorized.
- Docs and public interfaces updated.
- Rollout, rollback, and operational ownership recorded where applicable.
- Queue, migration, data, and money obligations explicitly closed or honestly blocked at a non-complete boundary.
- Final handoff distinguishes implemented, verified, deployed, and production-observed states.

Use this final summary shape:

```markdown
## Outcome
<What is now true for the user.>

## Candidate
<base/head, commit, patch, or changed-file identity>

## Evidence
- `<command>` — <result>
- <observable check> — <result>
- Review — <verdict and unresolved findings>

## Release state
<local | release candidate | staged | deployed | production observed>

## Residual risk and external steps
- <risk/step, owner, trigger>

## User-owned changes
<how pre-existing work was preserved and reconciled>
```

No fresh evidence means no completion claim. Confidence, prior runs, agent reports, and partial checks are not substitutes.
