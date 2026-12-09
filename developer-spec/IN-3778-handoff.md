# IN-3778: PDR Portal - Export Hospital Volume Report as CSV

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

Allows users to export the Hospital Volume by Data Type report as a CSV file for the currently selected QE. An "Export CSV" button downloads data with columns: QE, Hospital, Facility_ID, Primary_AA, CCD, TRN, LAB, ADT, Total, CCD_AA, TRN_AA, LAB_AA, ADT_AA, Chain. Filename includes the QE name (e.g., Healthix_Hospital_Volume.csv).

Already implemented in the prototype. Origin: Bronx RHIO meeting, Dec 4 2026.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com/#report=hospital-volume
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `build_reports.py` — Report generation including CSV export logic and button UI

## Requirements for Production

See the Jira ticket IN-3778 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
