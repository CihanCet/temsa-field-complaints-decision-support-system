-- ==================================================
-- FAZ 1 VERİ DOĞRULAMA KONTROLLERİ
-- Tüm error_count değerlerinin 0 olması beklenir.
-- ==================================================

SELECT
	'01 - Eksik failure_mode_id' AS control_name,
	COUNT(*) AS error_count
FROM complaints
WHERE failure_mode_id IS NULL

UNION ALL

SELECT
	'02 - Kategori ve arıza türü uyumsuzluğu',
	COUNT(*)
FROM complaints AS c
JOIN failure_modes as fm
	ON fm.failure_mode_id = c.failure_mode_id
	
WHERE c.category_id <> fm.category_id

UNION ALL

SELECT
	'03 - Geçersiz safety impact score',
	COUNT(*)
FROM failure_modes
WHERE safety_impact_score NOT BETWEEN 1 AND 5

UNION ALL

SELECT
	'04 - Geçersiz customer_impact_score',
	COUNT(*)
FROM failure_modes
WHERE customer_impact_score NOT BETWEEN 1 AND 5

UNION ALL

SELECT
	'05 - Pasif arıza türüne bağlı şikayet',
	COUNT(*)
FROM complaints AS c
JOIN failure_modes AS fm
	ON fm.failure_mode_id = c.failure_mode_id
WHERE fm.is_active <> 1

UNION ALL

SELECT
	'06 - Kök nedeni olmayan şikayet',
	COUNT(*)
FROM complaints AS c

WHERE NOT EXISTS (
	SELECT 1
	FROM complaint_root_causes AS crc
	WHERE crc.complaint_id = c.complaint_id
)

UNION ALL


SELECT
    '07 - Çözüm adayı olmayan şikâyet',

    COUNT(*)

FROM complaints AS c

WHERE NOT EXISTS (

    SELECT 1

    FROM complaint_root_causes AS crc

    JOIN root_cause_solutions AS rcs
        ON rcs.root_cause_id = crc.root_cause_id

    WHERE crc.complaint_id = c.complaint_id
)

UNION ALL


SELECT
    '08 - Çözüldü ama resolution_date boş',

    COUNT(*)

FROM complaints

WHERE
    status = 'Çözüldü'
    AND resolution_date IS NULL
	
UNION ALL


SELECT
    '09 - Açık ama resolution_date dolu',

    COUNT(*)

FROM complaints

WHERE
    status <> 'Çözüldü'
    AND resolution_date IS NOT NULL
	
UNION ALL


SELECT
    '10 - Resolution date şikâyet tarihinden önce',

    COUNT(*)

FROM complaints

WHERE
    resolution_date IS NOT NULL
    AND date(resolution_date) < date(complaint_date)

UNION ALL


SELECT
    '11 - Last update şikâyet tarihinden önce',

    COUNT(*)

FROM complaints

WHERE
    date(last_update_date) < date(complaint_date)
	
UNION ALL


SELECT
    '12 - Geçersiz confidence score',

    COUNT(*)

FROM complaint_root_causes

WHERE
    confidence_score IS NULL
    OR confidence_score < 0
    OR confidence_score > 1

UNION ALL


SELECT
    '13 - Geçersiz effectiveness score',

    COUNT(*)

FROM root_cause_solutions

WHERE
    effectiveness_score IS NULL
    OR effectiveness_score < 0
    OR effectiveness_score > 1
	
UNION ALL


SELECT
    '14 - Boş arıza türü adı',

    COUNT(*)

FROM failure_modes

WHERE
    failure_mode_name IS NULL
    OR TRIM(failure_mode_name) = ''

UNION ALL


SELECT
    '15 - Boş şikâyet açıklaması',

    COUNT(*)

FROM complaints

WHERE
    complaint_description IS NULL
    OR TRIM(complaint_description) = ''
	
UNION ALL 

SELECT
	'16 - Referans tarihi eksik',
	
	CASE
		WHEN EXISTS (
			SELECT 1
			FROM system_parameters
			WHERE parameter_name = 'reference_date'
		) THEN 0
		ELSE 1
	END
	
UNION ALL

SELECT
	'17 - Referans tarihi geçersiz',
	COUNT(*)
FROM system_parameters
WHERE
	parameter_name = 'reference_date'
	AND date(parameter_value) IS NULL;
	
	
-- ==================================================
-- HER ŞİKÂYET İÇİN EN İYİ ÇÖZÜM ÜRETİLEBİLİYOR MU?
-- Beklenen sonuç: 120
-- ==================================================

WITH ranked_recommendations AS (

    SELECT
        c.complaint_id,

        ROW_NUMBER() OVER (

            PARTITION BY c.complaint_id

            ORDER BY
                crc.confidence_score
                    * rcs.effectiveness_score DESC,

                rcs.effectiveness_score DESC,

                crc.confidence_score DESC,

                s.solution_name ASC

        ) AS recommendation_rank

    FROM complaints AS c

    JOIN complaint_root_causes AS crc
        ON crc.complaint_id = c.complaint_id

    JOIN root_cause_solutions AS rcs
        ON rcs.root_cause_id = crc.root_cause_id

    JOIN solutions AS s
        ON s.solution_id = rcs.solution_id
)

SELECT
    COUNT(*) AS top_recommendation_count

FROM ranked_recommendations

WHERE recommendation_rank = 1;