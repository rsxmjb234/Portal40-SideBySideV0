# Features Suggested — Bronx RHIO Meeting, Dec 4, 2026

## 1. Date Format: MM/DD/YY HH:MM
**Status:** Open — needs clarifying questions answered  
**Jira:** TBD  
**Description:** All dates displayed in the portal should use `MM/DD/YY HH:MM` format, both in summary views and detail/drill-in views. Applies to patient clinical data (labs, encounters, vitals, etc.).

**Clarifying questions for Michael:**
- Applies to emulator patient views only, or also volume reports?
- 2-digit year (26) or 4-digit (2026)?

---

## 2. "Other Discrepancy" — 3rd Category for Data Issues
**Status:** Open — needs clarifying questions answered  
**Jira:** TBD  
**Description:** Add a third discrepancy type to the missing data capture feature. Currently there are two:
- "In PDR, not at QE"
- "In QE, not in PDR"

New third option: **"Other Discrepancy"** — for cases where data exists in both but doesn't match (wrong values, formatting issues, data quality problems).

**Clarifying questions for Michael:**
- Same fields as the other two (data type, item, date, notes)?
- Plus a free-text description of what's different?
- Any specific categories of "other" to pre-populate (e.g., "Values don't match", "Wrong patient", "Missing fields")?

---

## 3. Lab Result Status in Summary and Detail
**Status:** Open — needs clarifying questions answered  
**Jira:** TBD  
**Description:** Add HL7 v2 result status to lab displays. Standard statuses:
- **F** = Final
- **C** = Corrected / Updated
- **P** = Preliminary
- **X** = Cancelled
- **I** = Incomplete

Show in both:
- **Summary view:** as a badge/tag next to the lab value (e.g., "Glucose 126 mg/dL `Final`")
- **Detail/drill-in view:** as a column in the lab results table

**Clarifying questions for Michael:**
- Is the status available in the C-CDA or only in HL7 ORU feeds?
- Show all statuses, or only flag non-Final (Preliminary, Corrected)?

---

## 4. Timestamp on Date/Time Fields
**Status:** Duplicate of #1  
**Description:** Same as item 1 — add time (HH:MM) to date fields throughout the portal.

---

## 5. Ancillary Data: Result Status
**Status:** Open — merged with #3  
**Description:** Same as item 3. "Ancillary" refers to lab results. Standard HL7 v2 result statuses (Final, Updated/Corrected, Preliminary) should be displayed in both summary and detail views.

---

## 6. Sample JSON Error Messages
**Status:** Complete — examples below  
**Jira:** N/A (documentation only)  
**Description:** Sample JSON for the two discrepancy types, for Bronx to understand the data model.

### "In PDR, not at QE" (PDR has data the QE doesn't)
```json
{
  "direction": "PDR_HAS_QE_DOES_NOT",
  "patient": {
    "first_name": "Marcus",
    "last_name": "Evans",
    "dob": "1950-06-01",
    "mpiid": "MARCUS-GOLDEN-0001"
  },
  "qe": "BRONX",
  "source": "BXLEB",
  "mrn": "515366",
  "mrn_array": [
    "BRONX|BXLEB|515366",
    "BRONX|SBH|284731",
    "BRONX|MMC|362948"
  ],
  "data_id": "CCD-BXLEB-2026-11-15-001",
  "data_type": "CCD",
  "document_date": "2026-11-15",
  "facility": "Bronx-Lebanon Hospital",
  "severity": "High",
  "notes": "CCD dated 11/15 found in PDR under BXLEB but QE confirms no record of this encounter for the patient.",
  "reviewer": "Mike",
  "report_date": "2026-12-04T14:30:00Z"
}
```

### "In QE, not in PDR" (QE has data PDR doesn't)
```json
{
  "direction": "QE_HAS_PDR_DOES_NOT",
  "patient": {
    "first_name": "Marcus",
    "last_name": "Evans",
    "dob": "1950-06-01",
    "mpiid": "MARCUS-GOLDEN-0001"
  },
  "qe": "BRONX",
  "source": "BXLEB",
  "mrn": "515366",
  "mrn_array": [
    "BRONX|BXLEB|515366",
    "BRONX|SBH|284731",
    "BRONX|MMC|362948"
  ],
  "item_type": "Lab",
  "item": "Hemoglobin A1c",
  "item_date": "2026-11-10",
  "item_result": "7.2%",
  "facility": "Bronx-Lebanon Hospital",
  "severity": "Medium",
  "notes": "QE shows HbA1c result from 11/10 visit. Not found in any PDR document for this patient under BXLEB.",
  "reviewer": "Mike",
  "report_date": "2026-12-04T14:30:00Z"
}
```

---

## 7. Collapse on Hospital Volume
**Status:** ✅ Complete — implemented in prototype  
**Jira:** [IN-3777](https://nyec.atlassian.net/browse/IN-3777)  
**Where in portal:** https://main.d3pz3oj6iuj9t4.amplifyapp.com/#report=hospital-volume  
**Description:** Hospital groups (shared AA systems) have a clickable chevron to expand/collapse the list of individual hospitals. A "Collapse All / Expand All" button toggles all groups at once.

---

## 8. Export of the Volume View
**Status:** ✅ Complete — implemented in prototype  
**Jira:** [IN-3778](https://nyec.atlassian.net/browse/IN-3778)  
**Where in portal:** https://main.d3pz3oj6iuj9t4.amplifyapp.com/#report=hospital-volume  
**Description:** "Export CSV" button downloads the Hospital Volume data for the selected QE. Columns: QE, Hospital, Facility_ID, Primary_AA, CCD, TRN, LAB, ADT, Total, CCD_AA, TRN_AA, LAB_AA, ADT_AA, Chain.

---

## Previously Completed (referenced in meeting)

### Date Range Filter for Patient Views
**Status:** ✅ Complete — implemented in prototype  
**Jira:** [IN-3776](https://nyec.atlassian.net/browse/IN-3776)  
**Where in portal:** All emulator pages (HixnyEmulator.html, etc.)  
**Description:** From/To date inputs filter all clinical data to a specific time window.
