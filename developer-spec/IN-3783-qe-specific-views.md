# IN-3783: QE-Specific Patient Views — Requirements & Prototype Specification

## Overview

The PDR Data Validation Portal includes a set of **QE-specific patient views** — one emulator page per New York Qualified Entity (QE) — that render the same underlying patient data through the visual lens of each QE's actual clinical portal UX. The purpose is to provide NYeC staff and QE partners with a **side-by-side comparison** of how the same patient record appears across different QE portals, enabling validation that CCD, ORU, and TRN data is correctly parsed, interleaved, and presented regardless of the viewer.

The prototype uses synthetic patient data generated from Synthea CCDs combined with generated HL7 v2 ORU lab messages and C-CDA discharge summaries (TRNs). Each QE view is a standalone static HTML page styled to match the look and feel of that QE's real portal. All five views share the same parsed data pipeline (`ccda_parse.py`) and display the same 10 patient cohort.

## Core Concept

Each QE has its own clinical portal with a distinct UX style. This feature creates **one rendered view per QE**, each styled to visually match that QE's actual portal:

| QE | Emulator File | Portal Style | Region |
|----|--------------|-------------|--------|
| **Hixny** | `HixnyEmulator.html` | SMART on FHIR — card dashboard + tabbed navigation | Capital Region |
| **HEALTHeLINK** | `HEALTHeLINKEmulator.html` | Fusion/Epic — sidebar Chartbook navigation | Western New York |
| **Healthix** | `HealthixEmulator.html` | SMART on FHIR — card dashboard + tabbed navigation | NYC & Long Island |
| **HealtheConnections** | `HealtheConnectionsEmulator.html` | Dark-navy sidebar, teal brand, category pills, two-column clinical layout | Central NY, North Country & more |
| **Bronx RHIO** | `BronxEmulator.html` | IMAT Solutions — left-nav sidebar, zebra-striped tables, toolbar + pager bar | The Bronx |

The same patient data (parsed from CCD + ORU + TRN documents) renders through each QE-specific builder. A user can open any two emulators side-by-side in a browser and compare how the same patient's data appears in Hixny vs. Bronx RHIO, for example.

## Data Parsing — `ccda_parse.py`

All QE builders share a single parsing module (`ccda_parse.py`) that serves as the **single source of truth** for data extraction and reconciliation. It handles three document types:

### C-CDA Continuity of Care Documents (CCDs)

`parse_ccd(path)` parses a C-CDA R2.1 XML document and extracts:

- **Demographics**: given name, family name, administrative gender, date of birth (formatted `MM/DD/YYYY`), computed age, full address (street, city, state, zip), race, ethnicity, preferred language
- **Identifiers**: MRN + assigning authority (formatted as `QE|Source`), Enterprise ID (EID), shared MPID (cross-source person key), Synthea-originated MPIID, source MPID tag (from filename)
- **MRN Array**: all `<id>` elements under `patientRole` with an `assigningAuthorityName` are collected into `mrn_list[]` as `{qe, source, mrn}` objects — this supports the multi-source patient matching display
- **Problems/Diagnoses**: condition name (SNOMED display or original text), onset date, resolved date, status (Active if no resolved date, Resolved otherwise)
- **Medications**: drug name (from `manufacturedMaterial`), start date, stop date, RxNorm code, dose quantity, route, frequency, prescriber name, refills, indication, computed human-readable sig (e.g. "Take 500 mg by mouth once daily")
- **Lab Results** (from "Diagnostic Results" section): organized as panels, each with components containing test name, LOINC code, value, unit, interpretation flag (`Normal`, `Low`, `High`, `Abnormal`, `Critical High`, `Critical Low`), reference range, date, source (`CCD`), `superseded` flag (initially `false`)
- **Vital Signs**: test name, value, unit, date
- **Immunizations**: vaccine name, date administered, sorted descending by date
- **Procedures**: procedure name, date (looks in both "Surgeries" and "Procedures" sections)
- **Encounters**: encounter name/type, start/end dates, facility name (from participant LOC), attending physician, PCP, discharge disposition (sdtc extension), reason for visit, encounter type code — sorted descending by start date
- **Allergies**: allergen/substance name

All dates are formatted using `fmt_clinical_date()` which produces `MM/DD/YY HH:MM` for timestamps or `MM/DD/YY` for date-only values. An `iso_date()` helper converts these to `YYYY-MM-DD` for `data-date` attributes used by the date filter.

A `has` summary dict is computed with counts for each section (Conditions, Allergies, Medications, Immunizations, Vital Signs, Lab Results, Procedures, Encounters).

### HL7 v2.5.1 ORU^R01 Lab Messages

`load_oru_hl7(patients, pattern)` parses genuine HL7 v2 pipe-delimited messages:

- **PID-3** extraction: MRN, QE, Source from the first repetition (`mrn^^^QE&Source^MR`)
- **OBX segments**: LOINC code, test display name, numeric value, unit, reference range, abnormal flag (mapped from HL7 codes: `N`→Normal, `H`→High, `L`→Low, `HH`→Critical High, `LL`→Critical Low), collection datetime, **result status** from OBX-11 (`F`→Final, `C`→Corrected, `P`→Preliminary, `X`→Cancelled, `I`→Incomplete)
- Results are matched to patients by MRN and appended to the patient's `oru[]` array
- ORU-derived identity (`QE|Source:MRN`) is merged into the patient's `mrn_list` (deduplicated)

### FHIR Observation NDJSON (ORU)

`load_oru(patients, pattern)` parses FHIR Observation resources from NDJSON files:

- Matches by MPID (from `subject.identifier` with system ending in `:mpid`)
- Extracts LOINC code, display name, valueQuantity, effectiveDateTime
- Maps FHIR status codes to HL7 result status (`final`→`F`, `corrected`→`C`, `preliminary`→`P`, etc.)

### C-CDA Discharge Summaries (TRNs)

TRN documents are parsed by the same `parse_ccd()` function since they are valid C-CDA R2.1 documents. They contribute:

- Encounter entries with facility name, admit/discharge dates, encounter type (Inpatient, Emergency, Observation)
- Problems section (the patient's condition list as known at discharge)
- Full patient demographics and identifier set

### CCD/ORU Reconciliation

`_reconcile_oru(P)` performs de-duplication between CCD and ORU lab results:

- Builds a set of `(LOINC, date)` keys from CCD lab components
- For each ORU result: marks `dup=True` if its `(LOINC, date)` matches a CCD lab
- For each CCD lab component: marks `superseded=True` if an ORU result exists with the same `(LOINC, date)`
- In the rendered views, superseded CCD labs appear with strikethrough styling; the ORU result is marked as "preferred"

### Person-Level Merge

`merge_by_person(patients)` groups parsed documents by `person_key` (shared MPID or `family|given|dob` fallback) into a single virtual record per person:

- Unions `mrn_list`, `oru`, and all clinical sections
- Deduplicates within each section using composite keys (e.g., `(name, onset)` for problems, `(LOINC, date, value)` for ORU)
- Re-runs `_reconcile_oru()` after merge
- Recomputes the `has` summary counts

## QE Views Implemented

### 1. Hixny & Healthix — SMART on FHIR Style (`build_smart.py`)

**Style**: Card-based dashboard with tabbed navigation. Gradient blue header bar, patient context banner with avatar, FHIR resource tags, provenance badges.

**Brand**: `--brand: #00A3E0`, `--brand-d: #1B365D`

**Tabs**: Summary, Conditions, Medications, Lab Results, Vitals, Immunizations, Procedures, Encounters, Demographics (plus a hidden Allergies pane accessible from the summary card)

**Summary dashboard**: Six cards displayed in a responsive grid:
- **Allergies** (AllergyIntolerance) — red accent if allergies exist, green if NKA
- **Active Problems** (Condition) — first 6 active conditions with onset dates
- **Medications** (MedicationRequest) — first 6 active (or all if none active)
- **Recent Lab Results** (Observation) — ORU results first (with ORU badge), then latest CCD panel (with CCD badge); superseded CCD results shown with strikethrough
- **Vital Signs** (Observation) — first 6 vitals with values and dates
- **Immunizations** (Immunization) — first 6 with dates

**Patient banner**: avatar circle (initials), full name, sex, age, DOB, MRN, allergy/problem/med/lab count chips, MPI ID

**FHIR tags**: Each section header includes a monospace FHIR resource type tag (e.g., `Condition`, `MedicationRequest`)

**Detail drill-in**: Table rows carry `data-extra` attributes with JSON arrays of `[label, value]` pairs for expanded detail (e.g., medication sig, prescriber, LOINC code)

**Hixny and Healthix use the same renderer** (`build_smart.py`). `build_home.py` imports it once for Hixny, then `importlib.reload()`s it for Healthix with different env vars (`CHART_QE`, `CHART_OUT`, `CHART_CCD_DIR`).

### 2. HEALTHeLINK — Fusion / Epic Style (`build_chart.py`)

**Style**: Sidebar "Chartbook" navigation with a main content area. Clinical chart flags bar, section-at-a-time display, search/filter controls (decorative in prototype).

**Navigation items**: Clinical Summary, Conditions, Allergies, Medications, Documents, Immunizations, Vital Signs, Lab Results, Diagnostic Studies, Procedures, Histories, Encounters, Appointments, Care Team, Cohorts, Claims, Demographics, Insurance, Reports — items without data are disabled

**Chart flags bar**: Colored badges (ALG/NKA, Rx, Dx, Lab, Imm) with counts

**Patient banner**: `LASTNAME, Firstname`, gender, age, DOB, MPIID, MPID tag

**Section rendering**: Each clinical section is a collapsible "card" with accent stripe, title + count badge, search input (disabled), sort/filter icon. Tables include sortable column headers (decorative arrows).

**Lab dedup display**: Same CCD/ORU reconciliation — ORU group displayed first with colored badges (`📄 CCD` / `🔬 ORU`), duplicate notes ("preferred · duplicate of CCD" or "new result"), superseded CCD rows with strikethrough

**Contains its own inline `parse_ccd()`** but at module level re-imports from `ccda_parse.py` to override (`from ccda_parse import parse_ccd, load_oru, load_oru_hl7, merge_by_person`) ensuring both views behave identically.

### 3. HealtheConnections — HEC Portal Style (`build_healtheconn.py`)

**Style**: Fixed dark-navy sidebar (90px wide, collapsible), white header bar with logo, teal brand accents, two-column clinical layout, category pills row, tab groups within sections.

**Sidebar icons**: emoji-based navigation icons (Home, Patient, Encounters, Labs, etc.) — fixed left position with collapse toggle

**Patient tab bar**: Shows current patient name with arrow navigation (◀ ▶) for switching between patients

**Synopsis bar**: "Patient Synopsis" heading with an "Organizations ▶" dropdown button

**Category pills**: Row of dark-navy pill buttons with count badges — one per clinical category (Allergy, CCD Results, Clinical-Notes, Encounter, Encounter Diagnosis, Immunization, Laboratory, Medication, Problem List, Procedure, Social History, Vitals). Clicking a pill scrolls to the corresponding section.

**Demographics panel**: Three-panel grid:
1. Demographics (Name, DOB, Age, Gender, Address, Phone)
2. Patients — MRN table showing Organization, MRN, Name, DOB for each source in the MRN Array
3. Related Person (placeholder — "No related persons on file")

**Two-column layout**: Sections rendered in a two-column grid:
- Encounters (full-width) with summary panel (last 6 months icons + most recent 3 table)
- Allergies + Laboratory Results (side-by-side)
- Procedures + Vitals (side-by-side)
- Problems (with Problem List / Encounter Diagnosis tab switcher) + Source CCDs (with Diagnostic Reports / Clinical Notes / Source CCDs tabs)
- Medications (full-width)
- Immunizations (full-width)

**Tab groups**: Problems section has tabs for "Problem List" and "Encounter Diagnosis". Source CCDs section has tabs for "Diagnostic Reports", "Clinical Notes", and "Source CCDs".

**Source labels**: Each table row shows a Source column derived from the patient's MRN list (facility/organization name).

### 4. Bronx RHIO — IMAT Solutions Style (`build_bronx.py`)

**Style**: Clean sidebar navigation (232px wide) with a main content area, dark blue patient banner, toolbar with action buttons, zebra-striped tables with leading magnifier (🔍) column, pagination bar.

**Header**: Simple app bar with brand text, patient dropdown, date filter, user menu. Bottom border is 3px solid `#1B365D`.

**Navigation sidebar**: Items matching IMAT portal structure:
- Patient Info, Advance Directives, **Summary** (default selected), Admits/Discharges/Registrations, Labs, Observations/Vitals, Transcribed Reports, Radiology, Medications - Administered, Medications - Prescribed, Problems, Immunizations, Procedures, eHealth Exchange2, Links, All
- Items without data are disabled (greyed out, no click handler)

**Patient banner**: Dark navy `#1B365D` background, white text: `Lastname, Firstname  DOB  (Age)  Sex`. Help icon (?) at right.

**Toolbar**: Refresh icon, sort arrows, "🔍 VIEW RECORDS" button (teal), "✓ SELECT TO PRINT" link, print icon button

**Summary view**: Card grid with mini-lists:
- Problems (first 8 active)
- Medications (first 8)
- Recent Labs (ORU first with badge, then CCD)
- Observations / Vitals (first 6)
- Immunizations (first 6)

**Tables**: Zebra-striped with every-other-row shading (`#f5f7f8`). Leading `🔍` icon column on every row. Same CCD/ORU lab dedup with badges, same superseded styling.

**Pagination bar**: Shows page controls (`⇐ ◀ [1] / 1 ▶ ⇒`), "250 items per page", item count. Static in prototype.

**Footer**: "Data as of MM/DD/YYYY HH:MM:SS AM/PM" timestamp

### 5. All Views — Common Rendering Features

All five views share these behaviors:

- **Patient dropdown selector** (`<select id="psel">`) in the app header to switch between the 10 patients. JavaScript hides/shows `.patient` divs by `data-idx`.
- **Date range filter** with `<input type="date">` From/To fields, Apply button, Clear button, status text. Auto-populates min/max dates from `data-date` attributes on the currently visible patient's data rows. The filter hides rows outside the range and updates group headers accordingly.
- **CCD/ORU source badges** on lab results — `CCD` and `ORU` badges with distinct styling per view
- **Result status badges** on ORU results only — `Final`, `Corrected`, `Preliminary`, `Cancelled`, `Incomplete` with color-coded pill badges (green for Final, amber for Corrected/Preliminary, red for Cancelled, grey for Incomplete)
- **Superseded CCD strikethrough** — CCD lab results duplicated by ORU are shown with line-through text decoration and a "superseded by ORU" tag
- **Detail drill-in** via `data-extra` attributes on table rows — JSON arrays of `[label, value]` pairs for medications (sig, dose, route, frequency, prescriber, refills, indication, RxNorm code), labs (LOINC code, panel, result status, source), ORU results (LOINC code, source feed, result status, duplicate status), and encounters (encounter type, facility, attending, PCP, discharge disposition, reason)
- **Missing Data capture form** (injected via `bug_widget.py`) — a floating widget for reporting data quality issues
- **MRN Array display** — each patient carries a `data-mrns` attribute encoding all `QE|Source:MRN` pairs; demographics sections show the full MRN list per patient

## Patient Data Sections

Each QE view renders the following clinical sections (naming varies by QE style):

| Section | Data Source | Key Fields |
|---------|-----------|------------|
| **Problems / Diagnoses** | CCD + TRN | Condition name, onset date, resolved date, status (Active/Resolved) |
| **Medications** | CCD | Drug name, start date, stop date, status (Active/Completed), sig, dose, route, frequency, prescriber, RxNorm code |
| **Lab Results** | CCD (panels + components) + ORU (interleaved) | Test name, value, units, abnormal flag, reference range, date, source badge (CCD/ORU), result status badge (ORU only), superseded indicator |
| **Vital Signs** | CCD | Test name, value, units, date |
| **Immunizations** | CCD | Vaccine name, date, status (Completed) |
| **Procedures** | CCD | Procedure name, date |
| **Encounters** | CCD + TRN | Encounter type, start/end date, facility, attending, PCP, discharge disposition, reason |
| **Allergies** | CCD | Allergen/substance name |
| **Demographics** | CCD | Name, DOB, age, gender, address, race, ethnicity, language, MRN, MPI ID, MPID tag |
| **MRN Array** | CCD + ORU identifiers | QE, Source, MRN — one row per source identity; demonstrates patient matching across facilities |

### Lab Results — CCD + ORU Interleaving

The lab section is the most complex, interleaving two data sources:

1. **ORU results** are displayed first in a distinct group header ("Laboratory Feed · ORU (Health Information Exchange) — N results")
2. Each ORU result shows:
   - `ORU` source badge
   - Test name (bold)
   - Dedup tag: `preferred` (if duplicates a CCD result) or `new` (unique to ORU)
   - Result status badge: `Final`, `Corrected`, `Preliminary`, `Cancelled`, or `Incomplete`
   - Value, units, abnormal flag, reference range, date
3. **CCD panels** follow, grouped under panel headers (e.g., "Basic metabolic panel 2024")
4. Each CCD component shows:
   - `CCD` source badge
   - Test name
   - `superseded by ORU` tag (if a matching ORU result exists)
   - Superseded rows have strikethrough styling on the test name and value
5. A **legend** explains the badges and strikethrough convention

## UX Features

### Patient Dropdown Selector

A `<select>` element in the header bar lists all 10 patients with their name, gender, age, and DOB. Selecting a patient:
- Hides all `.patient` divs except the selected one (via `data-idx` matching)
- Scrolls to the top of the page
- Re-runs the date range auto-population for the new patient

### Date Range Filter

Located in the header bar next to the patient selector:
- **From** and **To** `<input type="date">` fields
- **Auto-populated** on page load and on patient change: scans all `[data-date]` attributes in the visible patient's DOM, sets From to the minimum date and To to the maximum date
- **Apply** button: hides all `[data-date]` rows outside the From–To range; also hides group header rows (`tr.grp`, `tr.oru-grp`, `tr.grouphdr`) when no child data rows are visible beneath them; updates status text ("Showing N of M items")
- **Clear** button: resets all rows to visible, clears the date inputs and status text

### Collapsible Sections

- **SMART on FHIR views**: Tab-based — clicking a tab shows only that section's pane
- **Fusion/Epic view**: Sidebar nav — clicking a Chartbook item shows the corresponding section wrapper
- **HealtheConnections view**: All sections visible in a scrolling two-column layout; category pills provide quick-scroll-to-section; tab groups within sections (Problems, Source CCDs)
- **IMAT/Bronx view**: Sidebar pane switching — clicking a nav item shows only that pane

### Result Status Badges (ORU Only)

ORU lab results carry a result status code from OBX-11 or FHIR status, rendered as color-coded pill badges:

| Status | Badge Color | CSS Class |
|--------|------------|-----------|
| Final | Green (`#ecfdf3` / `#067647`) | `.rs-final` |
| Corrected | Amber (`#fffaeb` / `#b45309`) | `.rs-corrected` |
| Preliminary | Amber (`#fffaeb` / `#b45309`) | `.rs-prelim` |
| Cancelled | Red (`#fef3f2` / `#b42318`) | `.rs-cancelled` |
| Incomplete | Grey (`#f2f4f7` / `#667085`) | `.rs-incomplete` |

### Missing Data Capture Form

A floating widget (injected by `bug_widget.py` via `inject()`) is present on every emulator page. It allows users to report missing or incorrect data they observe while reviewing a patient's record.

## Synthetic Data — 10 Patient Cohort

### Generation Pipeline

`generate_patients.py` creates the full synthetic dataset:

1. Reads `patient_profiles.json` for the 10 patient definitions
2. For each patient × QE × source combination:
   - **CCD**: Clones a Synthea base CCD, re-stamps identity (name, DOB, gender, address, MRN, EID, shared MPID)
   - **ORU**: Generates an HL7 v2.5.1 `ORU^R01` message with lab results driven by the patient's condition profile
   - **TRN**: Generates a minimal C-CDA R2.1 discharge summary with encounter (facility, type, admit/discharge dates) and the patient's problem list
   - **MPI JSON**: Generates a Patient Match API POST body for each QE|Source|MRN combination
3. Outputs to `sample_patients/{patient_id}/{qe_lower}/` with subdirectories `ccda/`, `oru-hl7/`, `trn/`, and `mpi/`

### Condition-Driven Abnormal Lab Values

Lab values are not random — they are driven by the patient's condition profile via `ABNORMAL_RULES`:

- Each SNOMED condition code maps to specific LOINC tests with expected abnormal ranges
- Example: Diabetes (44054006) → Glucose (`2339-0`) High 110–220 mg/dL, HbA1c (`4548-4`) High 6.5–9.5%
- Example: CKD Stage 4 (431857002) → Creatinine High 2.5–5.0, eGFR Low 15–29, BUN High 35–65, Potassium High 5.1–6.0
- Example: Anemia (271737000) → Hemoglobin Low 7.0–11.5, Hematocrit Low 22–35, Iron Low 20–55, Ferritin Low 5–11
- Tests not affected by any condition use their normal reference range
- A deterministic `random.Random(seed_key)` per patient-source ensures reproducible values

### Lab Panel Definitions

`patient_profiles.json` contains `condition_lab_map` (SNOMED → panel names) and `lab_panel_defs` (panel → test definitions with LOINC, name, unit, reference range, normal range, precision). Panels include:

`bmp`, `hba1c`, `lipid`, `troponin`, `bnp`, `cbc`, `gfr`, `microalbumin`, `abg`, `hepatic`, `inr`, `ana_panel`, `iron`, `thyroid`, `cea`, `reticulocyte`

### The 10 Patients

Each patient has a clinically coherent condition profile and is assigned to all 5 QEs, with 2–3 sources per QE:

| # | Patient | DOB | Sex | Key Conditions | MPID |
|---|---------|-----|-----|---------------|------|
| 1 | Marcus Evans | 1950-06-01 | M | DM2, HTN, Hyperlipidemia, CKD3, Osteoarthritis | MARCUS-GOLDEN-0001 |
| 2 | Gloria Washington | 1948-12-15 | F | CHF, A-fib, CAD, HTN | GLORIA-GOLDEN-0002 |
| 3 | Robert Chen | 1955-10-30 | M | COPD, Asthma, Pulmonary HTN, HTN | ROBERT-GOLDEN-0003 |
| 4 | Dolores Ramirez | 1962-04-14 | F | CKD4, DM2, HTN, Anemia, Hyperlipidemia | DOLORES-GOLDEN-0004 |
| 5 | James Thompson | 1958-07-22 | M | Stroke, Epilepsy, HTN, Hyperlipidemia | JAMES-GOLDEN-0005 |
| 6 | Sonia Petrova | 1970-11-08 | F | Crohn's, Cirrhosis, Portal HTN, Anemia | SONIA-GOLDEN-0006 |
| 7 | Angela Mitchell | 1975-03-25 | F | RA, Lupus, CKD2, HTN | ANGELA-GOLDEN-0007 |
| 8 | David Park | 1983-09-17 | M | DM1, Hypothyroidism, Obesity, Hyperlipidemia | DAVID-GOLDEN-0008 |
| 9 | William Harris | 1945-06-03 | M | Colon cancer, Anemia, DVT, HTN | WILLIAM-GOLDEN-0009 |
| 10 | Evelyn Rodriguez | 1940-02-18 | F | CHF, COPD, DM2, CKD3, A-fib, Osteoporosis | EVELYN-GOLDEN-0010 |

### QE Source Assignments

Each patient is assigned to all 5 QEs. Each QE assignment includes 2–3 source facilities:

| QE | Typical Sources |
|----|----------------|
| **HIXNY** | SPLPC Primary Care (SPLPCPRIME), Albany Medical Center (ALBMC), Ellis Hospital (ELLS) |
| **HEALTHeLINK** | Kingsbrook Jewish Medical Center (KINGSB), Erie County Medical Center (ECMC), Roswell Park (RPCI) |
| **Healthix** | Mount Sinai Hospital (MSSM), NewYork-Presbyterian Hospital (NYP), Bellevue Hospital Center (BELLEVUE) |
| **HealtheConnections** | UHS Wilson Medical Center (UHS), St. Joseph Hospital Health Center (SJHHC), SUNY Upstate (UPSTATE) |
| **Bronx RHIO** | Bronx-Lebanon Hospital (BXLEB), St. Barnabas Hospital (SBH), Montefiore Medical Center (MMC) |

Each source has: MRN, Enterprise ID (EID), base CCD (Synthea template), facility name, TRN admit date, encounter type (Inpatient / Emergency / Observation).

## Architecture

### Static HTML Generation Pipeline

```
patient_profiles.json
        │
        ▼
generate_patients.py ──► sample_patients/
        │                   {patient_id}/
        │                     {qe_lower}/
        │                       ccda/     ← C-CDA XML (re-stamped Synthea)
        │                       oru-hl7/  ← HL7 v2.5.1 ORU^R01 messages
        │                       trn/      ← C-CDA discharge summaries
        │                     mpi/        ← Patient Match JSON + CSV
        │
        ▼
build_home.py (orchestrator)
        │
        ├── _merge_qe_data(qe)  ← merges all patients' data for one QE into a temp dir
        ├── _set_env()           ← sets CHART_CCD_DIR, CHART_ORU_HL7, CHART_TRN_DIR,
        │                          CHART_OUT, CHART_QE via environment variables
        │
        ├── import build_smart   ──► HixnyEmulator.html         (SMART on FHIR)
        ├── import build_chart   ──► HEALTHeLINKEmulator.html   (Fusion/Epic)
        ├── reload(build_smart)  ──► HealthixEmulator.html      (SMART on FHIR)
        ├── import build_healtheconn ──► HealtheConnectionsEmulator.html (HEC)
        ├── import build_bronx   ──► BronxEmulator.html         (IMAT)
        │
        └── writes index.html   ← landing page with QE cards + volume reports
```

### Environment-Based Configuration

Each builder reads its data paths and QE identity from environment variables, set by `build_home.py` before each import:

| Variable | Purpose |
|----------|---------|
| `CHART_CCD_DIR` | Directory containing CCD XML files for this QE |
| `CHART_ORU_HL7` | Directory containing HL7 ORU `.hl7` files for this QE |
| `CHART_TRN_DIR` | Directory containing TRN discharge summary XMLs |
| `CHART_OUT` | Output HTML filename |
| `CHART_QE` | QE identifier string (used in page title, body data attribute) |
| `CHART_TITLE` | Page title (optional, used by SMART renderer) |

### Builder Module Structure

Each `build_*.py` module follows the same pattern:

1. Import `ccda_parse` functions (parse_ccd, load_oru, load_oru_hl7, merge_by_person)
2. Read env vars for data paths
3. Parse all CCDs + TRNs → list of patient dicts
4. Load ORU (FHIR NDJSON if present, then HL7 v2 from `CHART_ORU_HL7`)
5. Merge by person (dedup + reconcile)
6. Render each patient as an HTML block
7. Assemble full HTML document with CSS, header, patient blocks, JavaScript
8. Inject bug widget via `bug_widget.inject()`
9. Write to `CHART_OUT`

### Generated Output

Each emulator HTML file is a self-contained static page (~2.2–2.4 MB) with:

- Inline CSS (no external stylesheets)
- Inline JavaScript (patient switching, tab navigation, date filter, section navigation)
- All 10 patients' rendered HTML embedded in the page
- Bug widget for data quality reporting

## Current State

This is a **working prototype** using synthetic data. Key characteristics:

- All patient data is **100% synthetic**, generated from Synthea CCDs with re-stamped identities
- Lab values are clinically coherent (condition-driven abnormal ranges) but not from real patients
- The 5 QE views are styled to approximate each QE's real portal UX but are not pixel-perfect replicas
- Search, sort, and filter controls in the Fusion view are decorative (disabled)
- Pagination in the IMAT/Bronx view is static
- The HealtheConnections sidebar navigation icons are emoji-based (not the actual HEC icon set)
- TRN documents are minimal (encounter + problems only; no full narrative or other sections)

### Production Path

A production implementation would:

- Replace synthetic CCDs with real patient data from the PDR S3 buckets (`s3://pdr-*/`)
- Replace generated ORU messages with actual HL7 v2 lab feeds from the SHIN-NY infrastructure
- Replace generated TRNs with real discharge summaries from hospital sources
- Integrate with the actual MPI (Verato) for patient matching instead of the synthetic MPID scheme
- Apply HIPAA-compliant access controls (the prototype has no authentication)
