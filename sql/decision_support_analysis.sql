
-- 1. Aylara gore sikayet dagilimi

SELECT 
	strftime('%Y-%m', complaint_date) AS complaint_month,
	COUNT(*) AS complaint_count
FROM complaints
GROUP BY
	strftime('%Y-%m', complaint_date)
ORDER BY
	complaint_month;


--2. aylara gore onem seviyesi dagilimi

SELECT
	strftime('%Y-%m', complaint_date) AS complaint_month,
	severity_level,
	COUNT(*) AS complaint_count
FROM complaints
GROUP BY
	severity_level,
	strftime('%Y-%m', complaint_date)
ORDER BY
	complaint_month,
	CASE severity_level
		WHEN 'Yüksek' THEN 1
		WHEN 'Orta' THEN 2
		WHEN 'Düşük' THEN 3
		ELSE 4
	END;
	
--2.2 Aylara gore onem seviyesi dagilimi

SELECT
	strftime('%Y-%m', complaint_date) AS complaint_month,
	SUM(
		CASE
			WHEN severity_level = 'Yüksek' THEN 1
			ELSE 0
		END
	) AS high_severity_level,
	SUM(
		CASE
			WHEN severity_level = 'Orta' THEN 1
			ELSE 0
		END
	) AS mid_severity_level,
	SUM(
		CASE
			WHEN severity_level = 'Düşük' THEN 1
			ELSE 0
		END
	) AS low_severity_level,
	COUNT(*) AS total_complaints
FROM complaints
GROUP BY 
	strftime('%Y-%m', complaint_date);
	

-- 3. Kok nedenlerin gorulme sikligi

SELECT
	rc.root_cause_name,
	rc.cause_type,
	COUNT(DISTINCT crc.complaint_id) AS related_complaint_count
FROM complaint_root_causes as crc
JOIN root_causes AS rc
	ON rc.root_cause_id = crc.root_cause_id
GROUP BY
	rc.root_cause_id,
	rc.root_cause_name,
	rc.cause_type
ORDER BY
    related_complaint_count DESC,
    rc.root_cause_name;


-- 4. Guven puanına gore kok neden oncelik analizi

SELECT
	rc.root_cause_name,
	rc.cause_type,
	COUNT(DISTINCT crc.complaint_id) 
		AS related_complaint_count,
	ROUND(
		AVG(
			crc.confidence_score), 2
	) AS average_confidence_score,
	ROUND(
		SUM(
			crc.confidence_score)
			,2
	) AS weighted_priority_score
FROM complaint_root_causes AS crc
JOIN root_causes AS rc
	ON rc.root_cause_id = crc.root_cause_id
GROUP BY
	rc.root_cause_id,
	rc.root_cause_name,
	rc.cause_type
ORDER BY weighted_priority_score DESC;


-- 5. Sikayet kategorisine gore en sik gorulen kok nedenler

SELECT
	cc.category_name,
	rc.root_cause_name,
	rc.cause_type,
	COUNT(c.complaint_id) AS related_complaint_count,
	ROUND(
		AVG(crc.confidence_score)
		,2
	) AS average_confidence_score
FROM complaints AS c
JOIN complaint_categories AS cc
	ON c.category_id = cc.category_id
JOIN complaint_root_causes AS crc
	ON c.complaint_id = crc.complaint_id
JOIN root_causes AS rc
	ON rc.root_cause_id = crc.root_cause_id
GROUP BY 
	rc.root_cause_id,
	rc.root_cause_name,
	rc.cause_type,
	cc.category_id,
	cc.category_name
ORDER BY
	cc.category_name,
	related_complaint_count DESC;
	
-- 6. Cozumlerin ortalama etkililik puani

SELECT
	s.solution_name,
	s.solution_type,
	COUNT(DISTINCT rcs.root_cause_id) AS related_root_cause_count,
	ROUND(
		MIN(rcs.effectiveness_score),2
	) AS minimum_effectiveness_score,
	ROUND(
		AVG(rcs.effectiveness_score),2
	) AS average_effectiveness_score,
	ROUND(
		MAX(rcs.effectiveness_score),2
	) AS maximum_effectiveness_score
FROM root_cause_solutions AS rcs
JOIN solutions AS s
	ON rcs.solution_id = s.solution_id
GROUP BY 
	s.solution_id,
	s.solution_name,
	s.solution_type
ORDER BY
	average_effectiveness_score DESC,
	related_root_cause_count DESC;
	

-- 7. Kok neden ve Cozum onerisi eslestirmesi

SELECT
	rc.root_cause_name,
	rc.cause_type,
	s.solution_name,
	s.solution_type,
	rcs.effectiveness_score
FROM root_cause_solutions AS rcs
JOIN root_causes AS rc
	ON rc.root_cause_id = rcs.root_cause_id
JOIN solutions AS s
	ON s.solution_id = rcs.solution_id
ORDER BY
	rc.root_cause_name,
	rcs.effectiveness_score DESC;
	
	
-- 8. Belirli bir sikayet icin cozum onerisi

SELECT
	c.complaint_id,
	vm.model_name,
	cc.category_name,
	c.complaint_description,
	c.severity_level,
	c.status,
	
	rc.root_cause_name,
	crc.confidence_score,
	
	s.solution_name,
	s.solution_type,
	rcs.effectiveness_score
FROM complaints AS c
JOIN vehicle_models AS vm
	ON vm.model_id = c.model_id
JOIN complaint_categories AS cc
	ON cc.category_id = c.category_id
JOIN complaint_root_causes AS crc
	ON crc.complaint_id = c.complaint_id
JOIN root_cause_solutions AS rcs
	ON rcs.root_cause_id = crc.root_cause_id
JOIN root_causes AS rc
	ON rc.root_cause_id = crc.root_cause_id
JOIN solutions AS s
	ON s.solution_id = rcs.solution_id
ORDER BY
    c.complaint_id,
    crc.confidence_score DESC,
    rcs.effectiveness_score DESC;
	

-- 9. birleşik öneri puanı 

SELECT
	c.complaint_id,
	vm.model_name,
	cc.category_name,
	
	c.complaint_description,
	c.severity_level,
	c.status,
	rc.root_cause_name,
	
	s.solution_name,
	s.solution_type,
	
	ROUND( confidence_score * effectiveness_score,3 ) AS recommendation_score
FROM complaints AS c
JOIN vehicle_models AS vm
	ON vm.model_id = c.model_id
JOIN complaint_categories AS cc
	ON cc.category_id = c.category_id
JOIN complaint_root_causes AS crc
	ON crc.complaint_id = c.complaint_id
JOIN root_causes AS rc
	ON rc.root_cause_id = crc.root_cause_id
JOIN root_cause_solutions AS rcs
	ON rcs.root_cause_id = rc.root_cause_id
JOIN solutions AS s
	ON s.solution_id = rcs.solution_id

ORDER BY
	c.complaint_id,
	recommendation_score DESC;
	
	
-- 10. Her sikayet icin en yuksek puanli cozum

WITH ranked_recommendations AS (
	SELECT
		c.complaint_id,
		vm.model_name,
		cc.category_name,
		
		c.complaint_description,
		c.severity_level,
		c.status,
		
		rc.root_cause_name,
		s.solution_name,
		s.solution_type,
		
		ROUND( crc.confidence_score * rcs.effectiveness_score,
			3
		) AS recommendation_score,
		
		ROW_NUMBER() OVER(
			PARTITION BY c.complaint_id
			ORDER BY 
				crc.confidence_score * rcs.effectiveness_score DESC,
				rcs.effectiveness_score DESC,
				crc.confidence_score DESC,
				s.solution_name ASC
		) AS recommendation_rank
		
		
	FROM complaints AS c
		JOIN vehicle_models AS vm
			ON vm.model_id = c.model_id
		JOIN complaint_categories AS cc
			ON cc.category_id = c.category_id
		JOIN complaint_root_causes AS crc
			ON c.complaint_id = crc.complaint_id
		JOIN root_causes AS rc
			ON crc.root_cause_id = rc.root_cause_id
		JOIN root_cause_solutions AS rcs
			ON rc.root_cause_id = rcs.root_cause_id
		JOIN solutions AS s
			ON s.solution_id = rcs.solution_id
)
SELECT	
	complaint_id,
	model_name,
	category_name,
	complaint_description,
	severity_level,
	status,
	root_cause_name,
	solution_name,
	solution_type,
	recommendation_score
FROM ranked_recommendations
WHERE recommendation_rank = 1
ORDER BY
	recommendation_score DESC;
	
	


	
	

	
	

