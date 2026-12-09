# IN-3794: PDR Portal - Research Reason Log View (Transparent Access for All Users)

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

In order to promote transparency, all users of the system can view the research reason log. This is a searchable, filterable view of all research reasons logged by all users. The view is driven by Athena queries against the S3-stored JSON logs (more scalable and flexible than parsing raw JSON each time). Users can filter by reviewer, patient, date range, and reason text — for example, "show me exactly which patients Magda looked at yesterday, along with why."

The prototype includes 100 simulated records covering sample patients from various QE views, with 90% using the default research reason and 10% using placeholder text.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `access_log_data.js` — Simulated access log data for the prototype view
  - `generate_sample_access_log.py` — Script that generates simulated access log records
  - `index.html` — Home page with Access Logs navigation
  - `athena.md` — Notes on Athena integration for querying research reason logs

## Requirements for Production

See the Jira ticket IN-3794 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
