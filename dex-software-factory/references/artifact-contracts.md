# Software Factory Artifact Contracts

Use this reference when creating, resuming, reviewing, invalidating, or handing off Standard, Full, or Incident work. These artifacts are the durable control plane; chat messages summarize them but never replace them.

## Contents

1. Workflow-directory selection
2. Directory contract
3. Canonical ownership
4. Machine-readable state
5. Approval envelope
6. Decision log
7. Evidence ledger
8. Risk ledger
9. Product contract
10. Architecture contract
11. Program-design contract
12. Slice-plan and slice-evidence contracts
13. Review contract
14. Release and rollback contract
15. Handoff contract
16. Incident contracts
17. Resumption and invalidation
18. Compact Standard-lane example

## 1. Workflow-directory selection

Choose exactly one workflow directory (the feature-specific directory, not its parent) in this precedence order:

1. Path explicitly requested by the user.
2. Path required by repository instructions.
3. Existing repository convention for active implementation plans.
4. `.plans/<feature-slug>/`.

The directory containing `factory-state.json` is canonical. Do not append the feature slug a second time or create a competing tree to satisfy another tool's default. When a tool expects a different path, point it at the workflow directory or use a temporary derived artifact whose provenance names the canonical source.

Fast-lane work has no factory-state directory. It keeps intent, changed scope, RED disposition, checks, and exact-diff review in the repository's existing task record/final handoff. If work cannot finish as that bounded unit or needs restartable approval/state, it routes to Standard.

## 2. Directory contract

Create only artifacts required by the chosen lane:

```text
<workflow-directory>/
├── factory-state.json          # machine-readable workflow state
├── 00-brief.md                 # outcome, constraints, route, approval envelope
├── 01-product.md               # Full, or when product decisions exist
├── 02-architecture.md          # Full, or when system decisions exist
├── 03-program-design.md        # Full, or when code-shape decisions exist
├── 04-slices.md                # ordered vertical slice contracts
├── 05-release.md               # rollout, rollback, operator checks
├── combined-plan.md            # Standard may replace 01–04 with this file
├── decisions.md                # append-only supersedable decisions
├── risks.md                    # active and resolved risk ledger
├── handoff.md                  # latest restartable checkpoint
├── investigations/            # bounded read-only research outputs
├── slices/                     # one execution/evidence report per slice
├── reviews/                    # scoped and whole-change review reports
└── evidence/                   # raw or summarized command/output artifacts
```

Standard work minimally uses `00-brief.md`, `combined-plan.md`, `factory-state.json`, and `handoff.md`, then adds slice evidence and review records as work occurs. A compact `combined-plan.md` may contain versioned Decisions, Risks, and Slices sections. Split those into `decisions.md`, `risks.md`, or `04-slices.md` when entries multiply, invalidation history matters, several sessions/agents need append-only ownership, or the combined file stops being easy to review. Use `05-release.md` only when release operations matter. State always names the canonical location so the same decision is not maintained twice. The helper therefore initializes all four Standard decision phases to `combined-plan.md` and Execution to `slices/`; if the plan is later split, update those locators in the same state transition.

Full work normally uses the numbered phase artifacts. Incident work uses `00-brief.md`, `investigations/incident-<timestamp>.md`, `slices/mitigation.md`, `05-release.md`, and `handoff.md`, followed by a Standard or Full durable-fix plan. Incident initialization records the exact UTC-stamped investigation path as the Architecture locator and `slices/mitigation.md` as the Execution locator; do not replace them with generic numbered design/evidence paths.

## 3. Canonical ownership

Assign one primary controller as the only writer of:

- `factory-state.json`;
- the current approval envelope;
- numbered phase documents and `combined-plan.md`;
- `decisions.md` and `risks.md` dispositions;
- integrated slice status;
- completion and release state.

Subagents and other workers write only their assigned files under `investigations/`, `slices/`, `reviews/`, or `evidence/`. A worker report may recommend a state transition; the controller verifies it and performs the transition.

Every artifact begins with this identity block:

```markdown
# <Artifact title>

- Feature: <name>
- Slug: <feature-slug>
- Artifact version: <integer, starting at 1>
- Status: <draft | proposed | approved | invalidated | verified | superseded>
- Owner: <controller or assigned worker>
- Candidate/base: <commit, branch, patch id, or N/A>
- Depends on: <artifact names and versions, or none>
- Updated at: <UTC timestamp>
```

Use a new artifact version when a load-bearing decision changes. Preserve the prior version in version control or the decision log; do not silently reinterpret an old approval.

## 4. Machine-readable state

Initialize state with the bundled helper:

```bash
python3 <this-skill>/references/scripts/factory_state.py init \
  <workflow-directory> \
  --feature "<feature name>" \
  --lane <standard|full|incident>
```

After the envelope and decision files are final, generate (do not hand-type) an approval's immutable basis:

```bash
python3 <this-skill>/references/scripts/factory_state.py approval-basis \
  <workflow-directory> \
  --scope approval_envelope \
  --scope product \
  --scope architecture \
  --artifact 01-product.md=v1 \
  --artifact 02-architecture.md=v1 \
  --json
```

Repeat `--scope SCOPE_ID` and `--artifact PATH=VERSION` for the exact authority and packet being approved, then copy every emitted field into that approval entry. `scope_sha256` binds the sorted, duplicate-free scope list so later edits cannot silently expand authority.

`factory-state.json` is a locator and consistency ledger, not a prose design document. The abridged example below shows the field contracts; a real file keeps all six phase keys generated by the helper.

```json
{
  "schema_version": 4,
  "feature_name": "Team plan upgrades",
  "slug": "team-plan-upgrades",
  "lane": "full",
  "active_mode": "normal",
  "release_state": "planning",
  "requested_release_state": "production-observed",
  "candidate_lineage": {"candidate": null, "base": null, "head": null},
  "incident_record": null,
  "created_at": "2026-08-07T20:00:00Z",
  "updated_at": "2026-08-07T20:00:00Z",
  "approval_envelope": {
    "version": 1,
    "approval_id": "approval-product-and-envelope-v1",
    "autonomous_actions": ["read-only research", "focused verification"],
    "human_decisions": ["billing semantics", "production enablement"],
    "stop_conditions": ["security uncertainty", "invalidated architecture"],
    "review_cadence": "after each load-bearing slice",
    "retry_budget": 3,
    "review_loop_budget": 2,
    "environment_boundary": {
      "local": {"authorized": true, "scope": "approved plan edits and focused verification"},
      "test_sandbox": {"authorized": true, "scope": "isolated billing fixtures only"},
      "staging": {"authorized": false, "scope": "named operator approval required"},
      "production": {"authorized": false, "scope": "not authorized"}
    },
    "expires_when": [
      "an approved decision is invalidated",
      "the environment changes materially",
      "the user revokes or replaces the envelope"
    ]
  },
  "phases": {
    "product": {
      "status": "approved",
      "depends_on": [],
      "artifact": "01-product.md",
      "not_needed_reason": null,
      "approval_id": "approval-product-and-envelope-v1",
      "candidate_id": null,
      "evidence": [],
      "review_ids": []
    },
    "architecture": {
      "status": "proposed",
      "depends_on": ["product"],
      "artifact": "02-architecture.md",
      "not_needed_reason": null,
      "approval_id": null,
      "candidate_id": null,
      "evidence": [],
      "review_ids": []
    }
  },
  "approvals": {
    "approval-product-and-envelope-v1": {
      "scope": ["approval_envelope", "product"],
      "scope_sha256": "<sha256 of canonical sorted scope list>",
      "approved_by": "user",
      "approved_at": "2026-08-07T20:30:00Z",
      "evidence": "User approved Product v1 in task conversation.",
      "envelope_version": 1,
      "envelope_sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "artifacts": [
        {
          "path": "01-product.md",
          "version": "v1",
          "sha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        }
      ]
    }
  },
  "slices": [],
  "active_blockers": [],
  "operational_obligations": {
    "queue_replay": {"status": "undetermined", "rationale": "Not yet assessed.", "ledger_paths": []},
    "migration": {"status": "undetermined", "rationale": "Not yet assessed.", "ledger_paths": []},
    "data_reconciliation": {"status": "undetermined", "rationale": "Not yet assessed.", "ledger_paths": []},
    "money_reconciliation": {"status": "undetermined", "rationale": "Not yet assessed.", "ledger_paths": []}
  },
  "break_glass": null,
  "history": [
    {
      "at": "2026-08-07T20:00:00Z",
      "event": "workflow_initialized",
      "detail": "Initialized full lane."
    }
  ]
}
```

All six phase keys remain present: `product`, `architecture`, `program_design`, `slice_plan`, `execution`, and `release`. Their dependency lists are the canonical graph generated by the helper, not editable suggestions. Mark a phase `not-needed` only with `not_needed_reason` plus the decision-log reason. Full may omit Product when no product decision exists; it never omits Architecture, Program Design, or Slice Plan.

The envelope is versioned and its `approval_id` must name an approval whose scope includes `approval_envelope` before any phase is approved or any implementation progresses. Every approval—current or historical—retains at least one immutable artifact path/version/content digest; an empty binding list is invalid. Product, Architecture, Program Design, Slice Plan, and Release approvals bind that phase's current artifact, whose `Artifact version` header must match the approval's semantic version. Changing authority, bytes, or semantic identity makes the old approval stale without erasing its historical binding. Phase statuses `approved`, `implementing`, `verified`, and `complete` retain the applicable decision approval. Execution and Release use `candidate_id`, `evidence`, and `review_ids` for integrated candidate and external-boundary proof; do not rely only on slice-level evidence for those claims.

Valid states are:

| State | Meaning |
|---|---|
| `not-needed` | The route intentionally omits this phase; reason recorded |
| `pending` | Required but not started |
| `researching` | Evidence is being collected; no decision proposed yet |
| `proposed` | Decision artifact is ready for its configured approval/review |
| `approved` | Named artifact version and scope have explicit approval |
| `implementing` | Approved work is changing the candidate |
| `blocked` | A named external decision, resource, authority, or safety condition prevents transition |
| `invalidated` | New evidence contradicts an assumption or approved decision |
| `verified` | Required evidence exists for the current candidate; release boundary may remain |
| `complete` | Completion contract, including requested release boundary, is satisfied |

`active_mode` is `normal` or `incident`. An incident may temporarily overlay an existing Standard/Full workflow without erasing its planning lane; `incident_record` names the timestamped linked investigation in either case. Before approval or implementation, set `requested_release_state` to the exact boundary the user asked this workflow to reach: `not-in-scope`, `contained`, `local-candidate`, `release-candidate`, `staged`, `deployed`, or `production-observed`. It may begin as `undetermined` only during discovery. A completed Release phase must meet that requested boundary; reaching a weaker state is an honest blocker or partial result, not completion. `release_state` is one of:

| Release state | Meaning |
|---|---|
| `not-in-scope` | Merge, deployment, and production release are explicitly outside the workflow |
| `planning` | Release consequences are being designed; no candidate claim exists |
| `unmitigated` | Active or credible near-term harm is not yet contained |
| `contained` | New harm is stopped or bounded; durable repair or recovery remains |
| `local-candidate` | A candidate exists with local/integrated evidence below E3 |
| `release-candidate` | The exact candidate satisfies E3 and awaits authorized release work |
| `staged` | Candidate is deployed only to staging or test release infrastructure |
| `deployed` | Production deployment occurred, but the required observation claim is incomplete |
| `production-observed` | E4 evidence confirms the deployed behavior for the stated window |

`local-candidate` requires an identified integrated Execution candidate and evidence. `release-candidate` and every later state additionally require candidate-matched integrated and clean slice review records plus an approved, hash-bound Release artifact. Full and Incident release candidates require E3. From `release-candidate` onward, `candidate_lineage` records exact `candidate`, `base`, and `head`, and Release/Execution/reviews must match all three; changed bytes become a new candidate. Every operational obligation must be `not-applicable` with a concrete rationale or `complete` with a linked append-only ledger. `staged`, `deployed`, and `production-observed` require machine-readable environment authorization and structured E4 provenance for deployment, configuration, rollout/canary, a `start=<UTC>; end=<UTC>` interval, operator, and timestamp. `contained` accepts only `Outcome: contained`; production observation accepts only `Outcome: observed`. Standard and Full work at staging or later also requires accountable-human whole-diff attestation; an automated review cannot satisfy it. Incident containment requires the same human review unless an exact, bounded break-glass record applies, and `production-observed` always requires the post-containment human review.

Each `slices` entry uses this complete control shape:

```json
{
  "id": "slice-1",
  "name": "Authorized proration preview",
  "status": "pending",
  "depends_on": [],
  "artifact": "slices/slice-1-proration-preview.md",
  "approval_id": null,
  "candidate_id": null,
  "evidence": [],
  "review_ids": []
}
```

Before a slice enters `implementing`, `review-pending`, `verified`, or `complete`, `approval_id` names an approval whose scope includes the slice ID, `slice_plan`, or `execution`. `review-pending` means implementation and passing E1+ evidence are complete inside an approved review batch; it may satisfy a dependent slice's execution dependency only when the envelope permits batching, never when cadence says review after every slice. `verified` and `complete` require an exact `candidate_id` plus evidence paths; `complete` additionally requires a clean review. At most three slices may be open as `implementing`/`review-pending`; a batch review uses `Scope: slice-batch:<id>,<id>[,<id>]` with no duplicates and may be referenced by each member. Full and Incident load-bearing slices require a non-implementing independent reviewer. Reviews are artifact IDs/paths, not prose verdicts embedded in state.

Execution cannot be `verified` or `complete` with an empty slice ledger. `verified` requires every slice to be `verified` or `complete`; `complete` requires every slice to be `complete`, which transitively requires its approval, candidate, evidence, and review record. This prevents a phase label from becoming a completion claim without the durable proof it is supposed to summarize.

The schema-v4 helper's CLI validation is filesystem-aware. Every artifact locator is checked for relativity and containment even while pending, researching, or blocked; materialized artifacts, approvals, evidence, reviews, ledgers, revalidation/preservation evidence, and required brief/handoff files must exist as contained regular files, and symlinks—including workflow-directory ancestors—are rejected. It verifies substantive required sections/fields, hashes plus semantic versions, exact candidate/base/head, claim-specific evidence outcomes and machine-valid E4 action/interval provenance, whole-change/slice/batch review scope, fail-closed review-body findings against summaries, reviewer independence, and human attestation bound to a later `human_diff_review` approval of the exact review file. The binding is structural; external identity still comes from preserved user/change-request provenance. Pure in-memory `validate_state` remains structural; `status` and `validate` add on-disk checks.

Each `active_blockers` entry names the exact resume predicate:

```json
{
  "id": "blocker-1",
  "scope": ["architecture", "slice-2"],
  "reason": "Tenant-scoped idempotency invariant is disproven.",
  "owner": "billing architecture owner",
  "blocked_at": "2026-08-07T21:00:00Z",
  "resume_when": "Architecture v2 is approved and dependent slices are revalidated."
}
```

Keep only unresolved blockers in this array. On resolution, remove the entry only after appending a history event with the evidence and newly unblocked scope.

Every phase or slice whose status is `blocked` must have an active blocker naming that exact scope. Conversely, a scope covered by an active blocker cannot be `approved`, `implementing`, `review-pending`, `verified`, or `complete`. Every active blocker has an unresolved `blocker_added` event; resolution evidence is a real contained artifact before `blocker_resolved` removes it. History starts with `workflow_initialized`, uses a closed event vocabulary with ISO-UTC, non-decreasing timestamps, and explains every non-initial phase/slice/release/mode value. Only `scope_revalidated` with existing resolution evidence and a current approval issued after invalidation clears that scope. Arbitrary notes or status strings never clear either condition.

Every `phase_status_changed` event entering `approved`, `implementing`, `verified`, or `complete`, and every `slice_status_changed` event entering an active or terminal slice state, carries the immutable `approval_id` that already authorized the transition. Its `approved_at` is no later than the transition; later approval cannot rewrite history. A non-Incident lane entering Incident mode records `incident_record` on the `normal -> incident` event. Retaining that record after recovery requires the complete `normal -> incident -> normal` chain, so an incident artifact cannot be injected after the fact.

Every state transition appends a `history` record. Status/release transitions must be adjacent legal edges rather than invented jumps. Terminal workflows also record every used approval, evidence path, and review path with `approval_recorded`, `evidence_recorded`, and `review_recorded` events. `at`, `event`, and `detail` are required; include the applicable control fields:

```json
{
  "at": "2026-08-07T21:00:00Z",
  "event": "phase_status_changed",
  "scope": ["architecture"],
  "from": "approved",
  "to": "invalidated",
  "artifact": "02-architecture.md#v2",
  "evidence": ["investigations/idempotency-reproduction.md"],
  "detail": "Cross-tenant duplicate write disproved Architecture v1."
}
```

Do not delete or rewrite approvals/history to make current state look linear. Required decision phases move through `pending/researching -> proposed -> approved` before implementation. Evidence may move active work to `blocked` or `invalidated`; resumption returns it to the earliest valid state after the named predicate/approval. An upstream invalidation traverses the dependency graph: affected descendants require their own later revalidation evidence and post-invalidation approval. Preserve an apparently unaffected descendant only by recording `preserved_scope` and `preservation_evidence` on the invalidation. `verified -> complete` is allowed only when the completion boundary is satisfied. New evidence may invalidate even `verified` or `complete` work.

Validate state before resumption, phase approval, release readiness, and completion:

```bash
python3 <this-skill>/references/scripts/factory_state.py validate <workflow-directory>
```

### Operational obligation registry

The four `operational_obligations` entries prevent a release packet from silently omitting an applicable queue replay, migration, contamination repair, or money reconciliation duty. Each has:

```json
{
  "status": "undetermined | not-applicable | planned | blocked | complete",
  "rationale": "Concrete task-specific reason.",
  "ledger_paths": ["evidence/<operation>/<execution-id>.jsonl"]
}
```

Before `release-candidate`, every entry is either `not-applicable` or `complete`; `complete` requires a real append-only ledger linked from the Release/Incident control artifact. During containment, `blocked` is allowed only with an active blocker scoped to that obligation or Release. Unknown/disputed queue, data, migration, or money effects remain blocked rather than being converted into `not-applicable`.

A complete ledger is non-empty JSONL with at least one item-level entry. Its first record is the immutable execution envelope and its last record is the terminal reconciliation summary. The named approval is current-envelope-bound, explicitly covers the obligation or Release, and strictly predates `started_at`:

```jsonl
{"record_type":"execution","schema_version":1,"obligation":"money_reconciliation","execution_id":"recon-20260807-1","candidate":"candidate-final","environment":"production","approval_id":"approval-recon-1","started_at":"2026-08-07T20:00:00Z","input_manifest_sha256":"<64 lowercase hex>"}
{"record_type":"entry","operation_id":"op-1","provider_id":"provider-1","internal_state":"settled","provider_state":"settled","disposition":"matched","verification":"provider and application ids agree","at":"2026-08-07T20:05:00Z"}
{"record_type":"summary","execution_id":"recon-20260807-1","status":"complete","completed_at":"2026-08-07T20:10:00Z","processed_count":1,"succeeded_count":1,"failed_count":0,"unresolved_count":0,"result_sha256":"<64 lowercase hex>"}
```

Queue-replay entries carry concrete `message_id`, `batch_id`, `idempotency_key`, `outcome`, and `at`; the only closing outcomes are `replayed`, `deduplicated`, or `skipped-idempotent`. Migration entries carry concrete `range_id`, checkpoint, non-negative before/after counts, `at`, and one of `migrated`, `already-migrated`, or `verified-no-change`. Data-reconciliation dispositions are `matched`, `corrected`, or `compensated`; money-reconciliation dispositions are `matched`, `compensated`, `refunded`, or `reversed`. Free-form negations such as `not replayed`, `not migrated`, `not corrected`, or `not compensated` never count as success. Entry timestamps fall within the execution interval and remain ordered. A `complete` summary has zero failed/unresolved rows and its processed/succeeded counts exactly reconcile to the entry records. A header/summary pair with no entries, one-line assertion, empty file, aggregate without item identity, failed row, or ledger whose candidate/approval does not match current state cannot close the obligation.

Item identity is unique across all linked ledgers for the same obligation: queue uses `(message_id, batch_id, idempotency_key)`, migration uses `(range_id, checkpoint)`, data reconciliation uses `(record_id, expected_owner)`, and money reconciliation uses `(operation_id, provider_id)`. `input_manifest_sha256` is SHA-256 over canonical JSONL containing only those identity fields in entry order; `result_sha256` is SHA-256 over the complete canonical entry records. Canonical JSON uses sorted keys, compact separators, UTF-8, and one trailing newline per record. Repeated identities or arbitrary digest strings cannot inflate reconciled counts.

## 5. Approval envelope

Write the envelope in `00-brief.md` using this positive contract:

```markdown
# Brief — <feature>

<standard artifact identity block>

- Requested release boundary: not-in-scope | contained | local-candidate | release-candidate | staged | deployed | production-observed

## Approval envelope v<N>

### Outcome and scope
- Outcome: <observable result>
- Included: <bounded list>
- Non-goals: <bounded list>
- Expires when: <deadline, artifact invalidation, environment drift, or user revocation>

### Agent may proceed autonomously with
- <read-only research>
- <specific local edits/tests/services>
- <number or cadence of approved slices>
- <bounded delegation scopes>

### Human/operator decision is required for
- <unresolved product policy>
- <architecture/risk acceptance>
- <destructive, external, costly, or production action>

### Review cadence
- <after every load-bearing slice | after 1–3 small slices | final candidate>
- Evidence tier: <E1 | E2 | E3 | E4>
- Implementation retry budget: <positive count; a retry must change the hypothesis>
- Fix/re-review budget: <positive count before structural escalation>

### Stop conditions
- Signal: <observable condition> -> Action: <pause/contain/invalidate> -> Resume when: <evidence or approval>

### Environment boundary
- Local: authorized=<true|false>; scope=<allowed actions>
- Test/sandbox: authorized=<true|false>; scope=<actions and namespace>
- Staging: authorized=<true|false>; scope=<bounded action or prohibition>
- Production: authorized=<true|false>; scope=<bounded action and named operator or prohibition>
```

Record envelope approval in `factory-state.json` with `envelope_version`, the canonical `envelope_sha256` computed without the circular `approval_id`, and `artifacts[]` entries containing `path`, semantic `version`, and lowercase SHA-256. A later envelope can expand or narrow authority, but it does not retroactively authorize earlier actions. Re-hash and obtain a new approval after any authority or approved-artifact change. Approval records are append-only: the validator re-hashes mutable canonical files only for approvals currently bound by the envelope, a phase, or a slice. Historical approvals retain their recorded path/version/hash as provenance and are not falsely compared with later bytes at the same canonical path.

## 6. Decision log

Keep `decisions.md` append-only. Use one entry per load-bearing decision:

```markdown
## D-<NNN> — <decision title>

- Status: proposed | approved | superseded | rejected
- Phase: product | architecture | program_design | slice_plan | release
- Artifact/version: <name vN>
- Decided at: <UTC timestamp>
- Decided by: <user, operator, or named owner>
- Evidence: <source paths, reproduction, measurement, or external primary source>
- Decision: <one unambiguous statement>
- Why: <reason tied to outcome/invariants>
- Alternatives considered: <option and consequence>
- Consequences: <cost, coupling, operational effect>
- Revisit trigger: <observable condition>
- Supersedes/superseded by: <decision id or none>
```

Assumptions that have not been approved remain assumptions, not decisions. Give each a validation method and deadline before it becomes load-bearing.

## 7. Evidence ledger

Store raw outputs in `evidence/` when they are large. Reference them from the phase or slice report using:

```markdown
## E-<NNN> — <claim tested>

- Candidate: <exact candidate id, identical to state>
- Evidence level: E0 | E1 | E2 | E3 | E4
- Observed at: <second-resolution UTC timestamp>
- Command or source: <exact command, procedure, dashboard, or immutable source>
- Outcome: pass | contained | observed
- Expected signal: <what would prove or disprove the claim>
- Result detail: <exit code, counts, safe observation>
- Supports: <specific claim only>
- Does not establish: <maintainability, production configuration, etc.>
- Freshness invalidated by: <candidate, dependency, configuration, data, or environment change>
- RED or baseline: <required for E2+: pre-change failure or approved N/A reason>
- Focused checks: <required for E2+>
- Integration or contract checks: <required for E2+>
- Observable demonstration: <required for E2+>
- Affected regression checks: <required for E2+>
- Full required checks: <required for E3+>
- Migration or compatibility: <required for E3+>
- Security or failure modes: <required for E3+>
- Rollout rehearsal: <required for E3+>
- Rollback rehearsal: <required for E3+>
- Environment: <required for E4: staging | production>
- Deployment: <required for E4: immutable deployment identity>
- Configuration: <required for E4: relevant config/flag/schema identity>
- Canary or rollout: <required for E4: cohort and progression>
- Action at: <required for E4: second-resolution UTC timestamp before or at observation start>
- Observation window: <required for E4: start=YYYY-MM-DDTHH:MM:SSZ; end=YYYY-MM-DDTHH:MM:SSZ>
- Operator: <required for E4: named actor/role>
- Action: <required when break glass was used: exact action from state>
- Break-glass authorization: <required when used: exact break_glass.id>
- Raw artifact: <relative path or none>
```

Evidence must be attributable to the exact candidate and name reproducible proof rather than a self-assertion. E1+ requires the five common detail fields, E2+ adds focused/integrated behavior proof, and E3+ adds the full required verification/compatibility/security/rollout/rollback packet. Execution and slice completion require `Outcome: pass`; `contained` cannot masquerade as passing implementation evidence. E4 identities must be concrete—`unavailable` is not provenance—and `Observed at` is at or after the interval end. Use `contained` only for a containment claim and `observed` for staged/deployed/production-observed claims; neither is interchangeable with a passing E3 candidate record. A previous green run becomes stale when relevant code, configuration, data, dependencies, or environment changes.

## 8. Risk ledger

Use `risks.md` for uncertainty with consequences:

```markdown
## R-<NNN> — <risk title>

- Status: open | mitigated | accepted | realized | transferred
- Category: product | correctness | security | privacy | data | external | operations | maintainability
- Trigger: <observable event>
- Impact: <users/data/money/service/review cost>
- Likelihood basis: <evidence or explicitly qualitative>
- Prevention: <design/control>
- Detection: <test/metric/log/review>
- Mitigation/rollback: <exact action>
- Owner: <person or role>
- Must resolve before: <phase/slice/release boundary>
- Residual risk and acceptance: <decision id or none>
```

Do not convert missing evidence into a low-likelihood rating. Mark it unknown and assign a research or proof action.

## 9. Product contract

For Full work, the helper enforces the template's phase-specific review surfaces rather than only headings and word count: Product exposes outcome/measure and Given/when/then acceptance behavior; Architecture exposes ownership, consistency/idempotency, trust, failure, and rollback contracts; Program Design exposes diff-form code shape, types, invariants, behavior tests, and maintainability; Release exposes state, observation, abort, containment, and an executable checklist. This is structural completeness, not semantic judgment. The named approver and reviewers remain responsible for whether the content is correct and task-specific.

`01-product.md` is complete when a reviewer can determine what should be true for the user without inferring technical design.

Required sections:

```markdown
## User and problem
<Persona and pain in user terms.>

## Outcome and success evidence
- Desired outcome: <observable user result>
- Measure: <metric, support signal, or acceptance observation>
- Baseline/target: <values when available; otherwise how they will be established>

## Journey and states
<Main path plus empty/loading/failure/cancel/recovery behavior.>

## Acceptance criteria
- Given <state>, when <action>, then <observable behavior>.

## Product semantics requiring approval
- <policy choice the implementation must not invent>

## Non-goals
- <explicitly excluded behavior>

## Mockups
- <relative path and question resolved, or “not needed”>

## Open feasibility questions
- <question, bounded research method, owner>
```

For refactors and internal reliability work with no meaningful product decision, mark Product `not-needed` and name the invariant or operational outcome in `00-brief.md`.

## 10. Architecture contract

`02-architecture.md` is complete when system ownership, contracts, failure behavior, and operational consequences are explicit and grounded in current evidence.

Required sections:

```markdown
## Current-state evidence
- <path/symbol/command> -> <fact>

## Proposed system fit
<Components touched, ownership, and dependency direction.>

## End-to-end flow
<Sequence diagram or numbered call order including failure paths.>

## Contracts
- <route/event/function> request/input -> response/output -> stable errors

## Data and invariants
- Ownership:
- Schema/query shapes:
- Consistency/ordering/idempotency:
- Migration/backfill/compatibility:

## Trust boundaries
- Identity source, authorization, tenancy, privacy, redaction, abuse cases.

## Reliability and operations
- Timeouts/cancellation/retries/degradation:
- Structured events/metrics/traces/alerts:
- Configuration and dependency versions:

## Rollout and rollback
- Deployment order, compatibility window, flags, canary, abort signals, compensation.

## Alternatives and least-confident decisions
- Option -> benefit, cost, rejection reason, revisit trigger.
```

Name environment-variable and secret identifiers, never values.

## 11. Program-design contract

`03-program-design.md` previews the implementation's shape without implementation bodies.

Required sections:

````markdown
## File-tree diff
```diff
 src/domain
+  feature.ts       # NEW — owns <one responsibility>
~  route.ts         # MODIFIED — wires <contract>; no domain policy
```

## Call-stack changes
```diff
 entrypoint
   handler
+    authorizeActor
+    featureService.execute
+      repository.applyInvariant
```

## Types and signatures
<Key types, functions, results/errors, units, and ownership. No bodies.>

## State transitions and invariants
- <from> + <event> -> <to>; forbidden transitions; atomicity boundary.

## Error and observability map
- Boundary -> expected domain error -> external error code -> wide-event fields.

## Test design
- Test name -> behavior -> production change that would make it fail.

## Maintainability review
- Change locality, dependencies, extension point, deliberate duplication, deletion opportunities.

## Least-confident decisions
1. <decision, evidence gap, how to challenge before code>
````

If a file is hard to name or carries several unrelated responsibilities, revise the design rather than hiding the problem behind a helper layer.

## 12. Slice-plan and slice-evidence contracts

`04-slices.md` defines dependency-ordered, observable vertical units. Every state slice uses the exact stable id named in the current hash-approved plan; broad `execution` approval cannot introduce an unnamed slice:

```markdown
## Slice <stable-slice-id> — <behavioral outcome>

- Depends on: <slice ids or none>
- User/system-visible result: <observable behavior>
- Invariant introduced/proven: <one statement>
- Included: <bounded behavior>
- Excluded: <later behavior>
- Expected files/boundaries: <list>
- Evidence tier: E1 | E2 | E3 | E4
- RED check: `<command>` -> <expected failure, or approved N/A reason>
- GREEN checks: `<commands>` -> <expected signals>
- Observable demonstration: <curl/browser/CLI/fixture>
- Review: <controller | independent | human, and cadence>
- Rollback/disable: <exact mechanism>
- Stop conditions: <slice-specific signals>
```

After implementation, create `slices/slice-<N>-<slug>.md`:

```markdown
# Slice <N> report — <name>

- Owner/workspace/base:
- Candidate head or patch:
- Files changed:
- Contract version:
- Implementation summary:
- RED evidence:
- GREEN and regression evidence:
- Observable result:
- Review verdict and finding dispositions:
- Rollback checked:
- Remaining uncertainty:
- Controller acceptance:
```

A slice becomes `complete` in state only when its evidence list is non-empty and its configured review contract is satisfied.

## 13. Review contract

Store each review under `reviews/`:

```markdown
# Review — <scope>

- Reviewer:
- Reviewer kind: accountable-human | specialist-human | independent-agent | controller
- Reviewer relationship: non-implementer | implementer | controller
- Reviewed at:
- Review type: spec | engineering | security | maintainability | release
- Scope: whole-change | slice:<id> | slice-batch:<id>,<id>[,<id>]
- Candidate/base/head: candidate=<exact id>; base=<exact id or not-applicable>; head=<exact id>
- Requirements/decision versions:
- Evidence inspected:
- Files/diff inspected:
- Human diff review required before: merge | enablement | release | not-required
- Human attestation evidence: attested:<approval-id> | pending | not-required

## Verdicts
- Spec compliance: pass | fail | cannot verify
- Engineering quality: pass | fail | cannot verify
- Release readiness: pass | fail | not in scope
- Critical findings: none | <comma-separated finding ids>
- Blocking findings: none | <comma-separated finding ids>
- Unresolved findings: none | <comma-separated finding ids>

## Findings
### F-<NNN> — <title>
- Severity: Critical | Important | Minor | Question
- Evidence: <file/line, behavior, command, or contract>
- Consequence:
- Required disposition:
- Status: open | fixed | rejected-with-rationale | deferred-with-owner | blocking

## Residual uncertainty
- <claim the review could not establish and who owns it>
```

An automated review artifact never satisfies the accountable-human requirement. A review supports a release claim only when candidate/base/head are exact, it is whole-change and engineering/release scoped, the reviewer is a non-implementer, applicable verdicts pass, and the structured finding bodies exactly reconcile with Critical/blocking/unresolved summaries. Every currently referenced candidate-matched whole-change review must be clean; one passing review cannot mask another referenced review's blocking or unresolved finding. Superseded review records remain in append-only history but leave the current phase's `review_ids` only after their findings are explicitly resolved in the controlling re-review. One qualified non-implementing accountable human may satisfy both independent and human review. Human attestation is valid only as `attested:<approval-id>` where that approval is recorded after `Reviewed at`, has scope `human_diff_review`, binds the exact review file/version/hash, and preserves external user/change-request provenance. The helper proves this internal binding, not the real-world identity of the actor.

The implementer does not pre-label findings as false positives. The controller records the final disposition with evidence.

## 14. Release and rollback contract

Use `05-release.md` whenever deployment, schema/configuration change, external side effect, or operator action matters:

```markdown
## Release state
- Current: not-in-scope | planning | unmitigated | contained | local-candidate | release-candidate | staged | deployed | production-observed
- Candidate/deployment identity:
- Owner and approver:

## Preconditions
- Required checks, migration compatibility, configuration names, dashboards, access.

## Rollout
1. <ordered step>
- Canary population:
- Observation window:
- Success signals:
- Abort thresholds:

## Rollback and containment
- Stop new effects:
- Code/config rollback:
- Data compatibility:
- External effects that remain:
- Compensating actions and authorized owner:
- Rollback success signals:

## Operator checklist
- [ ] <exact action> -> expected <signal>; abort if <condition>

## Production evidence
- <deployment, configuration, canary, health, and timestamp—or explicitly unavailable>
```

If production access is unavailable, use `release-candidate` only when E3 is actually complete; otherwise use `planning`, `unmitigated`, `contained`, or `local-candidate` as the evidence warrants. When production observation is part of the requested outcome, set the factory `release` phase to `blocked`, record the operator action in `active_blockers`, and provide the exact checklist and resume trigger.

Authority is temporal, not just present somewhere in the packet. For ordinary staging/production action, the current environment-authorizing envelope approval and any required accountable-human review plus immutable attestation strictly precede E4 `Action at`; the attestation itself is strictly later than `Reviewed at`. Final whole-change review follows the candidate-matched integrated evidence/freeze it claims to inspect. A review or approval recorded after mutation cannot retroactively authorize it. One E4 record carries the action and complete observation interval used for the claim; validators do not assemble action, identity, or authority from unrelated records.

## 15. Handoff contract

Overwrite `handoff.md` with the latest restartable checkpoint while preserving important history in state/decisions/evidence:

```markdown
# Handoff — <feature>

- Updated at:
- Controller:
- Route and current phase/slice:
- Requested outcome and non-goals:
- Approval envelope/version:
- Approved artifact versions:
- Candidate/base/head: candidate=<exact id>; base=<exact id>; head=<exact id>
- Branch/workspace:
- Release state:
- Initial dirty-state manifest:
- Agent-owned delta:
- Completed/active/invalidated/blocked work:
- Active workers and handoff paths:
- Evidence and reviews:
- Risks and blockers:
- External resources/processes and owners:
- Rollback/cleanup state:
- Exact next action and prerequisites:
- Stop conditions still active:
```

All nineteen handoff fields are required and substantive. `Updated at`, lane/mode in the route, envelope version, candidate/base/head, and release state match `factory-state.json` exactly. Any implementing, review-pending, blocked, invalidated, verified, or complete work requires a current brief and handoff; Incident mode requires them immediately. The next controller must be able to resume without reading prior chat.

## 16. Incident contracts

For a standalone incident, or an incident overlay on existing work, create `investigations/incident-<UTC-timestamp>.md` immediately on entering Incident mode; the incident record may not wait until containment or completion. It uses the standard artifact identity block and these substantive sections:

```markdown
# Incident — <observable harm>

## Identity and authority
- Detected/declared at:
- Lane and active mode:
- Parent workflow/state, if any:
- Severity: <organization rubric or explicitly provisional>
- Incident commander:
- Technical/operator owners:
- Approvers for production, data, money, and communication actions:
- Environments and actions currently authorized:

## Impact and invariant
- Observed user/data/system impact:
- Earliest/latest known occurrence:
- Affected and possibly affected scope:
- Safety/business invariant being violated:
- Facts, inferences, and unknowns kept separate:

## Preserved evidence
- Candidate/deployment/config identities:
- Logs/traces/metrics and timestamps:
- Queue/migration/provider snapshots:
- Redaction/privacy handling:
- Reproduction status:

## Containment decision
- Options considered and risks:
- Selected smallest reversible action:
- Operator and approval evidence:
- Expected containment signal:
- Abort/rollback trigger:
- Actual result and timestamp:

## Timebox and no-go gate
- External deadline/window:
- Reserved verification/review/rollback/operator/handoff time:
- No-go decision cutoff:
- Go predicates:
- Automatic no-go/disabled state if predicates are absent:

## Proof boundary and next route
- Release state: unmitigated | contained | local-candidate | release-candidate | staged | deployed | production-observed
- Claims currently evidenced:
- Claims not evidenced:
- Active blockers/owners/resume conditions:
- Linked Standard/Full durable-fix workflow: <existing contained path to a Standard/Full factory-state.json, or approved-no-further-repair:<approval-id>>
```

Use `slices/mitigation.md` for the mitigation candidate:

```markdown
# Incident mitigation — <name>

- Harm stopped or invariant restored:
- Exact scope and non-goals:
- Candidate/base identity:
- Files/configuration/resources changed:
- Reproduction and RED evidence:
- Mitigation and GREEN evidence:
- Regression/security/failure evidence:
- Queue, migration, data, or external-effect safety proof:
- Review verdict and accountable reviewer:
- Rollout steps, owner, signals, observation window, abort threshold:
- Rollback/containment and compensating actions:
- Residual risk and structural debt:
- Operator handoff and next decision:
```

When an existing runbook permits emergency action without pre-mutation human review, record the one-use authority in state. Every field is required, the candidate must equal the Release/Execution candidate, and E4 observation must fall within the authorization window:

```json
{
  "break_glass": {
    "id": "bg-payments-20260807-1",
    "candidate_id": "mitigation-commit-or-config-digest",
    "action": "disable duplicate-charge consumer",
    "authorized_by": "named incident commander",
    "authorized_at": "2026-08-07T20:00:00Z",
    "reason": "Delay risks additional duplicate charges.",
    "scope": ["production"],
    "runbook": "payments-break-glass-v3",
    "expires_at": "2026-08-07T20:30:00Z",
    "post_review_due_at": "2026-08-07T21:00:00Z"
  }
}
```

The same controlling E4 record must bind the exact break-glass id and action, and its `Action at`, observation start, and observation end all fall inside `authorized_at..expires_at`. Incident-mode history must cover the complete action/observation interval whether authority came from break glass or the ordinary envelope; a retroactive mode entry or premature exit cannot legitimize an Incident mutation. Declaring break glass in E4 never falls back to ordinary envelope authority if the break-glass record is missing, mismatched, or scoped to another environment. Break glass never establishes `production-observed`; that state requires candidate-matched accountable-human review after containment and an immutable attestation recorded by `post_review_due_at`. Once that deadline passes according to current validation time, even a merely `contained`, `staged`, or `deployed` state is invalid without the post-review packet. After a recorded `normal -> incident -> normal` overlay, retain the one-use break-glass record as historical authority for its immutable E4 provenance; it grants no new action and must never be reused for another candidate or action.

Repository or organization incident runbooks override generic role names, severity levels, paging paths, and regulated communication requirements. This template supplies missing control fields; it does not invent local policy.

## 17. Resumption and invalidation

On resume:

1. Read repository instructions, `factory-state.json`, `00-brief.md`, current phase artifacts, decisions, risks, latest handoff, and active worker reports.
2. Re-inspect revision, worktree, processes, and external namespaces.
3. Validate state with `factory_state.py validate`.
4. Attribute drift before writing.
5. Resume at the earliest pending, blocked-now-unblocked, or invalidated dependency.

When a decision is invalidated:

```markdown
## I-<NNN> — <invalidation title>

- Observed at:
- Evidence:
- Contradicted assumption/decision:
- Earliest affected phase:
- Affected downstream phases/slices/evidence:
- Unaffected work that may continue:
- Immediate containment:
- Revised decision required:
- Approval required from:
- Resume condition:
```

Change the earliest affected phase to `invalidated` or `researching`, traverse the dependency graph, and change affected active descendants to `invalidated` or `blocked`. A descendant may be preserved only with explicit `preserved_scope` plus `preservation_evidence`. Resumption requires existing resolution evidence, a scope-specific `scope_revalidated` event, and an approval issued after invalidation for the current artifact/version; downstream approvals are never inherited across a changed dependency. The old approval remains historical evidence.

Every invalidation/revalidation scope ID is a currently known phase or stable slice ID, appears at most once per event, and is rejected on typo or invention. Every `scope_revalidated` event declares `resolution_kind: revised | reaffirmed`; reaffirmation also records a concrete `reaffirmation_reason`. Each event retains its own immutable approval and obeys `invalidation_at < approved_at <= revalidation_at`; only the latest resolved cycle must equal the scope's current approval. Its non-empty resolution artifact uses:

```markdown
# Resolution — <scope>
- Scope: <comma-joined event scope in exact order>
- Invalidated at: <UTC timestamp of the controlling invalidation>
- Resolution: revised | reaffirmed
- Current artifact: <relative path>
- Current artifact version: <vN>
- Current artifact sha256: <64 lowercase hex>
- Evidence: <why the contradiction is resolved>
```

Each entry under `preserved_scope` maps to its own evidence file through `preservation_evidence`:

```markdown
# Preservation — <scope id>
- Scope: <exact preserved scope id>
- Invalidation: <exact UTC timestamp from the controlling scope_invalidated event>
- Preserved artifact: <relative path>
- Preserved artifact version: <vN>
- Preserved artifact sha256: <64 lowercase hex>
- Dependency impact: <why the changed upstream decision does not alter this scope>
- Evidence: <tests, contracts, diff, or invariant proof>
```

The helper matches the latest direct or dependency-propagated controlling invalidation timestamp. For the current cycle it also matches the canonical scope artifact, referenced bytes/version/hash, and current approval binding; earlier cycles remain append-only and validate against their own approval records without being re-hashed against later canonical bytes. Preserved descendants still need an approval issued after the upstream invalidation, and invalidation expires the approval envelope itself; record a new current envelope approval before any resumed implementing/terminal claim. Zero-byte files, generic assertions, invented invalidation identifiers, unrelated artifacts, or unchanged pre-invalidation approvals do not revalidate work.

## 18. Compact Standard-lane example

Scenario: add saved filters to an existing internal issue list. The work touches the list query, URL state, and UI but has no new security boundary, migration, or external side effect. Repository discovery and explicit user approval have already established that “saved” means named presets encoded in a shareable URL, not server persistence or cross-device sync; those semantics must not be inferred from this example in a real task.

```text
.plans/saved-filters/
├── factory-state.json
├── 00-brief.md
├── combined-plan.md
├── slices/
│   ├── slice-1-url-round-trip.md
│   └── slice-2-saved-filter-control.md
├── reviews/
│   └── final-review.md
├── evidence/
└── handoff.md
```

`00-brief.md` records:

- Outcome: a user can select a named filter and share the resulting URL.
- Non-goals: no server-side persistence or cross-device sync.
- Autonomous actions: local edits and tests, two slices, review after Slice 2.
- Stop conditions: existing URL compatibility would break or authorization behavior changes.
- Environment: local only.

`combined-plan.md` records:

- Product: selecting a filter updates visible issues and the shareable URL; invalid filters fall back safely.
- Architecture: reuse the existing URL parser and query state; no new endpoint or database state.
- Program design: one typed `SavedFilterId`, one mapping beside existing filter policy, UI control delegates to the existing query updater.
- Slices: (1) URL round-trip with controlled mapping; (2) UI control and empty/invalid-state behavior.

One approval covers Product, Architecture, Program Design, and Slice Plan v1. Both slices reference that approval. Slice 1 records a failing/passing URL behavior test and focused type check. Slice 2 records UI behavior, affected regression suite, observable browser result, and final review. The execution phase may become `complete`; because merge/deployment was not requested, the release phase is `not-needed` and `release_state` is `not-in-scope`. That closes the local task, not a merge-readiness claim: if the change is production-intended, record accountable human diff review before merge or enablement.

This example is intentionally compact. Add artifacts because consequences require them, not to make the directory look comprehensive.
