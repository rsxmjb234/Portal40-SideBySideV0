"""
enrich_lookup_with_equivalences.py

Reads the hospital AA lookup (lookup_aa_by_data_type.csv) and the MPI-derived
source equivalence file (SourcesThatAreTheSameSourceEitherAtASingleOrAcrossQEs.csv).

For every (qe, assigning_authority) in the lookup, finds equivalent sources
from the equivalence file and adds them as additional rows — same hospital,
facility ID, and data type — so the report builder can look for data under
both the primary and secondary AAs.

Usage:
    python enrich_lookup_with_equivalences.py          # preview only
    python enrich_lookup_with_equivalences.py --apply   # write enriched CSV
"""
import csv, os, sys, shutil
from collections import defaultdict

LOOKUP = 'lookups/lookup_aa_by_data_type.csv'
EQUIV  = 'lookups/SourcesThatAreTheSameSourceEitherAtASingleOrAcrossQEs.csv'

# Map equivalence QE names -> lookup QE names
EQUIV_TO_LOOKUP_QE = {
    'HEALTHIX': 'Healthix',
    'HIXNY': 'Hixny',
    'BRONX': 'Bronx RHIO',
    'HEALTHELINK': 'HEALTHeLINK',
    'TXD': 'HEALTHeLINK',
    'HECDCS': 'HealtheConnections',
}
# Reverse: lookup QE name -> equivalence QE names (can be multiple)
LOOKUP_TO_EQUIV_QE = defaultdict(set)
for eq, lk in EQUIV_TO_LOOKUP_QE.items():
    LOOKUP_TO_EQUIV_QE[lk].add(eq)


def build_equiv_index(path):
    """Build equivalence graph: (equiv_qe, source) -> set of (equiv_qe, source).

    Bidirectional — if A↔B, both A→B and B→A are stored.
    """
    graph = defaultdict(set)
    with open(path, encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            a = (r['QE_NAME_A'].strip(), r['SOURCE_A'].strip())
            b = (r['QE_NAME_B'].strip(), r['SOURCE_B'].strip())
            graph[a].add(b)
            graph[b].add(a)
    return graph


def main():
    apply = '--apply' in sys.argv

    # 1. Build equivalence graph
    graph = build_equiv_index(EQUIV)
    print(f'Equivalence graph: {len(graph)} source nodes')

    # 2. Read current lookup
    with open(LOOKUP, encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        lookup_rows = list(reader)
    print(f'Current lookup: {len(lookup_rows)} rows')

    # 3. Collect all unique (lookup_qe, aa) pairs
    lookup_pairs = set()
    for r in lookup_rows:
        qe = r['qe'].strip()
        aa = r['assigning_authority'].strip()
        if qe and aa:
            lookup_pairs.add((qe, aa))
    print(f'Unique (qe, aa) pairs in lookup: {len(lookup_pairs)}')

    # 4. For each lookup pair, find equivalent AAs
    #    Map lookup (qe, aa) -> set of equivalent (lookup_qe, equiv_aa)
    equiv_map = {}  # (lookup_qe, aa) -> set of (lookup_qe, equiv_aa)
    for (lk_qe, aa) in lookup_pairs:
        equiv_qe_names = LOOKUP_TO_EQUIV_QE.get(lk_qe, set())
        equivalents = set()
        for eq_qe in equiv_qe_names:
            key = (eq_qe, aa)
            if key in graph:
                for (eq_qe_b, source_b) in graph[key]:
                    # Map back to lookup QE name
                    target_lk_qe = EQUIV_TO_LOOKUP_QE.get(eq_qe_b)
                    if target_lk_qe and target_lk_qe == lk_qe:
                        # Same QE, different AA — this is an equivalence we want
                        if source_b != aa:  # don't add self
                            equivalents.add(source_b)
        if equivalents:
            equiv_map[(lk_qe, aa)] = equivalents

    # Report
    total_new_aas = sum(len(v) for v in equiv_map.values())
    print(f'\nFound equivalences for {len(equiv_map)} lookup (qe, aa) pairs')
    print(f'Total new AA aliases to add: {total_new_aas}')
    print()
    for (qe, aa), aliases in sorted(equiv_map.items()):
        print(f'  {qe} | {aa} -> +{len(aliases)}: {", ".join(sorted(aliases))}')

    # 5. Generate new rows
    # Build ownership map: which AAs are primary to which facilities
    aa_owned_by = {}
    for r in lookup_rows:
        key = (r['qe'].strip(), r['assigning_authority'].strip())
        if key not in aa_owned_by:
            aa_owned_by[key] = set()
        aa_owned_by[key].add(r['nys_facility_id'].strip())

    new_rows = []
    existing_keys = set()
    for r in lookup_rows:
        key = (r['qe'].strip(), r['nys_facility_id'].strip(),
               r['data_type'].strip().upper(), r['assigning_authority'].strip())
        existing_keys.add(key)

    skipped_sibling = 0
    for r in lookup_rows:
        qe = r['qe'].strip()
        aa = r['assigning_authority'].strip()
        fid = r['nys_facility_id'].strip()
        if (qe, aa) in equiv_map:
            for alias_aa in equiv_map[(qe, aa)]:
                # Skip if alias is primary to a different facility (sibling, not alias)
                alias_owners = aa_owned_by.get((qe, alias_aa), set())
                if alias_owners and fid not in alias_owners:
                    skipped_sibling += 1
                    continue
                new_key = (qe, fid, r['data_type'].strip().upper(), alias_aa)
                if new_key not in existing_keys:
                    new_row = dict(r)
                    new_row['assigning_authority'] = alias_aa
                    new_rows.append(new_row)
                    existing_keys.add(new_key)

    print(f'\nNew rows to add: {len(new_rows)}')

    if not apply:
        print('\nDry run — use --apply to write the enriched CSV')
        return

    # 6. Back up and write
    backup = LOOKUP + '.bak'
    shutil.copy2(LOOKUP, backup)
    print(f'Backed up to {backup}')

    all_rows = lookup_rows + new_rows
    with open(LOOKUP, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f'Wrote enriched lookup: {len(all_rows)} rows ({len(lookup_rows)} original + {len(new_rows)} new)')


if __name__ == '__main__':
    main()
