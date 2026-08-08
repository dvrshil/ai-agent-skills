# Why Software Factories Fail: Theory to Operations

This reference maps Dex Horthy's essay to the operating rules of this skill. It is a causal map, not a substitute for the source and not an assertion that every empirical question in the essay is settled.

## Contents

1. [Sources and provenance](#sources-and-provenance)
2. [Evidence vocabulary](#evidence-vocabulary)
3. [The throughput narrative](#1-i-guess-we-doin-loops-now-the-throughput-narrative)
4. [Production brownfield scope](#2-scope-production-brownfield-work-not-casual-vibe-coding)
5. [Factory history and the review constraint](#3-a-brief-history-feedback-loops-existed-before-agents)
6. [Lights-off failure](#4-this-is-going-to-go-great-its-not)
7. [Maintainability degradation](#5-models-degrade-codebase-quality-over-time)
8. [Harness reinforcement learning and reward boundaries](#6-harness-success-reinforcement-learning-and-its-reward-boundary)
9. [The maintainability-verifier gap](#7-verifying-quality-is-orders-of-magnitude-harder-than-did-the-tests-pass)
10. [Slow frontier progress](#8-the-frontier-is-getting-better-slowly)
11. [Turning the lights back on](#9-turning-the-lights-back-on-human-judgment-at-the-constraint)
12. [Adaptive workflow depth](#10-30-minutes-of-planning-saves-hours-of-review-adaptive-depth-not-universal-ceremony)
13. [Pull-request quality](#11-you-probably-feel-like-you-have-too-many-pull-requests)
14. [The 2–3x constraint conclusion](#12-a-theory-of-constraints-2026-edition-the-23x-conclusion)
15. [What the essay does not establish](#13-what-the-essay-does-not-establish)

## Sources and provenance

- [Unabridged local source](../Why%20Software%20Factories%20Fail.md)
- [Canonical upstream source](https://github.com/humanlayer/advanced-context-engineering-for-coding-agents/blob/main/wsff.md)

The local package also includes the source's referenced `images/` figures. Its linked “Where does the time go” companion is incorporated into the package [README](../README.md#where-does-the-time-go), so the original's visual and supplementary flow remains inspectable offline without a confusing side-quest directory.

The essay is written by the founder of HumanLayer, a company selling human-agent collaboration tools. The author discloses that commercial and intellectual bias at the outset and returns to a HumanLayer product pitch at the end. Preserve that disclosure when relying on the essay. The workflow below is justified as a risk-management response to the essay's model, not as independent proof of the author's empirical claims.

## Evidence vocabulary

This map distinguishes four kinds of statements:

- **Observed or reported:** a cited mechanism, benchmark procedure, or external report. Its scope and methodology still matter.
- **Firsthand:** the author's account of HumanLayer's experience. Useful operational evidence, but one team's experience is not a controlled study.
- **Inferred:** a causal explanation or generalization argued from observations. Treat it as a working model, not established fact.
- **Prescriptive:** the author's recommended response. The corresponding `MUST`, `SHOULD`, and `MAY` rules below are binding for the skill even when the premise remains uncertain.

The essay's main causal chain is:

> Faster generation shifts the constraint to review -> removing human review increases reliance on fast verifiers -> fast verifiers measure short-horizon correctness better than long-horizon maintainability -> unobserved design debt accumulates -> later change and incident costs erase apparent velocity -> front-loaded decisions, small end-to-end slices, and human code review recover sustainable leverage.

The external reports and personal experience make this chain plausible; they do not prove every arrow. The skill therefore uses it as a conservative operating hypothesis and requires evidence from the current task and codebase.

## 1. `i guess we doin loops now`: the throughput narrative

**Essay move.** The opening describes the prevailing lights-off narrative: the human is the bottleneck, models are good enough, code is effectively free, and more autonomous loops should therefore produce more shipped software. StrongDM and OpenAI/Symphony are examples of the broader movement, not evidence that every implementation succeeds or fails.

**Causal role.** Once generation is cheap, queue throughput becomes easy to optimize and easy to mistake for delivery value. The disputed step is the assumption that verification and maintenance quality scale with generation.

**Operational consequences.**

- The skill **MUST NOT** use generated lines, agent count, task count, or queue throughput as a completion or quality metric.
- The controller **MUST** optimize for verified user outcome, reviewability, maintainability, and safe release, not maximum parallel output.
- Automated loops **MAY** accelerate bounded research, implementation, testing, and review, but every loop **MUST** have a stop condition, an evidence requirement, and an owner.

### 1.1 `it's uh...it's going`: warning signals, not proof

**Essay move.** The author cites public outage stories, commentary that codebases are deteriorating, sparse information about StrongDM's experiment, and Faros AI findings of weaker review and higher incident/bug measures. He explicitly calls the Faros report a correlation signal rather than a smoking gun and admits the argument feels directionally right to him.

**Causal role.** Increased AI use, reduced review, and worse production outcomes co-occur in the cited material, supporting caution but not identifying a single cause.

**Operational consequences.**

- The skill **MUST** label correlation, anecdote, inference, and direct repository evidence separately.
- Risk signals **MUST** trigger investigation or stronger verification; they **MUST NOT** be reported as a proven root cause without task-specific evidence.
- Unavailable evidence **MUST** remain an explicit gap. Sparse public reporting is not permission to invent a success or failure conclusion.

### 1.2 `You're holding it wrong` (you're not)

**Essay move.** The author rejects the claim that poor results are always caused by insufficient prompting, context, tokens, or harness sophistication. He cites his own history of teaching advanced agent workflows to show that his objection is not based on avoiding serious harness work. That establishes experience and perspective, not neutral authority.

**Causal role.** Blaming every failure on operator technique makes the proposed remedy unfalsifiable: every bad outcome merely calls for more tokens or another loop.

**Operational consequences.**

- Repeated failure **MUST NOT** default to “spend more tokens.” The controller **MUST** classify the blocker: missing evidence, ambiguous intent, invalid design, tool failure, model limitation, or external dependency.
- User or operator blame **MUST NOT** substitute for concrete failure evidence.

### 1.3 `This is not a skill issue`

**Essay move.** The explicit thesis is that harness work cannot, by itself, repair limitations produced by model training and reward design. The essay promises a history of the factory, an account of the benchmark/training mismatch, and a practical path to speed without lights-off operation; it intentionally argues in framework-independent terms.

**Causal role.** Better tool use can improve execution, but repeated prompting cannot guarantee a capability that the model or verifier does not reliably possess.

**Operational consequences.**

- Retry and review loops **MUST** be bounded. When the same failure recurs, stop, preserve evidence, change strategy, or request the relevant human decision.
- Harness features and skills **MUST** be treated as execution aids, not maintainability proofs.
- The workflow **MUST** define outcomes and evidence independently of any particular agent framework, plugin, or vendor.

## 2. Scope: production brownfield work, not casual vibe coding

**Essay move.** The argument distinguishes side projects with few users from long-lived production systems. The author's estimate that agent-built systems may begin exhibiting brownfield constraints after three to six months is experiential, not a measured threshold.

**Causal role.** Consequence, lifespan, coupling, and cost of change determine the necessary rigor; “AI-generated” versus “human-written” does not.

**Operational consequences.**

- Routing **MUST** consider ambiguity, reversibility, blast radius, longevity, and production consequence.
- Obvious, reversible, low-risk work **SHOULD** use the fast lane. Meaningful bounded work **SHOULD** use the standard lane. Money, authorization, privacy, destructive data change, public contracts, distributed consistency, infrastructure, or production rollout **MUST** use the full factory unless an incident requires containment first.
- Throwaway prototypes **MAY** trade maintainability for speed only when that status and disposal boundary are explicit.
- Codebase age or line count **MUST NOT** be used as the sole routing rule.

## 3. A brief history: feedback loops existed before agents

### 3.1 The 2022 software factory

**Essay move.** The pre-AI factory already contains linked loops: humans choose work, trackers hold state, developers implement, CI and humans review, changes ship, monitoring detects failures, and user feedback re-enters planning.

**Causal role.** Delivery is a socio-technical control system, not a code-generation step. Replacing the builder does not remove the need for product choice, state, feedback, verification, or operations.

**Operational consequences.**

- One primary controller **MUST** own canonical task state, decisions, and evidence.
- The skill **MUST** preserve explicit feedback paths from verification, review, rollout, incidents, and users back to the relevant decision or slice.
- Agents **MUST NOT** infer authority to merge, deploy, enable production behavior, contact users, or mutate external systems merely because they can implement code.

### 3.2 `front-loading alignment`

**Essay move.** Traditional teams spend time on product and architecture alignment because implementation and review are expensive. The claim that a small amount of planning can save hours of rework is an experience-based leverage claim, not a guaranteed ratio.

**Causal role.** A decision changed in prose is cheaper than the same decision changed after it has propagated through a large diff.

**Operational consequences.**

- Significant ambiguity **MUST** be resolved at the earliest phase that owns it: product intent before architecture, architecture before program shape, and program shape before broad implementation.
- Planning depth **MUST** be proportional to the cost of misunderstanding. The skill **MUST NOT** impose full ceremony on trivial work.
- Later evidence that invalidates an upstream decision **MUST** invalidate only affected downstream work, preserve the former decision, and backtrack deliberately.

### 3.3 The agentic factory: generation accelerates, review becomes the constraint

**Essay move.** Agents reduce build time from hours or days to minutes or hours, while human understanding and testing often remain slower. Automated review, browser testing, incident intake, and user-feedback intake speed individual loops but can leave review as the limiting step.

**Causal role.** Increasing work in progress faster than review capacity creates a backlog of changes whose value and safety are not yet known.

**Operational consequences.**

- Parallelism **MUST** be bounded by independent scopes and integration/review capacity.
- Subagents **SHOULD** handle independent read-only research, isolated verification, or non-overlapping implementation. They **MUST NOT** concurrently edit canonical state or the same files.
- The controller **MUST NOT** dispatch more implementation than can be integrated and reviewed in small, comprehensible increments.
- Review latency **SHOULD** be reduced by prior alignment and small diffs, not by silently deleting review.

### 3.4 The lights-off factory

**Essay move.** Lights-off operation removes the human code reader and compensates with more tests, sandboxes, orchestration, automated review, monitoring, rollout controls, and feedback collection.

**Causal role.** Those mechanisms detect many failures, but the factory now assumes that their combined signals are a sufficient proxy for maintainability and design judgment. The remainder of the essay disputes that assumption.

**Operational consequences.**

- Tests, static analysis, review agents, sandboxes, observability, rollout controls, and user feedback are all **REQUIRED when risk warrants them**, but they **MUST** be treated as complementary evidence.
- For production-intended standard- and full-lane changes, a human **MUST** read the material code diff before merge or enablement. Automated review can prioritize attention but cannot satisfy this requirement.
- High-risk slices **SHOULD** receive human review at slice boundaries so that codebase familiarity and correction cost remain bounded.

## 4. `This is going to go great (its not)`

**Essay move.** The author states the deliberately controversial conclusion that lights-off factories do not work. At this point it is the thesis to be supported, not a finding independently established by the preceding warning signals.

**Causal role.** This converts the opening concern into the question the rest of the essay must explain: why do more loops and fast checks fail to replace long-horizon judgment?

**Operational consequences.**

- Lights-off operation **MUST NOT** be the default for nontrivial production work.
- Any exception **MUST** state its limited scope, consequence boundary, verifier coverage, rollback, and human owner.

### 4.1 `We tried this`

**Essay move.** HumanLayer's July 2025 experiment put small and medium work through background agents without routine code reading. The author reports that difficult failures later required prolonged archaeology and that repeated episodes led to a hand-written restructuring. This is firsthand evidence with vivid costs, not a controlled or necessarily universal result.

**Causal role.** When humans stop reading the system, latent design debt and lost system familiarity compound. A hard failure then incurs both repair cost and context-reconstruction cost.

**Operational consequences.**

- The controller **MUST** keep plans, decisions, evidence, and slice status sufficient for a fresh session or human reviewer to recover context without reconstructing it from chat.
- Each slice **MUST** end in a reviewable state; long stretches of unreviewed implementation are prohibited for high-risk work.
- Incident work **MUST** route to containment, reproduction, smallest reversible mitigation, verification, and follow-up debt recording rather than forcing normal feature ceremony during an outage.
- A single team's failure story **MUST NOT** be presented as proof that all autonomous workflows fail.

## 5. `models degrade codebase quality over time`

**Essay move.** The author defines the relevant failure as loss of maintainability: changes become non-local, coupled, and prone to “shotgun surgery.” The claim that models cannot preserve or improve quality over time without substantial human steering is the essay's core inference. Footnote 3 narrows it: a model can perform an excellent refactor when a knowledgeable human identifies and directs it; that does not validate lights-off operation.

**Causal role.** One-shot functional success and long-term ease of change are different capabilities. The latter requires recognizing design pressure before an external test necessarily fails.

**Operational consequences.**

- Verification **MUST** evaluate both behavior and maintainability: locality of change, coupling, dependency direction, interface clarity, naming, type integrity, duplication tradeoffs, failure handling, and expected future changes.
- The architecture and program-design artifacts **MUST** expose the intended boundaries and code shape so reviewers can detect drift.
- Refactoring suggestions from agents **MAY** be used aggressively, but their necessity and fitness **MUST** be judged against current code evidence and human-owned intent.

### 5.1 `But surely the models have gotten better since then`

**Essay move.** The author says models have improved substantially at isolated tasks but, in his experience, little at maintaining a codebase over time. He explicitly says he cannot prove this and argues that no good benchmark currently measures the latter capability.

**Causal role.** Progress on one dimension must not be projected onto an unmeasured dimension.

**Operational consequences.**

- Model reputation, recency, or benchmark score **MUST NOT** reduce required evidence for a specific change.
- Claims about maintainability **MUST** be based on the actual diff, boundaries, tests, and review, not model branding.
- The skill **MUST** remain revisable: if reliable longitudinal evidence or verifiers emerge, this conservative control can be reevaluated.

## 6. Harness success, reinforcement learning, and its reward boundary

### 6.1 `Claude Code won because of Reinforcement Learning inside the harness`

**Essay move.** Earlier CLI agents had similar tools and strong context engineering, and SWE-Agent showed that tool shape affects performance. The author presents in-harness reinforcement learning as the canonically accepted explanation for Claude Code's execution quality and commercial rise. That explanation is plausible and industry-supported, but revenue and chronology do not independently prove the causal claim.

**Causal role.** Teams controlling both weights and harness can train reliable tool use more effectively than harness-only teams. This explains why tool-loop competence can improve sharply without implying equal improvement in architectural judgment.

**Operational consequences.**

- Tool and artifact interfaces **SHOULD** be simple, explicit, and deterministic because interface shape affects agent reliability.
- The skill **MUST** use the strongest available model/tooling pragmatically while keeping safety and review obligations invariant.
- Reliable editing, search, or command execution **MUST NOT** be conflated with reliable product, architecture, or maintainability judgment.

### 6.2 `Coding Agent RL in 60 seconds`

**Essay move.** The simplified loop is: generate solution traces, score them with a verifier, and update weights to make high-scoring traces more likely. Repeating this at scale makes the verifier's measurable objective consequential.

**Causal role.** Models become especially capable at behavior that yields frequent, cheap, reliable rewards. What cannot be scored quickly and reliably is harder to optimize directly.

**Operational consequences.**

- Every automated loop **MUST** state what its verifier measures and what it omits.
- Passing a verifier **MUST** support only the claim that verifier can establish; it **MUST NOT** silently stand in for product correctness, maintainability, security, or production health.
- Completion evidence **MUST** separate behavioral tests, static checks, observable demonstrations, diff review, rollout readiness, deployment, and production observation.

### 6.3 `There's no penalty for bad design`

**Essay move.** SWE-bench Multilingual rewards whether a hidden failing test is fixed and existing tests remain green. Agent-authored test edits are discarded before grading. This is a concrete description of a benchmark procedure. The essay correctly cautions that a benchmark is not itself an RL verifier; the example illustrates the shape and limits of short-horizon scoring. A patch can receive full reward while degrading design if the grader does not encode that cost.

**Causal role.** Optimizing observable test outcomes does not penalize unnecessary catches, unsafe casts, misplaced responsibilities, or other maintainability erosion unless a verifier happens to detect them.

**Operational consequences.**

- New behavioral tests **MUST** be capable of failing on the pre-change behavior; a test that passes before the fix is not evidence for the change.
- Agents **MUST NOT** skip, weaken, delete, or mock away relevant tests to obtain green status.
- Test success **MUST** be followed by diff review against codebase conventions and the approved architecture/program design.
- Broad catches, type escapes, suppressed diagnostics, and unrelated rewrites **MUST** receive explicit justification or be removed.

## 7. `Verifying quality is orders of magnitude harder than did the tests pass`

**Essay move.** Tests return a signal in seconds; bad architecture may impose its cost weeks, months, or years later, when a new requirement reveals excessive change amplification. Most benchmark tasks disclose a fixed problem up front, whereas real software discovers requirements over time. The claim that this makes maintainability much harder to optimize is an inference grounded in the mismatch of feedback horizons. The author acknowledges that RL and benchmarks differ, and infers that solved RL capability would likely influence benchmark design.

**Causal role.** Delayed, diffuse costs cannot be reliably back-propagated to the design choice that created them. Fast deterministic checks therefore have a structural blind spot.

**Operational consequences.**

- High-cost or hard-to-reverse decisions **MUST** be surfaced before implementation and recorded with assumptions, consequences, and rollback or migration strategy.
- The skill **MUST** prefer clear, local, reversible designs when current requirements do not justify additional coupling.
- Final review **MUST** ask how the next plausible change would propagate, not only whether today's tests pass.
- Deterministic validation **MUST** remain necessary but insufficient for nontrivial completion claims.

## 8. `The frontier is getting better, slowly`

**Essay move.** SWE-Marathon extends task horizon and reward channels; DeepSWE reduces contamination but does not by itself measure quality; Frontier Code adds multi-PR tasks, requires new tests to fail before the patch, and applies a judge model to curated quality rules. These are promising directions, not a solved maintainability oracle. The author's argument that a perfectly reliable quality judge might already be able to generate the better code is suggestive, not a theorem. He argues that more agents and tokens raise the floor but do not move the ceiling set by what training taught the model, while allowing that a future model may change the constraint.

**Causal role.** Better evals catch more defects, but model-based judgment shares model limitations and cannot yet provide a cheap, reliable long-horizon reward.

**Operational consequences.**

- Independent review agents **SHOULD** be used for consequential work because they can raise the floor, find omissions, and challenge assumptions.
- Reviewer agents **MUST** receive bounded, non-duplicative scopes and return findings with evidence; their agreement **MUST NOT** be treated as human approval.
- Test validity checks, mutation-style reasoning, multi-step scenarios, and longitudinal compatibility **SHOULD** be added where proportional to risk.
- The workflow **MUST NOT** freeze today's model limitations into dogma; changes to the evidence landscape should trigger a documented revision.

## 9. `Turning the lights back on`: human judgment at the constraint

**Essay move.** Because maintainability lacks a fast oracle, the author restores human code review and uses AI to front-load decisions across Product Requirements, System Architecture, Program Design, and Vertical Slices.

**Causal role.** Human attention is scarce, so it should be applied when decisions are cheap to change and when a small diff can still be understood—not only after a large patch exists.

**Operational consequences.**

- A human **MUST** retain authority over unresolved product semantics, consequential architecture, material program-shape tradeoffs, and production enablement.
- The controller **MUST** define an approval envelope: what can proceed autonomously, what requires a decision, review cadence, and stop conditions. Routine safe work inside the envelope **SHOULD NOT** require repeated permission.
- Standard- and full-lane production changes **MUST** culminate in a human-readable diff and human code review. Automated review is advisory evidence.
- If a human cannot review the entire generated change with reasonable effort, the work **MUST** be split or reworked before release.

### 9.1 Product review

**Essay move.** A short product artifact defines the user's problem and measurable success before technical design. Technical thoughts are deferred unless feasibility blocks product choice. For visible behavior, rough HTML mockups provide higher-bandwidth alignment than prose. Not every task needs this phase; obvious fixes, copy changes, and one-off scripts may proceed directly. The author recommends involving the eventual reviewer early.

**Operational consequences.**

- Product work **MUST** state user problem, desired outcome, scope, non-goals, and success evidence without prematurely fixing implementation.
- UI behavior **SHOULD** use a disposable, directly inspectable mockup when misunderstanding the interaction would be expensive.
- Feasibility uncertainty **MAY** trigger a bounded prototype or architecture investigation, with product assumptions left explicit.
- Product review **MAY** be omitted when there is no meaningful product decision; the omission and route **MUST** be clear.

### 9.2 System architecture

**Essay move.** Architecture aligns services, endpoints, schemas, queues, stores, contracts, transformations, and end-to-end flow. Diagrams can increase communication bandwidth but can also create false confidence. Architecture is high leverage and still insufficient without program design.

**Operational consequences.**

- Architecture **MUST** be derived from relevant current code and external constraints, not imagined structure.
- The artifact **MUST** identify touched boundaries, contracts, data ownership and query shapes, call flow, external dependencies, failure modes, and migration/rollback consequences as applicable.
- Visuals **SHOULD** be used when they make relationships easier to verify; a diagram **MUST NOT** substitute for explicit contracts or unresolved assumptions.
- If implementation evidence contradicts approved architecture, stop affected work and backtrack rather than patch around the contradiction.

### 9.3 Program design

**Essay move.** Before implementation, expose the internal shape of the change: file layout, key types and signatures, call stacks, and test plan. Lightweight pseudocode, call-stack trees, and file-tree diffs were more readable in the author's experience than elaborate diagrams. These are decisions otherwise discovered during expensive code review.

**Operational consequences.**

- Full-factory work **MUST** specify files, responsibilities, public or pivotal types/signatures, main call stacks, test cases, and least-confident decisions before broad implementation.
- Standard-lane work **SHOULD** include the same information compactly in a combined plan.
- Program-design artifacts **MUST NOT** contain implementation bodies or manufacture abstraction merely to make the plan look complete.
- Reviewers **MUST** be able to challenge ownership, dependency direction, error boundaries, and testability while changing the design still costs prose.

### 9.4 Vertical slices

**Essay move.** Models tend to propose horizontal stack-order plans—migration, service, API, frontend—which delay anything a person can touch. The author instead builds a narrow end-to-end tracer, often with mock data, then replaces mocks and adds business rules and error handling incrementally. He reports that reviewing roughly 100–200 lines and re-steering is cheaper than confronting an opaque 2,000-line change; those numbers are heuristics, not limits.

**Causal role.** An observable path exposes contract and design errors early, while the diff and correction cost are still small.

**Operational consequences.**

- Standard and full-factory implementation **MUST** be organized into independently observable, reviewable vertical slices whenever the system permits it.
- The first slice **SHOULD** be the thinnest end-to-end tracer that proves the boundaries connect; later slices replace mocks, add the real happy path, business rules, failures, and polish.
- Every slice **MUST** end with fresh behavioral evidence, relevant static checks, diff review, state update, and rollback notes.
- Horizontal prerequisite work **MAY** exist, but it **MUST** be bounded, independently verifiable, and tied to the next observable slice rather than becoming an unreviewed layer-wide batch.
- The controller **MUST** offer a re-steer point at an agreed cadence; high-risk work should default to every slice.

## 10. `30 minutes of planning saves hours of review`: adaptive depth, not universal ceremony

**Essay move.** The author recommends Product, Architecture, Program Design, and Vertical Slices for work where misunderstanding or poor design is expensive. He explicitly does not use the full sequence for every task. Although he calls this an “80/20 rule,” the concrete distribution is a rough guess: about 40% of tasks are one-shot or need one or two light feedback rounds; medium tasks combine product and system design in one document; large tasks use all phases, sometimes omitting product for work such as a major refactor. Models commonly execute one to three slices between reviews.

**Causal role.** The benefit comes from matching human attention to decision risk, not from performing four documents mechanically.

**Operational consequences.**

- The skill **MUST** route adaptively rather than enforce a literal 80/20 quota, a fixed line threshold, or four separate gates for every task.
- Fast lane: record intent and verification, then implement directly.
- Standard lane: use one combined product/architecture/program-design artifact, one approval envelope, and a few vertical slices.
- Full factory: separate consequential Product, Architecture, Program Design, and Slice Plan decisions.
- Incident lane: contain and restore first, then record and address design debt.
- A route **MAY** escalate when evidence reveals risk. It **MAY** de-escalate only before implementation and with a recorded reason.
- “Thirty minutes,” “40%,” and “one to three slices” **MUST** remain planning heuristics, not performance guarantees or rigid policy.

## 11. `You probably feel like you have too many pull requests`

**Essay move.** The essay argues that PR count is less important than PR quality. A clean PR aligned with prior decisions is easy to review; a PR requiring substantial rework imposes intellectual and emotional costs on author and reviewer. The 20% and 50% rework figures are rhetorical estimates, not measured thresholds.

**Causal role.** Review burden is driven by surprise, ambiguity, and rework more than by the mere existence of a review unit.

**Operational consequences.**

- The controller **MUST** keep diffs cohesive and traceable to approved decisions.
- Review packets **MUST** explain what changed, why, how it was verified, residual risk, and rollback.
- Mechanical checks **SHOULD** run before human review so human attention is spent on intent, design, and maintainability.
- A large but coherent diff **MAY** be acceptable; a small diff with unclear behavior, hidden coupling, or missing evidence is not automatically reviewable.

## 12. `a theory of constraints (2026 edition)`: the 2–3x conclusion

**Essay move.** The conclusion reframes model limitations as constraints to optimize around: learn them, design systems within them, seek leverage, and read the code. The author contrasts a speculative 10–100x lights-off promise with a safer 2–3x improvement while retaining near-human code quality. Both multipliers are directional rhetoric, not guaranteed measured outcomes.

**Causal role.** Sustainable speed comes from accelerating work that agents do well while spending human judgment at the maintainability bottleneck. Removing that bottleneck from the diagram does not remove it from the system.

**Operational consequences.**

- The skill **MUST** optimize for sustainable lead time and lower rework under explicit quality and safety constraints.
- It **MUST NOT** promise 2–3x, 10–100x, or any other multiplier without task-specific measurement.
- Completion **MUST** distinguish planned, implemented, locally verified, independently reviewed, staged, deployed, and production-observed states.
- The final handoff **MUST** leave the human able to understand the material diff, remaining uncertainty, operational consequences, and next safe action.

### 12.1 `PS We're obsessed with this`

**Essay move.** The author closes with a HumanLayer product pitch centered on software-factory building blocks and better maintainability verifiers. This makes the opening bias disclosure operationally important; it does not negate the argument, but readers should not mistake a vendor's prescription for neutral consensus.

**Operational consequences.**

- Commercial provenance **MUST** remain visible; no HumanLayer product is required to implement the workflow.
- The skill **MUST** specify behavior and artifact contracts independently of proprietary tooling.

### 12.2 `PPS Other resources`

**Essay move.** The final resource index exposes the talks, reports, papers, benchmarks, and related writing behind the argument. It provides provenance and routes for deeper evaluation rather than adding a new causal claim.

**Operational consequences.**

- The package **MUST** retain direct links to the unabridged local essay and its canonical upstream version.
- When a task depends on a cited external claim, the controller **SHOULD** inspect the primary source rather than relying on this map's summary.

## 13. What the essay does not establish

To preserve the source's caveats, the skill **MUST NOT** infer that:

- models cannot produce excellent code or perform valuable refactors;
- tests, linters, sandboxes, review agents, or stronger harnesses are unimportant;
- every task needs all four planning phases or repeated approvals;
- correlation reports or HumanLayer's experience prove a universal causal law;
- current benchmark limitations imply that maintainability can never be evaluated;
- human review guarantees correctness; or
- a particular productivity multiplier is available on every team or task.

The binding conclusion is narrower: until task-specific evidence demonstrates a reliable substitute for long-horizon design judgment, use automation to raise the floor and accelerate execution, keep decisions and diffs reviewable, preserve human control over consequential choices, and require a human to read production-intended nontrivial code before release.
