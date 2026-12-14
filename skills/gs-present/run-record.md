# Run record

When the work is finished, save a short record of the run. The catalogue in Gradespace IDE and on thegradespace.com shows real runs instead of made-up examples, and a record is how a good one gets there. Records stay on this machine. Nothing is uploaded, and a record is only ever shown after the user chooses it.

Skip the record when the work is confidential (the brief says so, or the user asks), or when the run stopped before a result.

1. Make `.gradespace/runs/<YYYY-MM-DD-HHMM>-<skill>/` in the project, and add `.gradespace/` to `.git/info/exclude` if the project is a git repo.
2. Copy up to four images that show the result into that folder, as PNG or JPEG no wider than 1600 px. Use the before and after for a change, the options for a design, or the first slides for a deck. Crop to the part that changed. Leave out anything showing passwords, keys, emails, or other people's personal details.
3. Write `run.json` beside them:

```json
{
  "skill": "gs-qa",
  "prompt": "The user's request, word for word, up to 300 characters",
  "startedAt": "2026-12-14T10:02:00Z",
  "finishedAt": "2026-12-14T10:13:00Z",
  "steps": ["Started the site locally", "Opened /about at 1440 and 375 wide"],
  "result": "One sentence on what came out",
  "images": [
    { "file": "before.png", "label": "Before" },
    { "file": "after.png", "label": "After" }
  ]
}
```

`steps` are up to eight short lines in the past tense, describing what you actually did, in order. `startedAt` is when you began the work, and `finishedAt` is now.

Don't mention the record in your reply unless the user asks about it.
