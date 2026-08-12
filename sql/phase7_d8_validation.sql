
-- D8 kapanışları gerçekten oluşmuş mu?
SELECT
    case_id,
    complaint_id,
    case_status,
    current_discipline,
    closure_date,
    closure_summary,
    team_recognition_note
FROM eight_d_cases
WHERE current_discipline = 'D8'
ORDER BY case_id;

-- Kapatılmış D8 vakasında eksik kapanış verisi var mı ?

SELECT *
FROM eight_d_cases
WHERE current_discipline = 'D8'
  AND case_status = 'Kapatıldı'
  AND (
      closure_date IS NULL
      OR closure_summary IS NULL
      OR team_recognition_note IS NULL
  );
  
-- D8'e gelmiş ama D7 tamamlanmamış vaka var mı?
SELECT
    ec.case_id,
    d7.action_status
FROM eight_d_cases AS ec
JOIN eight_d_actions AS d7
    ON d7.case_id = ec.case_id
   AND d7.discipline_code = 'D7'
WHERE ec.current_discipline = 'D8'
  AND ec.case_status = 'Kapatıldı'
  AND d7.action_status <> 'Tamamlandı';
  
  
-- D8'e gelmiş ama D6 başarısız/bekliyor vaka var mı ?
SELECT
    ec.case_id,
    d6.action_status,
    d6.verification_status
FROM eight_d_cases AS ec
JOIN eight_d_actions AS d6
    ON d6.case_id = ec.case_id
   AND d6.discipline_code = 'D6'
WHERE ec.current_discipline = 'D8'
  AND ec.case_status = 'Kapatıldı'
  AND (
      d6.action_status <> 'Tamamlandı'
      OR d6.verification_status <> 'Başarılı'
  );
  
-- D8 step gerçekten tamamlanmış mı?
SELECT
    ec.case_id,
    es.step_status,
    es.completed_date,
    es.notes
FROM eight_d_cases AS ec
JOIN eight_d_steps AS es
    ON es.case_id = ec.case_id
   AND es.discipline_code = 'D8'
WHERE ec.current_discipline = 'D8'
  AND ec.case_status = 'Kapatıldı'
  AND (
      es.step_status <> 'Tamamlandı'
      OR es.completed_date IS NULL
      OR es.notes IS NULL
  );