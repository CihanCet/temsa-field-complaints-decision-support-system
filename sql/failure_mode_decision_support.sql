-- 5.1 Arıza türüne göre en sık görülen kök nedenler

SELECT
    cc.category_name,
    fm.failure_mode_name,

    rc.root_cause_name,
    rc.cause_type,

    COUNT(
        DISTINCT c.complaint_id
    ) AS related_complaint_count,

    ROUND(
        AVG(crc.confidence_score),
        2
    ) AS average_confidence_score,

    ROUND(
        SUM(crc.confidence_score),
        2
    ) AS weighted_root_cause_score

FROM complaints AS c

JOIN complaint_categories AS cc
    ON cc.category_id = c.category_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = c.category_id

JOIN complaint_root_causes AS crc
    ON crc.complaint_id = c.complaint_id

JOIN root_causes AS rc
    ON rc.root_cause_id = crc.root_cause_id

GROUP BY
    cc.category_id,
    cc.category_name,

    fm.failure_mode_id,
    fm.failure_mode_name,

    rc.root_cause_id,
    rc.root_cause_name,
    rc.cause_type

ORDER BY
    cc.category_name,
    fm.failure_mode_name,
    weighted_root_cause_score DESC,
    related_complaint_count DESC,
    rc.root_cause_name;
	
-- 8. Şikâyetler için tüm çözüm önerisi adayları

SELECT
    c.complaint_id,
    c.complaint_date,

    vm.model_name,
    cc.category_name,
    fm.failure_mode_name,

    fm.safety_impact_score,
    fm.customer_impact_score,

    ROUND(
        fm.safety_impact_score * 0.70
        + fm.customer_impact_score * 0.30,
        2
    ) AS combined_impact_score,

    c.complaint_description,
    c.severity_level,
    c.status,

    rc.root_cause_name,
    rc.cause_type,
    crc.confidence_score,

    s.solution_name,
    s.solution_type,
    rcs.effectiveness_score

FROM complaints AS c

JOIN vehicle_models AS vm
    ON vm.model_id = c.model_id

JOIN complaint_categories AS cc
    ON cc.category_id = c.category_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = c.category_id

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
    crc.confidence_score DESC,
    rcs.effectiveness_score DESC,
    s.solution_name;
	
-- 9. Birleşik çözüm önerisi ve karar öncelik puanı

SELECT
    c.complaint_id,
    c.complaint_date,

    vm.model_name,
    cc.category_name,
    fm.failure_mode_name,

    fm.safety_impact_score,
    fm.customer_impact_score,

    ROUND(
        fm.safety_impact_score * 0.70
        + fm.customer_impact_score * 0.30,
        2
    ) AS combined_impact_score,

    c.complaint_description,
    c.severity_level,
    c.status,

    rc.root_cause_name,
    crc.confidence_score,

    s.solution_name,
    s.solution_type,
    rcs.effectiveness_score,

    ROUND(
        crc.confidence_score
        * rcs.effectiveness_score,
        3
    ) AS recommendation_score,

    ROUND(
        crc.confidence_score
        * rcs.effectiveness_score
        * (
            fm.safety_impact_score * 0.70
            + fm.customer_impact_score * 0.30
        ),
        3
    ) AS decision_priority_score

FROM complaints AS c

JOIN vehicle_models AS vm
    ON vm.model_id = c.model_id

JOIN complaint_categories AS cc
    ON cc.category_id = c.category_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = c.category_id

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
    recommendation_score DESC,
    rcs.effectiveness_score DESC,
    crc.confidence_score DESC,
    s.solution_name;
	
-- 10. Her şikâyet için en yüksek puanlı çözüm

WITH ranked_recommendations AS (

    SELECT
        c.complaint_id,
        c.complaint_date,

        vm.model_name,
        cc.category_name,
        fm.failure_mode_name,

        fm.safety_impact_score,
        fm.customer_impact_score,

        ROUND(
            fm.safety_impact_score * 0.70
            + fm.customer_impact_score * 0.30,
            2
        ) AS combined_impact_score,

        c.complaint_description,
        c.severity_level,
        c.status,

        rc.root_cause_name,
        rc.cause_type,
        crc.confidence_score,

        s.solution_name,
        s.solution_type,
        rcs.effectiveness_score,

        ROUND(
            crc.confidence_score
            * rcs.effectiveness_score,
            3
        ) AS recommendation_score,

        ROUND(
            crc.confidence_score
            * rcs.effectiveness_score
            * (
                fm.safety_impact_score * 0.70
                + fm.customer_impact_score * 0.30
            ),
            3
        ) AS decision_priority_score,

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

    JOIN vehicle_models AS vm
        ON vm.model_id = c.model_id

    JOIN complaint_categories AS cc
        ON cc.category_id = c.category_id

    JOIN failure_modes AS fm
        ON fm.failure_mode_id = c.failure_mode_id
        AND fm.category_id = c.category_id

    JOIN complaint_root_causes AS crc
        ON crc.complaint_id = c.complaint_id

    JOIN root_causes AS rc
        ON rc.root_cause_id = crc.root_cause_id

    JOIN root_cause_solutions AS rcs
        ON rcs.root_cause_id = rc.root_cause_id

    JOIN solutions AS s
        ON s.solution_id = rcs.solution_id
)

SELECT
    complaint_id,
    complaint_date,

    model_name,
    category_name,
    failure_mode_name,

    safety_impact_score,
    customer_impact_score,
    combined_impact_score,

    complaint_description,
    severity_level,
    status,

    root_cause_name,
    cause_type,
    confidence_score,

    solution_name,
    solution_type,
    effectiveness_score,

    recommendation_score,
    decision_priority_score

FROM ranked_recommendations

WHERE recommendation_rank = 1

ORDER BY
    decision_priority_score DESC,
    recommendation_score DESC,
    complaint_id;