# IN-3781: PDR Portal - Show Lab Result Status (Final/Preliminary/Corrected) from ORU Feeds

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

Displays HL7 v2 result status on lab results in both summary and detail views. Primary source is ORU (HL7 v2.5.1) feeds where OBX-11 carries the result status. Standard statuses: F = Final, C = Corrected, P = Preliminary, X = Cancelled, I = Incomplete/Pending. C-CDA also has statusCode on Result Observation (almost always "completed" / Final).

Display: summary view shows a badge/tag next to lab values (e.g., "Glucose 126 mg/dL [Final]"). Detail/drill-in view has a "Status" column. Final results shown in green/neutral, non-final (Preliminary, Corrected) highlighted in amber/orange.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `build_chart.py` — Chart view with lab result status badges and table columns
  - `build_smart.py` — QE emulator views with lab status display

## Requirements for Production

See the Jira ticket IN-3781 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
