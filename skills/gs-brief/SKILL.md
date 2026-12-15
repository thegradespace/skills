---
name: gs-brief
description: Write or update a project's brief, a short file every Gradespace skill reads first so the user never repeats context. Use when the user asks for a project brief, says "remember this about the project", or when another skill finds no brief in a project it is about to work on.
---

# Project brief

The brief lives at `.gradespace/brief.md` in the project root. Every gs skill reads it before working. Keep it under one page: facts that change the work, not a history.

## Write it

1. Read what the project already says about itself: README, CLAUDE.md or AGENTS.md, package or site metadata, design tokens, the live site's home and about pages.
2. Draft the brief from that. Mark anything you guessed with `(check)`.
3. If there is little to read, as with a new project, interview the user with [`grilling`](../grilling/SKILL.md) instead of guessing. If a client holds the answers, write them a [questionnaire](../to-questionnaire/SKILL.md).
4. Show the draft and ask only about the `(check)` items and anything missing that would change the work. Then save it.
5. Add `.gradespace/` to `.git/info/exclude` if it isn't already, so the brief stays out of commits unless the user wants it shared. If they do, they can commit `.gradespace/brief.md` on its own.

## Format

```markdown
# <Project name> brief

**What it is:** one sentence.
**Who it's for:** the main audiences, in order.
**The one job:** what a visitor or user must be able to do.
**Voice:** how it should sound, with two example lines.
**Brand:** colours, fonts and logo files, or "Gradespace brand" (see brand.md in gs-design or gs-present).
**Goals now:** two or three, with dates if there are any.
**Never:** things to avoid (claims, words, styles, data).
**Where it runs:** how to start it locally, the live URL, how it deploys. Name the project's `verify-*` skill if it has one.
**Tickets:** where the project's issues live, if anywhere.
**People:** who approves what, if it isn't the user.
```

## What belongs elsewhere

- What the project's words mean goes in `GLOSSARY.md`, and the reasons behind big technical choices go in decision records, both with [`domain-modeling`](../domain-modeling/SKILL.md). Name the glossary in the brief if there is one.
- The exact steps to launch, drive and prove the app go in a `verify-*` skill, written with [`create-verification-skill`](../create-verification-skill/SKILL.md). The brief only names it.
- How the user likes to work in every project goes in their own mode skill, written with [`automate-me`](../automate-me/SKILL.md).
- A mistake that agents keep making goes to [`correct`](../correct/SKILL.md), which makes it impossible instead of writing it down.

## Update it

When the user says something durable about the project ("we're targeting schools now", "never say cheap"), change the brief in place and say so in one line. Remove lines that stop being true. Don't add a log of changes.

## Linked skills

A link such as `../unslop/SKILL.md` is another skill, in the folder next to this one. Read it and follow all of it. If it isn't installed, do that step yourself as well as you can, and say which skill would have helped.
