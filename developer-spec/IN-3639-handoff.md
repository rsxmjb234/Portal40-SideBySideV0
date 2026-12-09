# IN-3639: PDR Portal - Build Document Review Workspace

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

The primary review screen for PDR documents. Displays retrieved patient documents grouped by clinical category (CCDs, Labs, TRNs, Other). Each document shows date, encounter date, facility, source, document identifier, QE, and MRN. Sections are expandable/collapsible so reviewers can focus on specific data types during their comparison work.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `build_chart.py` — Builds the chart/detail view with grouped clinical data sections
  - `build_smart.py` — Builds emulator patient views with document groupings
  - `lambda/ccd_parser/` — CCD parsing Lambda (handler.py, ccd_parser.py)
  - `ccds/` — Sample CCD documents used in the prototype

## Requirements for Production

See the Jira ticket IN-3639 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
