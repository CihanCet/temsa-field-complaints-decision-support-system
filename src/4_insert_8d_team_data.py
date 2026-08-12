
# --------------------------------------------------
# KUTUPHANELER
# --------------------------------------------------

import sqlite3
from pathlib import Path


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

conn = sqlite3.connect(
    database_path
)

cursor = conn.cursor()

cursor.execute(
    "PRAGMA foreign_keys = ON"
)


# --------------------------------------------------
# CLEAR EXISTING TEAM DATA
# --------------------------------------------------

def clear_existing_team_data():

    cursor.execute(
        "DELETE FROM eight_d_team_members"
    )

# --------------------------------------------------
# TEAM DATA
# --------------------------------------------------

team_query = """
SELECT
    edc.case_id,
    c.complaint_id,
    cc.category_name,
    fm.failure_mode_name,
    c.severity_level

FROM eight_d_cases AS edc

JOIN complaints AS c
    ON c.complaint_id = edc.complaint_id

JOIN complaint_categories AS cc
    ON cc.category_id = c.category_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = c.category_id

ORDER BY
    edc.case_id;
"""

# --------------------------------------------------
# FIELD ENGINEERING SPECIALISTS
# --------------------------------------------------

FIELD_ENGINEERING_SPECIALISTS = {

    "Kapı Sistemi":
        "Kapı Sistemleri Saha Mühendisi",

    "HVAC":
        "HVAC Saha Mühendisi",

    "Elektrik ve Elektronik":
        "Elektrik/Elektronik Saha Mühendisi",

    "Yazılım ve Haberleşme":
        "Yazılım/Haberleşme Saha Mühendisi",

    "Fren Sistemi":
        "Fren Sistemleri Saha Mühendisi",

    "Motor ve Aktarma Sistemi":
        "Motor ve Aktarma Saha Mühendisi",

    "Gövde ve İç Trim":
        "Gövde/Trim Saha Mühendisi",

    "Batarya ve Şarj Sistemi":
        "Batarya/Şarj Sistemleri Saha Mühendisi"
}

# --------------------------------------------------
# TECHNICAL SUPPORT MEMBERS
# --------------------------------------------------

TECHNICAL_SUPPORT_BY_CATEGORY = {

    "Kapı Sistemi": (
        "Ürün Geliştirme",
        "Kapı Sistemleri Mühendisi"
    ),

    "HVAC": (
        "Ürün Geliştirme",
        "HVAC Sistemleri Mühendisi"
    ),

    "Elektrik ve Elektronik": (
        "Elektrik/Elektronik",
        "Elektrik/Elektronik Mühendisi"
    ),

    "Yazılım ve Haberleşme": (
        "Yazılım",
        "Yazılım Mühendisi"
    ),

    "Fren Sistemi": (
        "Ürün Geliştirme",
        "Fren Sistemleri Mühendisi"
    ),

    "Motor ve Aktarma Sistemi": (
        "Ürün Geliştirme",
        "Motor ve Aktarma Mühendisi"
    ),

    "Gövde ve İç Trim": (
        "Ürün Geliştirme",
        "Gövde ve Trim Mühendisi"
    ),

    "Batarya ve Şarj Sistemi": (
        "E-Mobility",
        "Batarya ve Şarj Sistemleri Mühendisi"
    )
}

# --------------------------------------------------
# ADDITIONAL SUPPORT BY SEVERITY
# --------------------------------------------------

SEVERITY_SUPPORT_MEMBERS = {

    "Düşük": [],

    "Orta": [
        (
            "Kalite",
            "Kalite Mühendisi"
        )
    ],

    "Yüksek": [
        (
            "Kalite",
            "Kalite Mühendisi"
        ),
        (
            "Servis",
            "Servis Uzmanı"
        )
    ]
}

# --------------------------------------------------
# BUILD 8D TEAM
# --------------------------------------------------

def build_8d_team(
    category_name,
    severity_level
):

    team_members = []


    # Saha Mühendisliği - her vakada zorunlu
    field_engineer_role = (
        FIELD_ENGINEERING_SPECIALISTS[
            category_name
        ]
    )

    team_members.append(
        (
            "Saha Mühendisliği",
            field_engineer_role,
            1
        )
    )


    # İlgili dış teknik destek
    (
        technical_department,
        technical_role
    ) = TECHNICAL_SUPPORT_BY_CATEGORY[
        category_name
    ]

    team_members.append(
        (
            technical_department,
            technical_role,
            0
        )
    )


    # Önem seviyesine bağlı ek destek
    for (
        department_name,
        role_name
    ) in SEVERITY_SUPPORT_MEMBERS[
        severity_level
    ]:

        team_members.append(
            (
                department_name,
                role_name,
                0
            )
        )


    return team_members

# --------------------------------------------------
# GENERATE 8D TEAM DATA
# --------------------------------------------------

def generate_8d_team_data():

    cursor.execute(
        team_query
    )

    case_rows = (
        cursor.fetchall()
    )

    print(
        "\n8D vaka sayısı:",
        len(case_rows)
    )

    if len(case_rows) != 120:

        raise ValueError(
            "120 adet 8D vaka bekleniyordu. "
            f"Mevcut: {len(case_rows)}"
        )


    team_member_count = 0


    for row in case_rows:

        (
            case_id,
            complaint_id,
            category_name,
            failure_mode_name,
            severity_level
        ) = row


        team_members = (
            build_8d_team(
                category_name,
                severity_level
            )
        )


        for (
            department_name,
            role_name,
            is_team_lead
        ) in team_members:

            cursor.execute("""
                INSERT INTO eight_d_team_members (
                    case_id,
                    department_name,
                    role_name,
                    is_team_lead
                )
                VALUES (?, ?, ?, ?)
            """, (
                case_id,
                department_name,
                role_name,
                is_team_lead
            ))

            team_member_count += 1


    return team_member_count

# --------------------------------------------------
# MAIN
# --------------------------------------------------

try:

    clear_existing_team_data()

    generated_team_member_count = (
        generate_8d_team_data()
    )

    conn.commit()

    print(
        "\n8D ekip üretimi tamamlandı."
    )

    print(
        "Oluşturulan ekip üyesi sayısı:",
        generated_team_member_count
    )


except Exception:

    conn.rollback()

    raise


finally:

    conn.close()
