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
# CLEAR EXISTING ASSESSMENTS
# --------------------------------------------------

def clear_existing_assessments():

    cursor.execute(
        "DELETE FROM eight_d_assessments"
    )

# --------------------------------------------------
# ASSESSMENT DATA
# --------------------------------------------------

assessment_query = """
SELECT
    edc.case_id,
    c.complaint_id,
    c.model_id,
    c.failure_mode_id,

    c.severity_level,
    c.status,

    vm.model_name,

    cc.category_name,

    fm.failure_mode_name,
    fm.safety_impact_score,
    fm.customer_impact_score

FROM eight_d_cases AS edc

JOIN complaints AS c
    ON c.complaint_id = edc.complaint_id

JOIN vehicle_models AS vm
    ON vm.model_id = c.model_id

JOIN complaint_categories AS cc
    ON cc.category_id = c.category_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = c.category_id

ORDER BY
    edc.case_id;
"""

# --------------------------------------------------
# FAILURE MODE FREQUENCY
# --------------------------------------------------

def get_failure_mode_frequency():

    cursor.execute("""
        SELECT
            failure_mode_id,
            COUNT(*) AS frequency_count

        FROM complaints

        GROUP BY
            failure_mode_id
    """)

    return {
        failure_mode_id: frequency_count

        for (
            failure_mode_id,
            frequency_count
        ) in cursor.fetchall()
    }

def calculate_frequency_score(
    frequency_count
):

    if frequency_count >= 11:
        return 5

    if frequency_count >= 8:
        return 4

    if frequency_count >= 5:
        return 3

    if frequency_count >= 3:
        return 2

    return 1

# --------------------------------------------------
# RECURRENCE COUNTS
# --------------------------------------------------

def get_recurrence_counts():

    cursor.execute("""
        SELECT
            model_id,
            failure_mode_id,
            COUNT(*) AS recurrence_count

        FROM complaints

        GROUP BY
            model_id,
            failure_mode_id
    """)

    return {
        (
            model_id,
            failure_mode_id
        ): recurrence_count

        for (
            model_id,
            failure_mode_id,
            recurrence_count
        ) in cursor.fetchall()
    }

def calculate_recurrence(
    recurrence_count
):

    if recurrence_count >= 5:

        return (
            "Kronik Tekrar",
            5
        )

    if recurrence_count == 4:

        return (
            "Yüksek Tekrar",
            4
        )

    if recurrence_count == 3:

        return (
            "Orta Tekrar",
            3
        )

    if recurrence_count == 2:

        return (
            "Düşük Tekrar",
            2
        )

    return (
        "Tekil",
        1
    )

# --------------------------------------------------
# FAILURE MODE ASSESSMENT PROFILES
# --------------------------------------------------

FAILURE_MODE_ASSESSMENT_PROFILES = {

    # KAPI SISTEMI
    "Kapının kapanma komutuna tepki vermemesi": {
        "brand_value": 4,
        "homologation_safety": 4,
        "vor_function_loss": 4,
        "delivery_impact": 4,
        "sales_impact": 3,
        "cost": 3,
        "perceived_quality": 4
    },

    "Kapalı konum bilgisinin alınamaması": {
        "brand_value": 4,
        "homologation_safety": 4,
        "vor_function_loss": 4,
        "delivery_impact": 3,
        "sales_impact": 3,
        "cost": 3,
        "perceived_quality": 4
    },

    "Kapı hareketinin yavaş veya düzensiz olması": {
        "brand_value": 3,
        "homologation_safety": 3,
        "vor_function_loss": 3,
        "delivery_impact": 3,
        "sales_impact": 2,
        "cost": 2,
        "perceived_quality": 4
    },

    "Kapı kapalıyken açık kapı uyarısı oluşması": {
        "brand_value": 3,
        "homologation_safety": 3,
        "vor_function_loss": 3,
        "delivery_impact": 2,
        "sales_impact": 2,
        "cost": 2,
        "perceived_quality": 4
    },

    # HVAC
    "Yetersiz kabin soğutma performansı": {
        "brand_value": 4,
        "homologation_safety": 1,
        "vor_function_loss": 2,
        "delivery_impact": 3,
        "sales_impact": 3,
        "cost": 3,
        "perceived_quality": 5
    },

    "Yolcu hava kanallarında düşük hava debisi": {
        "brand_value": 3,
        "homologation_safety": 1,
        "vor_function_loss": 2,
        "delivery_impact": 2,
        "sales_impact": 2,
        "cost": 2,
        "perceived_quality": 4
    },

    "Hedef kabin sıcaklığına geç ulaşılması": {
        "brand_value": 3,
        "homologation_safety": 1,
        "vor_function_loss": 2,
        "delivery_impact": 2,
        "sales_impact": 2,
        "cost": 2,
        "perceived_quality": 4
    },

    "İklimlendirme sisteminin aralıklı devre dışı kalması": {
        "brand_value": 4,
        "homologation_safety": 2,
        "vor_function_loss": 3,
        "delivery_impact": 3,
        "sales_impact": 3,
        "cost": 3,
        "perceived_quality": 5
    },

    # ELEKTRIK VE ELEKTRONIK
    "Aralıklı elektrik sistemi uyarısı": {
        "brand_value": 3,
        "homologation_safety": 2,
        "vor_function_loss": 2,
        "delivery_impact": 2,
        "sales_impact": 2,
        "cost": 2,
        "perceived_quality": 3
    },

    "Elektronik bileşende geçici enerji kesintisi": {
        "brand_value": 4,
        "homologation_safety": 4,
        "vor_function_loss": 4,
        "delivery_impact": 4,
        "sales_impact": 3,
        "cost": 4,
        "perceived_quality": 4
    },

    "Sensör besleme gerilimi uyarısı": {
        "brand_value": 3,
        "homologation_safety": 3,
        "vor_function_loss": 3,
        "delivery_impact": 3,
        "sales_impact": 2,
        "cost": 3,
        "perceived_quality": 3
    },

    "Gösterge veya kontrol panelinin geçici devre dışı kalması": {
        "brand_value": 4,
        "homologation_safety": 3,
        "vor_function_loss": 4,
        "delivery_impact": 3,
        "sales_impact": 3,
        "cost": 3,
        "perceived_quality": 5
    },

    "Yardımcı elektrik devresinde düzensiz çalışma": {
        "brand_value": 3,
        "homologation_safety": 2,
        "vor_function_loss": 2,
        "delivery_impact": 2,
        "sales_impact": 2,
        "cost": 2,
        "perceived_quality": 3
    },

    # YAZILIM VE HABERLESME
    "Aralıklı CAN haberleşme kesintisi": {
        "brand_value": 4,
        "homologation_safety": 4,
        "vor_function_loss": 4,
        "delivery_impact": 4,
        "sales_impact": 4,
        "cost": 3,
        "perceived_quality": 4
    },

    "Kontrol üniteleri arasında yazılım uyumsuzluğu": {
        "brand_value": 4,
        "homologation_safety": 4,
        "vor_function_loss": 4,
        "delivery_impact": 4,
        "sales_impact": 4,
        "cost": 3,
        "perceived_quality": 4
    },

    "Yeniden başlatma sonrası kaybolan haberleşme hatası": {
        "brand_value": 3,
        "homologation_safety": 2,
        "vor_function_loss": 2,
        "delivery_impact": 2,
        "sales_impact": 2,
        "cost": 2,
        "perceived_quality": 3
    },

    "Fonksiyonun yazılım komutuna gecikmeli veya hatalı tepki vermesi": {
        "brand_value": 4,
        "homologation_safety": 4,
        "vor_function_loss": 4,
        "delivery_impact": 4,
        "sales_impact": 3,
        "cost": 3,
        "perceived_quality": 4
    },

    # FREN SISTEMI
    "Düşük hızda anormal fren sesi": {
        "brand_value": 4,
        "homologation_safety": 3,
        "vor_function_loss": 2,
        "delivery_impact": 2,
        "sales_impact": 3,
        "cost": 3,
        "perceived_quality": 5
    },

    "Tekrarlı frenlemede titreşim veya düzensiz tepki": {
        "brand_value": 5,
        "homologation_safety": 5,
        "vor_function_loss": 5,
        "delivery_impact": 5,
        "sales_impact": 4,
        "cost": 4,
        "perceived_quality": 5
    },

    "Fren sensörü uyarısı veya sağ-sol ölçüm farkı": {
        "brand_value": 5,
        "homologation_safety": 5,
        "vor_function_loss": 4,
        "delivery_impact": 4,
        "sales_impact": 4,
        "cost": 4,
        "perceived_quality": 5
    },

    "Fren pedalında sertlik veya gecikmeli tepki": {
        "brand_value": 5,
        "homologation_safety": 5,
        "vor_function_loss": 5,
        "delivery_impact": 5,
        "sales_impact": 4,
        "cost": 4,
        "perceived_quality": 5
    },

    # GOVDE VE IC TRIM
    "İç trim titreşim veya tıkırtı sesi": {
        "brand_value": 3,
        "homologation_safety": 1,
        "vor_function_loss": 1,
        "delivery_impact": 1,
        "sales_impact": 2,
        "cost": 2,
        "perceived_quality": 5
    },

    "Panel temas veya sürtünme sesi": {
        "brand_value": 3,
        "homologation_safety": 1,
        "vor_function_loss": 1,
        "delivery_impact": 1,
        "sales_impact": 2,
        "cost": 2,
        "perceived_quality": 5
    },

    "Bağlantı gevşekliğine bağlı gövde sesi": {
        "brand_value": 4,
        "homologation_safety": 2,
        "vor_function_loss": 2,
        "delivery_impact": 2,
        "sales_impact": 3,
        "cost": 3,
        "perceived_quality": 5
    },

    # MOTOR VE AKTARMA
    "Tahrik sistemi tepkisinde düzensizlik": {
        "brand_value": 4,
        "homologation_safety": 4,
        "vor_function_loss": 4,
        "delivery_impact": 4,
        "sales_impact": 4,
        "cost": 4,
        "perceived_quality": 4
    },

    "Tahrik sistemi sıcaklık veya soğutma uyarısı": {
        "brand_value": 5,
        "homologation_safety": 5,
        "vor_function_loss": 5,
        "delivery_impact": 5,
        "sales_impact": 4,
        "cost": 5,
        "perceived_quality": 5
    },

    "Aktarma bağlantısında titreşim": {
        "brand_value": 4,
        "homologation_safety": 3,
        "vor_function_loss": 3,
        "delivery_impact": 3,
        "sales_impact": 3,
        "cost": 4,
        "perceived_quality": 4
    },

    "Motor veya tahrik sisteminde güç kaybı": {
        "brand_value": 5,
        "homologation_safety": 5,
        "vor_function_loss": 5,
        "delivery_impact": 5,
        "sales_impact": 5,
        "cost": 5,
        "perceived_quality": 5
    },

    "Motor veya aktarma bölgesinde sıvı kaçağı": {
        "brand_value": 5,
        "homologation_safety": 5,
        "vor_function_loss": 5,
        "delivery_impact": 5,
        "sales_impact": 4,
        "cost": 5,
        "perceived_quality": 5
    },

    # BATARYA VE SARJ
    "Şarj bağlantısı veya şarj başlangıç problemi": {
        "brand_value": 5,
        "homologation_safety": 4,
        "vor_function_loss": 5,
        "delivery_impact": 5,
        "sales_impact": 5,
        "cost": 4,
        "perceived_quality": 5
    },

    "Batarya sıcaklık sensörü ölçüm farkı": {
        "brand_value": 4,
        "homologation_safety": 5,
        "vor_function_loss": 4,
        "delivery_impact": 4,
        "sales_impact": 4,
        "cost": 4,
        "perceived_quality": 4
    },

    "Şarj kontrol iletişimi veya yazılım problemi": {
        "brand_value": 5,
        "homologation_safety": 4,
        "vor_function_loss": 5,
        "delivery_impact": 5,
        "sales_impact": 5,
        "cost": 4,
        "perceived_quality": 5
    },

    "Batarya gerilim dengesizliği uyarısı": {
        "brand_value": 5,
        "homologation_safety": 5,
        "vor_function_loss": 5,
        "delivery_impact": 5,
        "sales_impact": 5,
        "cost": 5,
        "perceived_quality": 5
    }
}


# --------------------------------------------------
# GENERATE 8D ASSESSMENTS
# --------------------------------------------------

def generate_8d_assessments():

    cursor.execute(
        assessment_query
    )

    assessment_rows = (
        cursor.fetchall()
    )

    print(
        "\n8D vaka sayısı:",
        len(assessment_rows)
    )

    if len(assessment_rows) != 120:

        raise ValueError(
            "120 adet 8D vaka bekleniyordu. "
            f"Mevcut: {len(assessment_rows)}"
        )


    frequency_counts = (
        get_failure_mode_frequency()
    )

    recurrence_counts = (
        get_recurrence_counts()
    )


    assessment_count = 0


    for row in assessment_rows:

        (
            case_id,
            complaint_id,
            model_id,
            failure_mode_id,
            severity_level,
            status,
            model_name,
            category_name,
            failure_mode_name,
            safety_impact_score,
            customer_impact_score
        ) = row


        # Failure mode değerlendirme profilini al
        profile = (
            FAILURE_MODE_ASSESSMENT_PROFILES[
                failure_mode_name
            ]
        )


        # Frequency hesapla
        frequency_count = (
            frequency_counts[
                failure_mode_id
            ]
        )

        frequency_score = (
            calculate_frequency_score(
                frequency_count
            )
        )


        # Recurrence hesapla
        recurrence_count = (
            recurrence_counts[
                (
                    model_id,
                    failure_mode_id
                )
            ]
        )

        (
            recurrence_status,
            recurrence_score
        ) = calculate_recurrence(
            recurrence_count
        )


        # Assessment kaydını veritabanına ekle
        cursor.execute("""
            INSERT INTO eight_d_assessments (
                case_id,
                brand_value_score,
                homologation_safety_score,
                vor_function_loss_score,
                delivery_impact_score,
                sales_impact_score,
                cost_score,
                perceived_quality_score,
                frequency_count,
                frequency_score,
                recurrence_count,
                recurrence_status,
                recurrence_score
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            case_id,

            profile[
                "brand_value"
            ],

            profile[
                "homologation_safety"
            ],

            profile[
                "vor_function_loss"
            ],

            profile[
                "delivery_impact"
            ],

            profile[
                "sales_impact"
            ],

            profile[
                "cost"
            ],

            profile[
                "perceived_quality"
            ],

            frequency_count,
            frequency_score,

            recurrence_count,
            recurrence_status,
            recurrence_score
        ))

        assessment_count += 1


    return assessment_count


# --------------------------------------------------
# MAIN
# --------------------------------------------------

try:

    clear_existing_assessments()

    generated_assessment_count = (
        generate_8d_assessments()
    )

    conn.commit()

    print(
        "\n8D assessment üretimi tamamlandı."
    )

    print(
        "Oluşturulan assessment sayısı:",
        generated_assessment_count
    )


except Exception:

    conn.rollback()

    raise


finally:

    conn.close()
