---
name: gs-jobs
description: Find jobs the user is qualified for, tailor a truthful CV, cover letter or personal statement for each, fill in the application form and stop at Submit for the user's go, then track applications, follow-ups and interview prep. Use when the user asks to find jobs, check a job's fit, apply for a job, tailor a CV, write a cover letter or personal statement, set up their career profile, track applications or prepare for an interview.
---

# Jobs

If the project has `.gradespace/brief.md`, read it first and follow it.

## The rules

1. **Never submit an application without the user's go for that one application.** A message
   `Submit application <id>` sent from the Career queue is that go, for that id only. Anything
   else (a batch, "apply to all", a score threshold) is not. Fill forms and stop at Submit.
2. **Never invent experience.** Every claim in a CV, letter, statement or form answer comes from
   the user's career record or evidence bank. If a strong line needs a fact that isn't recorded,
   write `[NEEDS: what's required]` and list it for the user. Never guess a screening answer
   (right to work, clearance, salary, criminal record, disability, notice period).
3. **Respect each site's rules** in `references/sites.md`. Where automated applying is banned,
   find and prepare only; the user submits.
4. **Keep it on this computer.** Profiles and applications live in `~/.gradespace/career/`.
   Don't upload a CV anywhere except the application it was written for.

## 1. Load the profile

Read `~/.gradespace/career/profile.json` (format in `references/data-format.md`).

- **It exists:** read the files its `sources` point at. Check they still exist.
- **It doesn't, but a skill with `references/career-record.md` and `references/evidence-bank.md`
  is installed** (for example `civil-service-applications`): use that skill's files as the
  sources, don't copy them, and follow that skill's own rules too. Ask only for what's missing
  from preferences (roles, locations, salary floor, work pattern, sites), then write
  `profile.json`.
- **Neither:** set the user up with `references/profile-setup.md`. Don't search or apply until
  they have checked the profile you built.

## 2. Find matches

When asked to find jobs, or on the scheduled daily run:

1. Read `references/sites.md` and search each site in `preferences.sites` **with its own search
   link** (not general web search, which mostly finds closed adverts), once per role and place.
   Collect the advert links from the results pages.
2. **Open every advert that looks like a fit** (up to about 15) and read the closing date,
   grade, salary and essential criteria from the advert itself. A lead you haven't opened is not
   a match; don't report it as one, and don't stop at a list of leads.
3. Skip adverts already in `applications.json` (match on URL), closed ones, ones below the
   salary floor or outside the locations, and anything that isn't a job (studentships, courses,
   training schemes you pay for).
4. Score each remaining advert against its **essential criteria**, one by one: `strong` (direct,
   evidenced), `partial` (transferable, needs an argument) or `gap`. The score is the share of
   essentials met, counting partial as half, adjusted down for a grade or seniority mismatch.
   Write a one-line `summary` such as `4 of 5 essentials · missing: line management`.
5. Add each one to `applications.json` with status `match`, creating the file if needed. Keep
   the best ten per run, including weak ones with an honest low score so the user sees why.
6. Tell the user the top matches with score, closing date and the honest reason. Say plainly
   which ones aren't worth their time.

If the user asks for a daily search and a scheduling tool is available (`schedule_task`), offer
to schedule `$gs-jobs Find new matches` each morning.

## 3. Prepare an application

For a match the user wants (or `Prepare application <id>`):

1. Save the advert text to `applications/<id>/advert.md` and list title, employer, grade,
   salary, location, closing date, essential criteria verbatim, what the sift assesses, and every
   word limit. If something isn't stated, ask rather than assume.
2. Write what the advert asks for, in `applications/<id>/`:
   - `cv.docx` from the master CV: rewrite the profile paragraph for this job, put the bullets
     that evidence its criteria first, mirror its wording, cut what's irrelevant, two pages.
   - `statement.md` (cover letter or personal statement) and, for Civil Service roles,
     `behaviours.md` with STAR statements: most words in Action, written as "I", a quantified
     result, the judgement call explicit, a different example for each behaviour.
   - Mark each sentence that carries a claim with the evidence it came from, as an HTML comment
     `<!-- evidence: <example name> -->`, so the review screen can link it.
   - Note every word or character limit; section 3a enforces them.
3. Collect every form question you can foresee into `answers.json`: the answer and where it came
   from (`profile`, `career-record`, `evidence-bank`) or `null` when only the user can answer.
   **Check the profile's `standardAnswers` first** (answers the user saved for every
   application, such as notice period or right to work) and use them, with source `profile`.
   Copy only the still-`null` ones into the entry's `needsYou`, worded as short questions.
4. **Check and polish** every document (section 3a below) before going on.
5. Set the entry's status to `ready`. Tell the user what's ready, what needs them, and the
   closing date.

## 3a. Check and polish

Run this after drafting, after any revision, and on `Polish application <id>`. Never estimate a
word count; always use the script.

1. **Voice.** If the `gs-write` skill is installed, read its `voice.md` and its edit rules and
   write in that voice.
   Otherwise use plain, specific, first-person British or US English to match the advert.
2. **Check** each document with the advert's limit:
   `python3 -I <this skill>/scripts/check_text.py <file> --limit <words>` (or `--chars <n>` for
   boxes that count characters, and `--sections` for `behaviours.md`, one `## ` heading per
   statement). It prints exact counts and flags: AI-sounding phrases, "responsible for",
   "we" in behaviour statements, sentences over 40 words, repeated openers, unfilled `[NEEDS]`.
3. **Fix every flag** by rewording in the user's voice, and apply the rules in
   [`unslop`](../unslop/SKILL.md) in full. The advert's own wording stays where it answers a criterion. Read each paragraph as the panel would:
   it should sound like a capable person talking about their own work, not a template.
4. **Over the limit?** Rewrite to fit, aiming for 90 to 100% of the limit. Cut in this order:
   situation and context, repeated points, adjectives and adverbs, then merge sentences. Never
   drop a claim that carries an `<!-- evidence -->` marker unless a stronger one already covers
   that criterion, never add a claim, and keep the markers on the claims you keep.
5. **Under 70% of the limit?** Say so, and offer to use the room with more evidence from the
   bank. Don't pad.
6. Re-run the script until every document is within its limit with no flags (an unfilled
   `[NEEDS]` may stay; list it under `needsYou`).
7. Record the result in the entry's `documents` (format in `references/data-format.md`) and
   set `polishedAt` to today. Tell the user each document's count against its limit and what
   you changed.

## 4. Fill and submit

Follow `references/applying.md`. In short:

- `Fill application <id>`: open the advert's apply link in the in-app browser, sign in with the
  user's saved session (ask them to sign in if needed; never ask for their password in chat),
  fill every field from the application folder, upload `cv.docx` where asked, and **stop on the
  last page before Submit**. Show the user the page.
- Before filling or submitting, if the entry's `answersUpdatedAt` is newer than its
  `polishedAt` (or there is no `polishedAt`), the user answered questions in the Career screen:
  read `answers.json`, fold any answer that changes the documents into them (a new tool, a
  confirmed fact for a `[NEEDS]` marker), then check and polish again (section 3a).
- `Submit application <id>`: do the same fill, check every field against `answers.json`, and
  only if nothing needs the user, press Submit once. Save the confirmation (reference number,
  screenshot) to the folder, set status `applied`, `appliedAt` today and `followUpAt` two weeks
  later. If anything doesn't match or a new question appears, stop and ask.
- On a site where automated applying is banned, give the user the prepared documents and the
  link instead, and set status `ready` with a note.

## 5. Track and follow up

`Skip application <id>`: set its status to `skipped` and ask, in one line, why (so future
searches can avoid similar roles; note it in the entry's `note`).

Keep `applications.json` current: `applied`, `interview` (with `interviewAt`), `offer`,
`rejected`, `skipped`. When a follow-up is due, offer a short follow-up email; draft it with
`gs-mail` if installed, never send it. When asked about the week, report what's due: closing
dates, follow-ups, interviews.

## 6. Interview prep

For `Prep me for the interview for <id>`: read the advert, the application as sent and the
evidence bank. Give the likely questions (criteria-based, behaviours, technical, motivation),
the best example for each with the judgement call to stress, the weak spots a panel will probe
and how to answer them honestly, and three questions to ask the panel. Offer a mock interview,
one question at a time, scoring each answer against the criteria.

## Done

End each run with: what you found or prepared, what needs the user, what you submitted (only
with their go) and the next closing date.

## Linked skills

A link such as `../unslop/SKILL.md` is another skill, in the folder next to this one. Read it and follow all of it. If it isn't installed, do that step yourself as well as you can, and say which skill would have helped.
