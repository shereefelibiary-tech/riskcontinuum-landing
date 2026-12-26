# Claims on the homepage, how-it-works, health-systems and partners

Last checked: December 26, 2026. When one of these changes, change the page and this table together.

| Claim | Where | Source | Scope and limits |
| --- | --- | --- | --- |
| Hero figures (25 vs. 13 in 100 over 30 years) | Homepage | `scripts/refresh-hero.py` (engine output) | One demo patient; modeled, if treatment is kept up |
| Simulator and patient view figures | Homepage | Engine output; `scripts/refresh-patient-view.py` | Demo patients; ranges cover trial uncertainty only |
| 725 test patients match the AHA's PREVENT code on six endpoints | Homepage | `methods.html#evaluation`, run of December 12, 2026, revision `2f0b946` | Agreement with a reference implementation, at display precision |
| 8,669 software tests passed | Homepage | Same run | Software verification |
| 500 test patients: FHIR and paste agree | Homepage, partners | Same run | Synthetic records; not a live EHR |
| 1,038 cases compared before release | Homepage | Same run | Output regression, not clinical correctness |
| No evidence yet of improved outcomes | Homepage, health systems | `methods.html#limits` | Keep until a study says otherwise |
| Prevention checklist: fracture, breast and colorectal screening, aortic aneurysm, liver and hepatitis C | Homepage, how it works | App release of December 20, 2026 | Status only, no risk estimate. Lung screening is flagged, not assessed; cervical and prostate are not included |
| AI is not used in the assessment | Homepage | App configuration | Any commentary is separate and optional |
| Chart text stays on the device | Hero, footer, health systems | `privacy.html` | Pasted charts and browser-side launch only; do not extend to other connections |
| SMART on FHIR, CDS Hooks and draft orders: tested, not live | Health systems, partners | `faq.html`, app documentation | Test patients only; off in the public app |
| Population view: early concept | Homepage, health systems | Product direction | Not built for real patient data |
| 162 million adults; 1 million events; ~15 minutes | Health systems | Cited on the page (JAHA 2026; Million Hearts; Medical Care 2021) | National figures, not Risk Continuum results |

Four kinds of evidence stay separate in the wording: software verification, agreement with a reference, guideline
concordance, and clinical effectiveness. Only the first three have been done.
