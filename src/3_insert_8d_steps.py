# --------------------------------------------------
# KUTUPHANELER
# --------------------------------------------------

import sqlite3

from datetime import date, timedelta
from pathlib import Path

from project_config import REFERENCE_DATE


# --------------------------------------------------
# DATABASE PATH
# --------------------------------------------------

project_folder = Path(__file__).resolve().parent.parent

database_path = (
    project_folder
    / "database"
    / "field_complaints.db"
)


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

conn = sqlite3.connect(database_path)

cursor = conn.cursor()

cursor.execute(
    "PRAGMA foreign_keys = ON"
)

# --------------------------------------------------
# 8D DISCIPLINES
# --------------------------------------------------

DISCIPLINE_CODES = [
    "D1",
    "D2",
    "D3",
    "D4",
    "D5",
    "D6",
    "D7",
    "D8"
]

# --------------------------------------------------
# 8D STEP DESCRIPTIONS
# --------------------------------------------------

STEP_DESCRIPTIONS = {

    "D1": (
        "Problemin çözümü için gerekli "
        "8D ekibinin oluşturulması."
    ),

    "D2": (
        "Şikâyet, araç ve arıza bilgileri kullanılarak "
        "problemin detaylı şekilde tanımlanması."
    ),

    "D3": (
        "Problemin etkisini sınırlandırmak için "
        "geçici aksiyonların belirlenmesi."
    ),

    "D4": (
        "Problemin olası kök nedenlerinin "
        "analiz edilmesi."
    ),

    "D5": (
        "Doğrulanan kök nedene yönelik kalıcı "
        "düzeltici aksiyonun seçilmesi."
    ),

    "D6": (
        "Kalıcı düzeltici aksiyonun uygulanması "
        "ve etkinliğinin doğrulanması."
    ),

    "D7": (
        "Problemin tekrarını önlemek amacıyla "
        "önleyici aksiyonların belirlenmesi."
    ),

    "D8": (
        "8D çalışmasının sonuçlandırılması "
        "ve vakanın kapatılması."
    )
}

# --------------------------------------------------
# DATE CONVERSION
# --------------------------------------------------

def parse_date(
    date_value
):

    if date_value is None:
        return None

    return date.fromisoformat(
        date_value
    )

# --------------------------------------------------
# BUILD 8D STEP DATES
# --------------------------------------------------

def build_step_dates(
    case_open_date,
    current_discipline,
    case_status,
    closure_date
):

    case_open_date = parse_date(
        case_open_date
    )

    closure_date = parse_date(
        closure_date
    )

    current_index = (
        DISCIPLINE_CODES.index(
            current_discipline
        )
    )


    if case_status == "Kapatıldı":

        process_end_date = (
            closure_date
        )

        reached_step_count = 8

    else:

        process_end_date = (
            REFERENCE_DATE
        )

        reached_step_count = (
            current_index + 1
        )


    total_process_days = (
        process_end_date
        - case_open_date
    ).days


    if total_process_days < 0:

        raise ValueError(
            "8D süreç bitiş tarihi "
            "başlangıç tarihinden önce."
        )


    step_dates = {}


    for index, discipline_code in enumerate( # enumerate() 2 li tuple halince cevirir
        DISCIPLINE_CODES
    ):

        if index >= reached_step_count:

            step_dates[
                discipline_code
            ] = (
                None,
                None
            )

            continue


        start_offset = round(
            total_process_days
            * index
            / reached_step_count
        )

        step_start_date = (
            case_open_date
            + timedelta(
                days=start_offset
            )
        )


        if (
            case_status != "Kapatıldı"
            and index == current_index
        ):

            step_completed_date = None

        else:

            end_offset = round(
                total_process_days
                * (index + 1)
                / reached_step_count
            )

            step_completed_date = (
                case_open_date
                + timedelta(
                    days=end_offset
                )
            )


        step_dates[
            discipline_code
        ] = (
            step_start_date.isoformat(),

            step_completed_date.isoformat()
            if step_completed_date
            else None
        )


    return step_dates
#!!!!

# --------------------------------------------------
# CLEAR EXISTING STEP DATA
# --------------------------------------------------

def clear_existing_step_data():

    # Step kayıtları D4/TRIZ ve aksiyon tablolarının parent'ıdır.
    # Step'ler yeniden üretilecekse downstream kayıtlar önce temizlenir.
    cursor.execute("DELETE FROM eight_d_triz_case_portfolio")
    cursor.execute("DELETE FROM eight_d_triz_analysis")
    cursor.execute("DELETE FROM eight_d_root_cause_analysis")
    cursor.execute("DELETE FROM eight_d_actions")
    cursor.execute("DELETE FROM eight_d_steps")

    cursor.execute("""
        DELETE FROM sqlite_sequence
        WHERE name IN (
            'eight_d_actions',
            'eight_d_root_cause_analysis',
            'eight_d_triz_analysis',
            'eight_d_triz_case_portfolio'
        )
    """)


# --------------------------------------------------
# READ 8D CASES
# --------------------------------------------------

cases_query = """
SELECT
    case_id,
    case_open_date,
    current_discipline,
    case_status,
    closure_date

FROM eight_d_cases

ORDER BY case_id;
"""
# --------------------------------------------------
# BUILD STEP STATUSES
# --------------------------------------------------

def build_step_statuses(
    current_discipline,
    case_status
):

    current_index = (
        DISCIPLINE_CODES.index(
            current_discipline
        )
    )

    step_statuses = []

    for index, discipline_code in enumerate(
        DISCIPLINE_CODES
    ):

        if case_status == "Kapatıldı":

            step_status = "Tamamlandı"

        elif index < current_index:

            step_status = "Tamamlandı"

        elif index == current_index:

            step_status = "Devam Ediyor"

        else:

            step_status = "Başlanmadı"

        step_statuses.append(
            (
                discipline_code,
                step_status
            )
        )

    return step_statuses

# --------------------------------------------------
# BUILD STEP NOTE
# --------------------------------------------------

def build_step_note(
    discipline_code,
    step_status
):

    description = (
        STEP_DESCRIPTIONS[
            discipline_code
        ]
    )

    if step_status == "Tamamlandı":

        return (
            description
            + " Adım tamamlandı."
        )

    if step_status == "Devam Ediyor":

        return (
            description
            + " Çalışma devam ediyor."
        )

    if step_status == "Başlanmadı":

        return (
            description
            + " Adım henüz başlatılmadı."
        )

    raise ValueError(
        "Bilinmeyen step status: "
        f"{step_status}"
    )
# --------------------------------------------------
# GENERATE 8D STEPS
# --------------------------------------------------

def generate_8d_steps():

    cursor.execute(
        cases_query
    )

    cases = (
        cursor.fetchall()
    )

    print(
        "\n8D vaka sayısı:",
        len(cases)
    )

    if len(cases) != 120:

        raise ValueError(
            "120 adet 8D vaka bekleniyordu. "
            f"Mevcut: {len(cases)}"
        )

    step_count = 0

    for case in cases:

        (
            case_id,
            case_open_date,
            current_discipline,
            case_status,
            closure_date
        ) = case

        step_statuses = (
            build_step_statuses(
                current_discipline,
                case_status
            )
        )

        step_dates = (
            build_step_dates(
                case_open_date,
                current_discipline,
                case_status,
                closure_date
            )
        )

        for (
            discipline_code,
            step_status
        ) in step_statuses:

            (
                started_date,
                completed_date
            ) = step_dates[
                discipline_code
            ]

            step_note = (
                build_step_note(
                    discipline_code,
                    step_status
                )
            )

            cursor.execute("""
                INSERT INTO eight_d_steps (
                    case_id,
                    discipline_code,
                    step_status,
                    started_date,
                    completed_date,
                    notes
                )
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                case_id,
                discipline_code,
                step_status,
                started_date,
                completed_date,
                step_note
            ))

            step_count += 1
            
    return step_count

# --------------------------------------------------
# MAIN
# --------------------------------------------------

try:

    clear_existing_step_data()

    generated_step_count = (
        generate_8d_steps()
    )

    conn.commit()

    print(
        "\n8D adım üretimi tamamlandı."
    )

    print(
        "Oluşturulan 8D adım sayısı:",
        generated_step_count
    )


except Exception:

    conn.rollback()

    raise


finally:

    conn.close()
