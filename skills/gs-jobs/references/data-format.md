# Career data format

Everything lives in `~/.gradespace/career/`. The Career workspace in Gradespace reads these
files, so keep them valid JSON and keep field names exactly as below.

```
~/.gradespace/career/
  profile.json
  applications.json
  applications/<id>/advert.md, cv.docx, statement.md, behaviours.md, answers.json, confirmation.*
  career-record.md, evidence-bank.md, master-cv.docx   (only for profiles built by gs-jobs)
```

## profile.json

```json
{
  "version": 1,
  "name": "Ada Lovelace",
  "updatedAt": "2026-11-08T09:00:00Z",
  "sources": {
    "careerRecord": "/absolute/path/career-record.md",
    "evidenceBank": "/absolute/path/evidence-bank.md",
    "masterCv": "/absolute/path/master-cv.docx"
  },
  "preferences": {
    "roles": ["Policy adviser", "Research officer"],
    "locations": ["London", "Remote"],
    "salaryFloor": 40000,
    "currency": "GBP",
    "workPattern": "hybrid",
    "sites": ["civil-service-jobs", "reed", "jobs-ac-uk", "linkedin"]
  }
}
```

`sources` may point into another skill's `references/` folder; never copy those files.

`standardAnswers` (optional) holds answers the user gave once for every application, saved
from the Career screen: `[{ "question": "Notice period", "answer": "One month" }]`. Use them
for matching questions instead of asking again.
A missing preference is `null`. Site ids are listed in `sites.md`.

## applications.json

```json
{
  "version": 1,
  "updatedAt": "2026-11-08T09:00:00Z",
  "applications": [
    {
      "id": "2026-11-08-dfe-policy-adviser-heo",
      "title": "Policy Adviser, HEO",
      "employer": "Department for Education",
      "url": "https://www.civilservicejobs.service.gov.uk/...",
      "site": "civil-service-jobs",
      "location": "London",
      "salary": "£38,000 - £42,000",
      "closingDate": "2026-11-14",
      "score": 91,
      "summary": "5 of 5 essentials · ministerial briefing partial",
      "criteria": [{ "name": "Policy development", "fit": "strong" }],
      "status": "ready",
      "needsYou": [{ "question": "Expected salary", "answer": null }],
      "documents": [
        { "name": "Cover letter", "file": "statement.md", "words": 298, "limit": 300, "unit": "words", "flags": 0 }
      ],
      "polishedAt": "2026-11-08",
      "answersUpdatedAt": null,
      "note": null,
      "foundAt": "2026-11-08",
      "appliedAt": null,
      "followUpAt": null,
      "interviewAt": null
    }
  ]
}
```

- `id`: date found, employer and title in lowercase with hyphens; unique; never reused.
- `status`: `match`, `ready`, `applied`, `interview`, `offer`, `rejected` or `skipped`.
- `fit`: `strong`, `partial` or `gap`.
- Dates are `YYYY-MM-DD`; `updatedAt` is an ISO timestamp. Update it on every write.
- `documents`: one entry per document or statement box, from the last `check_text.py` run.
  `limit` is `null` when the advert sets none; `unit` is `words` or `characters`; `flags` is
  how many issues remain.
- `answersUpdatedAt`: set by the Career screen when the user answers questions there; their
  answers are in the folder's `answers.json` with source `you`.
- `needsYou` lists only questions still unanswered; remove an item once the user answers it,
  and record the answer in the folder's `answers.json`.

## answers.json

```json
[
  { "question": "Do you have the right to work in the UK?", "answer": "Yes", "source": "profile" },
  { "question": "Expected salary", "answer": null, "source": null }
]
```
