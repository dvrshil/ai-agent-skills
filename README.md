# AI Agent Skills

A collection of agent skills I've crafted, adapted, or curated for the AI agents I use. Each skill has its own folder with a `SKILL.md` entry point and any supporting references.

## Skills

| Skill | What it does |
| --- | --- |
| [AI no-slop writing humanizer](./ai-no-slop-writing-humanizer/) | Edits or audits writing for 40 common AI-writing patterns while preserving its meaning, facts, and voice. |
| [Software Factory](./dex-software-factory/) | Routes non-trivial software work through Fast, Standard, Full, or Incident lanes with proportional planning, durable state, vertical slices, and evidence-based completion. |

## AI no-slop writing humanizer

A writing editor and auditor with two modes:

- **Edit:** makes the smallest useful changes needed to remove formulaic AI-writing patterns without flattening the writer's voice.
- **Audit:** names the patterns it finds, quotes the evidence, and suggests fixes without rewriting the text or guessing who wrote it.

The skill judges words, punctuation, and sentence structures in context instead of banning them outright. It combines ideas from two open-source skills; see its [attribution](./ai-no-slop-writing-humanizer/ATTRIBUTION.md).

## Software Factory

An adaptive human-agent operating system for building production software with the lights on. It is an operational adaptation of Dex Horthy's essay "Why Software Factories Fail (or: harness engineering is not enough)", bundled in full with figures, provenance, and [attribution](./dex-software-factory/ATTRIBUTION.md).

- Routes work by consequence rather than line count: Fast for obvious, low-risk, reversible changes; Standard for bounded multi-file features; Full for high-ambiguity or high-blast-radius work (billing, authorization, migrations, public contracts, production rollout); Incident for urgent containment.
- Scales planning to risk: one combined plan and approval envelope for Standard, separate Product/Architecture/Program Design/Slice Plan decisions for Full, and a compact first-response runbook for incidents.
- Keeps durable, restartable state on disk — decisions, approvals, evidence, risks, reviews, and handoffs — validated by a dependency-free `factory_state.py` helper (schema v4) that enforces hash-bound approvals, phase/slice state machines, evidence tiers E0–E4, break-glass incident authority, and operational obligation ledgers.
- Preserves human judgment at the constraint: an accountable human reads production-intended diffs before merge or enablement, and completion claims distinguish implemented, locally verified, release candidate, deployed, and production-observed states.

## Using a skill

Copy the complete skill folder into the skills directory used by your compatible agent. Keep its `SKILL.md` and any `references/` files together.
