# IN-3779: PDR Portal - Display Dates as MM/DD/YY HH:MM in Patient Views

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

All dates in the QE emulator patient views display in MM/DD/YY HH:MM format, both in summary cards and detail/drill-in tables. Dates without a time component show MM/DD/YY only. This applies to lab dates, encounter dates, vital dates, immunization dates, procedure dates, and medication dates. Scope is emulator patient views only (not volume reports). Works across all 5 QE emulator views.

Origin: Bronx RHIO meeting, Dec 4 2026.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `build_chart.py` — Chart view with date formatting in summary and detail tables
  - `build_smart.py` — QE emulator views with date formatting logic

## Requirements for Production

See the Jira ticket IN-3779 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
