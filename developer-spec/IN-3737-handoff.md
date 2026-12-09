# IN-3737: PDR Portal - Volume Reports by Assigning Authority

## Handoff Context

This prototype was built by the POC team in an insecure sandbox environment to explore ideas and show customers early prototypes. The Jira tickets communicate functional requirements and business needs to the professional development team building in a secure landscape. The prototype code in this repo demonstrates the concept and UX but is NOT production code — it runs on static HTML deployed to AWS Amplify with Lambda backends in a sandbox account. This .md file and the Jira ticket together form the requirements handoff.

## What This Feature Does

Four reports that let QEs understand the volume of data in PDR by Assigning Authority. Each report has a QE filter. The prototype uses saved Athena query results; production will wire to a service (Lambda or similar).

1. **Volume by QE** — Stacked bar chart showing CCD + TRN + LAB + ADT per QE, 28-day window + ADT snapshot. Sorted by total, hover for exact counts.
2. **Hospital Volume** — Last 10 days of Article 28 hospitals, CCD + TRN + LAB + ADT, filterable by QE. Facility IDs from Salesforce SCPA lookup, AA from lookup table.
3. **Non-Hospital Volume** — Same structure for non-hospital providers, pre-sorted by total descending.
4. **AA Mapping Report** — Shows Assigning Authority to facility mapping including chain/system groupings.

## Prototype Implementation

- Live prototype: https://main.d3pz3oj6iuj9t4.amplifyapp.com
- GitHub repo: https://github.com/rsxmjb234/Portal40-SideBySideV0
- Key files:
  - `build_reports.py` — Generates all four report HTML pages with charts and tables
  - `build_home.py` — Builds the home page with report navigation
  - `refresh_reports.py` — Refreshes report data from Athena queries
  - `vol_data.js` — Volume by QE report data
  - `hosp_data.js` — Hospital volume report data
  - `nonhosp_data.js` — Non-hospital volume report data
  - `mapping_data.js` — AA mapping report data
  - `lookups/` — Lookup tables including SCPA facility and AA mappings
  - `docs/` — Report specifications and SQL queries

## Requirements for Production

See the Jira ticket IN-3737 for full functional requirements. The prototype demonstrates the UX; production implementation should follow the organization's security, authentication, and infrastructure standards.
