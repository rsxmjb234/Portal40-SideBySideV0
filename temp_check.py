from athena_hello_world import athena_query

# Check what AAs are mapped to facilities 513 and 551
sql = """SELECT nys_facility_id, hospital_name, data_type, assigning_authority 
FROM pdr_inventory.lookup_aa_by_data_type 
WHERE nys_facility_id IN ('513', '551')
ORDER BY nys_facility_id, data_type, assigning_authority"""

rows, _ = athena_query(sql)
for r in rows:
    print(f"  fid={r['nys_facility_id']}  {r['data_type']:>4}  {r['assigning_authority']:<15}  {r['hospital_name']}")
