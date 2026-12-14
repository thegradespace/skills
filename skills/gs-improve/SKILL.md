---
name: gs-improve
description: Reassess a project end to end and improve it, from findings to approved designs to built and tested changes. Use when the user says "reassess", "improve this", "review and improve", "what can be better here" or points at a folder, repo or site and asks for it to be made better. Runs research, a product and QA review, copy and UI proposals shown in Studio, then builds only what the user approves.
---

# Improve

If the project has `.gradespace/brief.md`, read it first and follow it.

One command takes a project from "reassess this" to shipped improvements. Work in phases and stop for the user's approval before building. Each phase uses the matching skill when it is installed; if one is missing, do that step yourself to the same standard.

## 0. Scope

Work out what the folder is (web app, website, mobile app, docs, a deck), who it serves and what "better" means for it. Read its README, CLAUDE.md or AGENTS.md and design tokens first. If the user named a focus ("just the copy", "the onboarding"), keep to it. Decide sensible defaults instead of asking; ask only when the answer would change the work.

## 1. Assess

Run what fits, in parallel where you can:

- **Product, code and QA review:** assess-repo for a codebase, audit-website for a live URL.
- **Real use:** gs-qa on the running app or site, along the paths its users take. Nothing mocked.
- **Research:** a short look at two or three comparable products and current guidance for this kind of product, enough to back each proposal with a reason. Cite sources; never invent stats or quotes.

Keep raw findings out of the reply. Merge them into one ranked list.

## 2. Propose

Give one short ranked list, at most ten items, each with: what is wrong, the fix, why it matters (from a finding or a source) and the size (small, medium, large). Group them:

- **Text:** headlines, buttons, empty states, errors, onboarding. Write the new wording in the user's voice (with gs-write if it's installed).
- **UI:** layout, hierarchy, states, accessibility, mobile.
- **Fixes:** bugs and broken flows found in QA.

Mark the three you recommend doing first.

## 3. Design

For text and UI items that change what people see, show before and after in Studio (with gs-design if it's installed): 2 or 3 options for the biggest change, a single before/after for small ones. Use the project's real components, tokens and copy.

Save each option as one self-contained file (HTML with inlined styles and images, or PNG) in `.gradespace/studio/<YYYY-MM-DD-short-name>/` in the project, with `studio.json` beside them: `{"title": "...", "recommended": "A", "variants": [{"id": "A", "title": "...", "note": "one line", "file": "a.html"}]}`. Add `.gradespace/` to `.git/info/exclude`. Messages starting `Studio pick for`, `Studio comment on option` or `Studio restore for` are the user's choice and feedback.

Then stop and ask the user to pick, comment in Studio or say "build". Bug fixes need no design; list them and include them in the build unless the user says otherwise.

## 4. Build

Build only what the user approved:

- Work on a new branch, or in a git worktree when other work is in progress. Follow the project's own rules in AGENTS.md or CLAUDE.md.
- Keep each change small and match the surrounding code.
- Add tests where the project's rules ask for them, run its checks, and fix failures.
- Never push to the main branch, deploy or publish without the user's go.

## 5. Check

Run gs-qa again on every changed path, at desktop and phone width. Capture before and after screenshots of each visible change. If something can't be checked, say so plainly.

## 6. Deliver

Report in a few lines: what changed, with before/after images; what was checked and the result; what is left from the list; and the next step (merge, deploy or release) for the user to approve.

## Run record

When the work is finished, follow `run-record.md` beside this file.
