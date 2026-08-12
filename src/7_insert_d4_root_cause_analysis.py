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
# CLEAR EXISTING D4 DATA
# --------------------------------------------------

def clear_existing_d4_data():

    cursor.execute(
        "DELETE FROM eight_d_root_cause_analysis"
    )

    cursor.execute("""
        DELETE FROM sqlite_sequence
        WHERE name = 'eight_d_root_cause_analysis'
    """)


d4_query = """
SELECT
    edc.case_id,
    c.complaint_id,
    fm.failure_mode_name,

    eds.step_status,
    eds.started_date,
    eds.completed_date,

    rc.root_cause_id,
    rc.root_cause_name,
    rc.cause_type,

    crc.confidence_score,

    eda.brand_value_score,
    eda.homologation_safety_score,
    eda.vor_function_loss_score,
    eda.delivery_impact_score,
    eda.sales_impact_score,
    eda.cost_score,
    eda.perceived_quality_score,
    eda.frequency_score,
    eda.recurrence_score

FROM eight_d_cases AS edc

JOIN complaints AS c
    ON c.complaint_id = edc.complaint_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id

JOIN eight_d_steps AS eds
    ON eds.case_id = edc.case_id
    AND eds.discipline_code = 'D4'

JOIN eight_d_assessments AS eda
    ON eda.case_id = edc.case_id

JOIN complaint_root_causes AS crc
    ON crc.complaint_id = c.complaint_id

JOIN root_causes AS rc
    ON rc.root_cause_id = crc.root_cause_id

WHERE eds.step_status IN (
    'Devam Ediyor',
    'Tamamlandı'
)

ORDER BY
    edc.case_id,
    crc.confidence_score DESC,
    rc.root_cause_id;
"""

# --------------------------------------------------
# FISHBONE CLASSIFICATION
# --------------------------------------------------

FISHBONE_BY_ROOT_CAUSE = {

    # --------------------------------------------------
    # KAPI SISTEMI
    # --------------------------------------------------

    "Kapı sensörü hizasızlığı":
        "Ölçüm",

    "Düşük pnömatik kapı basıncı":
        "Makine",

    "Kapı mekanizması sürtünmesi":
        "Makine",


    # --------------------------------------------------
    # HVAC
    # --------------------------------------------------

    "HVAC filtresi tıkanıklığı":
        "Metot",

    "Düşük soğutucu akışkan seviyesi":
        "Malzeme",

    "HVAC sensörü ölçüm sapması":
        "Ölçüm",


    # --------------------------------------------------
    # ELEKTRIK VE ELEKTRONIK
    # --------------------------------------------------

    "Gevşek elektrik konnektörü":
        "Makine",

    "Kablo demeti temas problemi":
        "Malzeme",

    "Düşük besleme gerilimi":
        "Makine",


    # --------------------------------------------------
    # YAZILIM VE HABERLESME
    # --------------------------------------------------

    "CAN haberleşme kesintisi":
        "Makine",

    "Kontrol ünitesi yazılım uyumsuzluğu":
        "Metot",

    "Haberleşme hattı sonlandırma problemi":
        "Makine",


    # --------------------------------------------------
    # FREN SISTEMI
    # --------------------------------------------------

    "Düzensiz fren balatası aşınması":
        "Malzeme",

    "Fren sensörü kalibrasyon problemi":
        "Ölçüm",

    "Fren hattı basınç sapması":
        "Makine",


    # --------------------------------------------------
    # GOVDE VE IC TRIM
    # --------------------------------------------------

    "Gevşek iç trim bağlantısı":
        "Metot",

    "Bağlantı elemanı tork yetersizliği":
        "Metot",

    "Panel temas ve tolerans problemi":
        "Malzeme",


    # --------------------------------------------------
    # MOTOR VE AKTARMA SISTEMI
    # --------------------------------------------------

    "Tahrik sensörü sinyal kararsızlığı":
        "Ölçüm",

    "Soğutma devresi performans düşüşü":
        "Makine",

    "Aktarma bağlantısı ayar problemi":
        "Metot",

    "Sızdırmazlık elemanı veya hortum bağlantısı kaçağı":
        "Malzeme",


    # --------------------------------------------------
    # BATARYA VE SARJ SISTEMI
    # --------------------------------------------------

    "Şarj konnektörü temas problemi":
        "Malzeme",

    "Batarya sıcaklık sensörü sapması":
        "Ölçüm",

    "Şarj kontrol yazılım uyumsuzluğu":
        "Metot",

    "Batarya hücre veya modül dengesizliği":
        "Malzeme"
}


# --------------------------------------------------
# VERIFICATION METHOD BY FISHBONE BRANCH
# --------------------------------------------------

VERIFICATION_METHOD_BY_BRANCH = {

    "İnsan": (
        "İşlem kayıtları, uygulama adımları ve ilgili "
        "operasyon koşulları kontrol edilir."
    ),

    "Makine": (
        "İlgili sistem veya bileşen fonksiyonel test, "
        "fiziksel kontrol ve çalışma parametresi ölçümleri "
        "ile doğrulanır."
    ),

    "Metot": (
        "Uygulanan bakım, montaj, ayar veya yazılım "
        "prosedürü incelenerek yöntem uygunluğu kontrol edilir."
    ),

    "Malzeme": (
        "İlgili parça veya akışkanın fiziksel durumu, "
        "ölçüleri ve teknik uygunluğu kontrol edilir."
    ),

    "Ölçüm": (
        "Sensör veya ölçüm değerleri referans değerlerle "
        "karşılaştırılarak kalibrasyon ve ölçüm doğruluğu "
        "kontrol edilir."
    ),

    "Çevre": (
        "Problem oluştuğu andaki çevresel ve çalışma "
        "koşulları karşılaştırmalı olarak incelenir."
    )
}


# --------------------------------------------------
# CASE PRIORITY SCORE
# --------------------------------------------------

def calculate_case_priority_score(
    brand_value_score,
    homologation_safety_score,
    vor_function_loss_score,
    delivery_impact_score,
    sales_impact_score,
    cost_score,
    perceived_quality_score,
    frequency_score,
    recurrence_score
):

    weighted_score = (

        homologation_safety_score * 0.20

        + vor_function_loss_score * 0.15

        + recurrence_score * 0.15

        + frequency_score * 0.10

        + cost_score * 0.10

        + brand_value_score * 0.10

        + delivery_impact_score * 0.075

        + sales_impact_score * 0.075

        + perceived_quality_score * 0.05
    )

    # Bütün kriterler 1-5 aralığında olduğu için
    # ağırlıklı sonuç da 1-5 arasındadır.
    # 20 ile çarparak 0-100 ölçeğine taşıyoruz.

    return round(
        weighted_score * 20,
        2
    )


# --------------------------------------------------
# ROOT CAUSE PRIORITY SCORE
# --------------------------------------------------

def calculate_root_cause_priority_score(
    case_priority_score,
    confidence_score
):

    return round(
        case_priority_score
        * confidence_score,
        2
    )


# --------------------------------------------------
# VERIFICATION RESULT
# --------------------------------------------------

def get_verification_result(
    verification_status
):

    if verification_status == "Doğrulandı":

        return (
            "Yapılan doğrulama sonucunda aday kök neden "
            "problemi açıklayan birincil kök neden olarak "
            "doğrulandı."
        )

    if verification_status == "Elendi":

        return (
            "Yapılan doğrulama sonucunda aday kök nedenin "
            "problem ile yeterli ilişkisi bulunmadığından "
            "aday elendi."
        )

    if verification_status == "Doğrulanıyor":

        return (
            "Aday kök neden için doğrulama kontrolleri "
            "devam ediyor."
        )

    if verification_status == "Bekliyor":

        return (
            "Aday kök neden için doğrulama işlemi "
            "henüz başlatılmadı."
        )

    raise ValueError(
        "Geçersiz doğrulama durumu: "
        f"{verification_status}"
    )


# --------------------------------------------------
# GENERATE D4 DATA
# --------------------------------------------------

try:

    # Önce D4 için gerekli verileri oku.

    cursor.execute(
        d4_query
    )

    d4_rows = cursor.fetchall()


    # --------------------------------------------------
    # FISHBONE CONTROL
    # --------------------------------------------------

    # Veritabanında bulunan bir kök neden
    # Fishbone dictionary içerisinde tanımlanmamışsa
    # program devam etmez.

    missing_fishbone_root_causes = sorted({

        row[7]

        for row in d4_rows

        if row[7] not in FISHBONE_BY_ROOT_CAUSE
    })


    if missing_fishbone_root_causes:

        raise ValueError(
            "Fishbone sınıfı tanımlanmamış kök nedenler var: "
            f"{missing_fishbone_root_causes}"
        )


    # Kontroller başarılıysa önce eski D4 verilerini temizle.

    clear_existing_d4_data()


    root_cause_analysis_records = []

    current_case_id = None

    candidate_rank = 0


    for row in d4_rows:

        (
            case_id,
            complaint_id,
            failure_mode_name,
            step_status,
            started_date,
            completed_date,
            root_cause_id,
            root_cause_name,
            cause_type,
            confidence_score,
            brand_value_score,
            homologation_safety_score,
            vor_function_loss_score,
            delivery_impact_score,
            sales_impact_score,
            cost_score,
            perceived_quality_score,
            frequency_score,
            recurrence_score
        ) = row

        # --------------------------------------------------
        # ROOT CAUSE RANK
        # --------------------------------------------------

        # SQL sorgusu confidence_score DESC sıralı olduğu için
        # her case içerisindeki ilk kök neden
        # en yüksek güven puanlı adaydır.

        if case_id != current_case_id:

            current_case_id = case_id

            candidate_rank = 1

        else:

            candidate_rank += 1


        # --------------------------------------------------
        # FISHBONE BRANCH
        # --------------------------------------------------

        fishbone_branch = (
            FISHBONE_BY_ROOT_CAUSE[
                root_cause_name
            ]
        )


        # --------------------------------------------------
        # CASE PRIORITY SCORE
        # --------------------------------------------------

        case_priority_score = (
            calculate_case_priority_score(
                brand_value_score,
                homologation_safety_score,
                vor_function_loss_score,
                delivery_impact_score,
                sales_impact_score,
                cost_score,
                perceived_quality_score,
                frequency_score,
                recurrence_score
            )
        )


        # --------------------------------------------------
        # ROOT CAUSE PRIORITY SCORE
        # --------------------------------------------------

        priority_score = (
            calculate_root_cause_priority_score(
                case_priority_score,
                confidence_score
            )
        )

        # --------------------------------------------------
        # D4 TAMAMLANDI
        # --------------------------------------------------

        if step_status == "Tamamlandı":

            # En yüksek güven puanlı aday
            # birincil kök neden kabul edilir.

            if candidate_rank == 1:

                verification_status = (
                    "Doğrulandı"
                )

                is_primary_root_cause = 1

            else:

                verification_status = (
                    "Elendi"
                )

                is_primary_root_cause = 0


            verified_date = (
                completed_date
            )


        # --------------------------------------------------
        # D4 DEVAM EDIYOR
        # --------------------------------------------------

        elif step_status == "Devam Ediyor":

            # En yüksek öncelikli aday
            # doğrulama sürecine alınır.

            if candidate_rank == 1:

                verification_status = (
                    "Doğrulanıyor"
                )

            else:

                verification_status = (
                    "Bekliyor"
                )


            is_primary_root_cause = 0

            verified_date = None


        else:

            raise ValueError(
                "D4 için geçersiz step status: "
                f"{step_status}"
            )


        # --------------------------------------------------
        # VERIFICATION METHOD
        # --------------------------------------------------

        verification_method = (
            VERIFICATION_METHOD_BY_BRANCH[
                fishbone_branch
            ]
        )


        # --------------------------------------------------
        # VERIFICATION RESULT
        # --------------------------------------------------

        verification_result = (
            get_verification_result(
                verification_status
            )
        )


        # --------------------------------------------------
        # NOTES
        # --------------------------------------------------

        notes = (
            f"Arıza türü: {failure_mode_name}. "
            f"Vaka öncelik puanı: {case_priority_score:.2f}. "
            f"Aday kök neden güven puanı: {confidence_score:.2f}. "
            f"Kök neden öncelik puanı: {priority_score:.2f}."
        )


        # --------------------------------------------------
        # RECORD
        # --------------------------------------------------

        root_cause_analysis_records.append((
            case_id,
            "D4",
            root_cause_id,
            fishbone_branch,
            priority_score,
            verification_status,
            verification_method,
            verification_result,
            verified_date,
            is_primary_root_cause,
            notes
        )) # bütün kayıtları listede topladık


    # --------------------------------------------------
    # INSERT D4 DATA
    # --------------------------------------------------

    cursor.executemany("""
        INSERT INTO eight_d_root_cause_analysis (
            case_id,
            discipline_code,
            root_cause_id,
            fishbone_branch,
            priority_score,
            verification_status,
            verification_method,
            verification_result,
            verified_date,
            is_primary_root_cause,
            notes
        )
        VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        )
    """, root_cause_analysis_records)# listeyi burada kullandık


    conn.commit()


    # --------------------------------------------------
    # RESULT
    # --------------------------------------------------

    print(
        "D4 kök neden analizi başarıyla oluşturuldu."
    )


    print(
        "Toplam D4 aday kök neden kaydı:",
        len(root_cause_analysis_records)
    )


    # --------------------------------------------------
    # VERIFIED ROOT CAUSES
    # --------------------------------------------------

    cursor.execute("""
        SELECT COUNT(*)
        FROM eight_d_root_cause_analysis
        WHERE verification_status = 'Doğrulandı'
    """)

    verified_root_cause_count = (
        cursor.fetchone()[0]
    )


    # --------------------------------------------------
    # ROOT CAUSES UNDER VERIFICATION
    # --------------------------------------------------

    cursor.execute("""
        SELECT COUNT(*)
        FROM eight_d_root_cause_analysis
        WHERE verification_status = 'Doğrulanıyor'
    """)

    root_causes_under_verification = (
        cursor.fetchone()[0]
    )


    print(
        "Doğrulanmış birincil kök neden sayısı:",
        verified_root_cause_count
    )


    print(
        "Doğrulaması devam eden kök neden sayısı:",
        root_causes_under_verification
    )


except Exception as error: # hata olursa buraya gel

    conn.rollback() # degisikleri geri al

    print(
        "D4 kök neden analizi oluşturulamadı."
    )

    print(
        "Hata:",
        error
    )


finally: # ne olursa olsun en son buraya gelir

    conn.close() # baglantıyı kapat
