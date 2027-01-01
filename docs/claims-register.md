# Claims on the homepage, how-it-works, health-systems and partners

Last checked: December 27, 2026 (homepage; production `585b485a`). When one of these changes, change the page and this table together.

| Claim | Where | Source | Scope and limits |
| --- | --- | --- | --- |
| Hero figures (25% vs. 13% over 30 years) | Homepage, health systems | `scripts/refresh-hero.py` (engine output) | One demo patient; modeled, if treatment is kept up |
| Patients by event: three shown, the rest one tap away | Homepage | `scripts/refresh-samples.py` (engine output) | Numbers only for heart attack and stroke and heart failure (PREVENT), kidney failure (KFRE) and hip fracture (FRAX printed on the DEXA report); the rest is status |
| 2 million broken bones a year; 1 in 3 not up to date on colorectal screening | Health systems | BHOF infographic (2019); CDC, Prev Chronic Dis 2025;22:250139 (2023 data) | National figures, not Risk Continuum results |
| Walkthrough, trends, notes, next steps, checks and patient view figures | Homepage (walkthrough, trends), how it works (the rest) | `scripts/refresh-samples.py`, `scripts/refresh-patient-view.py` (engine output; both have a check) | Demo patients; ranges cover trial uncertainty only |
| 725 test patients match the AHA's PREVENT code on six endpoints | Homepage, health systems | `methods.html#evaluation`, checks of December 26, 2026, revision `3f14b8f` | Agreement with a reference implementation, at display precision |
| More than 15,000 software tests | Homepage, health systems | 15,697 passed on `3f14b8f` (methods page); 16,323 collected on `585b485a` | Software verification; the homepage says results in practice are what a pilot measures |
| Built by a practicing, board-certified internist | Homepage, FAQ | Founder, confirmed December 28, 2026 | Internal medicine |
| 500 test patients: FHIR and paste agree | Homepage, partners | Same run | Synthetic records; not a live EHR |
| 1,260 cases compared before release | Homepage | Same run | Output regression, not clinical correctness |
| No evidence yet of improved outcomes | Homepage, health systems | `methods.html#limits` | Keep until a study says otherwise |
| Prevention checklist: fracture, breast and colorectal screening, aortic aneurysm, hepatitis C | Homepage, how it works | Production revision `3f14b8f`; `methods.html#prevention-checklist` | Status only, no risk estimate. Lung screening is flagged, not assessed; cervical and prostate are not included |
| Imaging follow-up: findings in pasted CT, MRI, PET, ultrasound and X-ray reports that ask for follow-up | How it works, FAQ, methods, homepage (Paula Reyes) | App pull requests #479 and #484; on for everyone in production since December 28, 2026 | Pasted reports only; does not replace the full report. Tested on made-up reports |
| No AI is used | Health systems, partners, FAQ, privacy, PREVENT page | App configuration (AI turned off in production) | Change all five pages, and the privacy policy first, before any AI feature is switched on |
| Diagnoses found in the data are Diagnosis Considerations: suggested codes on screen, name only in the note | How it works, health systems, FAQ, methods (and its PDF) | App pull request #495, live since December 30, 2026 | Exception: osteoporosis by DEXA, listed as a diagnosis with its code |
| Opening: one line per made-up patient (536 with a PREVENT estimate), one 57-year-old's line with a plan | Homepage | `scripts/refresh-story.py` (the app's clinical snapshots), `scripts/refresh-hero.py` | PREVENT estimates; plan effects modeled, if treatment is kept up |
| The chart read line by line (George Whitaker, 110 lines) | Homepage | `scripts/refresh-story.py`; event rows from `scripts/refresh-samples.py` | Demo patient; each highlighted line is matched to its event by the script |
| App screens: visit view, staging, next test, signals, trends, diagnoses, checklist, patient view | Homepage | Captured January 1, 2027 from the live app's public demo patients (`assets/home/`) | Recapture when one of these screens changes |
| The film: a made-up patient's visit in ten scenes | Homepage | `scripts/refresh-story.py` (card, orders, PREVENT with a statin and systolic BP at 120, the June 2025 and October 2026 visits, one CT report); app `docs/cds_hooks.md`, `docs/ONE_CLICK_PREVENTION_OPENEMR.md` | SMART on FHIR and the card work with test patients and are off in the public app; name no EHR or clinic as a user. Scenes titled "Next" are not built for clinics: keep "Next". Orders exist only in a sandbox: tests and referrals, never medicines |
| Copy and paste today; SMART on FHIR once an organization connects its EHR | Homepage, how it works, FAQ | `faq.html` | Off in the public app |
| Instant: pasted chart to full assessment in 0.9 seconds; the film's clock runs at that speed | Homepage | Measured January 1, 2027 on the live app, desktop Chromium, two loads of the public showcase chart (`/try?case=showcase`): read 0.28 and 0.32 s, assessed 0.60 and 0.56 s (the app's own `duration_ms`) | Computing time on a desktop with the app open. The first open also loads the engine, about 6 s in the same test. Excludes the clinician confirming values. Not measured on a phone. Measure again if the app slows |
| Constant: same inputs, same answer | Homepage | Fixed rules, same version | Says nothing about reading every chart without error |
| Always available; always on | Homepage | Runs in the browser on the device | Means any time, any browser. Not an uptime promise |
| "Next: your whole panel at a glance": 625 made-up patients sorted by what the engine said | Homepage | `scripts/refresh-story.py` | Not built: keep "Next". The caption says the patients are made up |
| "Next": AI that never leaves your device; an assessment that updates with each new result | Homepage | Owner, January 1, 2027; app `docs/VISION.md` | Not built: keep "Next" and future tense. Say AI is in use only once the on-device reader is live |
| 40 Showcase patients, their values and dates | Homepage | `scripts/refresh-samples.py` | Demo patients |
| Two quotes from Jason Coben, MD | Homepage | Dr. Coben, who approved the wording and how he is listed (confirmed by the owner, December 29, 2026) | One physician's opinion, a colleague of the founder, and the page says so. Not evidence of patient outcomes; do not reword |
| Chart text stays on the device | Hero, footer, health systems | `privacy.html` | Pasted charts and browser-side launch only; do not extend to other connections |
| SMART on FHIR, CDS Hooks and draft orders: designed for and tested, not live | Homepage, how it works, FAQ, health systems, partners | `faq.html`, app documentation | Test patients only; off in the public app |
| Population view: early concept | Health systems | Product direction | Not built for real patient data |
| Scaffold examples: rising albuminuria with normal eGFR; coronary calcification on chest CT; an earlier lung nodule reconciled with later scans and biopsy | Health systems | Run through the engine at `577c9cbac` (live per the app work board, December 30, 2026); imaging follow-up as above | Pasted charts. What RC shows, not an effect on outcomes |
| Pilot plan: three steps, 3 to 5 volunteers, 90 days, read-only (sign-ins that could write are refused), record stays in the browser, engine files hash-checked, four documents for the institution | Health systems | App `docs/integrations/epic/pilot-plan.md` and `security-and-safety.md` | A plan; each step needs the institution's approval. Tested with test patients only. Name a certification or agreement only once it is in place |
| Designed to live inside the EMR | Health systems | Embedded in an OpenEMR test system; chart launch tested in vendor test environments | Design intent. Name an EMR as running it only after it runs in that EMR's chart window. Rereads the chart at each launch; does not update while open |
| Potential financial value | Health systems | None yet: the page says a pilot is where measuring the return begins | No dollar amounts, savings projections or demonstrated returns until a study supports them |
| 162 million adults; 1 million events; ~15 minutes | Health systems | Cited on the page (JAHA 2026; Million Hearts; Medical Care 2021) | National figures, not Risk Continuum results |

Four kinds of evidence stay separate in the wording: software verification, agreement with a reference, guideline
concordance, and clinical effectiveness. Only the first three have been done.
