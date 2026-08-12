-- genel bakis

SELECT
	'system_parameters' AS table_name,
	COUNT(*) AS record_count
FROM system_parameters

UNION ALL

SELECT 'failure_modes', 
	COUNT(*)
FROM failure_modes

UNION ALL

SELECT 'vehicle_models',
	COUNT(*)
FROM vehicle_models

UNION ALL

SELECT 'complaint_categories', COUNT(*)
FROM complaint_categories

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


-- foreign key kontrolu

PRAGMA foreign_key_check;

-- ilk analiz: kategoriye gore sikayet sayisi

SELECT
	cc.category_name,
	COUNT(*) AS complaint_count
FROM complaints AS c
JOIN complaint_categories AS cc
	ON c.category_id = cc.category_id
GROUP BY cc.category_name
ORDER BY complaint_count DESC;


-- ikinci analiz: arac modeline gore sikayet sayisi
SELECT 
	model_name,
	vehicle_type,
	complaint_count
FROM(
-- 1. BÖLÜM: Senin Orijinal Sorgun (Araclara Gore Gruplama)
	SELECT
		vm.model_name,
		vm.vehicle_type,
		COUNT(*) AS complaint_count,
		1 AS sira_no -- bu gruba 1 numarasi veriyoruz
	FROM complaints AS c
	JOIN vehicle_models AS vm
		ON c.model_id = vm.model_id
	GROUP BY
		vm.model_id,
		vm.model_name,
		vm.vehicle_type
	
	UNION ALL
-- 2. BÖLÜM: Genel Toplam Satırı
	SELECT
		'GENEL TOPLAM: ' as model_name,
		'-' AS vehicle_type,
		COUNT(*) AS complaint_count,
		2 AS sira_no -- bu gruba 2 numarasi veriyoruz
	FROM complaints
) AS final_tablo

ORDER BY sira_no ASC, complaint_count DESC;


-- UCUNCU ANALİZ: Onem seviyelerine gore dagilim

SELECT
	severity_level,
	COUNT(*) AS complaint_count,
	ROUND(
		COUNT(*) * 100.0 / (
		SELECT COUNT(*)
		FROM complaints
		),
		2
	) AS percentage
FROM complaints
GROUP BY severity_level
ORDER BY
	CASE severity_level
		WHEN 'Yüksek' THEN 1
		WHEN 'Orta' THEN 2
		ELSE 4
	END;
	
-- DORDUNCU ANALIZ: sikayet durumlari

SELECT 
	status, 
	COUNT(*) AS complaint_count,
	ROUND(
		COUNT(*) * 100.0 / (
		SELECT COUNT(*)
		FROM complaints
		),
		2
	) AS percentage
FROM complaints
GROUP BY status
ORDER BY 
	CASE status
		WHEN 'Doğrulama Bekliyor' THEN 1
		WHEN 'İnceleniyor' THEN 2
		WHEN 'Çözüldü' THEN 3
		ELSE 4
	END;
	

-- BESİNCİ ANALIZ: Kategori ve onem seviyesi

SELECT
	cc.category_name,
	c.severity_level,
	COUNT(*) AS complaint_categories
FROM complaints AS c
JOIN complaint_categories AS cc
	ON cc.category_id = c.category_id
GROUP BY 
	cc.category_name,
	c.severity_level
ORDER BY
	cc.category_name,
	CASE severity_level
		WHEN 'Yüksek' THEN 1
		WHEN 'Orta' THEN 2
		WHEN 'Düşük' THEN 3
		ELSE 4
	END;
		

-- Altinci analiz: Elektrikli olmayan araclarda
-- batarya sikayeti var mi	

SELECT
	vm.model_name,
	vm.vehicle_type,
	cc.category_name,
	COUNT(*) AS complaint_count
FROM complaints AS c
JOIN vehicle_models AS vm
	ON vm.model_id = c.model_id
JOIN complaint_categories AS cc
	ON cc.category_id = c.category_id
WHERE 
	cc.category_name = 'Batarya ve Şarj Sistemi'
	AND vm.vehicle_type NOT LIKE 'Elektrikli%'
GROUP BY
	vm.model_name,
	vm.vehicle_type,
	cc.category_name;
-- yoksa dogru yapmisiz demek
	

-- Yedinci analiz: iki kok nedenli sikayetler

SELECT
	c.complaint_id,
	vm.model_name,
	cc.category_name,
	COUNT(crc.root_cause_id) AS root_cause_count
FROM complaints AS c
JOIN vehicle_models AS vm
	ON c.model_id = vm.model_id
JOIN complaint_categories AS cc
	ON c.category_id = cc.category_id
JOIN complaint_root_causes AS crc
	ON c.complaint_id = crc.complaint_id
GROUP BY
	c.complaint_id,
	vm.model_name,
	cc.category_name
HAVING COUNT(crc.root_cause_id) > 1
ORDER BY c.complaint_id;

-- olası cozumlere bakma
SELECT 
	c.complaint_id,
	c.complaint_description,
	crc.root_cause_id,
	rc.root_cause_name,
	rcs.solution_id,
	s.solution_name
FROM complaints AS c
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
	rc.root_cause_id;


-- Elektrikli olmayan araçlarda batarya şikayeti
-- beklenen sonuç 0 satır

SELECT
	c.complaint_id,
	vm.model_name,
	vm.vehicle_type,
	cc.category_name
FROM complaints AS c
JOIN vehicle_models AS vm
	ON vm.model_id = c.model_id
JOIN complaint_categories AS cc
	ON cc.category_id = c.category_id
WHERE
	cc.category_name = 'Batarya ve Şarj Sistemi'
	AND vm.vehicle_type NOT LIKE 'Elektrikli%';
	

-- veri dogrulama özeti

SELECT
	'00 - Referans tarih parametresi eksik veya geçersiz'
	AS kontrol,
	CASE
		WHEN COUNT(*) = 1
			AND DATE(MAX(parameter_value)) IS NOT NULL THEN 0
		ELSE 1
	END AS hata_sayısı
FROM system_parameters
WHERE parameter_name = 'reference_date'

UNION ALL

SELECT 
	'01 - Kök nedeni olmayan şikayet' AS kontrol,
	COUNT(*) AS hata_sayısı
FROM complaints AS c
LEFT JOIN complaint_root_causes AS crc
	ON c.complaint_id = crc.complaint_id
WHERE crc.complaint_id IS NULL
-- LEFT JOIN iki tabloda eşleşmeyen
-- satırların da gelmesini saglar

UNION ALL

SELECT
	'02 - Çözüm adayı olmayan şikayet',
	COUNT(*)
FROM(
	SELECT
		c.complaint_id
	FROM complaints AS c
	LEFT JOIN complaint_root_causes AS crc
		ON c.complaint_id = crc.complaint_id
	LEFT JOIN root_cause_solutions AS rcs
		ON rcs.root_cause_id = crc.root_cause_id
	GROUP BY c.complaint_id
	HAVING COUNT(rcs.solution_id) = 0
	) AS complaints_without_solution

UNION ALL
	
SELECT 
	'Çözümü olmayan kök neden',
	COUNT(*)
FROM root_causes AS rc
LEFT JOIN root_cause_solutions AS rcs
	ON rc.root_cause_id = rcs.root_cause_id
WHERE rcs.root_cause_id IS NULL

UNION ALL

SELECT
	'04 - Geçersiz güven puanı',
	COUNT(*)
FROM complaint_root_causes
WHERE 
	confidence_score IS NULL
	OR confidence_score < 0
	OR confidence_score > 1
	
UNION ALL

SELECT
	'05 - Geçersiz etkililik puanı',
	COUNT(*)
FROM root_cause_solutions
WHERE
	effectiveness_score IS NULL
	OR effectiveness_score < 0
	OR effectiveness_score > 1

UNION ALL

SELECT
	'06 - Geçersiz Önem Seviyesi',
	COUNT(*)
FROM complaints
	WHERE 
		severity_level IS NULL 
		OR severity_level NOT IN (
			'Yüksek',
			'Orta',
			'Düşük'
		)
		
UNION ALL

SELECT
	'07 - Geçersiz şikayet durumu',
	COUNT(*)
FROM complaints
	WHERE
		status IS NULL
		OR status NOT IN (
			'Çözüldü',
			'İnceleniyor',
			'Doğrulama Bekliyor'
		)

UNION ALL

SELECT
	'08 - Geçersiz şikayet kaynağı',
	COUNT(*)
FROM complaints
	WHERE
		complaint_source IS NULL
		OR complaint_source NOT IN (
			'Müşteri Bildirimi',
			'Yetkili Servis',
			'Saha Mühendisi',
			'Uzaktan Teşhis Sistemi'
		)
		
UNION ALL

SELECT
	'09 - Durum ve çözüm tarihi uyumsuzluğu',
	COUNT(*)
FROM complaints
WHERE
	(
		status = 'Çözüldü'
		AND (
			resolution_date IS NULL
			OR TRIM(resolution_date) = ''
		)
	)
	OR
	(
		status <> 'Çözüldü'
		AND resolution_date IS NOT NULL
		AND TRIM(resolution_date) <> ''
	)
	
UNION ALL

SELECT
	'10 - Geçersiz Tarih Biçimi',
	COUNT(*)
FROM complaints
WHERE
	DATE(complaint_date) IS NULL
	OR DATE(last_update_date) IS NULL
	OR (
		resolution_date IS NOT NULL
		AND TRIM(resolution_date) <> ''
		AND DATE(resolution_date) IS NULL
	)
	
UNION ALL

SELECT
	'11 - Tarih Sıralaması hatası',
	COUNT(*)
FROM complaints
	WHERE
		DATE(last_update_date) < DATE(complaint_date)
	OR (
		resolution_date IS NOT NULL
		AND TRIM(resolution_date) <> ''
		AND DATE(resolution_date) < DATE(complaint_date)
	)
	OR (
		status = 'Çözüldü'
		AND DATE(last_update_date) < DATE(resolution_date)
	)
	
UNION ALL

SELECT
	'12 - Referans tarihinden sonraki tarih',
	COUNT(*)
FROM complaints
WHERE
	DATE(complaint_date) > (
		SELECT DATE(parameter_value)
		FROM system_parameters
		WHERE parameter_name = 'reference_date'
		)
	OR DATE(last_update_date) > (
		SELECT DATE(parameter_value)
		FROM system_parameters
		WHERE parameter_name = 'reference_date'
		)
	OR (
		resolution_date IS NOT NULL
		AND TRIM(resolution_date) <> ''
		AND DATE(resolution_date) > (
		SELECT DATE(parameter_value)
		FROM system_parameters
		WHERE parameter_name = 'reference_date'
		)
	)

UNION ALL

SELECT
	'13 - Elektrikli olmayan araçta batarya şikayeti',
	COUNT(*)
FROM complaints AS c
JOIN vehicle_models AS vm
	ON vm.model_id = c.model_id
JOIN complaint_categories AS cc
	ON cc.category_id = c.category_id
WHERE 
	cc.category_name = 'Batarya ve Şarj Sistemi'
	AND vm.vehicle_type NOT LIKE 'Elektrikli%'
	
UNION ALL

SELECT
	'14 - Kök neden sayısı 1-2 aralığında olmayan şikayet',
	COUNT(*)
FROM (
	SELECT
		c.complaint_id,
		COUNT(crc.root_cause_id) as root_cause_count
	FROM complaints as c
	LEFT JOIN complaint_root_causes AS crc
		ON c.complaint_id = crc.complaint_id
	GROUP BY c.complaint_id
	HAVING COUNT (crc.root_cause_id) NOT BETWEEN 1 AND 2
) AS invalid_root_cause_count;



			