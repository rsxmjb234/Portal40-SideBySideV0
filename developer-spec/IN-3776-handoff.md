# IN-3776: PDR Portal - Date Range Filter for Patient Views

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

Adds a date range filter (From / To) to patient views so reviewers can narrow clinical data to a specific time window. When set, only data within the range is shown. This lets reviewers say "show me everything for this patient between Oct 1 and Oct 31" and focus on the relevant period for comparison.

**What gets filtered:** Labs (by result/collection date), Encounters (by encounter/admission date), Vitals (by measurement date), Immunizations (by administration date), Procedures (by procedure date), TRN/Discharge Summaries (by discharge date).

**What does NOT get filtered:** Conditions/Problem List (ongoing, no single date), Allergies (ongoing), and document-level metadata.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `build_chart.py` — Patient chart view with date filter UI and filtering logic
  - `build_smart.py` — QE emulator views with date range filter support
  - See also: `developer-spec/06-date-range-filter.md` — Detailed spec for the date range filter

## Requirements for Production

See the Jira ticket IN-3776 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
