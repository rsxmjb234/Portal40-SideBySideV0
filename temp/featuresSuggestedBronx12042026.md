# Features Suggested — Bronx RHIO Meeting, Dec 4, 2026

## 1. Date Format: MM/DD/YY HH:MM
**Status:** Open  
**Jira:** [IN-3779](https://nyec.atlassian.net/browse/IN-3779)  
**Description:** All dates in QE emulator patient views should use `MM/DD/YY HH:MM` format, both in summary cards and detail/drill-in tables. Dates without time show `MM/DD/YY` only. Does not apply to volume reports.

---

## 2. "Other Discrepancy" — 3rd Category for Data Issues
**Status:** Open  
**Jira:** [IN-3780](https://nyec.atlassian.net/browse/IN-3780)  
**Description:** Add a third discrepancy direction: "Other Discrepancy" for cases where data exists in both PDR and QE but doesn't match (wrong values, formatting, data quality). Same fields as the other two directions.

---

## 3. Lab Result Status in Summary and Detail
**Status:** Open  
**Jira:** [IN-3781](https://nyec.atlassian.net/browse/IN-3781)  
**Description:** Display HL7 v2 result status on lab results (Final, Corrected, Preliminary, Cancelled, Incomplete). Primary source is ORU feeds (OBX-11). C-CDA also has statusCode on Result Observation but is almost always "completed" (Final) since CCDs are generated after results finalize. Show as badge in summary, column in detail. Non-Final results highlighted in amber/orange.

**Research finding:** C-CDA *does* have result status (required `statusCode` field on Result Observation, bound to Result Status value set). However, in practice CCDs almost always contain "completed" results. Preliminary and Corrected are primarily seen in real-time ORU feeds. The portal should parse status from both sources.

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
