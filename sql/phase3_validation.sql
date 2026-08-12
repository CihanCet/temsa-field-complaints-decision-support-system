-- ==================================================
-- PHASE 3 VALIDATION
-- D4 - ROOT CAUSE ANALYSIS / FISHBONE VALIDATION
-- ==================================================


-- ==================================================
-- 1. TAMAMLANAN D4 VAKALARINDA
--    KÖK NEDEN ANALİZİ VAR MI?
-- ==================================================

SELECT
    eds.case_id,
    eds.step_status
FROM eight_d_steps AS eds

LEFT JOIN eight_d_root_cause_analysis AS rca
    ON rca.case_id = eds.case_id

WHERE
    eds.discipline_code = 'D4'
    AND eds.step_status = 'Tamamlandı'

GROUP BY
    eds.case_id,
    eds.step_status

HAVING
    COUNT(rca.analysis_id) = 0;


-- Beklenen:
-- 0 satır
--
-- Çünkü D4 tamamlanmışsa
-- en az bir kök neden analiz edilmiş olmalıdır.



-- ==================================================
-- 2. TAMAMLANAN HER D4 VAKASINDA
--    TAM OLARAK 1 PRIMARY ROOT CAUSE VAR MI?
-- ==================================================

SELECT
    eds.case_id,

    SUM(
        CASE
            WHEN rca.is_primary_root_cause = 1
            THEN 1
            ELSE 0
        END
    ) AS primary_root_cause_count

FROM eight_d_steps AS eds

JOIN eight_d_root_cause_analysis AS rca
    ON rca.case_id = eds.case_id

WHERE
    eds.discipline_code = 'D4'
    AND eds.step_status = 'Tamamlandı'

GROUP BY
    eds.case_id

HAVING
    SUM(
        CASE
            WHEN rca.is_primary_root_cause = 1
            THEN 1
            ELSE 0
        END
    ) <> 1;


-- Beklenen:
-- 0 satır
--
-- Tamamlanan her D4 vakasında
-- yalnızca bir adet birincil kök neden olmalıdır.



-- ==================================================
-- 3. PRIMARY ROOT CAUSE
--    GERÇEKTEN DOĞRULANMIŞ MI?
-- ==================================================

SELECT
    analysis_id,
    case_id,
    root_cause_id,
    verification_status,
    is_primary_root_cause

FROM eight_d_root_cause_analysis

WHERE
    is_primary_root_cause = 1
    AND verification_status <> 'Doğrulandı';


-- Beklenen:
-- 0 satır
--
-- Primary root cause olan kayıt
-- mutlaka Doğrulandı olmalıdır.



-- ==================================================
-- 4. DOĞRULANMIŞ ROOT CAUSE
--    PRIMARY OLARAK İŞARETLENMİŞ Mİ?
-- ==================================================

SELECT
    analysis_id,
    case_id,
    root_cause_id,
    verification_status,
    is_primary_root_cause

FROM eight_d_root_cause_analysis

WHERE
    verification_status = 'Doğrulandı'
    AND is_primary_root_cause <> 1;


-- Beklenen:
-- 0 satır



-- ==================================================
-- 5. D4 TAMAMLANDIĞINDA
--    TÜM ADAYLAR SONUÇLANMIŞ MI?
-- ==================================================

SELECT
    rca.case_id,
    rca.root_cause_id,
    rca.verification_status

FROM eight_d_root_cause_analysis AS rca

JOIN eight_d_steps AS eds
    ON eds.case_id = rca.case_id
    AND eds.discipline_code = 'D4'

WHERE
    eds.step_status = 'Tamamlandı'
    AND rca.verification_status NOT IN (
        'Doğrulandı',
        'Elendi'
    );


-- Beklenen:
-- 0 satır
--
-- D4 tamamlandıktan sonra
-- Bekliyor veya Doğrulanıyor kalmamalıdır.



-- ==================================================
-- 6. D4 TAMAMLANDIĞINDA
--    PRIMARY OLMAYAN ADAYLAR ELENMİŞ Mİ?
-- ==================================================

SELECT
    rca.case_id,
    rca.root_cause_id,
    rca.verification_status,
    rca.is_primary_root_cause

FROM eight_d_root_cause_analysis AS rca

JOIN eight_d_steps AS eds
    ON eds.case_id = rca.case_id
    AND eds.discipline_code = 'D4'

WHERE
    eds.step_status = 'Tamamlandı'

    AND rca.is_primary_root_cause = 0

    AND rca.verification_status <> 'Elendi';


-- Beklenen:
-- 0 satır



-- ==================================================
-- 7. D4 DEVAM EDİYORSA
--    PRIMARY ROOT CAUSE OLUŞMUŞ MU?
-- ==================================================

SELECT
    rca.case_id,
    rca.root_cause_id,
    rca.verification_status,
    rca.is_primary_root_cause

FROM eight_d_root_cause_analysis AS rca

JOIN eight_d_steps AS eds
    ON eds.case_id = rca.case_id
    AND eds.discipline_code = 'D4'

WHERE
    eds.step_status = 'Devam Ediyor'
    AND rca.is_primary_root_cause = 1;


-- Beklenen:
-- 0 satır
--
-- D4 devam ederken kök neden henüz
-- kesin primary root cause olmamalıdır.



-- ==================================================
-- 8. D4 DEVAM EDİYORSA
--    TAM OLARAK 1 ADAY DOĞRULANIYOR MU?
-- ==================================================

SELECT
    eds.case_id,

    SUM(
        CASE
            WHEN rca.verification_status = 'Doğrulanıyor'
            THEN 1
            ELSE 0
        END
    ) AS verifying_candidate_count

FROM eight_d_steps AS eds

JOIN eight_d_root_cause_analysis AS rca
    ON rca.case_id = eds.case_id

WHERE
    eds.discipline_code = 'D4'
    AND eds.step_status = 'Devam Ediyor'

GROUP BY
    eds.case_id

HAVING
    SUM(
        CASE
            WHEN rca.verification_status = 'Doğrulanıyor'
            THEN 1
            ELSE 0
        END
    ) <> 1;


-- Beklenen:
-- 0 satır
--
-- En yüksek confidence'a sahip aday
-- Doğrulanıyor durumda olmalıdır.



-- ==================================================
-- 9. D4 DEVAM EDİYORSA
--    DOĞRULANMIŞ VEYA ELENMİŞ ADAY VAR MI?
-- ==================================================

SELECT
    rca.case_id,
    rca.root_cause_id,
    rca.verification_status

FROM eight_d_root_cause_analysis AS rca

JOIN eight_d_steps AS eds
    ON eds.case_id = rca.case_id
    AND eds.discipline_code = 'D4'

WHERE
    eds.step_status = 'Devam Ediyor'

    AND rca.verification_status IN (
        'Doğrulandı',
        'Elendi'
    );


-- Beklenen:
-- 0 satır



-- ==================================================
-- 10. D4 BAŞLANMADIĞI HALDE
--     ROOT CAUSE ANALYSIS OLUŞMUŞ MU?
-- ==================================================

SELECT
    eds.case_id,
    rca.analysis_id,
    rca.root_cause_id

FROM eight_d_steps AS eds

JOIN eight_d_root_cause_analysis AS rca
    ON rca.case_id = eds.case_id

WHERE
    eds.discipline_code = 'D4'
    AND eds.step_status = 'Başlanmadı';


-- Beklenen:
-- 0 satır



-- ==================================================
-- 11. AKTİF D4 VAKALARININ
--     8D ASSESSMENT KAYDI VAR MI?
-- ==================================================

SELECT
    eds.case_id,
    eds.step_status

FROM eight_d_steps AS eds

LEFT JOIN eight_d_assessments AS eda
    ON eda.case_id = eds.case_id

WHERE
    eds.discipline_code = 'D4'

    AND eds.step_status IN (
        'Devam Ediyor',
        'Tamamlandı'
    )

    AND eda.case_id IS NULL;


-- Beklenen:
-- 0 satır
--
-- Çünkü priority score hesaplaması
-- assessment puanlarına bağlıdır.



-- ==================================================
-- 12. PRIORITY SCORE NULL VEYA NEGATİF Mİ?
-- ==================================================

SELECT
    analysis_id,
    case_id,
    root_cause_id,
    priority_score

FROM eight_d_root_cause_analysis

WHERE
    priority_score IS NULL
    OR priority_score < 0;


-- Beklenen:
-- 0 satır



-- ==================================================
-- 13. PRIORITY SCORE
--     FORMÜLLE UYUŞUYOR MU?
-- ==================================================

SELECT
    rca.case_id,
    rca.root_cause_id,

    rca.priority_score
        AS stored_priority_score,

    ROUND(

        ROUND(

            (
                eda.homologation_safety_score * 0.20
                + eda.vor_function_loss_score * 0.15
                + eda.recurrence_score * 0.15
                + eda.frequency_score * 0.10
                + eda.cost_score * 0.10
                + eda.brand_value_score * 0.10
                + eda.delivery_impact_score * 0.075
                + eda.sales_impact_score * 0.075
                + eda.perceived_quality_score * 0.05
            ) * 20,

            2

        ) * crc.confidence_score,

        2

    ) AS expected_priority_score

FROM eight_d_root_cause_analysis AS rca

JOIN eight_d_cases AS edc
    ON edc.case_id = rca.case_id

JOIN complaint_root_causes AS crc
    ON crc.complaint_id = edc.complaint_id
    AND crc.root_cause_id = rca.root_cause_id

JOIN eight_d_assessments AS eda
    ON eda.case_id = rca.case_id

WHERE
    ABS(

        rca.priority_score

        -

        ROUND(

            ROUND(

                (
                    eda.homologation_safety_score * 0.20
                    + eda.vor_function_loss_score * 0.15
                    + eda.recurrence_score * 0.15
                    + eda.frequency_score * 0.10
                    + eda.cost_score * 0.10
                    + eda.brand_value_score * 0.10
                    + eda.delivery_impact_score * 0.075
                    + eda.sales_impact_score * 0.075
                    + eda.perceived_quality_score * 0.05
                ) * 20,

                2

            ) * crc.confidence_score,

            2

        )

    ) > 0.001;


-- Beklenen:
-- 0 satır
--
-- Python'da kullandığımız:
--
-- case_priority_score
-- =
-- weighted assessment score * 20
--
-- priority_score
-- =
-- case_priority_score * confidence_score
--
-- hesabını yeniden kontrol eder.



-- ==================================================
-- 14. GEÇERSİZ FISHBONE BRANCH VAR MI?
-- ==================================================

SELECT
    analysis_id,
    case_id,
    fishbone_branch

FROM eight_d_root_cause_analysis

WHERE
    fishbone_branch NOT IN (
        'İnsan',
        'Makine',
        'Metot',
        'Malzeme',
        'Ölçüm',
        'Çevre'
    )

    OR fishbone_branch IS NULL;


-- Beklenen:
-- 0 satır



-- ==================================================
-- 15. ROOT CAUSE KAYDI OLMAYAN
--     ANALİZ VAR MI?
-- ==================================================

SELECT
    rca.analysis_id,
    rca.case_id,
    rca.root_cause_id

FROM eight_d_root_cause_analysis AS rca

LEFT JOIN root_causes AS rc
    ON rc.root_cause_id = rca.root_cause_id

WHERE
    rc.root_cause_id IS NULL;


-- Beklenen:
-- 0 satır



-- ==================================================
-- 16. CASE KAYDI OLMAYAN
--     D4 ANALİZİ VAR MI?
-- ==================================================

SELECT
    rca.analysis_id,
    rca.case_id

FROM eight_d_root_cause_analysis AS rca

LEFT JOIN eight_d_cases AS edc
    ON edc.case_id = rca.case_id

WHERE
    edc.case_id IS NULL;


-- Beklenen:
-- 0 satır



-- ==================================================
-- 17. AYNI CASE + ROOT CAUSE
--     BİRDEN FAZLA KAYITLI MI?
-- ==================================================

SELECT
    case_id,
    root_cause_id,
    COUNT(*) AS duplicate_count

FROM eight_d_root_cause_analysis

GROUP BY
    case_id,
    root_cause_id

HAVING
    COUNT(*) > 1;


-- Beklenen:
-- 0 satır



-- ==================================================
-- 18. VERIFIED DATE KONTROLÜ
-- ==================================================

SELECT
    rca.case_id,
    rca.root_cause_id,
    eds.step_status,
    eds.completed_date,
    rca.verified_date,
    rca.verification_status

FROM eight_d_root_cause_analysis AS rca

JOIN eight_d_steps AS eds
    ON eds.case_id = rca.case_id
    AND eds.discipline_code = 'D4'

WHERE

    (
        eds.step_status = 'Tamamlandı'
        AND (
            rca.verified_date IS NULL
            OR rca.verified_date <> eds.completed_date
        )
    )

    OR

    (
        eds.step_status = 'Devam Ediyor'
        AND rca.verified_date IS NOT NULL
    );


-- Beklenen:
-- 0 satır



-- ==================================================
-- INFORMATIONAL SUMMARY
-- Bu bölüm hata kontrolü değildir.
-- ==================================================


-- D4 step status dağılımı

SELECT
    step_status,
    COUNT(*) AS case_count

FROM eight_d_steps

WHERE
    discipline_code = 'D4'

GROUP BY
    step_status

ORDER BY
    step_status;



-- Verification status dağılımı

SELECT
    verification_status,
    COUNT(*) AS record_count

FROM eight_d_root_cause_analysis

GROUP BY
    verification_status

ORDER BY
    verification_status;



-- Fishbone dağılımı

SELECT
    fishbone_branch,
    COUNT(*) AS root_cause_count

FROM eight_d_root_cause_analysis

GROUP BY
    fishbone_branch

ORDER BY
    root_cause_count DESC;



-- Primary root cause sayısı

SELECT
    COUNT(*) AS primary_root_cause_count

FROM eight_d_root_cause_analysis

WHERE
    is_primary_root_cause = 1;