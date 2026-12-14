# Job sites

| id | Site | What the agent may do |
|---|---|---|
| `civil-service-jobs` | Civil Service Jobs | Find, prepare, fill; submit only with the user's go per application |
| `reed` | Reed | Find, prepare, fill; submit with the user's go |
| `find-a-job` | DWP Find a Job | Find; apply on the employer's page it links to, with the user's go |
| `jobs-ac-uk` | jobs.ac.uk (links out to employer systems) | Find, prepare, fill the employer's form; submit with the user's go |
| `employer` | An employer's own careers page or applicant system (Workday, Greenhouse, Lever, Taleo, Oleeo) | Fill; submit with the user's go |
| `linkedin` | LinkedIn | **Find and prepare only.** Its user agreement bans bots and automated applying; give the user the documents and link |
| `indeed` | Indeed | **Find and prepare only.** Its terms ban automated use; give the user the documents and link |

## How to search

General web search mostly turns up closed adverts. Search the sites themselves:

| id | Search |
|---|---|
| `jobs-ac-uk` | Fetch `https://www.jobs.ac.uk/search/?keywords=<words>&location=<place>`; adverts are links like `/job/<CODE>/<slug>` |
| `reed` | Fetch `https://www.reed.co.uk/jobs/<words-with-hyphens>-jobs-in-<place-with-hyphens>`; adverts are links like `/jobs/<slug>/<number>` |
| `civil-service-jobs` | Needs its search form. In Gradespace, open `https://www.civilservicejobs.service.gov.uk/csr/index.cgi` in the in-app browser, search by keyword and location, and read the results. Without a browser, say so and suggest the user signs in there |
| `find-a-job` | DWP Find a Job, which also lists many Civil Service posts: `https://findajob.dwp.gov.uk/search?q=<words>&w=<place>`. It can be slow; skip it if it times out |
| `linkedin`, `indeed` | Web search for `site:` results is acceptable for finding; open the advert to check it's open |

Run one search per role and place in the profile; open only adverts that look like a fit, and
always check the closing date on the advert itself.

For every site:

- Read listings at a human pace: open only adverts you shortlist, no bulk scraping.
- If a CAPTCHA, bot check or "are you human" page appears, stop and hand over to the user.
  Never try to solve or get around it.
- Never create an account for the user. If a site needs one, ask them to create it and sign in
  in the in-app browser.
- If a site's terms or a banner say automated applications aren't allowed, treat it like
  LinkedIn and tell the user.
