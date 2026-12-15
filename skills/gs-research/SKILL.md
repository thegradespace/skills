---
name: gs-research
description: Research a question across reliable sources and write a short, cited report the user can act on. Use when the user asks to research, look into, compare options, find out what is current, size a market, check rules or deadlines, or gather evidence for a decision. For a full literature review or academic manuscript checks, use deep-research or claim-audit if installed.
---

# Research

If the project has `.gradespace/brief.md`, read it first and follow it.

## 1. Pin the question

Restate the question in one sentence, with who it's for and the decision it feeds. Note the place and date that matter (UK rules differ from US ones; "current" means today's date). Decide sensible defaults instead of asking, unless the answer would change the work.

## 2. Search

- Search widely first, then read the best sources in full. Prefer primary sources: official guidance (gov.uk, regulators), the organisation's own pages, datasets, peer-reviewed papers. Use news and blogs only to find primary sources or for recent events, and say when you do.
- Run independent searches in parallel. Stop when new sources stop changing the answer.
- Record each source's title, publisher, date and URL as you go.

## 3. Check

- Every figure, quote and claim in the report must come from a source you read. Never invent statistics, quotes or citations. If you can't find a number, say so and mark it as a gap. When only a person can fill the gap, offer [`to-questionnaire`](../to-questionnaire/SKILL.md).
- Where sources disagree, say which you trust more and why.
- Flag anything that may be out of date, and the date of the newest source.

## 4. Write the report

Save it as `.gradespace/research/<YYYY-MM-DD-short-name>.md` in the project (add `.gradespace/` to `.git/info/exclude`), and give the main points in the reply:

```markdown
# <Answer as a headline>

**Question:** ... **For:** ... **Date:** ...

## Answer
Three to five sentences a busy reader can act on.

## Findings
1. Finding, with evidence [1].
2. ...

## Gaps and risks
What we couldn't confirm, and what would change the answer.

## Sources
[1] Publisher, "Title", date. URL
```

Edit the report and the reply with [`unslop`](../unslop/SKILL.md) before you deliver them. Leave quotes, figures and hedges about the evidence as they are.

Offer a PDF (with the `pdf` skill) or slides (with gs-present) if the user will share it.

## Linked skills

A link such as `../unslop/SKILL.md` is another skill, in the folder next to this one. Read it and follow all of it. If it isn't installed, do that step yourself as well as you can, and say which skill would have helped.

## Run record

When the work is finished, follow `run-record.md` beside this file.
