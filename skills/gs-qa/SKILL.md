---
name: gs-qa
description: Real end-to-end QA of any web app. Runs it, drives it in a browser the way its users do, with nothing mocked, and reports what happened. Use when the user asks for QA, end-to-end testing, a click-through, to test something properly, or whether a change really works or is safe to release. For a read-only review of a repo, use assess-repo instead.
---

# End-to-end QA

If the project has `.gradespace/brief.md`, read it first and follow it.

Unit tests and tests with a stubbed API can't see the two sides disagreeing, or a page that only breaks once built. Use the current folder unless the user names another.

**Start from what the project already knows.** Look for a `verify-*` skill in `.agents/skills/`, `.claude/skills/` or the project's own skills folder. If there is one, use it in full: its launch and doctor steps, its way of driving the app, its feature map, its evidence folder and its cleanup. It replaces the finding-out in steps 1 and 2, and the rest of this page still applies, including the isolation rules. Run its doctor before the first journey and again after any surprise. If one of its steps is wrong, follow the repair run in [`maintain-verification-skill`](../maintain-verification-skill/SKILL.md) and go on.

1. **Map it.** Read the README, agent instructions, manifests and any existing browser tests. Note how it runs, each role, and what the change touches. For a change that other parts depend on, follow [`blast-radius`](../blast-radius/SKILL.md) and add a journey for each risk it leaves open. To judge a release, scope from everything that would ship, including database migrations.
2. **Isolate it before starting anything.** Find where its database, email, payments, AI, SMS and queues point, including what config files load by default.
   - Run on its own ports with its own throwaway database, away from any dev server the user has running, and without overwriting its build folder.
   - Set email to write files, and payments, AI and SMS to dummy or unreachable. Make startup fail if that's undone.
   - Never run against production. Use staging only if the user says to. Stop and ask if it can't be isolated.
   - Never create shared-password test accounts on a live system.
3. **Run a production build,** not dev mode: some bugs only exist there. Test a committed version, and say which, because uncommitted work may not be in the build. Run one heavy job at a time.
4. **Write journeys by role,** using the repo's browser test tool, or Playwright if it has none. Keep them in a folder separate from any mocked tests.
   - Mock nothing, and click what users click, by the labels on screen.
   - Fail every journey on an uncaught browser error, a 5xx, or a request to a live host.
   - Cover the people around a change: who acts, who is told, and who must not see it. Open the page and call the API as them.
   - Prove outcomes by reloading and checking as the other person, the stored data and the emails. A success message proves little.
   - Include phone width (375px), a reload mid-task and invalid links.
   - Wait for the real response or text, not a timer. Check a selector can't match something else with the same words.
5. **Break things on purpose and read what the person is told.** A failure nobody tested is where users meet a bare "500", "Failed to fetch" or a stack trace. For each journey, cause the failures around it and read the words on screen, in the web app and in any phone app:
   - A dependency down: make email, payments, AI, storage or SMS throw, then do the action that uses it. A side job such as a notice email must not fail the main action (signing in, saving). Where the main action half-worked, the message must say what was saved and what to do next.
   - A limit reached: devices, seats, plan, quota, file size, rate limit, lockout. The message names the limit and offers the way out on that screen, such as choosing which device to sign out.
   - Bad or stale input: malformed JSON, a missing field, an expired or reused link, a record deleted in another tab, two people editing at once.
   - No connection, a slow reply, and a session that ended mid-task.
   - An unexpected server error: force one (a test-only fault or a broken dependency) and check the reply still has the app's error shape and a plain message with a reference, and that the full error is in the logs, not on screen.
   - Fail the journey when the person sees a status code or status text alone, a raw exception or library message, an empty toast, "Something went wrong" with no next step, or nothing at all. A good message says what happened in plain words, whether their work was kept, and what to do next.
   - Check the fallbacks in the code too: what each client shows when the server sends no message, and every place a raw `error.message` or its equivalent reaches the screen.
6. **Look at the pages.** Read screenshots of failures and of new screens, including ones whose tests passed. Assertions miss wrong copy, misleading numbers and confusing layouts.
7. **Tell a bug from a bad test before reporting.** Compare the screen with the database. Change one thing at a time to confirm a cause. Check whether the seed data is missing something the real app would create. Read the code's docs: documented behaviour you dislike is a decision for the user, not a bug.
8. **Prove the tests can fail.** When a journey covers a fix, run it on the commit before the fix and see it fail for the right reason. A bug left unfixed becomes a test of the right behaviour, marked as an expected failure.
9. **Clean up.** Stop what you started and remove throwaway data. Copy any evidence you'll cite first.
10. **Save the route.** If the project has no `verify-*` skill, you have just worked out what one needs. Offer to write it with [`create-verification-skill`](../create-verification-skill/SKILL.md), or write it without asking when the user wanted the project set up for testing. If it has one and you drove a feature its map doesn't list, offer to add that feature.

When something fails only sometimes, use the first two phases of [`diagnosing-bugs`](../diagnosing-bugs/SKILL.md) to pin it down, so that you report a bug someone can repeat.

Change test files and the project's `verify-*` skill only. Don't fix the app, commit or push unless asked, and never paste secret values. When the user asks for fixes, fix unfriendly failure messages at the source, starting from a failing test as [`tdd`](../tdd/SKILL.md) describes (one handler for unexpected errors, one fallback per client) rather than screen by screen, and keep a test that fails without the fix.

**Report** in plain language, leading with the verdict:
- **Verdict:** safe to release or not yet, and why. Name the commits tested.
- **Results:** journeys run, how many worked, known issues still present, how many failed.
- **Failure messages:** each failure you caused and the exact words shown, marking the ones a person couldn't act on.
- **Problems,** worst first: what a person experiences, who it affects, how to reproduce it, and where it is in the code. Separate what you reproduced from what you only read.
- **Decisions for you:** working as built, but maybe not what they want.
- **Worked:** one line per area.
- **Not covered:** whatever isolation left out, such as real email, payments, the live database or real devices.

## Linked skills

A link such as `../unslop/SKILL.md` is another skill, in the folder next to this one. Read it and follow all of it. If it isn't installed, do that step yourself as well as you can, and say which skill would have helped.

## Run record

When the work is finished, follow `run-record.md` beside this file.
