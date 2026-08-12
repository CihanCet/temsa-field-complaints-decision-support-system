SELECT 'vehicle_models' AS table_name, COUNT(*) AS row_count
FROM vehicle_models

UNION ALL

SELECT 'complaint_categories', COUNT(*)
FROM complaint_categories

UNION ALL

SELECT 'failure_modes', COUNT(*)
FROM failure_modes

UNION ALL

SELECT 'complaints', COUNT(*)
FROM complaints

UNION ALL

SELECT 'root_causes', COUNT(*)
FROM root_causes

UNION ALL

SELECT 'solutions', COUNT(*)
FROM solutions

UNION ALL

SELECT 'complaint_root_causes', COUNT(*)
FROM complaint_root_causes

UNION ALL

SELECT 'root_cause_solutions', COUNT(*)
FROM root_cause_solutions;

SELECT COUNT(*) AS missing_failure_mode_count
FROM complaints
WHERE failure_mode_id IS NULL;

SELECT COUNT(*) AS category_failure_mode_mismatch
FROM complaints AS c
JOIN failure_modes AS fm
    ON c.failure_mode_id = fm.failure_mode_id
WHERE c.category_id <> fm.category_id;

SELECT
    c.complaint_id,
    vm.model_name,
    cc.category_name,
    fm.failure_mode_name,
    c.complaint_description,
    fm.safety_impact_score,
    fm.customer_impact_score,
    c.severity_level,
    c.status
FROM complaints AS c
JOIN vehicle_models AS vm
    ON c.model_id = vm.model_id
JOIN complaint_categories AS cc
    ON c.category_id = cc.category_id
JOIN failure_modes AS fm
    ON c.failure_mode_id = fm.failure_mode_id
ORDER BY c.complaint_id
LIMIT 20;

SELECT
    cc.category_name,
    fm.failure_mode_name,
    COUNT(*) AS complaint_count
FROM complaints AS c
JOIN complaint_categories AS cc
    ON c.category_id = cc.category_id
JOIN failure_modes AS fm
    ON c.failure_mode_id = fm.failure_mode_id
GROUP BY
    cc.category_name,
    fm.failure_mode_name
ORDER BY
    cc.category_name,
    complaint_count DESC;