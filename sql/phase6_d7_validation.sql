
-- D7 kayıtları
SELECT
    action_id,
    case_id,
    action_type,
    action_description,
    owner_role,
    planned_date,
    completion_date,
    action_status,
    solution_id
FROM eight_d_actions
WHERE discipline_code = 'D7'
ORDER BY case_id;

-- Eksik D7 verisi var mı ?
SELECT *
FROM eight_d_actions
WHERE discipline_code = 'D7'
  AND (
      action_description IS NULL
      OR owner_role IS NULL
      OR solution_id IS NULL
      OR action_status IS NULL
  );
 
-- D7 si olusturulan her vakanin D6 si var mi ? 
SELECT
    d7.case_id,
    d6.action_status AS d6_status,
    d6.verification_status AS d6_verification
FROM eight_d_actions AS d7
JOIN eight_d_actions AS d6
    ON d6.case_id = d7.case_id
   AND d6.discipline_code = 'D6'
WHERE d7.discipline_code = 'D7'
  AND (
      d6.action_status <> 'Tamamlandı'
      OR d6.verification_status <> 'Başarılı'
  );
  
  
-- D7 tamamlandıysa completion_date dolu mu ?
SELECT
    case_id,
    action_status,
    completion_date
FROM eight_d_actions
WHERE discipline_code = 'D7'
  AND action_status = 'Tamamlandı'
  AND completion_date IS NULL;
  
-- Devam eden D7 lerde yanlışlıkla devam ediyor var mı?
SELECT
    case_id,
    action_status,
    completion_date
FROM eight_d_actions
WHERE discipline_code = 'D7'
  AND action_status = 'Devam Ediyor'
  AND completion_date IS NOT NULL;