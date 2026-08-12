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
# ENSURE D8 COLUMNS
# --------------------------------------------------
#
# Mevcut veritabanı daha önce oluşturulduğu için
# database_setup.py değişikliği tek başına mevcut
# .db dosyasına yeni sütun eklemez.
#
# Bu nedenle migration burada yapılır.
#
# --------------------------------------------------

def ensure_d8_schema():

    cursor.execute("""
        PRAGMA table_info(
            eight_d_cases
        )
    """)

    existing_columns = {
        row[1]
        for row in cursor.fetchall()
    }


    required_columns = {

        "closure_summary": "TEXT",

        "team_recognition_note": "TEXT"
    }


    for (
        column_name,
        column_definition
    ) in required_columns.items():

        if column_name not in existing_columns:

            cursor.execute(
                f"""
                ALTER TABLE eight_d_cases
                ADD COLUMN {column_name}
                {column_definition}
                """
            )


# --------------------------------------------------
# CLEAR EXISTING D8 GENERATED DATA
# --------------------------------------------------

def clear_existing_d8_data():

    cursor.execute("""
        UPDATE eight_d_cases

        SET
            closure_summary = NULL,
            team_recognition_note = NULL

        WHERE
            current_discipline = 'D8'
    """)


    cursor.execute("""
        UPDATE eight_d_steps

        SET notes = NULL

        WHERE
            discipline_code = 'D8'
    """)


# --------------------------------------------------
# D8 CLOSURE QUERY
# --------------------------------------------------
#
# Bir vaka D8 kapanışına ancak:
#
# 1. Vaka D8'de ve kapalıysa,
# 2. D8 tamamlandıysa,
# 3. D4 primary root cause doğrulandıysa,
# 4. D5 kalıcı aksiyon tamamlandıysa,
# 5. D6 başarıyla doğrulandıysa,
# 6. D7 önleyici aksiyon tamamlandıysa
#
# alınır.
#
# --------------------------------------------------

D8_QUERY = """
SELECT

    edc.case_id,

    edc.complaint_id,

    edc.case_open_date,

    edc.closure_date,

    c.status,

    cc.category_name,

    fm.failure_mode_name,

    rc.root_cause_name,

    d5.action_description,

    s.solution_name,

    d6.verification_method,

    d6.acceptance_criterion,

    d6.verification_status,

    d7.action_description,

    d8.step_status,

    d8.started_date,

    d8.completed_date


FROM eight_d_cases AS edc


JOIN complaints AS c

    ON c.complaint_id =
        edc.complaint_id


JOIN complaint_categories AS cc

    ON cc.category_id =
        c.category_id


JOIN failure_modes AS fm

    ON fm.failure_mode_id =
        c.failure_mode_id


JOIN eight_d_root_cause_analysis AS rca

    ON rca.case_id =
        edc.case_id

    AND rca.verification_status =
        'Doğrulandı'

    AND rca.is_primary_root_cause = 1


JOIN root_causes AS rc

    ON rc.root_cause_id =
        rca.root_cause_id


JOIN eight_d_actions AS d5

    ON d5.case_id =
        edc.case_id

    AND d5.discipline_code =
        'D5'

    AND d5.action_type =
        'Kalıcı Düzeltici Aksiyon'


JOIN solutions AS s

    ON s.solution_id =
        d5.solution_id


JOIN eight_d_actions AS d6

    ON d6.case_id =
        edc.case_id

    AND d6.discipline_code =
        'D6'

    AND d6.action_type =
        'Doğrulama Aksiyonu'


JOIN eight_d_actions AS d7

    ON d7.case_id =
        edc.case_id

    AND d7.discipline_code =
        'D7'

    AND d7.action_type =
        'Önleyici Aksiyon'


JOIN eight_d_steps AS d8

    ON d8.case_id =
        edc.case_id

    AND d8.discipline_code =
        'D8'


WHERE

    edc.current_discipline = 'D8'

    AND edc.case_status = 'Kapatıldı'

    AND edc.closure_date IS NOT NULL

    AND c.status = 'Çözüldü'

    AND d5.action_status =
        'Tamamlandı'

    AND d6.action_status =
        'Tamamlandı'

    AND d6.verification_status =
        'Başarılı'

    AND d7.action_status =
        'Tamamlandı'

    AND d8.step_status =
        'Tamamlandı'


ORDER BY
    edc.case_id;
"""


# --------------------------------------------------
# GET TEAM MEMBERS
# --------------------------------------------------

def get_case_team(
    case_id
):

    cursor.execute("""
        SELECT

            department_name,
            role_name,
            is_team_lead

        FROM eight_d_team_members

        WHERE
            case_id = ?

        ORDER BY
            is_team_lead DESC,
            department_name,
            role_name
    """, (
        case_id,
    ))


    return (
        cursor.fetchall()
    )


# --------------------------------------------------
# BUILD CLOSURE SUMMARY
# --------------------------------------------------

def build_closure_summary(
    failure_mode_name,
    root_cause_name,
    solution_name,
    acceptance_criterion,
    preventive_action
):

    preventive_action = (
        preventive_action
        .strip()
        .rstrip(".")
    )


    return (

        f"{failure_mode_name}: "

        f"Yapılan kök neden analizi sonucunda "
        f"'{root_cause_name}' birincil kök neden "
        f"olarak doğrulandı. "

        f"Kalıcı düzeltici çözüm olarak "
        f"'{solution_name}' uygulandı ve D6 "
        f"doğrulamasında tanımlanan kabul kriterinin "
        f"sağlandığı doğrulandı. "

        f"Problemin tekrarını önlemek amacıyla "
        f"{preventive_action.lower()}. "

        f"8D süreci tamamlanarak vaka kapatıldı."
    )


# --------------------------------------------------
# BUILD TEAM RECOGNITION NOTE
# --------------------------------------------------

def build_team_recognition_note(
    team_members
):

    if not team_members:

        raise ValueError(
            "D8 için takım üyesi bulunamadı."
        )


    team_lead = None

    supporting_departments = []


    for (
        department_name,
        role_name,
        is_team_lead
    ) in team_members:


        if is_team_lead == 1:

            if team_lead is not None:

                raise ValueError(
                    "Bir vaka için birden fazla "
                    "8D takım lideri bulundu."
                )


            team_lead = (
                role_name
            )


        else:

            if (
                department_name
                not in supporting_departments
            ):

                supporting_departments.append(
                    department_name
                )


    if team_lead is None:

        raise ValueError(
            "D8 için takım lideri bulunamadı."
        )


    if supporting_departments:

        department_text = (
            ", ".join(
                supporting_departments
            )
        )


        return (

            f"{team_lead} liderliğinde yürütülen "
            f"8D çalışmasında {department_text} "
            f"ekiplerinin kök neden analizi, çözüm "
            f"uygulaması, doğrulama ve tekrar önleme "
            f"aşamalarındaki katkıları kayıt altına "
            f"alınmıştır."
        )


    return (

        f"{team_lead} liderliğinde yürütülen "
        f"8D çalışmasının teknik analiz, çözüm, "
        f"doğrulama ve tekrar önleme adımları "
        f"tamamlanmıştır."
    )


# --------------------------------------------------
# BUILD D8 STEP NOTE
# --------------------------------------------------

def build_d8_step_note(
    root_cause_name,
    solution_name
):

    return (

        f"Birincil kök neden '{root_cause_name}' için "
        f"uygulanan '{solution_name}' kalıcı çözümünün "
        f"etkinliği doğrulanmış, D7 önleyici aksiyonu "
        f"tamamlanmış ve 8D vakası kapatılmıştır."
    )


# --------------------------------------------------
# CLEAN D7 PREVENTIVE ACTION TEXT
# --------------------------------------------------

def clean_d7_preventive_action(
    root_cause_name,
    action_description
):

    if action_description is None:

        raise ValueError(
            "D8 için D7 önleyici aksiyon açıklaması "
            "bulunamadı."
        )


    action_description = (
        action_description
        .strip()
    )


    expected_prefix = (
        f"{root_cause_name}:"
    )


    if action_description.startswith(
        expected_prefix
    ):

        action_description = (
            action_description[
                len(expected_prefix):
            ]
            .strip()
        )


    return action_description


# --------------------------------------------------
# GENERATE D8 CLOSURE DATA
# --------------------------------------------------

def generate_d8_closure_data():

    cursor.execute(
        D8_QUERY
    )


    d8_rows = (
        cursor.fetchall()
    )


    print(
        "\nD8 kapanışına uygun vaka sayısı:",
        len(d8_rows)
    )


    closure_count = 0


    processed_case_ids = set()


    for row in d8_rows:

        (
            case_id,
            complaint_id,
            case_open_date,
            closure_date,
            complaint_status,
            category_name,
            failure_mode_name,
            root_cause_name,
            d5_action_description,
            solution_name,
            verification_method,
            acceptance_criterion,
            verification_status,
            d7_action_description,
            d8_step_status,
            d8_started_date,
            d8_completed_date
        ) = row


        # --------------------------------------------------
        # DUPLICATE CASE CONTROL
        # --------------------------------------------------

        if case_id in processed_case_ids:

            raise ValueError(
                "D8 kapanış sorgusu aynı vaka için "
                "birden fazla satır üretti. "
                f"Case ID: {case_id}"
            )


        processed_case_ids.add(
            case_id
        )


        # --------------------------------------------------
        # BASIC VALIDATION
        # --------------------------------------------------

        if verification_status != "Başarılı":

            raise ValueError(
                "D8'e ulaşmış vaka için "
                "D6 doğrulaması başarılı değil. "
                f"Case ID: {case_id}"
            )


        if acceptance_criterion is None:

            raise ValueError(
                "D8'e ulaşmış vaka için "
                "D6 kabul kriteri bulunamadı. "
                f"Case ID: {case_id}"
            )


        if d7_action_description is None:

            raise ValueError(
                "D8'e ulaşmış vaka için "
                "D7 önleyici aksiyonu bulunamadı. "
                f"Case ID: {case_id}"
            )


        # --------------------------------------------------
        # TEAM
        # --------------------------------------------------

        team_members = (
            get_case_team(
                case_id
            )
        )


        # --------------------------------------------------
        # CLEAN D7 PREVENTIVE ACTION
        # --------------------------------------------------

        preventive_action = (
            clean_d7_preventive_action(

                root_cause_name,

                d7_action_description
            )
        )


        # --------------------------------------------------
        # CLOSURE SUMMARY
        # --------------------------------------------------

        closure_summary = (
            build_closure_summary(

                failure_mode_name,

                root_cause_name,

                solution_name,

                acceptance_criterion,

                preventive_action
            )
        )


        # --------------------------------------------------
        # TEAM RECOGNITION
        # --------------------------------------------------

        team_recognition_note = (
            build_team_recognition_note(
                team_members
            )
        )


        # --------------------------------------------------
        # D8 STEP NOTE
        # --------------------------------------------------

        d8_note = (
            build_d8_step_note(

                root_cause_name,

                solution_name
            )
        )


        # --------------------------------------------------
        # UPDATE 8D CASE
        # --------------------------------------------------

        cursor.execute("""
            UPDATE eight_d_cases

            SET

                closure_summary = ?,

                team_recognition_note = ?,

                stage_summary = ?

            WHERE
                case_id = ?
        """, (

            closure_summary,

            team_recognition_note,

            (
                "8D süreci tamamlandı; kalıcı çözüm "
                "başarıyla doğrulandı, tekrar önleyici "
                "aksiyon tamamlandı ve vaka kapatıldı."
            ),

            case_id
        ))


        # --------------------------------------------------
        # UPDATE D8 STEP NOTE
        # --------------------------------------------------

        cursor.execute("""
            UPDATE eight_d_steps

            SET
                notes = ?

            WHERE
                case_id = ?

                AND discipline_code = 'D8'
        """, (

            d8_note,

            case_id
        ))


        closure_count += 1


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
            "Category:",
            category_name
        )

        print(
            "Failure Mode:",
            failure_mode_name
        )

        print(
            "Primary Root Cause:",
            root_cause_name
        )

        print(
            "Permanent Solution:",
            solution_name
        )

        print(
            "D6 Verification:",
            verification_status
        )

        print(
            "D8 Status:",
            d8_step_status
        )

        print(
            "Closure Date:",
            closure_date
        )


    return closure_count


# --------------------------------------------------
# MAIN
# --------------------------------------------------

try:

    # --------------------------------------------------
    # ENSURE D8 COLUMNS
    # --------------------------------------------------

    ensure_d8_schema()


    # --------------------------------------------------
    # CLEAR OLD GENERATED D8 DATA
    # --------------------------------------------------

    clear_existing_d8_data()


    # --------------------------------------------------
    # GENERATE D8
    # --------------------------------------------------

    generated_closure_count = (
        generate_d8_closure_data()
    )


    # --------------------------------------------------
    # COMMIT
    # --------------------------------------------------

    conn.commit()


    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    print(
        "\nD8 kapanış verileri oluşturuldu."
    )


    print(
        "Oluşturulan D8 kapanış sayısı:",
        generated_closure_count
    )


    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_cases

        WHERE
            current_discipline = 'D8'

            AND case_status = 'Kapatıldı'

            AND closure_summary IS NOT NULL

            AND team_recognition_note IS NOT NULL
    """)


    completed_closure_count = (
        cursor.fetchone()[0]
    )


    print(
        "Tam kapanış verisine sahip vaka sayısı:",
        completed_closure_count
    )


    # --------------------------------------------------
    # MISSING DATA CONTROL
    # --------------------------------------------------

    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_cases

        WHERE
            current_discipline = 'D8'

            AND case_status = 'Kapatıldı'

            AND (
                closure_date IS NULL
                OR closure_summary IS NULL
                OR team_recognition_note IS NULL
            )
    """)


    missing_closure_data_count = (
        cursor.fetchone()[0]
    )


    print(
        "Eksik D8 kapanış verisi:",
        missing_closure_data_count
    )


    if missing_closure_data_count != 0:

        raise ValueError(
            "Kapatılmış D8 vakalarında eksik "
            "kapanış verisi bulundu. "
            f"Eksik vaka sayısı: "
            f"{missing_closure_data_count}"
        )


    if (
        completed_closure_count
        != generated_closure_count
    ):

        raise ValueError(
            "D8 oluşturulan kapanış sayısı ile "
            "tam kapanış verisine sahip vaka sayısı "
            "uyuşmuyor. "
            f"Generated: {generated_closure_count}, "
            f"Complete: {completed_closure_count}"
        )


except Exception as error:

    conn.rollback()


    print(
        "\nD8 kapanış verileri "
        "oluşturulamadı."
    )


    print(
        "Hata:",
        error
    )


finally:

    conn.close()
