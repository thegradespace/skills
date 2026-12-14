---
name: gs-review
description: Review a manuscript, thesis chapter or report before submission with a panel of independent simulated reviewers, in a chosen style (Calm, Balanced, Harsh or Editor triage), and optionally check every citation against its source. Use when the user asks for a review, peer review, reviewer comments, "what will reviewers say", a journal or conference check, or a claim or citation audit of a draft.
---

# Review

If the project has `.gradespace/brief.md`, read it first and follow it.

A drafted paper has usually been read only by its authors. This skill gives it independent readers before the real editor and reviewers do, then turns what they find into edits the author can accept or reject one by one. **It never changes the manuscript.**

## Pick the style

The user names a style, or the Gradespace IDE adds a line such as `Reviewer style: Harsh`. Default is **Balanced**. The style changes framing, strictness of the score and how much is flagged. **It never changes the facts:** every style reports the same real problems, and none invents problems to sound tougher or hides serious ones to sound kind.

| Style | Voice | Score and recommendation | Flags |
|---|---|---|---|
| **Calm** | A supportive senior colleague. Problems are next steps; starts with what works. | As a generous referee would score it. | Serious problems in full; minor ones grouped into a short "polish" list. |
| **Balanced** | A fair, typical journal referee. Direct and evidence-led. | As a typical referee for the target venue. | Everything that matters, ranked. |
| **Harsh** | "Reviewer 2": hostile but fair. Assumes the least charitable reading, quotes the text back. | As the strictest plausible referee at a top venue. | Everything, including small inconsistencies. |
| **Editor triage** | The handling editor's first five minutes. Short. | Desk reject / send to review / send with fixes, with desk-reject risk. | Scope, novelty, compliance with the author guide, presentation red flags only. Skips the full panel. |

## 1. Prepare a numbered plain-text copy

The manuscript may be an attached file (Gradespace IDE saves attachments and gives their path in the message), a path in the project, or pasted text. Accept .docx, .pdf, .md and .txt; ask for another format only if you truly can't read it (for .doc or .odt, convert with LibreOffice or pandoc first). Work from a copy: never write to the user's file.

Reviewers must cite passages precisely. Extract the manuscript to plain text with every paragraph numbered `[¶n]`, then tables as pipe-delimited rows and every chart's printed values as `[F#]` lines (chart text is lost in extraction).

- .docx: python-docx, one `[¶n]` per non-empty paragraph, then each table.
- LaTeX or Markdown: number paragraphs after rendering.
- Plain text: a paragraph is text between blank lines; if there are none, use line breaks.
- PDF only: not a raw text dump, which merges paragraphs. Use pdfplumber line positions: new paragraph on a larger vertical gap or a switch to bold; keep body-font lines; skip page numbers and submission-system headers.
- Add front matter facts (authors, affiliations, declarations present and absent) as an unnumbered block, and a note saying how the copy was built.

Save it as `.gradespace/review/<YYYY-MM-DD-short-name>/manuscript-numbered.txt` (add `.gradespace/` to `.git/info/exclude`).

## 2. Run the panel (not for Editor triage)

Independent reviewers, launched in parallel as separate agents; none sees another's output. Three when the venue is unknown, four when it is known:

- **Statistics / quantitative methods**, adapted to the field. Sample frame and response rate; recompute every table's percentages and check which denominators reproduce each figure; tests matched to data; reliability statistics used correctly; ceiling and acquiescence effects; whether every number is reconstructible.
- **Domain or practitioner reader** for the paper's setting. Is it actionable; does it engage accurately with current practice and regulation; cost, workload, equity; stale facts (look them up, with URLs); anything that reads as an advertisement.
- **Methodology and ethics**, in every panel. Is the named method applied or only name-checked; is each research question answered; insider, vendor or self-citation positions; ethics approval, consent, anonymisation and re-identification risk; leftover thesis cross-references. This reviewer alone lists internal inconsistencies, exhaustively.
- **Journal editor**, when the venue is named. Look up the CURRENT guide for authors, aims and scope with web search, recording each requirement with its URL and "verify" where the official page can't be fetched. Scope fit and contribution as that venue defines it; a compliance checklist (highlights, abstract and word limits, keywords, CRediT, competing interests, funding, data availability, generative-AI declaration, ethics, reference style, figures) marked Present / Missing / Non-compliant with the fix; at least 10 in-text citations checked against the reference list; plausible alternative venues, marked "verify".

Give every reviewer the chosen style and the same output contract: recommendation with a 0-100 score and two sentences; OVERCLAIMS (at most 8; ¶ number, exact quote, why, a replacement in the author's register); brief-specific CONCERNS (at most 8, with the fix); INTERNAL INCONSISTENCIES (methodology only); the editor's checklist; ONE SECTION TO EXPAND; WHAT IS STRONG in three sentences; SOURCES for external facts. Tell them: quote the text, do not rewrite the paper, never invent data, facts or venue requirements, write "verify" where unsure.

For **Editor triage**, run only the editor brief, shortened to: scope fit, novelty in one paragraph, the compliance checklist, desk-reject triggers, and a one-line verdict.

## 3. Optional: check the citations

When the user asks for a claim or citation audit, or chooses Harsh for a top venue, also check whether each source says what the citing sentence says:

- Build one section per source: its key, then every citing sentence with its `[¶n]`. Count them; that is the denominator.
- Split sources between two parallel agents (about 15 each at most). For each source: reach the actual text (DOI page, publisher, author PDF) and say what was reached; check the bibliographic details; rate each citing sentence SUPPORTED, PARTIALLY SUPPORTED (what is stretched), NOT SUPPORTED, or COULD NOT VERIFY (what was accessible), quoting the passage. Watch for exact figures from news sources, strong verbs ("consistently", "demonstrates"), "current" on dated sources, claims a source only repeats, and consequences the author added after a citation. Never guess: unreachable means COULD NOT VERIFY.
- When a source contradicts the claim, suggest reversing it in the text ("X, by contrast, found…") rather than deleting it, and say so.

## 4. Verify, merge and rank

Before merging, re-run any arithmetic the reviewers rely on and check a sample of their ¶ references against the numbered file. Drop or correct what doesn't hold.

Write one report in the chosen style, not one per reviewer:

1. **How to read this:** scores and recommendations in a table. Say plainly if the panel converges on reject or desk reject, in every style. Quote what reviewers agree is strong.
2. **Consensus overclaims:** sentences flagged by two or more reviewers, with the best replacement. Cheapest to fix, most damaging to leave.
3. **Statistics, tables and figures:** recomputations and fixes.
4. **Ethics, conflicts and method detail:** what only the authors know.
5. **Venue fit and audience gaps:** which need new data and which need a sentence.
6. **Compliance checklist** (when the venue is known) and **citation corrections** (when audited), most serious first, with the denominator.
7. **Mechanical inconsistencies** as a checklist.
8. **What I would do, in order:** stay with this venue or retarget, what can wait, and where to push back on a reviewer.

Append the full reviewer reports. Save the report as `report.md` in the review folder and as .docx (pandoc is fine) when the user wants a file; keep the numbered text alongside so ¶ references resolve. Give the verdict and the top five changes in the reply.

## 5. Do not edit the manuscript

Hand over the list. Apply edits only when the user says which ones, and re-run the panel only after substantial revision.

## Run record

When the work is finished, follow `run-record.md` beside this file.
