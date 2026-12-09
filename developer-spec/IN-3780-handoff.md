# IN-3780: PDR Portal - Add "Other Discrepancy" as 3rd Category in Missing Data Capture

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

Adds a third discrepancy direction to the missing data capture. The existing two are "In PDR, not at QE" and "In QE, not in PDR." The new option is "Other Discrepancy" for cases where data exists in both systems but does not match (wrong values, formatting issues, data quality problems). Same fields as the existing directions: data type, item, date, notes, severity, reviewer. The direction field becomes a 3-way choice. Findings are stored in the same secure S3 bucket with the direction recorded.

Origin: Bronx RHIO meeting, Dec 4 2026.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `lambda/validations/handler.py` — Lambda handling discrepancy submissions with the 3-way direction
  - `build_chart.py` — UI for the missing data capture panel with the third option

## Requirements for Production

See the Jira ticket IN-3780 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
