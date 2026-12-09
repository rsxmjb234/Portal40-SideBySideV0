# IN-3637: PDR Portal - Build Patient Demographics & Identity Panel

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

Displays patient demographic and identity information to help reviewers validate records. This includes MPIID, name, DOB, gender, associated MRNs, QE source identifiers, and QE|SOURCE|MRN mappings. The panel gives reviewers the context they need to confirm they are looking at the right patient and understand how identifiers map across QEs.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `build_chart.py` — Builds chart/detail view pages with patient demographics header
  - `build_smart.py` — Builds QE emulator views with patient identity display
  - `patient_profiles.json` — Sample patient data with demographics and identity fields

## Requirements for Production

See the Jira ticket IN-3637 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
