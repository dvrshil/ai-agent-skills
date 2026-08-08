# Software Factory

An adaptive human-agent operating system for building production software with the lights on.

It turns product intent, architecture, program design, implementation, review, and release into one durable workflow without forcing the same ceremony onto every task. Small work stays fast. Ambiguous or high-risk work receives the planning, human decisions, review, and operational evidence its consequences justify.

## Source and thesis

This skill is an operational adaptation of Dex Horthy's **“Why Software Factories Fail (or: harness engineering is not enough)”**:

- The full upstream essay prose is bundled as `Why Software Factories Fail.md`; its two local companion links are retargeted into this README so the package has no dead or confusing side-quest path.
- The canonical upstream source is [HumanLayer's `wsff.md`](https://github.com/humanlayer/advanced-context-engineering-for-coding-agents/blob/main/wsff.md).
- `references/theory-to-operations.md` maps the source's complete argumentative flow into explicit operating rules while preserving its caveats and the author's disclosed HumanLayer affiliation.
- [ATTRIBUTION.md](ATTRIBUTION.md) records the third-party provenance and licensing boundary. The upstream source repository does not currently publish a license file, so the bundled essay, companion text, and figures remain upstream material and are not relicensed by this skill's MIT license.

The canonical essay contains one same-document “80/20 rule” fragment whose heading actually lives in its companion essay. In this package, both that fragment and the later “where does the time go” link point to the integrated section below. The upstream prose is otherwise preserved, and its original snapshot hash is recorded in [ATTRIBUTION.md](ATTRIBUTION.md).

The central argument is not “agents are bad” or “use four planning documents.” It is that cheap generation moves the constraint to review, while fast automated verifiers do not reliably measure long-term maintainability. More loops and better harnesses raise the floor, but do not remove the need for human product judgment, architecture, code-shape decisions, and readable review. Sustainable leverage comes from making expensive decisions early and implementing in small, observable vertical slices.

## Where does the time go?

This is the short answer for a human installer wondering why this skill is so operationally detailed: writing code was never the whole delivery system, so making code generation dramatically faster does not make planning, review, verification, rollout, or recovery disappear. The point of the extra machinery is to compress those other costs without hiding them.

_Upstream companion to [Why Software Factories Fail](https://github.com/humanlayer/advanced-context-engineering-for-coding-agents/blob/main/wsff.md), reproduced here so its argument is visible at installation time._

Even before AI, only 25-50% of the time to ship a feature was writing the code itself. The rest was aligning/planning, code-review/rework, and testing/verifying the solution.

<div align="center"><img src="images/wheel-1-wm-shadow.png" width="50%" alt="Pre AI: a two-day feature where coding is only 2-4 hours -- planning, code review, and testing fill out the wheel"></div>

If you're only using AI to write the code, then you're taking the 2-4 hours of coding time down to 10-20 minutes, but you haven't accelerated anything else here.

<div align="center"><img src="images/wheel-2-wm-shadow.png" width="50%" alt="Naive AI: coding shrinks to 20 minutes, but planning, review, and testing are unchanged"></div>

But if you use AI to help you plan and align, then you actually get closer to 2-3x faster.

<div align="center"><img src="images/wheel-3-wm-shadow.png" width="50%" alt="Model-assisted planning and alignment: every slice shrinks -- coding from AI, review and testing because we aligned well"></div>

### The 80/20 rule in AI coding leverage

Let's assume that if you yolo a two-sentence prompt into your factory, your chance of getting a fully mergeable result is about 50%, and the chance you have to rework it is 50%.

<div align="center"><img src="images/rework-1-wm-shadow.png" width="50%" alt="Chance you'll have to rework it: a two-minute prompt lands at about 50%"></div>

Now let's say you are a principal engineer with 10 years of experience and the whole codebase across 100 repos downloaded into your head. You spend an afternoon writing a perfectly detailed spec by hand. Your odds are better, but you probably still have about a 10% chance that you'll have to redo something significant.

<div align="center"><img src="images/rework-2-wm-shadow.png" width="50%" alt="An afternoon hand-writing a detailed spec drops the rework chance to about 10%"></div>

At the far end, write every line yourself. Nothing is left for the agent to get wrong, so the rework chance goes to zero.

<div align="center"><img src="images/rework-3-wm-shadow.png" width="50%" alt="Write all code by hand: about zero percent rework, but no agent leverage"></div>

For this example, “chance you'll have to change something” and “how painful the change will be” are blurred into one percentage, though they are separate variables. If a model is 50% likely to get a button style wrong but the fix is one cheap prompt, the combined expected pain is low.

$$\text{expected pain} = P(\text{you'll have to change it}) \times \text{how painful the change is}$$

If you draw this out, there is an inverse relationship between effort invested up front and expected pain.

<div align="center"><img src="images/expected-pain-wm-shadow.png" width="50%" alt="Expected pain versus effort up front: about 80% of expected pain is gone in the first few minutes"></div>

What you do not want is to spend 6 hours planning a task for which you could have eliminated 80% of the expected pain in the first 10 minutes. For large work, use all the relevant phases; skip Product when it does not apply, such as for some large refactors. In most cases, send a model to implement 1-3 slices at a time and review as you go. It is much cheaper to re-steer early—whether the problem is internal design or actual functionality—than to reach the far side of 2,000 lines of code with no clear idea what is broken.

That is the reason for the adaptive lanes in this skill. It is intentionally more than a coding loop, but it is not a demand for maximum process on every task: Fast stays small, while Standard, Full, and Incident add only the controls justified by expected rework and operational consequence.

## What changed in this edition

The previous version reduced the source to four mandatory gates. This edition makes the workflow operational:

- Routes work through Fast, Standard, Full, or Incident lanes according to consequence rather than line count.
- Uses an approval envelope so authorized routine work continues without asking after every command or slice.
- Reads current brownfield code and worktree state before designing.
- Uses the repository's plan convention instead of hardcoding `docs/plans/`.
- Records machine-readable state, decisions, approvals, evidence, risks, reviews, and handoffs.
- Defines exact invalidation and backtracking when implementation disproves the plan.
- Separates safe agent parallelism from conflicting shared-state implementation.
- Requires behavioral, maintainability, security, operational, rollout, and rollback evidence in proportion to risk.
- Distinguishes local verification, release readiness, deployment, and production observation.
- Preserves a human-reviewable path through production code.

## The four lanes

| Lane | Typical work | Control model |
|---|---|---|
| **Fast** | Obvious, low-risk, reversible change | Inspect, test, implement, diff-review, verify inline; no factory-state directory |
| **Standard** | Meaningful bounded feature or multi-file change | One combined plan and approval envelope, then a few vertical slices |
| **Full** | High ambiguity/blast radius; billing, auth, privacy, migrations, distributed state, public contracts, infrastructure, production rollout | Separate Product, Architecture, Program Design, and Slice Plan decisions |
| **Incident** | Production degradation or urgent containment | Contain, reproduce, apply the smallest reversible mitigation, verify, observe, record follow-up debt |

The route can escalate as evidence reveals risk. The skill intentionally does not turn “human in the loop” into “human approves every tiny step.”

## Package

```text
software-factory/
├── SKILL.md
├── README.md
├── LICENSE
├── ATTRIBUTION.md
├── Why Software Factories Fail.md
├── images/                    # all local figures referenced by the source
├── agents/
│   └── openai.yaml
├── references/
│   ├── theory-to-operations.md
│   ├── artifact-contracts.md
│   ├── execution-and-recovery.md
│   ├── incident-first-response.md
│   ├── review-release-operations.md
│   ├── source-assets.sha256
│   └── scripts/
│       └── factory_state.py
```

`SKILL.md` is the compact control plane. References load only when their operational condition occurs:

- Read `theory-to-operations.md` for the full failure model, policy work, or Full-lane reasoning.
- Read `artifact-contracts.md` when creating, resuming, invalidating, or handing off durable state.
- Read `execution-and-recovery.md` for unknown, overlapping, dependency-relevant, generated, or multi-writer dirty state; multiple agents; compaction; plan drift; blocked loops; or incidents. A known-disjoint, stateless Fast edit stays on the inline `SKILL.md` contract.
- Read `incident-first-response.md` completely and immediately when active harm requires time-sensitive containment.
- Read `review-release-operations.md` for evidence design, specialist maintainability review, migrations, external effects, rollout, rollback, or Standard/Full/Incident completion. Ordinary Fast completion uses the inline `SKILL.md` contract unless a risk trigger selects specialist review.

`SKILL.md` contains the authoritative routing table. Full-lane work reads the four core operational references. During active harm, Incident work reads the compact first-response runbook completely before containment, then reads the complete artifact, execution/recovery, and review/release references after harm is bounded and before replay, durable repair, or a release/completion claim. Factory-policy, lights-off autonomy, maintainability-verifier, and skill-maintenance work reads the unabridged essay before the affected operational references. A request to understand or audit the whole method reads the original and all five references. Once a reference is selected, read it completely rather than filling gaps from memory.

## Using the skill

Invoke it explicitly:

```text
Use $software-factory to add organization billing with seat-based upgrades.
```

Or let the skill trigger for non-trivial brownfield work, architecture changes, multi-file features, migrations, authorization, billing, external side effects, or production-risk changes.

Good starting requests include the outcome and autonomy preferences:

```text
Use $software-factory for this feature. Move autonomously through routine work,
but stop for product-semantic, security, destructive-data, or production decisions.
Batch review after 1–3 small slices and preserve my current dirty worktree.
```

```text
Use $software-factory in incident mode. Contain the regression first, avoid
unrelated refactoring, show the evidence for the root cause separately from
the mitigation, and leave a follow-up plan for the structural repair.
```

## Durable state helper

For Standard, Full, and Incident work, initialize state in the exact workflow directory selected by repository/user instructions (default `.plans/<feature-slug>/`; do not append the slug twice). Fast work deliberately has no `factory-state.json`; if it needs restartable state, durable approvals, or an external/release boundary, reroute it to Standard before continuing:

```bash
python3 /path/to/software-factory/references/scripts/factory_state.py init \
  .plans/team-plan-upgrades \
  --feature "Team plan upgrades" \
  --lane full
```

Inspect or validate it:

```bash
python3 /path/to/software-factory/references/scripts/factory_state.py status \
  .plans/team-plan-upgrades

python3 /path/to/software-factory/references/scripts/factory_state.py validate \
  .plans/team-plan-upgrades
```

Generate the immutable fields for an approval entry after its envelope and decision artifacts are final:

```bash
python3 /path/to/software-factory/references/scripts/factory_state.py approval-basis \
  .plans/team-plan-upgrades \
  --scope approval_envelope \
  --scope product \
  --scope architecture \
  --artifact 01-product.md=v1 \
  --artifact 02-architecture.md=v1 \
  --json
```

Add `--json` to any command for automation-friendly output. `approval-basis` is read-only and emits the immutable normalized scope/digest, current envelope version/digest, and every named artifact's path/version/digest for direct use in an approval record. The dependency-free schema-v4 helper publishes state last through an exclusive randomized temporary file and no-overwrite link, rejects workflow-directory symlink ancestors, and initializes lane-appropriate canonical paths—including a timestamped Incident investigation and Standard's combined plan. `status` and `validate` enforce the requested release boundary, scope/envelope/artifact-bound approvals while retaining non-empty historical bindings append-only, approval-bound transition chronology, continuous typed phase/slice/release/Incident-mode history, known recovery scope identities, stable slice identities bound to the approved plan, bounded review batches, direct and dependency-propagated invalidation/revalidation and preservation proof, exact candidate/base/head lineage, phase-specific design surfaces and unambiguous restart artifacts, machine-readable environment authority approved strictly before action, explicit-success item-reconciled operational ledgers with reproducible canonical digests, honest release states, claim-specific E1–E4 provenance, exact retained break-glass provenance covering the action interval and current-time deadlines, fully valid durable-fix workflow links, aggregate fail-closed review findings, post-freeze review plus accountable-human attestation timing, and contained non-symlink paths.

Development tests and verifier scratch artifacts are intentionally not shipped in the skill directory. Validation lives outside the distributable tree so invocation loads only runtime instructions, references, source assets, metadata, and the state helper.

## Approval model

An approval envelope records:

- Actions the agent may take autonomously.
- Decisions reserved for the user or production operator.
- Review cadence.
- Retry and fix/re-review budgets, plus expiry conditions.
- Observable stop conditions.
- Environments and external mutations actually authorized.

Approvals apply to a specific envelope and decision set. Each approval records the envelope version/hash and every approved artifact's path, semantic version, and SHA-256. Replacing either the envelope content or an approved file makes the approval mechanically stale. If implementation reveals that a database cannot enforce an invariant, a cross-tenant risk exists, or user-visible semantics must change, the skill invalidates only affected downstream decisions and requests approval for the revised load-bearing choice. It does not restart everything or continue against a stale plan.

## Agent orchestration

The primary controller alone owns canonical state, integration, and completion claims. Parallel agents are appropriate for independent read-only archaeology, isolated tests, feasibility research, and fresh reviews. Concurrent edits to the same files, schema, lockfile, plan state, or mutable environment are serialized.

Every delegated task receives a bounded brief, exclusive ownership, expected evidence, output artifact, and stop conditions. Artifact paths—not pasted chat history—carry durable context.

## Verification philosophy

Tests establish bounded behavior; they do not prove long-term maintainability or production safety. Depending on risk, the final evidence also covers:

- Observable product behavior and failure paths.
- Regression, types, lint, build, integration, and end-to-end checks.
- Change locality, boundaries, dependency direction, and code comprehension.
- Authorization, privacy, data integrity, retries, ordering, and idempotency.
- Migration compatibility, feature flags, telemetry, rollout, rollback, and compensating actions.
- Independent review and a human-readable final diff.

The skill never treats `unmitigated`, `contained`, `local-candidate`, `release-candidate`, `deployed`, and `production-observed` as synonyms.

## Validation for skill maintainers

The regression and packaging tests are maintained outside the distributable so test-run artifacts cannot pollute an installed skill. From this skill's development workspace, run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s work/software-factory-quality/tests -v
```

Validate a generated workflow state with `factory_state.py validate`. When changing the skill itself, re-run realistic pressure scenarios for brownfield risk, user-requested autonomy, plan invalidation, incidents, and unavailable production evidence. Preserve the full upstream essay prose, the README-integrated companion argument, and the source snapshot provenance; verify figure checksums and ensure every bundled local figure/link resolves after packaging.

## License and attribution

Original skill code and authored operational documentation are distributed under the MIT License; see [LICENSE](LICENSE). The bundled unabridged essay prose, README-integrated companion text, and figures are credited to Dex Horthy/HumanLayer and retain their upstream rights; see [ATTRIBUTION.md](ATTRIBUTION.md). Inclusion of third-party material does not imply endorsement of this adaptation.

## Boundaries

- This skill does not authorize merging, pushing, deploying, enabling flags, charging money, contacting users, deleting data, or modifying production merely because implementation is requested.
- It does not promise zero incidents or perfect maintainability.
- It does not replace repository-specific instructions, accountable reviewers, operators, security review, or legal/compliance requirements.
- It is designed to make assumptions, authority, evidence, and residual risk explicit so agents can move quickly without hiding the cost elsewhere.
