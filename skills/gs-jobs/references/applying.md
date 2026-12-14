# Filling and submitting an application

Use the in-app browser tools (Gradespace's `preview_*` tools). The user's sign-ins persist there.

## Fill (`Fill application <id>`)

1. Read `applications.json` for the entry and its folder: `answers.json`, `cv.docx`,
   `statement.md`, `behaviours.md`.
2. Open the entry's `url` and follow the apply link. If a sign-in page appears and the user isn't
   signed in, ask them to sign in in the browser panel and say when they're done. Never ask for a
   password in chat.
3. Fill each page from the folder. Paste statements exactly as written; respect each box's
   limit and check the count after pasting. Upload `cv.docx` (or a PDF made from it if the form
   only takes PDF).
4. For a question with no stored answer, stop on that page and ask the user. Save their answer
   to `answers.json` and remove it from `needsYou`.
5. Stop on the final review page, **before Submit**. Take a snapshot and tell the user it's ready
   and how to send it (the Send button in Career, or "submit it" here).

## Submit (`Submit application <id>`, or the user says to submit in this chat)

1. Fill as above, or continue from the filled review page.
2. Check every field on the review page against `answers.json` and the documents. If anything
   differs, is empty, or a new question appeared, stop and ask.
3. Press Submit once. Don't retry a failed submit without asking; it may have gone through.
4. Save the confirmation page (reference number, screenshot or PDF) to the folder as
   `confirmation.*`.
5. Update the entry: `status: "applied"`, `appliedAt` today, `followUpAt` 14 days later,
   `needsYou: []`.
6. Tell the user it's sent, the reference, and when to follow up.
