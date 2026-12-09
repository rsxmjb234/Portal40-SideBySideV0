# IN-3782: PDR Portal - Cohort Search

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

Each QE view lists cohort members. A comparison searches one identifier first (from the view's QE if available, otherwise from another QE), then queries identifiers PDR didn't link back, up to a configurable cap. Each identifier gets a status: first search, linked, searched separately, not matched, or not searched (cap reached). The seed identifier is chosen deterministically — the one flagged primary in the cohort, or the first in stable order. Follow-up queries handle identifiers not covered, up to `maxQueriesPerJob`.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `build_smart.py` — QE emulator views with cohort member listing and search status
  - `build_chart.py` — Patient chart view accessed from cohort search results

## Requirements for Production

See the Jira ticket IN-3782 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
