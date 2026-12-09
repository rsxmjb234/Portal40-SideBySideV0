# IN-3640: PDR Portal - Build Discrepancy Capture Sidebar

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

A side panel that lets reviewers capture data-quality discrepancies during review. There are two primary directions: "In PDR, not at QE" and "In QE, not in PDR." Entry points appear on every patient view — a Missing Data control opens the capture panel pre-populated from the current patient and section. A companion MRN Array control lists every QE|Source|MRN for the patient, copyable in one click. The panel is dismissable without submitting, and findings that may contain PHI are stored securely in S3 (not Jira).

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `lambda/validations/handler.py` — Lambda function that handles validation/discrepancy submissions to S3
  - `lambda/validations/cors-config.json` — CORS configuration for the validation endpoint
  - `lambda/validations/s3-policy.json` — S3 access policy for secure storage
  - `build_chart.py` — UI implementation of the capture sidebar in patient views
  - See also: `developer-spec/03-missing-data-logging.md` — Detailed spec for the missing data feature

## Requirements for Production

See the Jira ticket IN-3640 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
