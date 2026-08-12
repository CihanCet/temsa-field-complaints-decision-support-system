SELECT
    action_id,
    case_id,
    action_description,
    owner_role,
    action_status,
    solution_id,
    verification_method,
    acceptance_criterion,
    verification_status,
    verification_note
FROM eight_d_actions
WHERE discipline_code = 'D6'
ORDER BY case_id;

SELECT *
FROM eight_d_actions
WHERE discipline_code = 'D6'
  AND (
      verification_method IS NULL
      OR acceptance_criterion IS NULL
      OR verification_status IS NULL
      OR solution_id IS NULL
  );
  
SELECT
    case_id,
    action_status,
    verification_status
FROM eight_d_actions
WHERE discipline_code = 'D6'
  AND action_status = 'Tamamlandı'
  AND verification_status <> 'Başarılı';
  
SELECT
    case_id,
    action_status,
    verification_status
FROM eight_d_actions
WHERE discipline_code = 'D6'
  AND action_status = 'Devam Ediyor'
  AND verification_status <> 'Bekliyor';
  
SELECT
    d5.case_id,
    d5.verification_status AS d5_verification,
    d6.verification_status AS d6_verification
FROM eight_d_actions AS d5
JOIN eight_d_actions AS d6
    ON d6.case_id = d5.case_id
    AND d6.discipline_code = 'D6'
WHERE d5.discipline_code = 'D5'
  AND d5.verification_status <> d6.verification_status;