# IN-3777: PDR Portal - Collapsible Hospital Groups in Volume Report

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

Hospital groups (shared AA systems like NYC H+H, NYU Langone, Northwell) are collapsible in the Hospital Volume report. Click a group header's chevron to expand/collapse the list of individual hospitals. A "Collapse All / Expand All" button toggles all groups at once. Default state is expanded. Collapse state persists when switching QE tabs.

Already implemented in the prototype. Origin: Bronx RHIO meeting, Dec 4 2026.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com/#report=hospital-volume
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `build_reports.py` — Report generation including hospital grouping logic and collapse/expand UI
  - `hosp_data.js` — Hospital volume data with chain/group metadata

## Requirements for Production

See the Jira ticket IN-3777 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
