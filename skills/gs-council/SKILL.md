---
name: gs-council
description: Convene a council of advisers, including other AI models where available, to look at a change, design, plan or piece of code and give independent verdicts on a decision. They advise only and never edit anything. Use when the user asks for a council, a panel, second opinions, "what would other models say", a sanity check before shipping, or help weighing a decision between options.
---

# Council

If the project has `.gradespace/brief.md`, read it first and follow it.

A council gives the user independent opinions before a decision: ship or not, option A or B, is this design ready. You are the chair. You frame the question, seat the advisers, and report what they said. **The council advises. Nobody on it, including you, changes the work.** After the report, the user decides what happens next.

## 1. Frame the decision

State in one sentence what is being decided, and by when it matters. If the user gave options, list them; if not, the options are usually "go ahead as it is", "go ahead with changes" and "don't". If you can't state the decision, ask the user one question, then go on. If the plan itself is still vague, work it out first with [`grilling`](../grilling/SKILL.md).

Gather what the advisers need to see into `.gradespace/council/<YYYY-MM-DD-short-name>/` in the project (add `.gradespace/` to `.git/info/exclude`):

- **Code or changes:** the diff (`git diff <base>...HEAD > material/change.diff`), plus the full text of the files it touches when the diff alone would mislead. Note the test results you have, with the command that produced them. For a risky change, run [`blast-radius`](../blast-radius/SKILL.md) first and add its writeup, with each fact marked proven or unproven.
- **A design:** each screen or graphic as a PNG at its real size (desktop and phone for anything responsive), plus the source file. Advisers judge what they can see, so never send a description in place of the picture.
- **A plan or decision:** the plan as written, the constraints (time, money, people, what can't change), and what is already known or ruled out.

**Use the right tool for the question.** A council gives opinions on a decision. To have models try to break a change and prove each failure with a run, use [`interrogate`](../interrogate/SKILL.md), and add its findings here if a decision still needs making. To have models build rival versions, use [`arena`](../arena/SKILL.md). To check whether a change does what was asked, use [`spec-review`](../spec-review/SKILL.md). When the decision is made and would be hard to reverse, offer to record it with [`domain-modeling`](../domain-modeling/SKILL.md).

Then write `brief.md` there: the decision, the options, the context a newcomer needs, the constraints, and the list of material. **Keep your own opinion out of it.** Don't say which option you prefer, don't describe the work as good or nearly done, and don't suggest what to look for. An adviser who is handed a conclusion returns it. Never put secrets in the brief or the material.

## 2. Seat the council

Three advisers by default, five for a decision that is costly to reverse, and never more than five. Each takes a different seat, so they don't all read the work the same way:

| The work | Seats |
| --- | --- |
| Code or a change | Correctness and edge cases · Security and data · Simplicity and upkeep · The user who has to live with it · Sceptic |
| A design | Clarity and hierarchy · Accessibility and small screens · Brand and message · The hurried first-time visitor · Sceptic |
| A plan or decision | Risk and what can go wrong · Cost and effort · The customer or user · Opportunity lost by doing this · Sceptic |

The Sceptic argues the strongest case against the option that looks most likely to win. Always seat one.

**Add a Rules and terms seat** whenever the work leans on something outside the project: another company's service or API, a licence, a platform's policies, personal data, payments, or the law. That adviser reads the actual terms and quotes them. Give this seat to an adviser that can browse the web; if none can, the chair does this reading (step 4).

**Put different models in the seats.** Different models miss different things, and that is the point of a council. Seat at least one model from another provider whenever one is available, and say in the report which model held which seat.

- **In Gradespace IDE:** call `orchestrator_capabilities` once, then start each seat on another provider's model with `delegate_task` (`role: "review"`, `mode: "async"`, one task per seat, all in the same turn so they run together). Use the provider's strongest model for the Sceptic and the seat closest to the main risk. Seats on your own provider can use your native subagent tool with a different model from yours where one is offered. Follow each task's `next`; don't poll.
- **Elsewhere:** use the other command-line agents that are installed and signed in, each told to answer without changing files. Close their input (`< /dev/null`) or they wait for typing that never comes:
  - `codex exec --sandbox read-only --skip-git-repo-check -C <project> -o <folder>/seat-<n>.md "<seat brief>" < /dev/null` (add `-m <model>` if the default model is refused, and `-i <image>` for each picture)
  - `claude -p --permission-mode plan "<seat brief>" < /dev/null > <folder>/seat-<n>.md`
  - any other agent with a non-interactive, read-only mode, used the same way.
- **Only one model available:** still run the council, with each seat as a separate agent that cannot see the others. Tell the user plainly that every seat was the same model, so agreement between them counts for less.

Never switch a seat to a different model than the one you announced without saying so. If a provider is unavailable or not signed in, say that and seat someone else.

## 3. Brief each adviser

Each adviser gets only this, with nothing from your conversation and nothing from the other advisers:

```
You are one adviser on a council. Your seat: <seat>, which means <one line on what this seat looks for>.

Read <absolute path>/brief.md and everything it lists under material. You may read other files in
the project to check a claim. Look at every image listed.

You advise only. Do not edit, create, move or delete any file, do not commit or push, do not
install anything, and do not run commands that change state. If you find a problem, describe it;
do not fix it.

Answer in exactly this form:

VERDICT: <one of the options in the brief>
CONFIDENCE: <low | medium | high>, and the one thing that would raise it
FINDINGS: up to five, most serious first. For each: what it is, the evidence (file and line, or
  where in the image), what happens if it is ignored, and how sure you are. Say "I did not verify
  this" where that is true. Do not pad the list: three real findings beat five weak ones.
WHAT I WOULD NEED TO CHANGE MY VERDICT: <one or two lines>
QUESTIONS FOR THE OWNER: <only ones whose answer would change your verdict>
FACTS I RELIED ON BUT DID NOT READ AT THE SOURCE: <outside facts your verdict depends on, such as
  a service's terms, limits, prices or a law, with where the answer would be found>
OUTSIDE MY SEAT: <anything serious you noticed that another seat should own, in one line each>

Judge only from what you can see and check. Do not guess at facts, and do not soften or
harden your view to be agreeable.
```

Save each answer as `seat-<n>-<seat>-<model>.md` in the council folder, unedited.

**An adviser who could not read the material has no verdict.** Some agents fail to open files (a broken install, a sandbox, a blocked path) and say so. Don't count that seat and don't accept a guess. Build one file with everything in it and give the adviser that instead:

```
{ cat brief.md; for f in material/<each text file>; do printf '\n\n===== %s =====\n' "$f"; cat -n "$f"; done; } > packet.txt
codex exec --sandbox read-only --skip-git-repo-check -C <folder> -o <folder>/seat-<n>.md "<seat brief, saying the brief and material follow below>" < packet.txt
```

In Gradespace IDE, start a new `delegate_task` for that seat with the packet's text in the task. Pictures can't be sent this way, so a design seat needs an adviser that can open images; if none can, say which seats went unfilled. Check each answer names real files and lines from the material before you treat it as a reading of it.

## 4. Check, then report

Before reporting:

1. **Confirm nothing was changed.** Compare `git status --short` and `git stash list` with how they were before the council sat. If an adviser changed anything, say so first in the report, show what, and undo it only with the user's go.
2. **Check the findings you are about to pass on.** Open the file and line, or look at the image. Mark each finding as *confirmed*, *could not confirm* or *wrong*, and say how you checked. An adviser's confident claim is not evidence. Don't drop a finding because only one adviser raised it: a lone correct finding is often the most valuable one.
3. **Go to the source for every outside fact.** If the decision or a finding depends on something written down elsewhere (a service's terms or API rules, a licence, a rate limit, a price, a platform policy, a regulation, a library's documented behaviour), read it yourself before you report. Collect these from every adviser's "facts I relied on" list and from your own doubts.
   - Read the primary page, not a summary of it: the terms, the API documentation, the licence text. Follow the links those pages give to the page that actually holds the rule. If a page refuses a plain fetch, use a browser tool or a web-fetch agent, then a search for an official copy.
   - Quote the words that settle the point, with the page, its heading and its "last updated" date, and the date you read it.
   - Say what the source does **not** address. "The terms are silent on this" is a finding; it is not permission.
   - Check the facts of the project the same way when an adviser's worry depends on them (is the site on IPv6, is there a CDN, is the port reachable): run the check instead of asking the user.
   - If the source leaves a real doubt that only its owner can clear up, say so, name who to ask and draft the question for the user to send.
4. **"Could not confirm" is for what cannot be checked**, not for what nobody looked up. Each such item says what was tried and who could answer it.
5. **Don't average.** Three "go" and one "no-go" is not "mostly go" if the one found a real fault.

Report to the user, in this order:

- **The decision** in one sentence.
- **Verdicts:** a table of seat, model, verdict and confidence.
- **Where they agree**, in a few lines.
- **Where they disagree**, with each side's best argument stated fairly, and what fact would settle it.
- **Findings that stand**, most serious first, each with its evidence and who raised it. Then the ones that were wrong, briefly.
- **Checked at the source:** each outside fact, the quote that settles it, where it is from and its date, and what the source is silent on.
- **Could not confirm**, only if anything is left, with what was tried.
- **The chair's view:** your own recommendation and the reason, clearly separate from the advisers'. Say which way you would go and what you would do first.
- **Questions for you** that the advisers need answered.

Write the same report to `report.md` in the council folder. Keep it to what the user needs to decide; the full answers are in the seat files.

Then stop. **Do not start fixing anything.** Offer the next step in one line ("Say the word and I'll make changes 1 and 3"), and wait for the user's go.

## A second round

Hold one only when the advisers split on something that matters and a fact could settle it. Send each adviser the opposing argument, without saying who made it or how the vote went, and ask whether it changes their verdict and why. One extra round at most; a council that still disagrees has told the user something true, so report the split.

## Cost

Every seat is a full read of the material by a capable model. Before seating more than three, or sending a very large diff, tell the user roughly how big the job is. For a small or easily reversed decision, say that a council is more than it needs and offer a single second opinion instead.

## Linked skills

A link such as `../unslop/SKILL.md` is another skill, in the folder next to this one. Read it and follow all of it. If it isn't installed, do that step yourself as well as you can, and say which skill would have helped.

## Run record

When the work is finished, follow `run-record.md` beside this file.
