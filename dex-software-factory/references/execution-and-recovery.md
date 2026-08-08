# Execution and Recovery

Use this reference when implementation touches an existing workspace, work can be delegated, context may be interrupted, evidence invalidates an approved decision, or the task enters an urgent incident path. Keep canonical artifact schemas in `artifact-contracts.md`; use this file for operating behavior.

## Contents

1. [Operating invariants](#operating-invariants)
2. [Preflight](#preflight)
3. [Dirty-worktree safety](#dirty-worktree-safety)
4. [Isolated workspaces](#isolated-workspaces)
5. [Primary-controller ownership](#primary-controller-ownership)
6. [Safe multi-agent execution](#safe-multi-agent-execution)
7. [Artifact-based handoffs](#artifact-based-handoffs)
8. [Context and compaction recovery](#context-and-compaction-recovery)
9. [Plan drift and upstream invalidation](#plan-drift-and-upstream-invalidation)
10. [Bounded implementation and review loops](#bounded-implementation-and-review-loops)
11. [Blocked work](#blocked-work)
12. [User-change overlap](#user-change-overlap)
13. [Emergency and incident lane](#emergency-and-incident-lane)
14. [Autonomy and approval envelopes](#autonomy-and-approval-envelopes)
15. [Observable stop conditions](#observable-stop-conditions)
16. [Partial-work recovery and handoff](#partial-work-recovery-and-handoff)

## Operating invariants

- Treat the user's existing files, changes, processes, data, credentials, and external resources as owned state. Inspect before mutating.
- Keep one primary controller responsible for canonical state, approvals, integration order, and completion claims.
- Parallelize independent evidence gathering and isolated work. Sequence writes to shared files, shared schemas, shared environments, and canonical artifacts.
- Keep plans falsifiable. When evidence disproves an assumption, record the evidence and invalidate affected decisions instead of forcing implementation through the old plan.
- Preserve a recoverable state after every bounded unit of work. Do not rely on chat history as the only record.
- Treat tests as evidence, not permission to ignore maintainability, security, product semantics, or rollout risk.
- Never translate urgency or a broad instruction to "keep going" into authority for destructive actions, production enablement, security tradeoffs, or scope changes.
- Make completion claims only from fresh evidence against the exact final candidate.

## Preflight

Complete preflight before the first write or external mutation. Repeat the drift-sensitive parts after a long pause, context recovery, branch change, or upstream update.

### 1. Resolve authority and scope

1. Read repository instructions and the canonical workflow directory.
2. Read the current state, approval envelope, decision log, risk ledger, slice ledger, and latest handoff.
3. Identify the requested outcome, excluded work, allowed environments, deadline, and whether deployment or only a reviewable candidate is authorized.
4. Identify decisions already approved and the exact artifact versions covered by those approvals.
5. Route the task to the fast, standard, full-factory, or incident lane. Escalate the route when new risk appears; do not de-escalate after implementation begins.

### 2. Capture the workspace baseline

Record enough information to distinguish pre-existing state from agent-created state:

- repository root and workflow directory;
- current branch and exact revision, when version control exists;
- staged, unstaged, and untracked paths;
- active merge, rebase, cherry-pick, bisect, or conflict state;
- running development services and test processes relevant to the task;
- generated files or tools known to rewrite the tree;
- hashes or preserved copies of dirty files that the task may touch;
- external test environment, tenant, database, queue, bucket, or namespace selected for verification.

Use read-only inspection first. In Git, suitable evidence includes `git status --porcelain=v2 --branch`, path-scoped diffs, and the current commit ID. Do not infer ownership merely because a change is unstaged or untracked.

### 3. Build an ownership map

Classify every expected path and shared resource:

| Class | Meaning | Default action |
| --- | --- | --- |
| Clean and feature-owned | No pre-existing change; within approved scope | May edit after recording scope |
| Dirty but unrelated | User change exists outside expected paths | Leave untouched and exclude from tooling |
| Dirty and dependency-relevant | Work depends on the change but need not edit it | Treat as an input; preserve and record it |
| Dirty and overlapping | Both user work and agent work would change the same semantic region | Stop or isolate; do not guess ownership |
| Generated or tool-owned | A command may rewrite it indirectly | Isolate or include the rewrite explicitly |
| Shared external state | Concurrent work can collide outside the repository | Allocate a unique namespace or serialize |

Record the path or resource owner, authorized writer, workspace, expected output, and integration order. Leave unowned items read-only.

### 4. Define the execution envelope

Before dispatching or implementing, record:

- permitted autonomous actions;
- decisions requiring human approval;
- destructive, external, costly, or production actions that are prohibited or separately gated;
- review cadence and evidence required at each boundary;
- retry and review-loop budgets;
- explicit stop conditions;
- the next safe checkpoint.

If any of these are unknown and the uncertainty can change product scope or create production risk, stop and ask. Otherwise choose the smallest reversible in-scope action and record the assumption.

## Dirty-worktree safety

Assume every preflight change belongs to the user unless provenance proves otherwise.

### Prohibited defaults

Do not run destructive or ownership-obscuring operations merely to obtain a clean tree:

- do not reset, restore, check out, clean, discard, or overwrite existing changes;
- do not stash user changes as an implementation convenience;
- do not stage or commit unrelated files;
- do not run repository-wide formatters, generators, migrations, or autofix commands when their write set is unknown;
- do not use bulk synchronization with deletion semantics;
- do not amend, rebase, force-push, merge, deploy, or modify production without explicit authority.

If the user explicitly authorizes one of these operations, resolve exact targets first, record the prior state and recovery method, and keep unrelated state out of scope.

### Safe edit protocol

A dirty worktree is not by itself a reason to create stateful recovery machinery. A Fast task may remain inline only when the initial dirty paths and the task's complete write set are known, there is one writer, the sets are semantically disjoint, and every formatter/generator/test used has a bounded write set. Record the preflight inventory, exclude unrelated paths from tools and candidate construction, and reconcile the exact final diff. The exception ends immediately if a dependency changes, a tool may rewrite unknown paths, another writer appears, or the task needs restartable state; then load the full provenance/isolation/recovery contract and escalate to Standard when durable coordination is needed.

1. Compare the target file with the baseline immediately before editing.
2. Refuse the edit if the file changed since baseline and the new change is not understood.
3. Apply a narrow patch rather than replacing the whole file.
4. Inspect the resulting diff by path and hunk.
5. Confirm that pre-existing hunks remain byte-for-byte or semantically intact.
6. Run only tools whose write sets are known; inspect status again after each tool that may generate files.
7. Attribute every new path and changed hunk to the approved task or leave it out of the candidate.

For non-Git workspaces, preserve equivalent evidence with file lists, timestamps, hashes, and path-scoped backups. Store sensitive backups only in an approved local location and remove them when no longer needed.

### Provenance and quarantine ledger

When more than one actor/writer is involved, or a pre-existing change is overlapping, dependency-relevant, generated by a shared tool, or otherwise part of the candidate's provenance, keep `investigations/workspace-provenance.md` (or the repository's equivalent) as the controller-owned integration ledger. Do not create this ledger solely because a known unrelated file is dirty during a disjoint Fast task.

```markdown
## Candidate <id>
- Actor and assignment:
- Workspace and base revision/hash:
- Input dirty-state manifest:
- Owned paths/resources and semantic regions:
- Patch/diff identity and changed hunks:
- Generated/external resources:
- Evidence identity and environment:
- Drift from assigned base:
- Overlap with user/other-agent work:
- Disposition: pending | accepted | rejected | quarantined
- Disposition evidence and controller:
```

If prior handoffs are absent or stale, derive provenance from workspace paths, Git metadata, file hashes/timestamps, process history, patch contents, and available logs. Label every inference. Quarantine means preserve the candidate read-only and exclude it from integration; it does not mean delete or rewrite it. Resume writes only after every candidate and pre-existing hunk is attributed or explicitly excluded.

## Isolated workspaces

Use isolation when experiments are noisy, verification mutates broad or unknown paths, multiple writers are needed, or the primary worktree contains changes that overlap or affect the task. A known, disjoint, single-writer Fast edit does not require an isolated worktree merely because an unrelated file is dirty.

### Choose the isolation mechanism deliberately

- Use a Git worktree at an exact revision for clean implementation ownership. Record that a worktree created from `HEAD` does not include dirty files from the primary worktree.
- Use a temporary copy when tests must observe the current dirty working-tree contents but must not write back. Exclude credentials, large caches, and repository metadata unless required.
- Use a container, sandbox, temporary database, or unique tenant namespace when collisions can occur outside the filesystem.
- Use a read-only checkout for research and review that does not need to produce changes.

Do not copy dirty inputs into an isolated workspace unless their ownership and purpose are known. Do not promote a bulk directory back into the primary tree.

### Promote isolated work safely

1. Freeze the isolated candidate and identify its exact base revision.
2. Produce a path-scoped patch or explicit file list containing only owned changes.
3. Re-read the destination baseline and detect new user changes.
4. Apply the candidate narrowly; stop on overlapping semantic changes.
5. Re-run affected verification in the destination workspace.
6. Reconcile the final status against the original dirty-worktree manifest.

Keep isolated external resources uniquely named. Record creation, owner, expiry, cleanup status, and any retained evidence. Never let cleanup delete a resource whose ownership is uncertain.

## Primary-controller ownership

Assign exactly one primary controller for a feature or incident. The controller must:

- own writes to canonical state, approval records, decision logs, phase artifacts, and the integrated candidate;
- maintain the dependency graph and invalidate downstream work when upstream decisions change;
- assign file and resource ownership before parallel work begins;
- serialize integration and resolve cross-worker assumptions;
- verify worker evidence against the actual candidate rather than trusting summaries;
- decide whether a finding is local, plan-invalidating, approval-requiring, or blocking;
- produce user-facing progress, risk, and completion claims;
- leave a restartable handoff whenever work pauses.

Subagents and other workers must not approve gates, change canonical phase state, broaden scope, integrate one another's work, or claim the feature complete. A worker may mark its own assignment complete only in its handoff artifact.

If the primary controller becomes unavailable, designate a new controller explicitly. The replacement must run the recovery procedure before making any write or status transition.

## Safe multi-agent execution

Parallelism is a latency optimization, not a reason to split a vertical slice into disconnected horizontal layers.

### Parallelize when all of these are true

- work units have independent inputs or stable read-only inputs;
- each unit has exclusive file and external-resource ownership;
- no unit depends on another unit's undecided output;
- each unit can produce independently reviewable evidence;
- integration order is defined;
- failure in one unit cannot corrupt another unit's workspace or environment.

Good parallel work includes:

- read-only codebase research on separate questions;
- independent architecture, security, or maintainability review;
- test execution in isolated environments with unique namespaces;
- implementation in disjoint modules after interfaces are approved and stable;
- documentation or fixtures in disjoint files when neither changes canonical state.

Serialize:

- canonical state and plan edits;
- changes to the same file or semantic region;
- schema migration and code that consumes the new schema;
- shared generated artifacts or lockfiles;
- operations against one mutable test tenant, queue, database, or deployment;
- integration, conflict resolution, final-candidate verification, and rollout decisions.

### Dispatch contract

Give each worker a bounded assignment containing:

- objective and explicit non-goals;
- allowed read paths and exclusive write paths;
- base revision, workspace, and external namespace;
- approved decisions and assumptions it may rely on;
- required evidence and handoff path;
- commands or mutations that require controller approval;
- retry budget and stop conditions;
- prohibition on editing canonical state or integrating unrelated work.

Reject a worker result that exceeds scope, lacks provenance, was verified against a stale base, or cannot be separated from unrelated changes. Do not duplicate the worker's assigned analysis in parallel; use the controller's time for integration and dependency work.

## Artifact-based handoffs

Make the handoff artifact—not a chat summary—the durable interface between workers and the controller. A worker handoff must include:

```markdown
# Handoff: <assignment>

- Owner:
- Workspace and base revision:
- Scope and non-goals:
- Files/resources inspected:
- Files/resources changed:
- Decisions assumed:
- Evidence commands and results:
- Candidate identifier or patch:
- Risks and unresolved questions:
- Stop condition reached, if any:
- Recommended next action:
```

Attach or link raw diffs, test output, logs, screenshots, reproductions, and measurements where useful. Redact secrets and sensitive data. State whether evidence is local, isolated, staged, deployed, or production-observed.

The controller must read the artifact and inspect the underlying diff or evidence before accepting it. Record acceptance, rejection, or requested revision in canonical state. Do not transcribe a long worker response into chat and treat it as durable context.

## Context and compaction recovery

Compact at phase, slice, review, and incident boundaries. Compact immediately when the harness warns about context pressure.

### Write a checkpoint before compaction or pause

Record:

- objective, route, and current phase/slice;
- current canonical state and last completed transition;
- approved decision versions and approval evidence;
- branch, revision, dirty-worktree manifest, and isolated workspaces;
- active owner map and outstanding worker handoffs;
- files changed and candidate identifier;
- commands run, exact results, and evidence locations;
- open risks, invalidated assumptions, and blocked conditions;
- autonomous actions still allowed;
- exact next action and its prerequisites;
- rollback or cleanup needed if work does not resume.

### Resume from artifacts, not recollection

1. Re-read repository instructions and the skill's required references.
2. Read canonical state, current phase artifacts, decisions, risks, evidence, and the latest handoff.
3. Re-inspect branch, revision, worktree state, running processes, and external resources.
4. Compare current state with the checkpoint. Treat unexplained drift as a stop condition.
5. Poll or recover outstanding worker handoffs; do not redispatch completed work blindly.
6. Re-run only cheap, drift-sensitive checks needed to confirm the next action remains valid.
7. Continue from the first pending or invalidated dependency, not from the beginning.

Do not claim that an old passing command still describes the current candidate. Re-run final evidence after integration.

## Plan drift and upstream invalidation

Treat a plan as invalidated when observed evidence contradicts a material assumption or when the proposed implementation would no longer satisfy an approved contract.

### Drift signals

- a chosen database, API, framework, or platform cannot enforce a required invariant;
- an interface or dependency changed after approval;
- security, privacy, authorization, tenancy, destructive-data, money, or production risk was omitted or understated;
- implementation requires files, services, migrations, or external actions absent from the approved plan;
- user-visible behavior, success criteria, or product semantics must change;
- tests expose a missing failure mode rather than a local coding defect;
- repeated implementation attempts require increasingly broad workarounds;
- evidence came from a stale candidate or unreliable environment.

### Classify the invalidation at the earliest affected level

| Evidence changes | Reopen |
| --- | --- |
| Local code shape within approved interfaces and risk | Current slice or implementation decision only |
| Types, call flow, files, test strategy, or component responsibility | Program design |
| Data ownership, persistence technology, service boundary, authorization model, external dependency, migration, or rollback model | Architecture |
| User-visible semantics, success metric, supported workflow, or scope | Product |
| Build order or proof boundary without changing earlier decisions | Slice plan |

When uncertain, reopen the earlier decision. A smaller revalidation is only safe when the controller can show that upstream contracts remain unchanged.

### Invalidation procedure

1. Stop affected implementation and prevent promotion or rollout.
2. Preserve the current candidate; do not erase failed work or rewrite history.
3. Append a recognized `scope_invalidated` or phase/slice status event with ISO-UTC timestamp, `scope`, `to: invalidated`, evidence, contradicted assumption, affected decisions, and reporter. Free-form history notes cannot change state.
4. Mark the earliest affected phase `invalidated` or `researching` as appropriate.
5. Traverse explicit dependencies and mark only affected downstream phases, slices, evidence, and approvals `invalidated`. A descendant may remain current only when the invalidation event names it under `preserved_scope` and links concrete `preservation_evidence`; absence of detected file overlap is not enough. Leave genuinely independent approved work intact.
6. Record safe work that may continue, such as read-only research or isolated reproduction.
7. Produce a revised decision with alternatives, consequences, migration/rollback impact, and least-confident assumptions.
8. Obtain the approval required by the envelope and bind it to the current envelope plus revised artifact version/hash. Do not treat an old approval as approval of the revision.
9. Revalidate every affected downstream artifact in dependency order. Each cleared scope records real resolution evidence and an approval issued after the upstream invalidation; the upstream approval alone does not reapprove descendants. Resume from the earliest invalidated unit.

Never silently edit an approved artifact in place. Preserve the superseded decision and its rationale in the log so future sessions can explain why work changed. Clear invalidation only with a `scope_revalidated` event that names existing resolution evidence and a current approval later than the invalidation; a later arbitrary status string or blocker note is not resolution.

## Bounded implementation and review loops

Define loop budgets in the approval envelope. If none are recorded, allow at most two failed attempts under the same hypothesis and at most two review-revision cycles for the same material finding before escalation.

### Implementation loop

For one reviewable vertical slice:

1. Confirm approved inputs, owned paths, rollback notes, and required evidence.
2. Create or identify a behavioral check that would detect the missing behavior. Ensure it can fail for the pre-change candidate.
3. Implement the smallest coherent vertical change.
4. Run focused behavioral and static checks.
5. Inspect the diff for scope, readability, error paths, security boundaries, and accidental generated changes.
6. Demonstrate observable behavior when applicable.
7. Record evidence against the candidate identifier.
8. Mark the slice `verified` only when its contract and review evidence are satisfied.

After a failed attempt, classify the failure before retrying. Require a changed hypothesis, new evidence, or narrower experiment; do not repeat the same action and expect a different result. If failure reveals plan drift, invoke invalidation instead of consuming the retry budget.

### Review loop

1. Freeze a candidate and give the reviewer its scope, approved decisions, risk ledger, diff, and evidence—not the intended verdict.
2. Classify findings as blocking, material but non-blocking, or nit.
3. Resolve one causal issue rather than patching each symptom independently.
4. Re-run affected checks and inspect the revised diff.
5. Request re-review only for findings whose closure needs independent confirmation.
6. Run fresh final-candidate verification after all integrations.

If the same material finding survives the loop budget, mark the work `blocked`; name the unresolved decision or missing evidence and request focused help. Never weaken a test, lower a security requirement, hide a finding, or broaden scope merely to close the loop.

## Blocked work

Use `blocked` when the next required transition cannot occur without a specific user decision, unavailable external fact or resource, unresolved ownership conflict, exhausted bounded loop, or failed safety precondition. Do not use it merely because work is difficult or incomplete.

Record every blocked state with:

- blocking condition and first observation;
- evidence and attempts already made;
- exhausted or remaining budget;
- affected phases and work that remains safely independent;
- exact decision, permission, resource, or event needed;
- owner of the unblock action;
- observable resume trigger;
- safe cleanup or rollback required while waiting.

Continue independent, authorized work only when it cannot bias the blocked decision or create integration debt. Once no meaningful safe work remains, stop issuing repeated status messages. Notify the user once with the evidence, recommended option, alternatives, and the smallest question that can unblock progress.

On resume, verify the trigger actually occurred, update stale workspace evidence, change `blocked` to the appropriate active state, and continue from the blocked dependency.

## User-change overlap

Treat semantic overlap—not only line overlap—as the hazard. A formatter, generated file, schema, lockfile, public type, or shared fixture may conflict even when hunks are separate.

### Proceed without interruption only when

- ownership is explicit;
- edits are disjoint in both text and behavior;
- tools can be scoped to owned paths;
- the final diff can preserve and attribute user changes;
- verification can include the combined state without mutating unrelated work.

### Stop when

- the same behavior or semantic region has competing edits;
- the required baseline cannot be reconstructed;
- a generator would overwrite unknown changes;
- integration requires choosing which user behavior to keep;
- the only separation method is destructive or obscures provenance.

Report the exact files and regions, why isolation is insufficient, and the smallest choice required. Offer safe options such as leaving the file untouched, using a new isolated module, waiting for the user to commit their work, or receiving permission for a specific merge. Do not ask the user to clean the entire tree when only one path conflicts.

## Emergency and incident lane

Use the incident lane when active user harm, security exposure, data loss, or service unavailability makes normal planning cadence unsafe. Keep control explicit; urgency reduces ceremony, not safety requirements.

During active harm, read `incident-first-response.md` completely and use it as the first-response packet. The longer sequence below governs recovery and durable follow-through once immediate harm is bounded.

A dangerous candidate that has never run and cannot execute automatically remains blocked Full work, not an incident. Use an incident overlay when active harm exists or a credible near-term external process can continue/run before normal review would contain it. For an incident discovered inside an existing workflow, preserve its `lane`, set `active_mode: incident`, record the incident artifact and affected state, then restore `active_mode: normal` after containment. A standalone production report may use `lane: incident`; link its durable repair as a separate Standard/Full workflow.

### Incident sequence

1. Declare the incident scope, severity, observed impact, and current authority.
2. Preserve logs, timestamps, revisions, configuration names, and reproduction evidence without collecting unnecessary secrets or personal data.
3. Contain further harm using the smallest reversible, pre-authorized action: disable a flag, reject a risky path, reduce exposure, or stop a worker.
4. Reproduce in an isolated environment when possible. Do not experiment on production merely because the bug is urgent.
5. Choose the smallest mitigation that restores a safe state. Avoid opportunistic refactors and irreversible migrations.
6. Verify the mitigation locally or in staging, including the failure mode that triggered the incident.
7. Obtain qualified accountable-human review and explicit authority before any production, destructive, externally consequential, or envelope-exceeding action. Use break glass only under an existing runbook for an exact candidate/action, bounded environment/window, and named authority; record the post-review deadline.
8. Apply the authorized mitigation with a rollback trigger and an exact `start=<ISO-UTC>; end=<ISO-UTC>` observation interval; bind break-glass E4 evidence to the exact action and authorization ID when used.
9. Record actual environment evidence separately from local or staged evidence.
10. Hand off monitoring, remaining risk, rollback steps, owner, and canonical queue/migration/data/money obligations. Preserve append-only ledgers for every completed operational obligation; unknown prior effects remain blocked.
11. After containment, route the durable fix through the appropriate factory lane and record deferred design debt.

Use the organization's incident rubric, paging path, and named roles when they exist. If they do not, label severity as provisional, identify the concrete harm and time sensitivity, and escalate to the accountable owner rather than inventing a universal numeric level.

For a deadline or maintenance window, record a no-go cutoff computed from the deadline minus the worst-case time for required verification, human review, rollback rehearsal, operator execution, and handoff/contingency buffer. At the cutoff, choose go only if every required predicate is evidenced and authorized. Otherwise keep/return the system to its safest disabled or contained state and hand off; do not spend the safety reserve on another speculative loop.

For a suspected cross-tenant or authorization exposure, default to deny, stop promotion, preserve evidence, and treat uncertainty as production risk. Do not trade away the authorization invariant to meet a deadline.

If production access or approval is unavailable, finish the safest local mitigation candidate and incident handoff; state clearly that production remains unverified or unmitigated.

## Autonomy and approval envelopes

An approval envelope defines where the controller may act without repeated permission. Record it as a versioned artifact tied cryptographically to the approved plan.

Include:

- scope and explicit non-goals;
- approved plan or decision paths, versions, and content hashes;
- environments and repositories in scope;
- permitted inspections, edits, tests, local services, and isolated resources;
- permitted delegation and worker write scopes;
- actions requiring explicit approval, including production, deployment, external messages, purchases, destructive changes, credential changes, and data migration;
- review cadence and required evidence;
- retry and review-loop budgets;
- stop conditions;
- expiry conditions such as deadline, plan invalidation, environment change, or user revocation.

Apply these rules:

- Prefer the most restrictive applicable instruction when envelopes conflict.
- Treat silence as no new approval.
- Treat approval as applying only to the recorded envelope hash, artifact hashes/versions, and consequences presented.
- Allow routine inspections, focused tests, reversible implementation choices, and pre-authorized slices to continue autonomously.
- Stop for unresolved product semantics, invalidated architecture, destructive action, security/privacy uncertainty, user-change overlap, unavailable proof, production enablement, or any consequence outside the envelope.
- Request delta approval for the changed decision; do not force the user to re-approve unaffected work.
- Record who approved what, when, and with which stated risks before transitioning to `approved`.

A request such as "keep going autonomously unless scope or production risk changes" authorizes continued safe investigation and in-envelope implementation. It does not authorize proceeding through a newly discovered architecture limitation or cross-tenant risk.

## Observable stop conditions

Use this table as the default stop policy. Add task-specific signals to the approval envelope.

| Observable signal | Immediate action | Record and ask for | Resume when |
| --- | --- | --- | --- |
| Product behavior or success criteria must change | Freeze affected work; invalidate Product and dependents | Before/after semantics, options, recommendation | Revised Product decision is approved |
| Approved technology cannot enforce a required invariant | Stop affected implementation; invalidate Architecture and dependents | Reproduction, alternatives, migration and rollback impact | Revised Architecture is approved and dependents revalidated |
| Security, privacy, authorization, or cross-tenant uncertainty | Stop promotion; default to deny; enter full-factory or incident handling | Threat path, containment, safe design, verification plan | Risk is contained and required decision/evidence exists |
| Dirty user changes semantically overlap required edits | Leave files untouched | Exact paths/regions and narrow resolution options | Ownership or merge choice is explicit |
| A destructive, costly, external, or production action is not authorized | Do not execute it | Exact target, impact, recovery path, requested authority | Explicit scoped approval is recorded |
| Test environment is flaky or proof cannot be reproduced | Do not call the candidate verified; isolate and characterize | Run history, failure signatures, reliable alternative | Required evidence is reproducible on the candidate |
| Retry or review-loop budget is exhausted | Mark the affected unit `blocked` | Attempts, changed hypotheses, unresolved decision | A new hypothesis, decision, or budget is approved |
| Current workspace differs from checkpoint without explanation | Stop writes and reconstruct provenance | Status delta and possible owners | Drift is attributed and baseline refreshed |
| Worker changed unowned files or used stale inputs | Reject integration and quarantine the candidate | Diff, base mismatch, required redo scope | Clean scoped result is produced |
| Deadline expires before evidence or approval | Preserve safe state and hand off partial work | Verified facts, unverified work, rollback, next decision | User extends scope/time or a new session resumes |
| Incident mitigation fails or rollback trigger fires | Stop rollout and execute the authorized rollback | Observed metrics, failed condition, current impact | Service is safe and a new mitigation is approved |

Do not convert a stop into a warning merely because time is short. Continue only independent work explicitly identified as safe in canonical state.

## Partial-work recovery and handoff

Leave partial work reviewable and reversible even when the task stops unexpectedly.

### Stabilize before handoff

1. Stop new writes and concurrent integrations.
2. Leave the repository buildable when practical; otherwise identify the exact broken boundary.
3. Do not leave a half-applied migration, active destructive job, exposed credential, or ambiguous production flag.
4. Disable incomplete user-facing behavior by the approved reversible mechanism.
5. Capture the candidate revision or patch, dirty-worktree reconciliation, and external-resource inventory.
6. Run the cheapest relevant check that truthfully describes the stopped state.
7. Clean up only resources proven to be agent-owned; record retained resources and expiry.

### Write the recovery handoff

Include:

- requested outcome and current route;
- canonical phase states, including `blocked` or `invalidated` reasons;
- completed, partially completed, and untouched slices;
- approvals and the exact decision versions they cover;
- pre-existing dirty state and agent-created delta;
- changed files, candidate identifier, and review status;
- commands run with timestamps and results;
- local, isolated, staged, deployed, and production-observed evidence clearly separated;
- open risks, failed attempts, and exhausted budgets;
- rollback or containment state;
- active processes and external resources with owners;
- exact next action, prerequisites, and stop conditions.

Use `complete` only when the completion contract is satisfied. Use `verified` for a candidate that has required evidence but has not crossed an unapproved release boundary. Use `blocked` or `invalidated` for partial work rather than optimistic prose.

At final handoff, reconcile every changed path against the baseline and state whether it is user-owned, agent-owned, generated, or unresolved. A fresh controller must be able to resume safely without reconstructing decisions from chat.
