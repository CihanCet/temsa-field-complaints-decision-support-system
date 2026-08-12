
-- 1. Toplam sikayet sayisi

SELECT 
	COUNT(*) AS total_complaints 
FROM complaints;


-- 2. kategoriye gore sikayet dagilimi

SELECT
	cc.category_name,
	COUNT(*) AS complaint_count
FROM complaints AS c
JOIN complaint_categories AS cc
	ON cc.category_id = c.category_id
GROUP BY 
	cc.category_id,
	cc.category_name
ORDER BY 
	complaint_count DESC;
	
-- 2.1 Kategori ve arıza türüne göre şikâyet dağılımı

SELECT
    cc.category_name,
    fm.failure_mode_name,
    fm.safety_impact_score,
    fm.customer_impact_score,
    COUNT(*) AS complaint_count,

    ROUND(
        COUNT(*) * 100.0
        /
        (
            SELECT COUNT(*)
            FROM complaints AS c2
            WHERE c2.category_id = c.category_id
        ),
        2
    ) AS category_percentage

FROM complaints AS c

JOIN complaint_categories AS cc
    ON cc.category_id = c.category_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = c.category_id

GROUP BY
    cc.category_id,
    cc.category_name,
    fm.failure_mode_id,
    fm.failure_mode_name,
    fm.safety_impact_score,
    fm.customer_impact_score

ORDER BY
    cc.category_name,
    complaint_count DESC,
    fm.failure_mode_name;
	

-- 3. Arac modeline gore sikayet sayisi

SELECT
	vm.model_name,
	COUNT(*) AS complaint_count
FROM complaints AS c
JOIN vehicle_models AS vm
	ON vm.model_id = c.model_id
GROUP BY 
	vm.model_id,
	vm.model_name
ORDER BY 
	complaint_count DESC;
	

-- 4. Arac turune gore sikayet dagilimi

SELECT
	vm.vehicle_type,
	COUNT(*) AS complaint_count
FROM complaints AS c
JOIN vehicle_models AS vm
	ON vm.model_id = c.model_id
GROUP BY
	vm.vehicle_type
ORDER BY
	complaint_count DESC;
	
	
-- 5. Onem seviyesine gore sikayet dagilimi

SELECT
	severity_level,
	COUNT(*) AS complaint_count,
	ROUND( COUNT(*) * 100.0 / ( SELECT COUNT(*) FROM complaints ), 2) AS percentage
FROM complaints
GROUP BY
	severity_level
ORDER BY
	CASE severity_level
		WHEN 'Yüksek' THEN 1
		WHEN 'Orta' THEN 2
		WHEN 'Düşük' THEN 3
		ELSE 4
	END;

	
-- 6. Duruma gore dagilim

SELECT
	status,
	COUNT(*) AS complaint_count,
	ROUND( COUNT(*) * 100.0 / ( SELECT COUNT(*) FROM complaints ), 2) AS percentage
FROM complaints
GROUP BY
	status
ORDER BY
	CASE status
		WHEN 'İnceleniyor' THEN 1
		WHEN 'Doğrulama Bekliyor' THEN 2
		WHEN 'Çözüldü' THEN 3
		ELSE 4
	END;
	

-- 7. Sikayet kaynagina gore dagilim

SELECT
	complaint_source,
	COUNT(*) AS complaint_count,
	ROUND( COUNT(*) * 100.0 / ( SELECT COUNT(*) FROM complaints), 2) AS percentage
FROM complaints
GROUP BY
	complaint_source
ORDER BY complaint_count DESC;


-- 8. Kategori ve onem seviyesi analizi

SELECT
	cc.category_name,
	c.severity_level,
	COUNT(*) AS complaint_count
FROM complaints AS c
JOIN complaint_categories AS cc
	ON c.category_id = cc.category_id
GROUP BY
	cc.category_id,
	cc.category_name,
	c.severity_level
ORDER BY
	CASE severity_level
		WHEN 'Yüksek' THEN 1
		WHEN 'Orta' THEN 2
		WHEN 'Düşük' THEN 3
		ELSE 4
	END;

-- 8.1 Arıza türü ve önem seviyesine göre şikâyet dağılımı

SELECT
    cc.category_name,
    fm.failure_mode_name,
    c.severity_level,
    COUNT(*) AS complaint_count

FROM complaints AS c

JOIN complaint_categories AS cc
    ON cc.category_id = c.category_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = c.category_id

GROUP BY
    cc.category_id,
    cc.category_name,
    fm.failure_mode_id,
    fm.failure_mode_name,
    c.severity_level

ORDER BY
    cc.category_name,
    fm.failure_mode_name,

    CASE c.severity_level
        WHEN 'Yüksek' THEN 1
        WHEN 'Orta' THEN 2
        WHEN 'Düşük' THEN 3
        ELSE 4
    END;

-- 8.2 Etki ağırlıklı arıza türü öncelik analizi

SELECT
    cc.category_name,
    fm.failure_mode_name,

    fm.safety_impact_score,
    fm.customer_impact_score,

    ROUND(
        fm.safety_impact_score * 0.70
        + fm.customer_impact_score * 0.30,
        2
    ) AS combined_impact_score,

    COUNT(*) AS complaint_count,

    SUM(
        CASE
            WHEN c.severity_level = 'Yüksek' THEN 1
            ELSE 0
        END
    ) AS high_severity_count,

    ROUND(
        COUNT(*)
        * (
            fm.safety_impact_score * 0.70
            + fm.customer_impact_score * 0.30
        ),
        2
    ) AS impact_priority_score

FROM complaints AS c

JOIN complaint_categories AS cc
    ON cc.category_id = c.category_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = c.category_id

GROUP BY
    cc.category_id,
    cc.category_name,
    fm.failure_mode_id,
    fm.failure_mode_name,
    fm.safety_impact_score,
    fm.customer_impact_score

ORDER BY
    impact_priority_score DESC,
    high_severity_count DESC,
    complaint_count DESC,
    fm.failure_mode_name;	

-- 9. Çözülmemiş yüksek önemdeki şikâyetler

SELECT
    c.complaint_id,
    vm.model_name,
    cc.category_name,
    fm.failure_mode_name,

    fm.safety_impact_score,
    fm.customer_impact_score,

    c.complaint_date,
    c.last_update_date,
    c.complaint_description,
    c.status,
    c.complaint_source

FROM complaints AS c

JOIN vehicle_models AS vm
    ON vm.model_id = c.model_id

JOIN complaint_categories AS cc
    ON cc.category_id = c.category_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = c.category_id

WHERE
    c.severity_level = 'Yüksek'
    AND c.status <> 'Çözüldü'

ORDER BY
    fm.safety_impact_score DESC,
    c.complaint_date,
    c.complaint_id;
	
	

	