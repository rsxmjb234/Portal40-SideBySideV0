# IN-3783: QE-Specific Patient Views — Requirements

## User Stories

**As a** data engineer responsible for data quality at a QE,
**I need** the ability to compare the data that is in PDR to the data that is in my local repository,
**so that** I can identify discrepancies, confirm completeness, and validate that data submitted by my QE is accurately represented in the statewide Patient Data Repository.

**As a** QE data quality reviewer,
**I need** a PDR interface that has a similar — albeit not identical — look and feel and business rules to my own QE's clinical portal,
**so that** the comparison is intuitive and I can quickly spot differences without learning an entirely new interface.

**As a** platform team building the validation tool,
**I need** a consistent data processing backend with different frontends per QE,
**so that** we can support all 5 QEs with one shared pipeline while each QE sees a familiar presentation of the data.

## Definition of Done

The Bronx RHIO data quality team signs off that the view for every QE meets their functional requirements. This includes confirmation that:

- Each QE view presents parsed data accurately and completely
- The look and feel of each view is sufficiently familiar to the corresponding QE's data quality reviewers
- The side-by-side comparison workflow supports their data validation process
- Any discrepancies identified during review are resolved or documented as known limitations

## Architecture Principle

The UX layer (QE-specific frontends) must be separate and distinct from the backend data processing engine. The backend is its own engine — responsible for ingesting, parsing, reconciling, and normalizing clinical data from multiple formats into a single unified patient record. The frontends consume that normalized output and render it according to QE-specific visual styles and navigation patterns.

This separation ensures that:

- Changes to data processing logic do not require changes to any QE frontend
- New QE views can be added without modifying the backend
- The backend can be tested and validated independently of any presentation layer

## Data Processing Engine — Backend Requirements

The backend engine must accept clinical data in the following formats and produce a unified patient record:

### Supported Input Formats

| Format | Standard | Content |
|--------|----------|---------|
| CCD | C-CDA R2.1 (XML) | Continuity of Care Documents — full patient summary including demographics, problems, medications, labs, vitals, immunizations, procedures, encounters, allergies |
| ORU | HL7 v2.x (pipe-delimited) | Lab result messages — individual test results with values, units, reference ranges, abnormal flags, result status |
| TRN | C-CDA R2.1 (XML) | Discharge summaries — encounter details with facility, admit/discharge dates, encounter type, problem list at discharge |

### Unified Patient Record

The engine must parse all input documents and produce a single normalized patient record containing:

- **Demographics**: Name, date of birth, age, gender, address, race, ethnicity, preferred language
- **Identifiers**: MRN + assigning authority per source, Enterprise ID, shared MPI ID — the full set of identities across all sources for patient matching
- **Problems / Diagnoses**: Condition name, onset date, resolved date, status (Active / Resolved)
- **Medications**: Drug name, start/stop dates, status, dosage, route, frequency, prescriber, RxNorm code
- **Lab Results**: Test name, LOINC code, value, units, abnormal flag (Normal / Low / High / Critical), reference range, collection date, source format (CCD or ORU), result status (Final / Corrected / Preliminary / Cancelled / Incomplete)
- **Vital Signs**: Test name, value, units, date
- **Immunizations**: Vaccine name, date administered
- **Procedures**: Procedure name, date
- **Encounters**: Encounter type, start/end dates, facility name, attending physician, PCP, discharge disposition, reason for visit
- **Allergies**: Allergen / substance name

### Reconciliation Rules

When the same patient has data from both CCD and ORU sources:

- Lab results must be reconciled by matching on LOINC code + collection date
- When a CCD lab result and an ORU lab result match, the ORU result is considered the preferred/authoritative source
- The CCD result is retained but marked as superseded
- ORU results with no CCD match are marked as new
- Identifiers from all sources are merged into a unified MRN array for the patient

### Person-Level Merge

When multiple documents exist for the same person (across sources and document types):

- Documents are grouped by shared MPI ID (or name + DOB fallback)
- All clinical sections are unioned and deduplicated
- Reconciliation is re-run after merge

## QE-Specific Frontends — Presentation Requirements

### One View Per QE

The system must provide one distinct patient view per QE, each styled to approximate the look and feel of that QE's actual clinical portal:

| QE | Portal Style | Region |
|----|-------------|--------|
| **Hixny** | SMART on FHIR — card dashboard with tabbed navigation | Capital Region |
| **HEALTHeLINK** | Fusion / Epic — sidebar Chartbook navigation with section-at-a-time display | Western New York |
| **Healthix** | SMART on FHIR — card dashboard with tabbed navigation | NYC & Long Island |
| **HealtheConnections** | Dark sidebar, teal brand accents, category pills, two-column clinical layout | Central NY & North Country |
| **Bronx RHIO** | IMAT Solutions — left-nav sidebar, zebra-striped tables, toolbar with pager bar | The Bronx |

A reviewer should be able to open any two QE views side-by-side and compare how the same patient's data appears in each.

### Common Functional Requirements (All Views)

All QE views must support:

1. **Patient selector** — dropdown to switch between patients in the review cohort
2. **Date range filter** — From / To date inputs that auto-populate to the selected patient's data range (earliest to latest date); a Filter button to restrict visible data to the selected range; a Clear button to reset
3. **Clinical sections** — all sections from the unified patient record (Problems, Medications, Labs, Vitals, Immunizations, Procedures, Encounters, Allergies, Demographics) must be presented, using QE-appropriate naming and layout
4. **Lab source badges** — each lab result must display whether it came from a CCD or an ORU feed
5. **Lab result status** — ORU lab results must display their result status (Final, Corrected, Preliminary, Cancelled, Incomplete) as a visual badge. CCD-sourced labs do not carry result status.
6. **Superseded indicator** — CCD lab results that have been superseded by a matching ORU result must be visually distinguished (e.g., strikethrough) so the reviewer knows which is authoritative
7. **MRN array** — the full set of identities (QE, source, MRN) for the patient must be viewable, demonstrating patient matching across facilities
8. **Detail drill-in** — additional detail for data elements (e.g., medication sig, LOINC code, prescriber, encounter disposition) must be accessible without leaving the view
9. **Missing data capture** — a mechanism for the reviewer to flag data that appears in their QE but is missing or incorrect in PDR

### QE-Specific Presentation Differences

Each QE view should reflect the navigation pattern and visual style of that QE's portal:

- **SMART on FHIR views** (Hixny, Healthix): Summary dashboard with cards for each clinical category, tabbed navigation to full detail views, FHIR resource type tags, patient banner with demographic chips
- **Fusion / Epic view** (HEALTHeLINK): Sidebar Chartbook navigation, clinical chart flags bar with count badges, section-at-a-time display with collapsible cards
- **HealtheConnections view**: Collapsible sidebar with icons, category pill navigation, two-column clinical layout, tab groups within sections (e.g., Problem List vs. Encounter Diagnosis)
- **IMAT view** (Bronx RHIO): Left-nav sidebar matching IMAT structure, dark patient banner, toolbar with action buttons, zebra-striped tables, pagination bar

## Review Cohort

The system must support a cohort of patients that can be reviewed across all QE views. Each patient in the cohort must have:

- A clinically coherent condition profile
- Data present at all participating QEs
- Multiple source facilities per QE (to exercise patient matching)
- Lab values that reflect the patient's conditions (e.g., elevated glucose for diabetic patients, low hemoglobin for anemic patients)

For the prototype, the cohort consists of 10 synthetic patients with condition-driven lab values. In production, the cohort would be drawn from real PDR data.

## Prototype Status

The current prototype demonstrates all requirements above using synthetic data. It is live at https://main.d3pz3oj6iuj9t4.amplifyapp.com.

Production implementation would replace synthetic data with real patient data from PDR, integrate with the Verato MPI for patient matching, and require HIPAA-compliant access controls.
