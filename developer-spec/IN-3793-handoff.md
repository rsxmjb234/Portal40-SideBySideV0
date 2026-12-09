# IN-3793: PDR Portal - Research Reason Audit Trail for Patient Record Access

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

Before viewing any patient data, reviewers must document the reason for their research. A dialog box appears when selecting a patient, requiring a research justification before data is shown. Users can select "Same reason as the last person" (pre-fills previous text) or enter a new reason. The default text is: "Performing side by side analysis of a randomly selected group of patients selected by BRONX based on recent portal utilization."

Research reasons are logged to S3 in compact JSON (no indentation — Athena-compatible). The log includes: system name ("PDRDataQuality"), logged-in user's unique ID, date/time, patient identifier, and the research reason text. The data in S3 must be secured the same way notes are secured because it may contain PHI/PII. The log format supports writes from other systems to the same S3 location.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `research_dialog.py` — Builds the research reason dialog UI and client-side logic
  - `lambda/research_reason_logger/handler.py` — Lambda function that persists research reasons to S3
  - `lambda/research_reason_logger/trust-policy.json` — IAM trust policy for the Lambda
  - `index.html` — Home page with research dialog integration (no chart loads by default)

## Requirements for Production

See the Jira ticket IN-3793 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
