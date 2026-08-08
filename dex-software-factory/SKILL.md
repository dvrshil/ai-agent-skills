---
name: software-factory
description: Use when changing non-trivial software where misunderstanding, maintainability loss, integration risk, review cost, or production impact makes one-shot implementation unsafe; especially brownfield features, multi-file changes, migrations, authorization, billing, external effects, architecture work, and tasks needing coordinated agents or durable plans.
---

# Software Factory

Build production software with the lights on: use agents for leverage while keeping product judgment, architecture, program design, code comprehension, and operational accountability explicit.

This is not a universal four-gate ceremony. Route work according to ambiguity, blast radius, reversibility, and review cost. Front-load only the decisions whose late discovery would create expensive rework; then implement in observable vertical slices small enough to review and redirect.

## The failure model

Use these premises throughout the workflow:

1. Agentic generation makes building cheaper; review and long-term comprehension become the bottleneck.
2. Tests, linters, sandboxes, review agents, and more loops catch many defects, but they do not reliably score maintainability. The cost of a bad boundary may appear months later.
3. A model can pass bounded tests while adding shotgun surgery, duplicate policy, lazy type escapes, broad exception handling, or opaque control flow.
4. Human judgment therefore moves upstream into product, architecture, and program-design decisions and stays present through readable code review.
5. Vertical slices preserve contact with the running product and make re-steering cheaper than reviewing a large horizontal diff.
6. Optimize for sustainable 2–3x leverage, not unverified 10–100x throughput or a lights-off queue.

For the full argument, evidence, caveats, and historical flow, read [theory-to-operations.md](references/theory-to-operations.md). The unabridged source is [Why Software Factories Fail.md](Why%20Software%20Factories%20Fail.md), with the [canonical upstream version](https://github.com/humanlayer/advanced-context-engineering-for-coding-agents/blob/main/wsff.md). Read the full source when changing this workflow, evaluating lights-off factory claims, or when the rationale behind a rule is contested.

## Load the right operating context

Read every selected reference completely before acting on the part of the task it governs. Do not skim a selected file and improvise the missing contract. The only staged-loading exception is active incident containment: read the compact incident-first runbook completely, establish authority and the containment packet, and act within it; load the longer references after immediate harm is bounded and before replay, durable repair, or a release/completion claim. If context is becoming constrained, compact task-specific decisions and evidence into the canonical plan, then resume from disk.

| Task signal | Required reading |
|---|---|
| Fast, obvious, low-risk work | This `SKILL.md`; load a reference only if a condition below appears |
| Standard planning | [artifact-contracts.md](references/artifact-contracts.md) before creating state or the combined plan |
| Work expected to span sessions or require restartable handoff | [artifact-contracts.md](references/artifact-contracts.md) and [execution-and-recovery.md](references/execution-and-recovery.md) |
| Full-factory work | All four operational references before presenting the first approval packet |
| Active incident or urgent containment | Read [incident-first-response.md](references/incident-first-response.md) immediately and completely; once harm is bounded, read the three longer Incident references below |
| Incident root-cause work, replay, durable repair, recovery, or Incident release/completion claim | [execution-and-recovery.md](references/execution-and-recovery.md), [review-release-operations.md](references/review-release-operations.md), and [artifact-contracts.md](references/artifact-contracts.md) |
| Dirty state whose write set is unknown, overlapping, generated, dependency-relevant, or shared by multiple writers; compaction/resume; blocked loop; plan drift; or user-change overlap | [execution-and-recovery.md](references/execution-and-recovery.md) and [artifact-contracts.md](references/artifact-contracts.md) |
| Fast work in a dirty tree where both write sets are known, single-writer, and provably disjoint | Stay in this `SKILL.md`; inventory the unrelated dirty paths, constrain tools to the task write set, and reconcile the final diff. Load the recovery references if those assumptions stop holding |
| Standard/Full slice evidence, independent review, migration, external side effect, rollout, rollback, or release-readiness/completion claim | [review-release-operations.md](references/review-release-operations.md) and [artifact-contracts.md](references/artifact-contracts.md) |
| Fast work whose risk makes an independent or specialist review useful | [review-release-operations.md](references/review-release-operations.md) only; keep the inline stateless Fast completion contract |
| Factory policy, workflow design, skill maintenance, benchmark/RL claims, lights-off autonomy, or maintainability-verifier arguments | The complete [Why Software Factories Fail.md](Why%20Software%20Factories%20Fail.md), then [theory-to-operations.md](references/theory-to-operations.md), then every operational reference affected by the change |
| User asks to understand, audit, or apply the whole method | Read the full original and all five references; synthesize the task-specific operating contract before proceeding |

When several rows apply, read the union of their required files. Full plus recovery/incident signals therefore loads all four core operational references and the incident-first runbook. The original essay is additional only when its own policy/rationale trigger applies. A dirty tree alone does not force a small, disjoint Fast task into a stateful recovery workflow; unknown or changing ownership does.

For Full work, `theory-to-operations.md` carries the source's causal model into the task without forcing the entire essay into every ordinary feature context. Read the unabridged essay as well when autonomy policy, human-review requirements, verifier sufficiency, or the factory model itself is a live decision.

## Start with current truth

Before proposing or changing code:

1. Read repository instructions and any existing plan/state for this task.
2. Inspect branch, HEAD, worktree status, relevant diffs, and untracked files without changing them.
3. Identify user-owned changes and likely overlap. Never reset, clean, restore, stash, overwrite, or broadly format them without explicit authority.
4. Read the current implementation, tests, configuration, and operational docs at the affected boundaries. Do not design against an imagined codebase.
5. Restate the outcome, constraints, non-goals, uncertainty, and what can be verified in the available environment.
6. Choose a workflow lane and state why in one sentence.

If the task already has state, resume from disk. Do not recreate completed work from chat memory.

## Route by consequence, not line count

| Lane | Use when | Planning and control |
|---|---|---|
| **Fast** | Outcome and fix are obvious; blast radius is narrow; change is reversible; no high-risk boundary is touched | Record intent and verification; inspect, test, implement, review, verify; no phase approval ceremony |
| **Standard** | Several files or boundaries change; some product/technical choices exist; rework would be meaningful but contained | One combined decision document, one approval envelope, then a few vertical slices with review at meaningful boundaries |
| **Full** | Ambiguity or blast radius is high; decisions are hard to reverse; review would otherwise be large; money, auth, privacy, destructive data, public contracts, distributed consistency, infrastructure, or production rollout is involved | Separate Product, Architecture, Program Design, and Slice Plan decision points; explicit approval for load-bearing decisions |
| **Incident** | Service degradation, security containment, data-risk containment, or an urgent production regression dominates | Contain, reproduce, choose the smallest reversible mitigation, verify, release safely, and record follow-up design debt; do not force a four-phase ceremony during an outage |

Trivial copy, rename, formatting, and obvious one-line configuration work usually belongs in Fast. A large mechanical migration can still require Full because blast radius and rollback risk matter. A broad refactor can skip Product but still require Architecture, Program Design, and Slice Plan.

For Fast work, keep the intent and verification in the task's existing record and final handoff; do not create factory state or a new plan solely to prove that the lane was selected. If the work needs durable approval/state, a restartable handoff across sessions, or an external/release boundary, route it to Standard or higher.

For a literal copy/metadata change with no meaningful pre-change behavioral test, do not manufacture a brittle test. Run repository-required static/focused checks, inspect or render the changed surface when practical, review the exact diff, and record RED as `N/A` with that reason.

Incident is also a temporary execution mode. If active harm or a credible near-term external effect appears inside Standard/Full work, preserve the underlying lane, set `active_mode` to `incident`, and link the incident record. If unsafe code has never run, cannot run automatically, and promotion is already disabled, keep the workflow Full and blocked rather than declaring an incident. After containment, return to the underlying lane or open a linked Standard/Full durable-fix workflow.

### Mandatory escalation signals

Escalate to Full when any of these is load-bearing:

- Authorization, tenancy isolation, secrets, privacy, or sensitive logging.
- Charging, refunds, payouts, quotas, entitlements, or other money-like state.
- Destructive or irreversible data changes.
- Schema compatibility, backfills, distributed transactions, idempotency, retries, concurrency, queues, or webhooks.
- Public APIs, SDKs, protocols, persistence formats, or cross-service contracts.
- New infrastructure, deployment topology, feature flags, or operational ownership.
- Unfamiliar brownfield behavior with weak tests or missing documentation.
- A diff too broad for a reviewer to understand as a coherent unit.

Perform safe read-only discovery before asking the user to choose a lane. Escalate when new evidence increases risk. De-escalate only before implementation and record why the smaller lane still covers the consequences.

## Establish the approval envelope

For Standard, Full, and Incident work, record an approval envelope before implementation. Treat explicit user instructions as the starting authority; do not invent extra pauses.

The envelope states:

- **Autonomous actions:** inspections, tests, local edits, artifact updates, slice batches, and reviews that may proceed without another response.
- **Human decisions:** product semantics, architecture alternatives, risk acceptance, destructive/external actions, deployment, or other choices reserved for the user/operator.
- **Review cadence:** after each slice, after 1–3 small slices, at load-bearing boundaries, or only at the final candidate.
- **Loop budgets and expiry:** bounded implementation/review attempts and the conditions that invalidate or end the envelope.
- **Stop conditions:** observable events that suspend affected work.
- **Environment boundary:** local, test/sandbox, staging, or production actions actually authorized.
- **Requested release boundary:** the exact state this workflow is being asked to reach, so completion cannot silently stop at a weaker local or deployment claim.

Default to continuing within the envelope. Bundle related decisions into one concise packet. Do not ask for approval of routine commands or implementation details the envelope already covers.

Approval applies to a named decision set and version, not vaguely to “the project.” Record who approved, when, the exact scope, current envelope version/hash, and every approved artifact's path/version/content hash. Editing an approved artifact is allowed, but its old approval becomes stale until the changed load-bearing decision is reviewed and approved again.

For Standard and Full work, an implementation request authorizes discovery and plan preparation, not undisclosed load-bearing choices. Present the named decision set once before implementation. If the user already supplied an equivalent explicit decision contract, record that instruction as the approval evidence instead of asking them to repeat it.

### Stop when

Pause only the affected work when:

- Product semantics or success criteria remain materially ambiguous.
- New evidence invalidates an approved architecture or invariant.
- User-owned changes overlap required edits and ownership cannot be separated safely.
- A destructive, externally consequential, or production action lacks authority.
- Authorization, privacy, data integrity, money, or rollback safety remains unproven.
- The required verification environment or evidence is unavailable.
- Repeated implementation/review attempts hit the loop breaker.

Continue safe research, reproduction, documentation, and non-overlapping verification while a decision is pending unless the stop condition forbids it.

## Put durable state in the repository

Use the exact workflow directory declared by repository/user instructions. Otherwise use `.plans/<feature-slug>/`. This path already includes the feature slug; do not append it again or introduce a competing `docs/plans/` convention.

For Standard, Full, and Incident work, create `factory-state.json` plus the artifacts appropriate to the lane. Use the bundled helper:

```bash
python3 <this-skill>/references/scripts/factory_state.py init \
  .plans/<feature-slug> \
  --feature "<feature name>" \
  --lane <standard|full|incident>

python3 <this-skill>/references/scripts/factory_state.py approval-basis \
  .plans/<feature-slug> \
  --scope approval_envelope \
  --scope product \
  --artifact combined-plan.md=v1 \
  --json

python3 <this-skill>/references/scripts/factory_state.py status .plans/<feature-slug>
python3 <this-skill>/references/scripts/factory_state.py validate .plans/<feature-slug>
```

Run `approval-basis` after the decision artifacts and envelope are final; repeat `--scope SCOPE_ID` for every exact authority scope and `--artifact PATH=VERSION` for every file in the approval packet, then record all emitted scope/envelope/artifact fields in the approval entry. The command is read-only and prevents mutable-scope or hand-computed digest drift.

For Standard, Full, and Incident work, run `validate` before resuming, approving a candidate, or making a completion/release claim. Schema v4 checks immutable approval bindings and semantic versions, the phase/dependency graph, adjacent and attributable history, blockers and invalidations, the requested release boundary, exact candidate/base/head lineage, machine-readable and time-ordered environment authority, non-empty operational ledgers and E1–E4 proof, bounded review batches and finding dispositions, independent reviewers and bound human attestation, restart artifacts, and contained non-symlink paths. Fast work has no state file to validate; use its completion branch below.

The state machine is:

`not-needed | pending | researching | proposed | approved | implementing | blocked | invalidated | verified | complete`

Those are phase statuses. Slices additionally use `review-pending` when implementation/evidence is complete inside an approved 1–3-slice batch but the configured batch review has not occurred. Track `active_mode` (`normal | incident`) and the honest `release_state` separately; never use phase `complete` as shorthand for merged, deployed, contained, or production-observed.

Before `release-candidate` or a stronger claim, record the integrated `candidate_lineage` (`candidate`, `base`, and `head`) and dispose every `operational_obligations` entry (`queue_replay`, `migration`, `data_reconciliation`, and `money_reconciliation`) as `not-applicable` with rationale or `complete` with a linked, non-empty append-only ledger. `contained` may keep an obligation `blocked` only with an active owner/resume blocker. Full/Incident release candidates require candidate-matched E3. E4 binds a concrete environment/deployment/configuration/operator, the exact action time, one `start=<UTC>; end=<UTC>` observation interval, and a claim-specific outcome; the controlling authorization and required pre-action review must precede the action.

Keep decisions, evidence, risks, approvals, slices, reviews, and external steps on disk. Chat is a notification surface, not the source of truth. Read [artifact-contracts.md](references/artifact-contracts.md) before creating or revising factory artifacts.

## Run the decision phases

Scale each phase to the lane. Fast records only the necessary intent and proof. Standard combines the applicable phases into one document and approval. Full separates load-bearing decisions so each remains cheap to change.

In Full, “separate decision points” means separately versioned artifacts and approval scopes, not necessarily separate user round trips. Bundle every decision whose upstream inputs are resolved into one concise approval packet. If an unresolved Product choice blocks honest Architecture or Program Design, present only that blocking decision and prepare downstream artifacts after it is approved. Product may be `not-needed` for a non-product change when the reason is recorded; Full never omits Architecture, Program Design, or Slice Plan.

### Product — decide what and why

Define:

- User/persona and problem in their terms.
- Desired outcome and how success will be observed.
- User journey, including empty, loading, failure, cancellation, and recovery states.
- Acceptance criteria and explicit non-goals.
- Policy or semantic choices a model must not invent during implementation.
- UI mockups when seeing the interaction resolves ambiguity better than prose.

Keep implementation detail out unless feasibility blocks the product decision. When it does, record the open question and run a bounded prototype/research spike; do not quietly choose architecture inside the product doc.

Product review may be unnecessary for internal refactors, migrations, or obvious bug fixes. Mark it `not-needed` with a reason rather than inventing user-facing prose.

### Architecture — decide system boundaries

Read current code first. Then define:

- Existing components touched and evidence for current behavior.
- End-to-end sequence and ownership of each decision/state transition.
- Interfaces, endpoint/event shapes, compatibility, and versioning.
- Data model, query shapes, invariants, migration/backfill, and consistency.
- Authentication, authorization, tenancy, privacy, and trust boundaries.
- Timeouts, cancellation, retries, idempotency, ordering, partial failure, and degradation.
- Configuration, dependencies, observability, rollout, rollback, and operational owner.
- Rejected alternatives, least-confident decisions, and research still required.

Use sequence diagrams when call order is the question. Do not let a diagram substitute for explicit contracts and failure behavior.

### Program Design — decide the shape of code

Make the decisions an agent would otherwise hide inside a large diff:

- File-tree diff with one responsibility per changed/created file.
- Call-stack trees for orchestration and control-flow changes; use diff notation when useful.
- Key types, interfaces, function/method signatures, and error/result contracts without implementation bodies.
- State transitions, invariants, and dependency direction.
- Test cases by behavior, including failure and adversarial cases.
- Where structured events, metrics, traces, and boundary exception capture belong.
- Maintainer review: change locality, coupling, deletion opportunities, framework leakage, and likely shotgun surgery.
- Least-confident choices worth challenging before code exists.

Program design is not a task list. It is a fast, human-readable preview of the code's structure.

### Slice Plan — decide how to stay in contact with the product

Define vertical slices in dependency order. Each slice must:

- Produce an observable behavior or prove a cross-layer path.
- Be independently implementable, testable, reviewable, and reversible or disable-able.
- Name acceptance behavior, expected files/boundaries, evidence tier, checks, and rollback.
- Keep data, domain, API, UI, and operations together when they serve the same behavior.
- End in a coherent working state, not an unfinished horizontal layer.

Start with a walking skeleton/tracer bullet only when it answers a real integration question. Do not add fake scaffolding that cannot fail meaningfully. A usual progression is end-to-end contract with controlled data, one real happy path, then business rules, failure modes, security, migration, and polish.

Prefer slices a reviewer can understand in one sitting. The controller may execute 1–3 small slices within the approval envelope before a review boundary; mark an implemented/evidenced predecessor `review-pending` so a dependent slice can proceed inside that approved batch, then attach one `slice-batch:<id>,<id>` review or separate slice reviews before integrated verification. Risk and coupling determine the batch, not a fixed line count.

## Coordinate agents without creating a slop multiplier

One primary controller owns canonical plans, state, integration, and user communication.

Use parallel agents only for independent domains with explicit file/tool ownership, such as:

- Read-only archaeology of separate subsystems.
- Independent feasibility research.
- Isolated test reproduction.
- Security, maintainability, or spec review.
- Non-overlapping deliverables with stable interfaces and isolated workspaces.

Give each agent a bounded brief, raw source paths, constraints, expected evidence, owned output path, and stop conditions. Pass artifacts by file path instead of pasting session history. Do not leak the desired conclusion to an independent reviewer.

Do not have agents edit the same files, canonical state, or dependent implementation concurrently. Do not dispatch the same investigation twice. The controller must use subagent output rather than repeat it; independently verify only the claims needed for integration or completion.

Read [execution-and-recovery.md](references/execution-and-recovery.md) before using multiple agents or writers, working with unknown/overlapping/dependency-relevant dirty state, resuming after compaction, handling plan drift, entering incident mode, or recovering from a blocked loop. For a genuinely Fast single-writer task whose known write set is disjoint from every pre-existing change, record the inventory and constrain tools inline; load the reference immediately if overlap or tool write scope becomes uncertain.

## Execute each slice as a closed loop

For every slice:

1. Re-read the approved slice contract and current state.
2. Confirm the workspace is isolated from user-owned changes and record the candidate base.
3. Write the smallest failing behavioral test when applicable; run it and confirm it fails for the intended reason.
4. Implement the smallest cohesive vertical change that satisfies the contract.
5. Run focused tests and static checks; demonstrate the observable behavior where applicable.
6. Inspect the diff for scope, accidental edits, secrets/PII, generated noise, unnecessary dependencies, and maintainability.
7. Run spec review and engineering-quality review at the configured cadence.
8. Resolve material findings with bounded fix/re-review loops.
9. Record commands, outputs, candidate identity, review verdict, rollback, and remaining uncertainty.
10. Update state and continue automatically if the approval envelope permits it.

For Standard, Full, and Incident work, read [review-release-operations.md](references/review-release-operations.md) before defining evidence, reviewing a load-bearing slice, changing data/external systems, or preparing completion/release claims. A genuinely Fast task uses the inline Fast proof/completion contract and loads this reference only if a conditional signal appears—at which point reassess whether the lane is still Fast.

## Backtrack surgically when evidence changes the plan

When implementation reveals a wrong earlier decision:

1. Stop affected implementation; preserve the partial diff and evidence.
2. Record the discovery, violated invariant, affected artifacts/slices, and immediate risk.
3. Mark the incorrect phase `invalidated`; traverse the dependency graph and mark affected dependent decisions/slices invalidated or blocked. Preserve a downstream scope only with explicit preservation evidence.
4. Continue independent safe investigation lanes.
5. Run the smallest spike or reproduction that resolves the uncertainty.
6. Revise the earlier artifact and decision log; preserve the superseded decision and why it changed.
7. Request approval only for the changed load-bearing decision set.
8. Revalidate downstream artifacts rather than blindly recreating them. Each resumed dependent records resolution evidence and an approval issued after the upstream invalidation; an old approval cannot silently survive a changed dependency.
9. Resume from the earliest affected slice with a new candidate base.

Do not force stale plans through implementation because time was already spent. Do not restart unaffected work merely because one decision changed.

## Handle incidents as a constrained lane

During an incident:

Read [incident-first-response.md](references/incident-first-response.md) completely before coordinating containment. It is the compact first-response contract; do not wait to load the longer theory and recovery references while active harm continues.

1. Establish severity, affected users/data, named roles, authority, and whether this is a standalone Incident lane or an incident overlay on existing work.
2. Prefer containment or disablement before a broad fix.
3. Preserve logs, traces, timestamps, versions, and reproduction evidence.
4. Choose the smallest reversible mitigation that restores the invariant.
5. Test the symptom and failure path; get the fastest qualified accountable-human review before a production mutation. Use break glass only when an existing runbook and named authority cover the exact candidate/action and delay creates greater imminent harm; bind that authority and action time in the same controlling E4 record and complete post-containment review by its recorded deadline.
6. Roll out with explicit abort signals and observe the result.
7. Record residual risk and create a follow-up Standard/Full workflow for structural repair.

For a timeboxed window, set a no-go decision cutoff early enough to preserve the worst-case time for verification, human review, rollback rehearsal, and an operator handoff. Crossing the cutoff without the required proof means contain/disable and hand off; the deadline never converts missing evidence into approval.

Urgency changes sequencing, not truth. Do not claim root cause, safety, or production recovery without corresponding evidence.

## Review code with the lights on

For production-intended Standard and Full work, require an accountable human to read the material code diff before merge or enablement. Full and Incident slice/code review must also be performed by a non-implementer; one qualified human can satisfy both roles when recorded accurately. Review agents can catch defects and reduce toil, but they do not replace the maintainer who understands how the change fits the codebase over time. Bind `attested:<approval-id>` to a later approval whose scope includes `human_diff_review` and whose immutable artifacts include the exact review file; for ordinary staging/production action that attestation and the authorizing envelope approval precede E4 `Action at`. The helper validates the structural binding but cannot authenticate the external actor, so preserve the user/change-request provenance. When no reviewer is currently available, deliver the review packet and keep the requested release boundary pending rather than representing automated consensus as human approval.

Make review cheap by supplying:

- Approved decisions and non-goals.
- File-tree and call-stack changes.
- Small coherent diffs.
- Behavioral and operational evidence.
- Explicit invariants, risks, and deferred work.

Tests passing is not permission to ignore coupling, readability, duplication, type escapes, broad exception handling, hidden state, or future change cost.

## Complete with evidence, not confidence

### Fast completion

Before reporting a Fast task complete:

1. Reconcile the exact intent/non-goals and identify the changed candidate or diff.
2. Run repository-required focused/static checks and the meaningful behavioral test, or record RED as `N/A` for a literal copy/metadata-only change with the reason.
3. Inspect or render the changed surface when practical and review the exact diff for accidental behavior, accessibility, analytics, generated noise, or unrelated edits.
4. Report outcome, candidate, evidence, residual environmental limits, and preservation of user-owned changes. Do not run `factory_state.py validate`; no Fast state exists.

If these conditions cannot be satisfied in the current bounded task, stop calling it Fast and initialize Standard state.

### Stateful completion

Before reporting Standard, Full, or Incident completion:

1. Freeze and identify the final candidate.
2. Reconcile every approved requirement and non-goal.
3. Run all required checks fresh on that candidate and read full outputs.
4. Complete independent review when the evidence tier requires it.
5. Confirm docs, migration compatibility, rollout, rollback, observability, and ownership.
6. Reconcile the final diff with the initial dirty-worktree inventory.
7. Validate workflow state:

```bash
python3 <this-skill>/references/scripts/factory_state.py validate .plans/<feature-slug>
```

8. Report implemented, locally verified, staged, deployed, and production-observed states separately.
9. Give exact residual risks and external/operator steps with owners.

If production access was unavailable, deliver an operator-ready release candidate; do not imply live configuration, canary behavior, telemetry, or rollback was verified.

## Common factory failures

| Rationalization | Operating correction |
|---|---|
| “The tests pass, so the design is good.” | Tests prove bounded behavior; perform maintainability and human code review. |
| “Add more review agents and let them loop.” | Extra loops raise the floor; bound loops and escalate structural failures to design judgment. |
| “The user wants speed, so skip thinking.” | Choose Fast or Standard deliberately; front-load only expensive decisions, then move continuously. |
| “Four approvals are safer.” | Use one approval envelope and gate only load-bearing decisions; ceremony can become its own bottleneck. |
| “Parallel agents are always faster.” | Parallelize independent domains; shared-state edits create conflicts, duplicate work, and integration debt. |
| “The agent summary is a review.” | Inspect the source/diff and evidence directly. |
| “Reverting the code is rollback.” | Account for data, messages, money, webhooks, configuration, and compensating actions. |
| “The plan is mostly right; keep coding.” | Invalidate the wrong decision and its dependents before they compound. |
| “The important context is in chat.” | Persist state, decisions, and evidence so a fresh session can resume safely. |
| “No production access, but it should be fine.” | State the environment boundary and hand an operator exact checks and abort criteria. |

The factory is successful when it increases throughput while preserving the team's ability to understand, review, change, operate, and recover the software—not when it merely produces more code.
