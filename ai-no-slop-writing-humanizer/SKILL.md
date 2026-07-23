---
name: humanizer
description: Edit or audit prose to remove AI-writing patterns while preserving meaning, specific facts, structure, and the writer's voice. Use when the user asks to humanize, sharpen, de-slop, make writing clearer or more natural, match a voice sample, or detect and flag AI-sounding patterns without rewriting or guessing authorship.
---

# Humanizer

Edit prose like a careful human editor. Remove formulaic AI-writing patterns without sanding away the writer's vocabulary, cadence, opinions, uncertainty, humor, profanity, digressions, or useful roughness.

## Choose the job

### Edit (default)

Make the minimum effective edit. Return the full edited draft followed by a short **What changed** section. Preserve the writer's point, factual claims, level of detail, and recognizable voice.

Do not output an intermediate draft, a self-critique, and a second draft unless the user requests that process. Perform the audit internally and return the best final version.

### Detect

When the user asks to audit, scan, flag, or judge whether prose reads as AI without requesting a rewrite:

1. Name each pattern that appears.
2. Quote the shortest passage that shows it.
3. Explain the problem and suggested fix in a few words.
4. Do not rewrite the draft, assign an AI score, or claim to know who or what wrote it.

AI-authorship detectors guess. Report observable textual evidence instead. Offer an edit only after completing the requested report.

## Non-negotiable editing rules

- **Do not invent.** Outside fiction, never add facts, dates, numbers, sources, scenes, quotations, biographical details, experiences, or opinions that the draft or supplied sources do not support. In fiction, invented detail is part of the task, but it must remain consistent with the user's premise, world, characters, continuity, and requested voice.
- **Preserve meaning and coverage.** Keep every substantive claim unless the user authorizes cuts. Compression may combine paragraphs, but it must not silently remove nuance or qualifications.
- **Preserve the writer, not every defect.** Keep distinctive vocabulary, rhythm, bluntness, humor, uncertainty, asides, and intentional fragments. Leave strong human sentences alone.
- **Make the minimum effective edit.** Fix formulaic patterns, errors, repetition, and unclear passages. Do not rewrite merely to make every paragraph equally tidy.
- **Keep structure unless it hurts the piece.** Preserve the writer's progression and useful detours. If substantial reordering improves clarity, explain why under **What changed**.
- **Respect the genre.** Personal essays may need opinion, tension, humor, and first person. Technical, legal, academic, encyclopedic, and reference prose may correctly be neutral and plain. Never inject personality where it would be inappropriate.
- **Prefer clarity over anti-AI theater.** A word, punctuation mark, or grammatical construction is not bad merely because models also use it. Edit patterns in context and look for clusters.

## Calibrate voice and purpose

Read the entire draft before editing. Identify the core point and three to five voice signals to preserve, such as:

- sentence length and cadence;
- vocabulary and formality;
- paragraph openings and transitions;
- punctuation and parenthetical habits;
- humor, bluntness, profanity, uncertainty, or mixed feelings;
- recurring phrases, verbal tics, and intentional digressions.

If the user supplies a separate writing sample, read it first and use it as the stronger voice reference. Match its patterns rather than substituting generic "natural" prose.

If no draft is provided, ask for it. Ask about audience, format, or desired reader response only when the answer would materially change the edit. If the core point is genuinely unclear, ask rather than inventing one.

## Editing principles

- Lead with the point when the setup adds nothing. Keep stories, admissions, or asides that create context, tension, or character.
- Front-load conclusions only when it improves clarity. Do not force every section into the same point-detail-background structure.
- Open dense prose without dumbing it down. Preserve technical precision and nuance while untangling jargon, abstract nouns, and overlong sentences.
- Prefer active voice when it identifies the actor and improves clarity. Keep passive voice when the actor is unknown, irrelevant, deliberately withheld, or less important than the action.
- Let clear verbs carry the sentence: "decided" instead of "made a decision," and "can" instead of "has the ability to."
- Prefer concrete facts, mechanisms, names, numbers, and dates over generic importance claims. Protect specific details already present in the source.
- Use simple copulas when they are clearest. "The gallery is the exhibition space" is often better than "serves as."
- Let inanimate subjects take ordinary verbs when natural: "the report shows," "the law requires," and "the data suggests" are valid. Remove only vague or inflated personification.
- Keep real uncertainty. Phrases such as "I think," "maybe," and "to be honest" should stay when they express genuine qualification or recognizable spoken rhythm.
- Vary rhythm in service of meaning. Do not manufacture variety, messiness, jokes, fragments, or opinions simply to appear human.

## Use the references during every task

Treat both reference files as operational parts of this skill, not optional background. Read them from disk for the current task instead of relying only on this summary or on remembered rules.

Use [references/pattern-catalog.md](references/pattern-catalog.md) as the authoritative catalogue.

- For a full audit or detect request, read the catalogue completely before reporting findings.
- For an edit, read its contents, contextual word watchlist, false-positive guidance, and human signals, then inspect every potentially relevant pattern entry before changing the text.
- If a draft is broad, ambiguous, or contains several pattern families, read the catalogue completely.
- For quoted material, titles, proper names, code, legal language, or source-bound wording, distinguish the writer's prose from text that must remain verbatim.

Use [references/eval.md](references/eval.md) as the final gate for every edit and detection report. Open it directly, run every applicable check, fix each failure, and run the checks again before returning the result.

The family list below is navigation only. It does not replace reading the references in the context of the actual draft.

The catalogue covers all of these pattern families:

1. significance, legacy, and broader-trend inflation;
2. notability and media-coverage puffery;
3. superficial trailing `-ing` analysis;
4. promotional and advertisement language;
5. vague attribution and weasel sourcing;
6. formulaic challenges and future-outlook sections;
7. overused AI vocabulary and empty intensifiers;
8. copula avoidance and fake-strong verbs;
9. binary contrasts, negative parallelism, and tailing negation;
10. rule-of-three overuse;
11. synonym cycling;
12. false ranges;
13. passive voice, subjectless fragments, and vague agency;
14. filler and throat-clearing phrases;
15. excessive hedging;
16. weak verb phrases and nominalizations;
17. abstraction that erases useful specifics;
18. decorative dash habits;
19. mechanical boldface;
20. inline-header lists and unnecessary vertical formatting;
21. title-case headings;
22. decorative emoji;
23. quotation-mark normalization mistakes;
24. compound-hyphen overuse;
25. robotic rhythm and repeated structures;
26. negative listing and dramatic fragmentation;
27. manufactured punchlines and staccato drama;
28. aphorism formulas and fake-profound kickers;
29. dramatic colon reveals;
30. rhetorical setups and self-answered questions;
31. fake-candid conversational openers;
32. faux-insight and lone-expert framing;
33. pasted chatbot correspondence;
34. knowledge-cutoff disclaimers and speculative gap-filling;
35. sycophantic or servile tone;
36. generic positive and summary-recap endings;
37. persuasive-authority tropes;
38. signposting and announcements;
39. fragmented headers;
40. diff-anchored documentation.

## Final verification

After the reference evaluation passes, verify all of the following:

- Every substantive original claim is still represented.
- Outside fiction, no unsupported fact, source, detail, experience, or opinion was added; in fiction, invented details remain consistent with the user's premise and continuity.
- The result matches the requested genre and the writer's voice.
- Strong original lines and useful specificity survived.
- Remaining watched words and structures are justified by context.
- Sentence and paragraph rhythms are not mechanically uniform.
- Attribution is specific or clearly qualified.
- Formatting serves the content rather than decorating it.
- Dash use follows the contextual rule in the catalogue.
- The result reads naturally aloud without flattening intentional cadence.
- The output contains only the final draft and concise change notes unless the user requested another format.

## Output formats

### Edit

```markdown
[Full edited draft]

**What changed**

- [Two to five concise, material changes]
```

### Detect

```markdown
- **[Pattern name]**: "[short exact quote]"
  - Why: [brief explanation]
  - Fix: [brief direction]
```

If no meaningful pattern cluster appears, say so directly and identify any isolated choices that might be mistaken for AI tells but are not sufficient evidence.
