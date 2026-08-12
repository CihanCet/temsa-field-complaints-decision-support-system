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
# CLEAR EXISTING D7 ACTION DATA
# --------------------------------------------------

def clear_existing_d7_action_data():

    cursor.execute("""
        DELETE FROM eight_d_actions
        WHERE discipline_code = 'D7'
    """)


# --------------------------------------------------
# PREVENTIVE ACTION BY ROOT CAUSE
# --------------------------------------------------
#
# D5:
#   mevcut vakadaki problemi kalıcı olarak çözer.
#
# D7:
#   aynı kök nedenin gelecekte veya benzer
#   sistemlerde tekrar oluşmasını önlemeye çalışır.
#
# Bu nedenle aksiyonlar;
#
# - standartlaştırma
# - kontrol planı
# - bakım planı
# - kalibrasyon kontrolü
# - montaj kontrolü
# - yazılım sürüm yönetimi
#
# gibi sistematik önlemler içerir.
#
# --------------------------------------------------

PREVENTIVE_ACTION_BY_ROOT_CAUSE = {

    # --------------------------------------------------
    # KAPI SISTEMI
    # --------------------------------------------------

    "Kapı sensörü hizasızlığı": (
        "Kapı sensörü montaj ve kalibrasyon kontrolü "
        "standart kontrol adımına eklenir; sensör konumu "
        "devreye alma sırasında referans değerlerle doğrulanır."
    ),

    "Düşük pnömatik kapı basıncı": (
        "Kapı pnömatik devresinde basınç ve kaçak kontrolü "
        "periyodik bakım planına eklenir; bağlantı noktaları "
        "standart kontrol listesi üzerinden takip edilir."
    ),

    "Kapı mekanizması sürtünmesi": (
        "Kapı mekanizmasının temizlik, yağlama, hizalama ve "
        "mekanik boşluk kontrolleri periyodik bakım "
        "standardına dahil edilir."
    ),


    # --------------------------------------------------
    # HVAC
    # --------------------------------------------------

    "HVAC filtresi tıkanıklığı": (
        "HVAC filtre kontrol ve değişim periyodu bakım "
        "planında standartlaştırılır; filtre durumu "
        "planlı bakım sırasında kontrol edilir."
    ),

    "Düşük soğutucu akışkan seviyesi": (
        "HVAC devresinde sızdırmazlık ve akışkan seviyesi "
        "kontrolü periyodik bakım prosedürüne eklenir; "
        "olası kaçak noktaları kontrol listesinde takip edilir."
    ),

    "HVAC sensörü ölçüm sapması": (
        "HVAC sensörlerinin referans ölçüm ve kalibrasyon "
        "kontrolü bakım planına eklenir; ölçüm sapmaları "
        "belirlenen kontrol adımlarında izlenir."
    ),


    # --------------------------------------------------
    # ELEKTRIK VE ELEKTRONIK
    # --------------------------------------------------

    "Gevşek elektrik konnektörü": (
        "Elektrik konnektörlerinde terminal sıkılığı ve "
        "kilitleme kontrolü montaj standardına eklenir; "
        "kritik bağlantılar devreye alma sırasında doğrulanır."
    ),

    "Kablo demeti temas problemi": (
        "Kablo demeti güzergahı, sabitleme noktaları ve "
        "temas riski bulunan bölgeler montaj kontrol planına "
        "eklenir; mekanik temas ve yalıtım uygunluğu kontrol edilir."
    ),

    "Düşük besleme gerilimi": (
        "Kritik elektrik besleme noktalarında gerilim ve "
        "bağlantı kontrolü devreye alma kontrol planına eklenir; "
        "gerilim düşümüne neden olabilecek bağlantılar izlenir."
    ),


    # --------------------------------------------------
    # YAZILIM VE HABERLESME
    # --------------------------------------------------

    "CAN haberleşme kesintisi": (
        "CAN haberleşme hattının bağlantı, sinyal ve hata "
        "kontrolleri devreye alma testlerine eklenir; "
        "tekrarlayan haberleşme hataları kayıt altına alınır."
    ),

    "Kontrol ünitesi yazılım uyumsuzluğu": (
        "Kontrol üniteleri için yazılım sürüm uyumluluk "
        "kontrolü standartlaştırılır; yazılım yükleme öncesinde "
        "uyumlu sürüm kombinasyonları doğrulanır."
    ),

    "Haberleşme hattı sonlandırma problemi": (
        "Haberleşme hattı sonlandırma direnci ve bağlantı "
        "kontrolü devreye alma prosedürüne eklenir; "
        "hat elektriksel değerleri standart kontrol kapsamında ölçülür."
    ),


    # --------------------------------------------------
    # FREN SISTEMI
    # --------------------------------------------------

    "Düzensiz fren balatası aşınması": (
        "Fren balatası aşınma durumu ve sağ-sol aşınma "
        "farkı periyodik bakım kontrol planına eklenir; "
        "düzensiz aşınma erken aşamada takip edilir."
    ),

    "Fren sensörü kalibrasyon problemi": (
        "Fren sensörlerinin referans değer ve kalibrasyon "
        "kontrolü bakım ve devreye alma prosedürüne eklenir; "
        "sensör sapmaları düzenli olarak izlenir."
    ),

    "Fren hattı basınç sapması": (
        "Fren hattı basınç ve sızdırmazlık kontrolü "
        "periyodik bakım planına eklenir; basınç sapmaları "
        "standart ölçüm adımlarıyla takip edilir."
    ),


    # --------------------------------------------------
    # GOVDE VE IC TRIM
    # --------------------------------------------------

    "Gevşek iç trim bağlantısı": (
        "İç trim bağlantılarında sıkılık kontrolü montaj "
        "kontrol planına eklenir; titreşime maruz kalan "
        "kritik bağlantı noktaları ayrıca doğrulanır."
    ),

    "Bağlantı elemanı tork yetersizliği": (
        "Kritik bağlantı elemanları için hedef tork değerleri "
        "montaj standardında tanımlanır; uygulanan tork "
        "değerlerinin kontrolü ve kayıt altına alınması sağlanır."
    ),

    "Panel temas ve tolerans problemi": (
        "Panel boşluk, temas ve tolerans kontrolleri montaj "
        "kalite planına eklenir; kritik temas bölgeleri "
        "montaj sonrasında kontrol edilir."
    ),


    # --------------------------------------------------
    # MOTOR VE AKTARMA SISTEMI
    # --------------------------------------------------

    "Tahrik sensörü sinyal kararsızlığı": (
        "Tahrik sistemi sensörlerinde sinyal ve kalibrasyon "
        "kontrolü devreye alma planına eklenir; sensör "
        "değerleri referans değerlerle karşılaştırılır."
    ),

    "Soğutma devresi performans düşüşü": (
        "Soğutma devresinde akış, sıcaklık ve bağlantı "
        "kontrolleri periyodik bakım planına eklenir; "
        "performans düşüşü göstergeleri düzenli olarak izlenir."
    ),

    "Aktarma bağlantısı ayar problemi": (
        "Aktarma sistemi bağlantı ve ayar değerlerinin "
        "kontrolü montaj ve bakım prosedüründe standartlaştırılır; "
        "kritik hizalama değerleri doğrulanır."
    ),

    "Sızdırmazlık elemanı veya hortum bağlantısı kaçağı": (
        "Conta, hortum ve bağlantı noktalarının sızdırmazlık "
        "kontrolü montaj ve bakım planına eklenir; kaçak riski "
        "yüksek bölgeler standart kontrol listesi ile takip edilir."
    ),


    # --------------------------------------------------
    # BATARYA VE SARJ SISTEMI
    # --------------------------------------------------

    "Şarj konnektörü temas problemi": (
        "Şarj konnektörü terminal temas ve kilitleme "
        "kontrolleri bakım ve devreye alma prosedürüne eklenir; "
        "kritik terminal bağlantıları düzenli olarak kontrol edilir."
    ),

    "Batarya sıcaklık sensörü sapması": (
        "Batarya sıcaklık sensörlerinin karşılaştırmalı ölçüm "
        "ve kalibrasyon kontrolü bakım planına eklenir; "
        "sensörler arasındaki ölçüm farkları takip edilir."
    ),

    "Şarj kontrol yazılım uyumsuzluğu": (
        "Şarj kontrol sistemi yazılım sürüm yönetimi "
        "standartlaştırılır; güncelleme öncesinde bileşenler "
        "arasındaki sürüm uyumluluğu doğrulanır."
    ),

    "Batarya hücre veya modül dengesizliği": (
        "Batarya hücre ve modül gerilim farklarının izlenmesi "
        "bakım ve teşhis planına eklenir; belirgin dengesizlikler "
        "erken aşamada değerlendirilir."
    )
}


# --------------------------------------------------
# PREVENTION TYPE BY ROOT CAUSE TYPE
# --------------------------------------------------

PREVENTION_TYPE_BY_CAUSE_TYPE = {

    "Sensör/Kalibrasyon":
        "Kalibrasyon ve Ölçüm Standardizasyonu",

    "Pnömatik/Hidrolik":
        "Basınç ve Kaçak Kontrolü",

    "Mekanik":
        "Mekanik Kontrol ve Bakım",

    "Bakım/Aşınma":
        "Periyodik Bakım",

    "Termal/Akışkan":
        "Akışkan ve Termal Kontrol",

    "Elektrik/Elektronik":
        "Elektriksel Kontrol Standardizasyonu",

    "Yazılım/Haberleşme":
        "Yazılım ve Haberleşme Standardizasyonu",

    "Montaj/Tolerans":
        "Montaj ve Kalite Standardizasyonu",

    "Batarya/Elektrik":
        "Batarya İzleme ve Dengeleme"
}


# --------------------------------------------------
# D7 OWNER
# --------------------------------------------------
#
# D7'de önleyici aksiyonun teknik sahibi,
# ilgili kategorideki teknik destek mühendisidir.
#
# Saha Mühendisliği vaka lideri olarak kalır,
# ancak standardizasyon / teknik önlem ilgili
# teknik bölüm tarafından yürütülür.
#
# --------------------------------------------------

def get_d7_technical_owners():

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
                "D7 için birden fazla teknik "
                "aksiyon sahibi bulundu. "
                f"Case ID: {case_id}"
            )


        owners[
            case_id
        ] = role_name


    return owners


# --------------------------------------------------
# D7 ACTION STATUS
# --------------------------------------------------

def get_d7_action_status(
    step_status
):

    if step_status == "Devam Ediyor":

        return "Devam Ediyor"


    if step_status == "Tamamlandı":

        return "Tamamlandı"


    raise ValueError(
        "D7 için geçersiz step status: "
        f"{step_status}"
    )


# --------------------------------------------------
# BUILD D7 ACTION DESCRIPTION
# --------------------------------------------------

def build_d7_action_description(
    root_cause_name,
    preventive_action
):

    return (

        f"{root_cause_name}: "
        f"{preventive_action}"
    )


# --------------------------------------------------
# D7 QUERY
# --------------------------------------------------
#
# D7 aksiyonu yalnızca:
#
# 1. D4 primary root cause doğrulanmışsa,
# 2. D5 kalıcı aksiyon tamamlanmışsa,
# 3. D6 tamamlanmış ve başarılıysa,
# 4. D7 başlamış veya tamamlanmışsa
#
# oluşturulur.
#
# --------------------------------------------------

D7_QUERY = """
SELECT

    d7.case_id,

    edc.complaint_id,

    cc.category_name,

    fm.failure_mode_name,

    rca.root_cause_id,

    rc.root_cause_name,

    rc.cause_type,

    d5.solution_id,

    s.solution_name,

    d6.verification_status,

    d7.step_status,

    d7.started_date,

    d7.completed_date


FROM eight_d_steps AS d7


JOIN eight_d_cases AS edc

    ON edc.case_id =
        d7.case_id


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
        d7.case_id

    AND rca.verification_status =
        'Doğrulandı'

    AND rca.is_primary_root_cause = 1


JOIN root_causes AS rc

    ON rc.root_cause_id =
        rca.root_cause_id


JOIN eight_d_actions AS d5

    ON d5.case_id =
        d7.case_id

    AND d5.discipline_code =
        'D5'

    AND d5.action_type =
        'Kalıcı Düzeltici Aksiyon'


JOIN solutions AS s

    ON s.solution_id =
        d5.solution_id


JOIN eight_d_actions AS d6

    ON d6.case_id =
        d7.case_id

    AND d6.discipline_code =
        'D6'

    AND d6.action_type =
        'Doğrulama Aksiyonu'


WHERE

    d7.discipline_code = 'D7'

    AND d7.step_status IN (
        'Devam Ediyor',
        'Tamamlandı'
    )

    AND d5.action_status =
        'Tamamlandı'

    AND d6.action_status =
        'Tamamlandı'

    AND d6.verification_status =
        'Başarılı'


ORDER BY
    d7.case_id;
"""


# --------------------------------------------------
# GENERATE D7 ACTIONS
# --------------------------------------------------

def generate_d7_actions():

    cursor.execute(
        D7_QUERY
    )


    d7_rows = (
        cursor.fetchall()
    )


    print(
        "\nD7 aşamasına ulaşmış vaka sayısı:",
        len(d7_rows)
    )


    # --------------------------------------------------
    # MAPPING VALIDATION
    # --------------------------------------------------

    missing_root_causes = sorted({

        row[5]

        for row in d7_rows

        if row[5]
        not in PREVENTIVE_ACTION_BY_ROOT_CAUSE
    })


    if missing_root_causes:

        raise ValueError(
            "D7 önleyici aksiyonu tanımlanmamış "
            "kök nedenler var: "
            f"{missing_root_causes}"
        )


    missing_cause_types = sorted({

        row[6]

        for row in d7_rows

        if row[6]
        not in PREVENTION_TYPE_BY_CAUSE_TYPE
    })


    if missing_cause_types:

        raise ValueError(
            "D7 önleme tipi tanımlanmamış "
            "cause type değerleri var: "
            f"{missing_cause_types}"
        )


    # --------------------------------------------------
    # OWNERS
    # --------------------------------------------------

    technical_owners = (
        get_d7_technical_owners()
    )


    action_count = 0


    # --------------------------------------------------
    # CASE LOOP
    # --------------------------------------------------

    for row in d7_rows:

        (
            case_id,
            complaint_id,
            category_name,
            failure_mode_name,
            root_cause_id,
            root_cause_name,
            cause_type,
            solution_id,
            solution_name,
            d6_verification_status,
            d7_step_status,
            started_date,
            completed_date
        ) = row


        # --------------------------------------------------
        # OWNER
        # --------------------------------------------------

        if (
            case_id
            not in technical_owners
        ):

            raise ValueError(
                "D7 teknik aksiyon sahibi "
                "bulunamadı. "
                f"Case ID: {case_id}"
            )


        owner_role = (
            technical_owners[
                case_id
            ]
        )


        # --------------------------------------------------
        # PREVENTIVE ACTION
        # --------------------------------------------------

        preventive_action = (
            PREVENTIVE_ACTION_BY_ROOT_CAUSE[
                root_cause_name
            ]
        )


        prevention_type = (
            PREVENTION_TYPE_BY_CAUSE_TYPE[
                cause_type
            ]
        )


        # --------------------------------------------------
        # ACTION DESCRIPTION
        # --------------------------------------------------

        action_description = (
            build_d7_action_description(

                root_cause_name,

                preventive_action
            )
        )


        # --------------------------------------------------
        # ACTION STATUS
        # --------------------------------------------------

        action_status = (
            get_d7_action_status(
                d7_step_status
            )
        )


        # --------------------------------------------------
        # COMPLETION DATE
        # --------------------------------------------------

        if (
            action_status
            == "Tamamlandı"
        ):

            completion_date = (
                completed_date
            )

        else:

            completion_date = None


        # --------------------------------------------------
        # INSERT D7 ACTION
        # --------------------------------------------------
        #
        # solution_id:
        #
        # D5'te doğrulanan çözümle bağlantıyı korumak
        # için aynı solution_id kullanılır.
        #
        # D7 bir doğrulama aksiyonu olmadığı için:
        #
        # verification_method    -> NULL
        # acceptance_criterion   -> NULL
        # verification_status    -> NULL
        # verification_note      -> NULL
        #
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

                verification_method,

                acceptance_criterion,

                verification_status,

                verification_note
            )

            VALUES (
                ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?,
                ?, ?
            )
        """, (

            case_id,

            "D7",

            "Önleyici Aksiyon",

            action_description,

            owner_role,

            started_date,

            completion_date,

            action_status,

            solution_id,

            None,

            None,

            None,

            None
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
            "Cause Type:",
            cause_type
        )

        print(
            "Prevention Type:",
            prevention_type
        )

        print(
            "Verified D5 Solution:",
            solution_name
        )

        print(
            "D6 Verification:",
            d6_verification_status
        )

        print(
            "D7 Owner:",
            owner_role
        )

        print(
            "D7 Status:",
            action_status
        )


    return action_count


# --------------------------------------------------
# MAIN
# --------------------------------------------------

try:

    # --------------------------------------------------
    # CLEAR OLD D7 ACTIONS
    # --------------------------------------------------

    clear_existing_d7_action_data()


    # --------------------------------------------------
    # GENERATE D7
    # --------------------------------------------------

    generated_action_count = (
        generate_d7_actions()
    )


    # --------------------------------------------------
    # COMMIT
    # --------------------------------------------------

    conn.commit()


    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    print(
        "\nD7 önleyici aksiyon üretimi tamamlandı."
    )


    print(
        "Oluşturulan D7 aksiyon sayısı:",
        generated_action_count
    )


    cursor.execute("""
        SELECT

            action_status,

            COUNT(*)

        FROM eight_d_actions

        WHERE
            discipline_code = 'D7'

        GROUP BY
            action_status

        ORDER BY
            action_status
    """)


    print(
        "\nD7 aksiyon durum dağılımı:"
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


    # --------------------------------------------------
    # OWNER DISTRIBUTION
    # --------------------------------------------------

    cursor.execute("""
        SELECT

            owner_role,

            COUNT(*)

        FROM eight_d_actions

        WHERE
            discipline_code = 'D7'

        GROUP BY
            owner_role

        ORDER BY
            COUNT(*) DESC,
            owner_role
    """)


    print(
        "\nD7 aksiyon sahibi dağılımı:"
    )


    for (
        owner_role,
        action_count
    ) in cursor.fetchall():

        print(
            "-",
            owner_role,
            ":",
            action_count
        )


    # --------------------------------------------------
    # BASIC DATA CONTROL
    # --------------------------------------------------

    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_actions

        WHERE
            discipline_code = 'D7'

            AND (
                action_description IS NULL
                OR owner_role IS NULL
                OR solution_id IS NULL
            )
    """)


    missing_data_count = (
        cursor.fetchone()[0]
    )


    print(
        "\nEksik temel D7 verisi:",
        missing_data_count
    )


except Exception as error:

    conn.rollback()


    print(
        "\nD7 önleyici aksiyonlar "
        "oluşturulamadı."
    )


    print(
        "Hata:",
        error
    )


finally:

    conn.close()
