# IN-3636: PDR Portal - Build Patient Search Experience

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

Provides patient search functionality using MPIID or QE|SOURCE|MRN identifiers. When a reviewer searches, the application retrieves all PDR records associated with that patient. The prototype demonstrates this through pre-loaded cohort members displayed in QE-specific emulator views. A backlog item (Story 2 in the ticket) covers ad-hoc search outside predefined cohorts, which requires substantial audit design and ARB review.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `build_smart.py` — Builds QE emulator pages with patient lists and search navigation
  - `index.html` — Home page with QE navigation
  - `patient_profiles.json` — Sample patient data used in the prototype
  - `sample_patients/` — Directory of sample patient data files
  - `generate_patients.py` — Script that generates sample patient profiles

## Requirements for Production

See the Jira ticket IN-3636 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
