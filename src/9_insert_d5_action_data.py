# --------------------------------------------------
# KUTUPHANELER
# --------------------------------------------------

import sqlite3
from pathlib import Path


# --------------------------------------------------
# DATABASE PATH
# --------------------------------------------------

project_folder = (
    Path(__file__).resolve().parent.parent
)

database_path = (
    project_folder
    / "database"
    / "field_complaints.db"
)


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

conn = sqlite3.connect(
    database_path
)

cursor = conn.cursor()

cursor.execute(
    "PRAGMA foreign_keys = ON"
)


# --------------------------------------------------
# CLEAR EXISTING D5 ACTION DATA
# --------------------------------------------------

def clear_existing_d5_action_data():

    cursor.execute("""
        DELETE FROM eight_d_actions
        WHERE discipline_code = 'D5'
    """)


# --------------------------------------------------
# D5 TECHNICAL OWNER
# --------------------------------------------------
#
# D1 takımında:
#
# - Saha Mühendisliği -> takım lideri
# - Teknik bölüm      -> kalıcı çözüm sahibi
# - Kalite / Servis   -> destek üyeleri
#
# D5 kalıcı aksiyon sahibini ilgili teknik
# destek rolünden seçiyoruz.
#
# --------------------------------------------------

def get_d5_technical_owners():

    cursor.execute("""
        SELECT
            case_id,
            role_name

        FROM eight_d_team_members

        WHERE
            is_team_lead = 0

            AND department_name NOT IN (
                'Kalite',
                'Servis'
            )

        ORDER BY
            case_id
    """)


    owner_rows = (
        cursor.fetchall()
    )


    owners = {}


    for (
        case_id,
        role_name
    ) in owner_rows:

        if case_id in owners:

            raise ValueError(
                "D5 için birden fazla teknik "
                "aksiyon sahibi bulundu. "
                f"Case ID: {case_id}"
            )


        owners[
            case_id
        ] = role_name


    return owners


# --------------------------------------------------
# D5 ACTION STATUS
# --------------------------------------------------

def get_d5_action_status(
    step_status
):

    if step_status == "Tamamlandı":

        return "Tamamlandı"


    if step_status == "Devam Ediyor":

        return "Devam Ediyor"


    raise ValueError(
        "D5 için geçersiz step status: "
        f"{step_status}"
    )

# --------------------------------------------------
# BUILD D5 ACTION DESCRIPTION
# --------------------------------------------------

def build_d5_action_description(
    solution_name,
    solution_description,
    triz_guidance
):

    solution_description = (
        solution_description
        .strip()
        .rstrip(".")
    )


    triz_guidance = (
        triz_guidance
        .strip()
        .rstrip(".")
    )


    return (

        f"'{solution_name}' kalıcı düzeltici aksiyon "
        f"olarak uygulanır. "

        f"{solution_description}. "

        f"TRIZ teknik çelişki analizi doğrultusunda "
        f"{triz_guidance}."
    )


# --------------------------------------------------
# BUILD VERIFICATION NOTE
# --------------------------------------------------

def build_verification_note(
    action_status
):

    if action_status == "Tamamlandı":

        return (
            "Kalıcı düzeltici aksiyon tamamlandı. "
            "Aksiyonun etkinliği D6 aşamasında "
            "doğrulanacaktır."
        )


    if action_status == "Devam Ediyor":

        return (
            "Kalıcı düzeltici aksiyon uygulanmaya "
            "devam etmektedir. Aksiyon tamamlandıktan "
            "sonra etkinlik doğrulaması D6 aşamasında "
            "gerçekleştirilecektir."
        )


    raise ValueError(
        "D5 verification note için "
        "geçersiz action status: "
        f"{action_status}"
    )


# --------------------------------------------------
# EXPECTED D5 CASES
# --------------------------------------------------
#
# Bir vaka D5 aksiyonu alabilmek için:
#
# 1. D5 başlamış veya tamamlanmış olmalı.
# 2. TRIZ V2.1 portfolio içinde PRIMARY veya
#    SUPPORTING yaklaşımı bulunmalı.
# 3. D4'te doğrulanmış primary root cause bulunmalı.
#
# --------------------------------------------------

D5_CASE_QUERY = """
SELECT DISTINCT

    eta.case_id

FROM eight_d_triz_analysis AS eta


JOIN eight_d_root_cause_analysis AS rca

    ON rca.case_id =
        eta.case_id

    AND rca.root_cause_id =
        eta.root_cause_id


JOIN eight_d_steps AS d5

    ON d5.case_id =
        eta.case_id

    AND d5.discipline_code =
        'D5'


WHERE

    eta.is_selected = 1

    AND eta.selection_status IN (
        'PRIMARY',
        'SUPPORTING'
    )

    AND rca.verification_status =
        'Doğrulandı'

    AND rca.is_primary_root_cause = 1

    AND d5.step_status IN (
        'Devam Ediyor',
        'Tamamlandı'
    )


ORDER BY
    eta.case_id;
"""


# --------------------------------------------------
# D5 SOLUTION CANDIDATES QUERY
# --------------------------------------------------
#
# Çözüm sıralaması:
#
# recommendation_score =
# confidence_score * effectiveness_score
#
# TRIZ artık çözüm puanına doğrudan eklenmez.
#
# Bir vaka için birden fazla uygulanabilir
# contradiction bulunabilir.
#
# Her contradiction için PRIMARY ve varsa
# SUPPORTING TRIZ yaklaşımları tek bir
# triz_guidance metninde birleştirilir.
#
# --------------------------------------------------

D5_SOLUTION_QUERY = """
WITH selected_triz_rows AS (

    SELECT

        eta.case_id,

        eta.root_cause_id,

        eta.contradiction_code,

        eta.selection_status,

        eta.principle_rank,

        eta.relevance_score,

        eta.solution_concept,

        tp.principle_number,

        tp.principle_name


    FROM eight_d_triz_analysis AS eta


    JOIN triz_principles AS tp

        ON tp.principle_id =
            eta.principle_id


    WHERE

        eta.is_selected = 1

        AND eta.selection_status IN (
            'PRIMARY',
            'SUPPORTING'
        )


    ORDER BY

        eta.case_id,

        eta.root_cause_id,

        eta.contradiction_code,

        CASE eta.selection_status
            WHEN 'PRIMARY' THEN 1
            WHEN 'SUPPORTING' THEN 2
            ELSE 3
        END,

        eta.principle_rank
),


selected_triz AS (

    SELECT

        case_id,

        root_cause_id,

        GROUP_CONCAT(

            contradiction_code
            || ' ['
            || selection_status
            || ']: TRIZ '
            || principle_number
            || ' - '
            || principle_name
            || ' -> '
            || solution_concept,

            ' | '

        ) AS triz_guidance,

        MAX(
            relevance_score
        ) AS max_triz_relevance


    FROM selected_triz_rows


    GROUP BY

        case_id,

        root_cause_id
)


SELECT

    st.case_id,

    edc.complaint_id,

    st.root_cause_id,

    rc.root_cause_name,

    st.triz_guidance,

    st.max_triz_relevance,

    crc.confidence_score,

    s.solution_id,

    s.solution_name,

    s.solution_type,

    s.description,

    rcs.effectiveness_score,

    ROUND(
        crc.confidence_score
        * rcs.effectiveness_score,
        4
    ) AS recommendation_score,

    d5.step_status,

    d5.started_date,

    d5.completed_date


FROM selected_triz AS st


JOIN eight_d_cases AS edc

    ON edc.case_id =
        st.case_id


JOIN complaints AS c

    ON c.complaint_id =
        edc.complaint_id


JOIN eight_d_root_cause_analysis AS rca

    ON rca.case_id =
        st.case_id

    AND rca.root_cause_id =
        st.root_cause_id


JOIN root_causes AS rc

    ON rc.root_cause_id =
        st.root_cause_id


JOIN complaint_root_causes AS crc

    ON crc.complaint_id =
        c.complaint_id

    AND crc.root_cause_id =
        st.root_cause_id


JOIN root_cause_solutions AS rcs

    ON rcs.root_cause_id =
        st.root_cause_id


JOIN solutions AS s

    ON s.solution_id =
        rcs.solution_id


JOIN eight_d_steps AS d5

    ON d5.case_id =
        st.case_id

    AND d5.discipline_code =
        'D5'


WHERE

    rca.verification_status =
        'Doğrulandı'

    AND rca.is_primary_root_cause = 1

    AND d5.step_status IN (
        'Devam Ediyor',
        'Tamamlandı'
    )


ORDER BY

    st.case_id,

    recommendation_score DESC,

    rcs.effectiveness_score DESC,

    crc.confidence_score DESC,

    s.solution_name ASC;
"""


# --------------------------------------------------
# GENERATE D5 ACTIONS
# --------------------------------------------------

def generate_d5_actions():

    # --------------------------------------------------
    # EXPECTED CASES
    # --------------------------------------------------

    cursor.execute(
        D5_CASE_QUERY
    )


    expected_case_ids = {

        row[0]

        for row in cursor.fetchall()
    }


    print(
        "\nD5 aksiyonu beklenen vaka sayısı:",
        len(expected_case_ids)
    )


    # --------------------------------------------------
    # SOLUTION CANDIDATES
    # --------------------------------------------------

    cursor.execute(
        D5_SOLUTION_QUERY
    )


    solution_rows = (
        cursor.fetchall()
    )


    if not solution_rows:

        if expected_case_ids:

            raise ValueError(
                "D5'e ulaşmış vakalar var ancak "
                "kalıcı çözüm adayı bulunamadı."
            )


        return 0


    # --------------------------------------------------
    # TECHNICAL OWNERS
    # --------------------------------------------------

    technical_owners = (
        get_d5_technical_owners()
    )


    # --------------------------------------------------
    # CHOOSE BEST SOLUTION FOR EACH CASE
    # --------------------------------------------------
    #
    # SQL sıralaması:
    #
    # recommendation_score DESC
    # effectiveness_score DESC
    # confidence_score DESC
    # solution_name ASC
    #
    # Bu nedenle her case için ilk satır
    # en uygun kalıcı çözüm adayıdır.
    #
    # TRIZ guidance aynı case/root cause için
    # bütün seçilmiş contradiction sonuçlarını
    # tek metinde taşır.
    #
    # --------------------------------------------------

    selected_solutions = {}


    for row in solution_rows:

        case_id = row[0]


        if (
            case_id
            not in selected_solutions
        ):

            selected_solutions[
                case_id
            ] = row


    selected_case_ids = set(
        selected_solutions.keys()
    )


    # --------------------------------------------------
    # MISSING SOLUTION CONTROL
    # --------------------------------------------------

    missing_solution_cases = (
        expected_case_ids
        - selected_case_ids
    )


    if missing_solution_cases:

        raise ValueError(
            "Bazı D5 vakaları için "
            "çözüm bulunamadı. Case ID'ler: "
            f"{sorted(missing_solution_cases)}"
        )


    # --------------------------------------------------
    # ACTION GENERATION
    # --------------------------------------------------

    action_count = 0


    for case_id in sorted(
        selected_solutions
    ):

        row = (
            selected_solutions[
                case_id
            ]
        )


        (
            case_id,
            complaint_id,
            root_cause_id,
            root_cause_name,
            triz_guidance,
            max_triz_relevance,
            confidence_score,
            solution_id,
            solution_name,
            solution_type,
            solution_description,
            effectiveness_score,
            recommendation_score,
            step_status,
            started_date,
            completed_date
        ) = row


        # --------------------------------------------------
        # TRIZ GUIDANCE CONTROL
        # --------------------------------------------------

        if not triz_guidance:

            raise ValueError(
                "D5 için seçilmiş TRIZ yönlendirmesi "
                "bulunamadı. "
                f"Case ID: {case_id}"
            )


        # --------------------------------------------------
        # OWNER
        # --------------------------------------------------

        if (
            case_id
            not in technical_owners
        ):

            raise ValueError(
                "D5 teknik aksiyon sahibi "
                "bulunamadı. "
                f"Case ID: {case_id}"
            )


        owner_role = (
            technical_owners[
                case_id
            ]
        )


        # --------------------------------------------------
        # ACTION STATUS
        # --------------------------------------------------

        action_status = (
            get_d5_action_status(
                step_status
            )
        )


        # --------------------------------------------------
        # ACTION DESCRIPTION
        # --------------------------------------------------

        action_description = (
            build_d5_action_description(

                solution_name,

                solution_description,

                triz_guidance
            )
        )


        # --------------------------------------------------
        # VERIFICATION
        # --------------------------------------------------
        #
        # D5:
        # kalıcı düzeltici aksiyonu seçer ve uygular.
        #
        # D6:
        # aksiyonun etkinliğini doğrular.
        #
        # Bu nedenle D5 oluşturulduğunda
        # verification_status = Bekliyor.
        #
        # --------------------------------------------------

        verification_status = (
            "Bekliyor"
        )


        verification_note = (
            build_verification_note(
                action_status
            )
        )


        # --------------------------------------------------
        # INSERT ACTION
        # --------------------------------------------------

        cursor.execute("""
            INSERT INTO eight_d_actions (

                case_id,

                discipline_code,

                action_type,

                action_description,

                owner_role,

                planned_date,

                completion_date,

                action_status,

                solution_id,

                verification_status,

                verification_note
            )

            VALUES (
                ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?
            )
        """, (

            case_id,

            "D5",

            "Kalıcı Düzeltici Aksiyon",

            action_description,

            owner_role,

            started_date,

            completed_date,

            action_status,

            solution_id,

            verification_status,

            verification_note
        ))


        action_count += 1


        # --------------------------------------------------
        # INFORMATION
        # --------------------------------------------------

        print(
            "\nCase:",
            case_id,
            "| Complaint:",
            complaint_id
        )


        print(
            "Primary Root Cause:",
            root_cause_name
        )


        print(
            "TRIZ Guidance:",
            triz_guidance
        )


        print(
            "Max TRIZ Relevance:",
            round(
                max_triz_relevance,
                4
            )
        )


        print(
            "Selected Solution:",
            solution_name
        )


        print(
            "Solution Type:",
            solution_type
        )


        print(
            "Effectiveness:",
            effectiveness_score
        )


        print(
            "Confidence:",
            confidence_score
        )


        print(
            "Recommendation Score:",
            recommendation_score
        )


        print(
            "Owner:",
            owner_role
        )


        print(
            "Action Status:",
            action_status
        )


    return action_count

# --------------------------------------------------
# VALIDATE SELECTED TRIZ RESULTS
# --------------------------------------------------

def validate_selected_triz_results():

    # --------------------------------------------------
    # PORTFOLIO FLAG CONSISTENCY
    # --------------------------------------------------

    cursor.execute("""
        SELECT

            case_id,

            root_cause_id,

            contradiction_code,

            principle_id,

            selection_status,

            is_selected

        FROM eight_d_triz_analysis

        WHERE

            (
                selection_status IN (
                    'PRIMARY',
                    'SUPPORTING'
                )

                AND is_selected <> 1
            )

            OR

            (
                selection_status = 'CANDIDATE'

                AND is_selected <> 0
            )
    """)


    inconsistent_flags = (
        cursor.fetchall()
    )


    if inconsistent_flags:

        raise ValueError(
            "TRIZ portfolio selection_status ve "
            "is_selected alanları uyumsuz. "
            f"Kayıtlar: {inconsistent_flags}"
        )


    # --------------------------------------------------
    # EXACTLY ONE PRIMARY PER CONTRADICTION
    # --------------------------------------------------

    cursor.execute("""
        SELECT

            case_id,

            root_cause_id,

            contradiction_code,

            SUM(
                CASE
                    WHEN selection_status = 'PRIMARY'
                    THEN 1
                    ELSE 0
                END
            ) AS primary_count

        FROM eight_d_triz_analysis

        GROUP BY

            case_id,

            root_cause_id,

            contradiction_code

        HAVING
            primary_count <> 1
    """)


    invalid_primary_groups = (
        cursor.fetchall()
    )


    if invalid_primary_groups:

        raise ValueError(
            "Her vaka/kök neden/contradiction için "
            "tam olarak bir PRIMARY TRIZ prensibi "
            "bulunmalıdır. "
            f"Kayıtlar: {invalid_primary_groups}"
        )


    # --------------------------------------------------
    # MAXIMUM TWO SUPPORTING PRINCIPLES
    # --------------------------------------------------

    cursor.execute("""
        SELECT

            case_id,

            root_cause_id,

            contradiction_code,

            SUM(
                CASE
                    WHEN selection_status = 'SUPPORTING'
                    THEN 1
                    ELSE 0
                END
            ) AS supporting_count

        FROM eight_d_triz_analysis

        GROUP BY

            case_id,

            root_cause_id,

            contradiction_code

        HAVING
            supporting_count > 2
    """)


    invalid_supporting_groups = (
        cursor.fetchall()
    )


    if invalid_supporting_groups:

        raise ValueError(
            "Bir contradiction için en fazla iki "
            "SUPPORTING TRIZ prensibi bulunabilir. "
            f"Kayıtlar: {invalid_supporting_groups}"
        )


    # --------------------------------------------------
    # RANK UNIQUENESS
    # --------------------------------------------------

    cursor.execute("""
        SELECT

            case_id,

            root_cause_id,

            contradiction_code,

            principle_rank,

            COUNT(*) AS rank_count

        FROM eight_d_triz_analysis

        GROUP BY

            case_id,

            root_cause_id,

            contradiction_code,

            principle_rank

        HAVING
            COUNT(*) > 1
    """)


    duplicate_ranks = (
        cursor.fetchall()
    )


    if duplicate_ranks:

        raise ValueError(
            "Aynı contradiction içinde tekrarlanan "
            "TRIZ principle_rank bulundu. "
            f"Kayıtlar: {duplicate_ranks}"
        )


    # --------------------------------------------------
    # SELECTED TRIZ EXISTENCE CONTROL
    # --------------------------------------------------

    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_triz_analysis

        WHERE

            is_selected = 1

            AND selection_status IN (
                'PRIMARY',
                'SUPPORTING'
            )
    """)


    selected_count = (
        cursor.fetchone()[0]
    )


    if selected_count == 0:

        raise ValueError(
            "D5 üretimi için aktif "
            "TRIZ portfolio sonucu bulunamadı."
        )


    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_triz_analysis

        WHERE
            selection_status = 'PRIMARY'
    """)


    primary_count = (
        cursor.fetchone()[0]
    )


    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_triz_analysis

        WHERE
            selection_status = 'SUPPORTING'
    """)


    supporting_count = (
        cursor.fetchone()[0]
    )


    print(
        "\nTRIZ V2.1 portfolio kontrolü başarılı."
    )


    print(
        "PRIMARY yaklaşım sayısı:",
        primary_count
    )


    print(
        "SUPPORTING yaklaşım sayısı:",
        supporting_count
    )


    print(
        "D5 için aktif TRIZ yaklaşımı:",
        selected_count
    )


# --------------------------------------------------
# MAIN
# --------------------------------------------------

try:

    # --------------------------------------------------
    # VALIDATE TRIZ RESULTS
    # --------------------------------------------------

    validate_selected_triz_results()

    # --------------------------------------------------
    # ONLY CLEAR D5 ACTIONS
    # --------------------------------------------------

    clear_existing_d5_action_data()


    # --------------------------------------------------
    # GENERATE
    # --------------------------------------------------

    generated_action_count = (
        generate_d5_actions()
    )


    # --------------------------------------------------
    # COMMIT
    # --------------------------------------------------

    conn.commit()


    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    print(
        "\nD5 kalıcı düzeltici aksiyon "
        "üretimi tamamlandı."
    )


    print(
        "Oluşturulan D5 aksiyon sayısı:",
        generated_action_count
    )


    cursor.execute("""
        SELECT
            action_status,
            COUNT(*)

        FROM eight_d_actions

        WHERE
            discipline_code = 'D5'

        GROUP BY
            action_status

        ORDER BY
            action_status
    """)


    print(
        "\nD5 aksiyon durum dağılımı:"
    )


    for (
        action_status,
        action_count
    ) in cursor.fetchall():

        print(
            "-",
            action_status,
            ":",
            action_count
        )


    cursor.execute("""
        SELECT COUNT(DISTINCT case_id)

        FROM eight_d_actions

        WHERE
            discipline_code = 'D5'
            AND solution_id IS NOT NULL
    """)


    cases_with_solution = (
        cursor.fetchone()[0]
    )


    print(
        "\nÇözüm atanmış D5 vaka sayısı:",
        cases_with_solution
    )


    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_actions

        WHERE
            discipline_code = 'D5'
            AND verification_status = 'Bekliyor'
    """)


    waiting_verification_count = (
        cursor.fetchone()[0]
    )


    print(
        "D6 doğrulaması bekleyen aksiyon sayısı:",
        waiting_verification_count
    )


except Exception as error:

    conn.rollback()


    print(
        "\nD5 kalıcı düzeltici aksiyon "
        "üretilemedi."
    )


    print(
        "Hata:",
        error
    )


finally:

    conn.close()
