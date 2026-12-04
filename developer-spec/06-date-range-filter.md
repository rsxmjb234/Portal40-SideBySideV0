# 06 — Date Range Filter for Patient Views

## Purpose

Allow a reviewer to set a date range (From / To) when viewing a patient's clinical record. All clinical data sections filter to only show items dated within that window. This supports the core use case: "Show me everything for this person between Date X and Date Y."

## Why This Matters

When comparing what's in PDR to what a QE has, reviewers need to look at a specific time window — not the patient's entire history. A hospital encounter from 3 years ago isn't relevant when validating last month's data flow. The date range filter narrows the view to the period under review.

## Prototype Reference

The prototype emulator pages (HixnyEmulator.html, etc.) already have a working date range filter. The production build should replicate this behavior with real PDR data.

## Behavior

1. **Date range inputs** appear in the patient view header, next to the patient selector.
   - **From**: start date (inclusive)
   - **To**: end date (inclusive)
   - Default: empty (show all data, no filter)

2. **Sections filtered by date:**
   - Labs (result date / collection date)
   - Encounters (encounter date / admission date)
   - Vitals (measurement date)
   - Immunizations (administration date)
   - Procedures (procedure date)
   - TRN / Discharge Summaries (discharge date)

3. **Sections NOT filtered** (always shown):
   - Conditions / Problem List (ongoing, no single date)
   - Allergies (ongoing)
   - Patient demographics / MRN array

4. **Filtering is client-side.** The full record is loaded; the filter shows/hides items based on their dates. No additional API calls needed.

5. **Count indicator:** When a filter is active, each section header shows "Showing X of Y" so the reviewer knows data is hidden.

6. **Clear button:** Removes the date filter and shows all data.

7. **URL persistence:** The date range should be reflected in the URL (query params or hash) so a filtered view can be shared with a colleague.

## Data Requirements

Each clinical item must have a parseable date. The data model ([04-pdr-data-model.md](04-pdr-data-model.md)) already includes dates on labs, encounters, vitals, immunizations, and procedures. The viewer must:
- Parse dates from the data (ISO 8601 or the format PDR returns)
- Handle missing dates gracefully (items with no date are always shown when a filter is active, with a "No date" indicator)

## Edge Cases

- **Date range with no results:** Show an empty section with "No items in this date range" rather than hiding the section entirely.
- **Partial overlap:** A hospital encounter spanning multiple days (admit → discharge) should show if any part of the stay falls within the range.
- **Multiple date fields:** Some items have both a "document date" and a "clinical date." Filter on the clinical date (the date the event happened), not the document submission date.

## Acceptance Criteria

- [ ] From/To date inputs are visible in the patient view header.
- [ ] Setting a date range filters labs, encounters, vitals, immunizations, and procedures.
- [ ] Conditions and allergies are not filtered.
- [ ] "Showing X of Y" count appears on filtered sections.
- [ ] Clear button removes the filter.
- [ ] Empty filter (no dates) shows all data.
- [ ] Items with no date are shown with a "No date" indicator when filter is active.
- [ ] Works in all QE views (each QE's layout handles the filter).

## Related

- [02-data-processing.md](02-data-processing.md) — merge and de-duplication rules
- [04-pdr-data-model.md](04-pdr-data-model.md) — person data model with date fields
- [05-ui-design.md](05-ui-design.md) — QE view layouts
- Prototype: `HixnyEmulator.html` with working date filter
