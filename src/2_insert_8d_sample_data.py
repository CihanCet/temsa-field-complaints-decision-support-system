# --------------------------------------------------
# KUTUPHANELER
# --------------------------------------------------

import random
import sqlite3
from pathlib import Path

from datetime import date

from project_config import (
    RANDOM_SEED,
    REFERENCE_DATE
)

# tarihe dönüstüren fonksiyon
def parse_date(
    date_value
):
    if date_value is None:
        return None

    return date.fromisoformat(
        date_value
        )

# --------------------------------------------------
# RANDOM SEED
# --------------------------------------------------

random.seed(
    RANDOM_SEED + 8
)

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
# CLEAR EXISTING 8D DATA
# --------------------------------------------------

def clear_existing_8d_data():

    # eight_d_steps ve eight_d_cases parent tablolardır.
    # Proje daha önce D4/TRIZ/D5-D8 aşamalarına kadar üretildiyse
    # bu child veriler önce temizlenmelidir.
    cursor.execute("DELETE FROM eight_d_triz_case_portfolio")
    cursor.execute("DELETE FROM eight_d_triz_analysis")
    cursor.execute("DELETE FROM eight_d_root_cause_analysis")

    cursor.execute("DELETE FROM eight_d_assessments")
    cursor.execute("DELETE FROM eight_d_actions")
    cursor.execute("DELETE FROM eight_d_team_members")
    cursor.execute("DELETE FROM eight_d_steps")
    cursor.execute("DELETE FROM eight_d_cases")

    # AUTOINCREMENT sayaçlarını sıfırla
    cursor.execute("""
        DELETE FROM sqlite_sequence
        WHERE name IN (
            'eight_d_cases',
            'eight_d_team_members',
            'eight_d_actions',
            'eight_d_assessments',
            'eight_d_root_cause_analysis',
            'eight_d_triz_analysis',
            'eight_d_triz_case_portfolio'
        )
    """)


# --------------------------------------------------
# COMPLAINTS FOR 8D
# --------------------------------------------------

complaints_query = """
SELECT
    complaint_id,
    complaint_date,
    resolution_date,
    severity_level,
    status,
    complaint_description

FROM complaints

ORDER BY complaint_id;
"""

# --------------------------------------------------
# DETERMINE 8D PROGRESS
# --------------------------------------------------

# öncesinde 8D icin status ile ayni gruplari kullanalim

def get_complaint_age_group(
    complaint_age_days
):

    if complaint_age_days <= 15:
        return "0-15"

    if complaint_age_days <= 45:
        return "16-45"

    if complaint_age_days <= 90:
        return "46-90"

    if complaint_age_days <= 180:
        return "91-180"

    return "180+"

# dogrulama bekleyenlerin 8d dagilimini belirleme

VALIDATION_WAITING_8D_WEIGHTS = {

    "0-15": {

        "Yüksek": {
            "D1": 15,
            "D2": 35,
            "D3": 50
        },

        "Orta": {
            "D1": 30,
            "D2": 45,
            "D3": 25
        },

        "Düşük": {
            "D1": 45,
            "D2": 40,
            "D3": 15
        }
    },


    "16-45": {

        "Yüksek": {
            "D1": 5,
            "D2": 25,
            "D3": 70
        },

        "Orta": {
            "D1": 15,
            "D2": 40,
            "D3": 45
        },

        "Düşük": {
            "D1": 30,
            "D2": 45,
            "D3": 25
        }
    },


    "46-90": {

        "Yüksek": {
            "D1": 0,
            "D2": 15,
            "D3": 85
        },

        "Orta": {
            "D1": 5,
            "D2": 30,
            "D3": 65
        },

        "Düşük": {
            "D1": 15,
            "D2": 40,
            "D3": 45
        }
    },


    "91-180": {

        "Yüksek": {
            "D1": 0,
            "D2": 10,
            "D3": 90
        },

        "Orta": {
            "D1": 0,
            "D2": 20,
            "D3": 80
        },

        "Düşük": {
            "D1": 5,
            "D2": 30,
            "D3": 65
        }
    },


    "180+": {

        "Yüksek": {
            "D1": 0,
            "D2": 5,
            "D3": 95
        },

        "Orta": {
            "D1": 0,
            "D2": 10,
            "D3": 90
        },

        "Düşük": {
            "D1": 0,
            "D2": 20,
            "D3": 80
        }
    }
}

# incelenenlerin 8D dagilimlarini belirleme

UNDER_INVESTIGATION_8D_WEIGHTS = {

    "0-15": {

        "Yüksek": {
            "D4": 15,
            "D5": 25,
            "D6": 35,
            "D7": 25
        },

        "Orta": {
            "D4": 35,
            "D5": 30,
            "D6": 25,
            "D7": 10
        },

        "Düşük": {
            "D4": 50,
            "D5": 30,
            "D6": 15,
            "D7": 5
        }
    },


    "16-45": {

        "Yüksek": {
            "D4": 10,
            "D5": 20,
            "D6": 35,
            "D7": 35
        },

        "Orta": {
            "D4": 20,
            "D5": 30,
            "D6": 30,
            "D7": 20
        },

        "Düşük": {
            "D4": 35,
            "D5": 35,
            "D6": 20,
            "D7": 10
        }
    },


    "46-90": {

        "Yüksek": {
            "D4": 5,
            "D5": 15,
            "D6": 30,
            "D7": 50
        },

        "Orta": {
            "D4": 10,
            "D5": 25,
            "D6": 35,
            "D7": 30
        },

        "Düşük": {
            "D4": 20,
            "D5": 35,
            "D6": 30,
            "D7": 15
        }
    },


    "91-180": {

        "Yüksek": {
            "D4": 0,
            "D5": 10,
            "D6": 25,
            "D7": 65
        },

        "Orta": {
            "D4": 5,
            "D5": 15,
            "D6": 30,
            "D7": 50
        },

        "Düşük": {
            "D4": 10,
            "D5": 25,
            "D6": 35,
            "D7": 30
        }
    },


    "180+": {

        "Yüksek": {
            "D4": 0,
            "D5": 5,
            "D6": 20,
            "D7": 75
        },

        "Orta": {
            "D4": 0,
            "D5": 10,
            "D6": 25,
            "D7": 65
        },

        "Düşük": {
            "D4": 5,
            "D5": 20,
            "D6": 30,
            "D7": 45
        }
    }
}

# ortak secim fonksiyonu

def choose_weighted_discipline(
    discipline_weights
):

    return random.choices(
        list(
            discipline_weights.keys()
        ),
        weights=list(
            discipline_weights.values()
        ),
        k=1
    )[0]


# kacinci 8d adiminda oldugunu belirleme
def determine_8d_progress(
    complaint_status,
    complaint_date,
    severity_level
):

    complaint_date = parse_date(
        complaint_date
    )

    complaint_age_days = (
        REFERENCE_DATE
        - complaint_date
    ).days

    if complaint_age_days < 0:

        raise ValueError(
            "Şikâyet tarihi referans tarihinden sonra: "
            f"{complaint_date}"
        )

    age_group = (
        get_complaint_age_group(
            complaint_age_days
        )
    )


    if complaint_status == "Doğrulama Bekliyor":

        discipline_weights = (
            VALIDATION_WAITING_8D_WEIGHTS[
                age_group
            ][
                severity_level
            ]
        )

        current_discipline = (
            choose_weighted_discipline(
                discipline_weights
            )
        )

        return (
            current_discipline,
            "Devam Ediyor"
        )


    if complaint_status == "İnceleniyor":

        discipline_weights = (
            UNDER_INVESTIGATION_8D_WEIGHTS[
                age_group
            ][
                severity_level
            ]
        )

        current_discipline = (
            choose_weighted_discipline(
                discipline_weights
            )
        )

        return (
            current_discipline,
            "Devam Ediyor"
        )


    if complaint_status == "Çözüldü":

        return (
            "D8",
            "Kapatıldı"
        )


    raise ValueError(
        "Bilinmeyen şikâyet durumu: "
        f"{complaint_status}"
    )
    
# --------------------------------------------------
# GENERATE 8D CASES
# --------------------------------------------------

def generate_8d_cases():

    cursor.execute(
        complaints_query
    )

    complaints = (
        cursor.fetchall()
    )

    print(
        "\nToplam şikâyet sayısı:",
        len(complaints)
    )

    if len(complaints) != 120:

        raise ValueError(
            "8D üretimi için 120 şikâyet bekleniyordu. "
            f"Mevcut: {len(complaints)}"
        )

    for complaint in complaints:

        (
            complaint_id,
            complaint_date,
            resolution_date,
            severity_level,
            status,
            complaint_description
        ) = complaint

        (
            current_discipline,
            case_status
        ) = determine_8d_progress(
            status,
            complaint_date,
            severity_level
        )

        case_open_date = (
            complaint_date
        )


        if current_discipline == "D1":

            stage_summary = (
                "Problemin çözümü için gerekli "
                "8D ekibi oluşturuluyor."
            )

            closure_date = None


        elif current_discipline == "D2":

            stage_summary = (
                "Şikâyet ve arıza bilgileri kullanılarak "
                "problem detaylı şekilde tanımlanıyor."
            )

            closure_date = None


        elif current_discipline == "D3":

            stage_summary = (
                "Problemin etkisini sınırlandırmak için "
                "geçici aksiyonlar belirleniyor."
            )

            closure_date = None


        elif current_discipline == "D4":

            stage_summary = (
                "Problemin olası kök nedenleri "
                "inceleniyor."
            )

            closure_date = None


        elif current_discipline == "D5":

            stage_summary = (
                "Kök nedene yönelik kalıcı düzeltici "
                "aksiyon seçiliyor."
            )

            closure_date = None


        elif current_discipline == "D6":

            stage_summary = (
                "Kalıcı düzeltici aksiyon uygulanıyor "
                "ve etkinliği doğrulanıyor."
            )

            closure_date = None


        elif current_discipline == "D7":

            stage_summary = (
                "Problemin tekrarını önlemeye yönelik "
                "önleyici aksiyonlar belirleniyor."
            )

            closure_date = None


        elif current_discipline == "D8":

            stage_summary = (
                "8D süreci tamamlandı ve vaka kapatıldı."
            )

            closure_date = (
                resolution_date
            )


        else:

            raise ValueError(
                "Bilinmeyen 8D aşaması: "
                f"{current_discipline}"
            )


        problem_statement = (
            complaint_description
        )


        cursor.execute("""
            INSERT INTO eight_d_cases (
                complaint_id,
                case_open_date,
                current_discipline,
                case_status,
                problem_statement,
                closure_date,
                stage_summary
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            complaint_id,
            case_open_date,
            current_discipline,
            case_status,
            problem_statement,
            closure_date,
            stage_summary
        ))

    return len(
        complaints
    )

# --------------------------------------------------
# MAIN
# --------------------------------------------------

try:

    clear_existing_8d_data()

    generated_case_count = (
        generate_8d_cases()
    )

    conn.commit()

    print(
        "\n8D vaka üretimi tamamlandı."
    )

    print(
        "Oluşturulan 8D vaka sayısı:",
        generated_case_count
    )


except Exception:

    conn.rollback()

    raise


finally:

    conn.close()
