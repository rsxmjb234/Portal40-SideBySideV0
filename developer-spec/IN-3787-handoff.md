# IN-3787: PDR Portal - Document Viewer

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

Lets a reviewer open one retrieved document at a time and see its original content exactly as PDR returned it, in a Raw view. The worker stores documents in an encrypted S3 cache. This feature adds a route that re-checks access and records an audit event before returning the cached content, plus a viewer in the HEALTHeLINK view. Documents are stored at `cache/<cohortMemberId>/<docKey>` (KMS, private). The Readable view is a separate ticket (IN-3639).

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `lambda/ccd_parser/handler.py` — Lambda for document content retrieval and parsing
  - `lambda/ccd_parser/ccd_parser.py` — CCD document parser
  - `build_chart.py` — Patient chart view with document viewer integration
  - `ccds/` — Sample CCD documents used for prototype demonstration

## Requirements for Production

See the Jira ticket IN-3787 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
