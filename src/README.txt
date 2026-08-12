TEMSA Final Source Patch

Replace/add these files under src/:
- database_setup.py
- 1_insert_sample_data.py
- 2_insert_8d_sample_data.py
- 3_insert_8d_steps.py
- powerbi_8d_export.py
- 13_final_database_validation.py (new)

Changes:
1) database_setup.py aligned with TRIZ V2.3 schema.
2) powerbi_8d_export.py aligned with V2.3 and exports powerbi_triz_case_portfolio.csv.
3) scripts 1/2/3 safely clear downstream 8D/TRIZ data before upstream rebuilds.
4) final validation script checks core DB, status/8D lifecycle, D4, TRIZ V2.2/V2.3, D5-D8 chain, dates and foreign keys.
