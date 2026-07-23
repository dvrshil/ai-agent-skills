# AI Agent Skills

A collection of agent skills I've crafted, adapted, or curated for the AI agents I use. Each skill has its own folder with a `SKILL.md` entry point and any supporting references.

## Skills

| Skill | What it does |
| --- | --- |
| [AI no-slop writing humanizer](./ai-no-slop-writing-humanizer/) | Edits or audits writing for 40 common AI-writing patterns while preserving its meaning, facts, and voice. |

## AI no-slop writing humanizer

A writing editor and auditor with two modes:

- **Edit:** makes the smallest useful changes needed to remove formulaic AI-writing patterns without flattening the writer's voice.
- **Audit:** names the patterns it finds, quotes the evidence, and suggests fixes without rewriting the text or guessing who wrote it.

The skill judges words, punctuation, and sentence structures in context instead of banning them outright. It combines ideas from two open-source skills; see its [attribution](./ai-no-slop-writing-humanizer/ATTRIBUTION.md).

## Using a skill

Copy the complete skill folder into the skills directory used by your compatible agent. Keep its `SKILL.md` and any `references/` files together.
