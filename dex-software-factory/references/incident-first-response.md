# Incident First Response

Read this entire compact runbook before coordinating urgent containment. Its purpose is to bound immediate harm without making responders ingest the full factory manual during an outage. It does not waive authority, evidence, or human accountability. After harm is bounded, read the longer Incident references routed by `SKILL.md` before replay, durable repair, or any release/completion claim.

## 1. Declare the situation and the control roles

Record immediately, in the existing incident system and the canonical workflow directory. Do not leave the incident record, brief, or restartable handoff as an empty placeholder while action is active:

- observed harm, affected users/data/money, start time, severity, and confidence;
- incident commander, technical lead, operator, communications owner, and decision authority;
- current code, configuration, schema, deployment, provider, and feature-flag identities;
- whether this is a standalone Incident lane or an incident overlay on Standard/Full work;
- the next decision time and a no-go cutoff that preserves time for verification and rollback.

Do not claim a root cause from correlation. Separate observed facts, hypotheses, and unknowns.

## 2. Choose the smallest safe move

Prefer, in order:

1. stop or disable the harmful path;
2. reduce exposure with an existing flag, queue pause, rate limit, or traffic control;
3. roll back a known deployment/configuration when its reverse effects are understood;
4. ship the smallest reversible mitigation that restores the violated invariant;
5. hand off with containment still active when proof cannot be completed safely.

Do not broaden an outage patch into cleanup or a structural rewrite. Code rollback alone may not reverse charges, messages, data writes, webhooks, migrations, or provider effects; name reconciliation and compensation separately.

## 3. Build the minimum containment packet

Before any production mutation, the operator packet names:

- exact candidate or configuration/action identity;
- observed invariant and the symptom this action should stop;
- authority boundary and named approver;
- available reproduction, failure-path, static, or focused-test evidence;
- blast radius, dependencies, and known counter-effects;
- rollout steps, canary or smallest cohort, and concurrency/rate limits;
- abort signal, rollback/disable steps, and who can execute them;
- metrics/logs/queries to observe, expected direction, and an exact UTC start/end observation interval;
- queue replay, migration, data reconciliation, and money reconciliation obligations, each with owner and current disposition;
- residual unknowns and the next decision time.

If the exact action, authority, abort signal, and observation plan are absent, the mutation is blocked.

## 4. Preserve human control

Get the fastest available qualified accountable human to inspect the exact diff/action and packet before mutation. Automated review may supplement that review but never represents it.

Skip the pre-mutation human review only when all are true:

- an existing break-glass runbook covers this class of action;
- a named authorized person invokes it for the exact candidate and action;
- delay creates greater imminent harm;
- scope and expiry are bounded;
- the state records reason, actor, authority, timestamps, environment, runbook, and post-review deadline.

Break glass is not a reusable approval. It authorizes only its recorded candidate/action and requires post-containment human review by the recorded deadline. One controlling E4 record names that exact `Action`, `Action at`, and `Break-glass authorization` ID; its action time and observation interval fall inside the authorization window. Generic “emergency approved” prose or authority assembled from separate records is not a binding.

## 5. Execute as a measured experiment

1. Preserve pre-change evidence and current identities.
2. Apply the smallest cohort or disablement first.
3. Observe the named signals for an exact `start=<ISO-UTC>; end=<ISO-UTC>` interval.
4. Abort immediately when an abort predicate fires; do not improvise a larger fix in production.
5. Record the exact operator, `Action at`, timestamp at or after interval end, deployment/configuration identity, cohort, outcome, and evidence location. Reject missing or placeholder identities such as `unavailable`. Use `Outcome: contained` only for a containment claim and `Outcome: observed` only for a staged/deployed/production-observed claim.
6. Keep status honest: `unmitigated`, `contained`, `deployed`, and `production-observed` are different claims.

Containment means the immediate harmful path is bounded for the stated scope. It does not prove root cause, permanent repair, data correctness, or full recovery.

## 6. Stabilize, reconcile, then expand context

After containment:

- quarantine uncertain retries/replays and reconcile unknown prior effects before resuming them;
- preserve append-only ledgers for charges, messages, migrations, repairs, and compensations; link every completed obligation from the Incident/Release artifact and keep unknown effects blocked;
- obtain the required post-containment human review by `post_review_due_at`; once overdue, a merely contained/staged/deployed state is not valid without that review, and `production-observed` always requires it;
- read `execution-and-recovery.md`, `review-release-operations.md`, and `artifact-contracts.md` completely;
- establish root cause with reproduction or primary evidence;
- invalidate affected decisions and open a linked Standard/Full durable-fix workflow;
- communicate what is observed, contained, still unknown, and owned next.

Urgency changes order, not truth. Missing evidence remains missing evidence.
