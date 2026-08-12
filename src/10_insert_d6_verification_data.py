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
# ENSURE D6 VERIFICATION COLUMNS
# --------------------------------------------------

def ensure_d6_schema():

    cursor.execute("""
        PRAGMA table_info(
            eight_d_actions
        )
    """)

    existing_columns = {
        row[1]
        for row in cursor.fetchall()
    }


    required_columns = {

        "verification_method": "TEXT",

        "acceptance_criterion": "TEXT"
    }


    for (
        column_name,
        column_definition
    ) in required_columns.items():

        if column_name not in existing_columns:

            cursor.execute(
                f"""
                ALTER TABLE eight_d_actions
                ADD COLUMN {column_name}
                {column_definition}
                """
            )


# --------------------------------------------------
# CLEAR EXISTING D6 ACTION DATA
# --------------------------------------------------

def clear_existing_d6_action_data():

    cursor.execute("""
        DELETE FROM eight_d_actions
        WHERE discipline_code = 'D6'
    """)


# --------------------------------------------------
# RESET D5 VERIFICATION BEFORE D6 REBUILD
# --------------------------------------------------
#
# D6 script can be rerun independently.
#
# Before rebuilding D6 results, previous D6 outcomes
# stored on D5 actions are reset to "Bekliyor".
# Cases that currently reach completed D6 will be
# updated again during generate_d6_actions().
#
# --------------------------------------------------

def reset_d5_verification_before_d6():

    cursor.execute("""
        UPDATE eight_d_actions

        SET
            verification_status = 'Bekliyor',

            verification_note = CASE

                WHEN action_status = 'Tamamlandı'
                THEN
                    'Kalıcı düzeltici aksiyon tamamlandı. '
                    || 'Aksiyonun etkinliği D6 aşamasında '
                    || 'doğrulanacaktır.'

                WHEN action_status = 'Devam Ediyor'
                THEN
                    'Kalıcı düzeltici aksiyon uygulanmaya '
                    || 'devam etmektedir. Aksiyon tamamlandıktan '
                    || 'sonra etkinlik doğrulaması D6 aşamasında '
                    || 'gerçekleştirilecektir.'

                ELSE verification_note
            END

        WHERE
            discipline_code = 'D5'

            AND action_type =
                'Kalıcı Düzeltici Aksiyon'
    """)


# --------------------------------------------------
# VERIFICATION METHOD BY SOLUTION TYPE
# --------------------------------------------------

VERIFICATION_METHOD_BY_SOLUTION_TYPE = {

    "Kalibrasyon/Ayar": (
        "Uygulama sonrası ilgili ölçüm ve kalibrasyon "
        "değerleri referans değerlerle karşılaştırılır "
        "ve fonksiyonel kontrol gerçekleştirilir."
    ),

    "Kontrol/Teşhis": (
        "İlgili sistem çalışma koşullarında tekrar test "
        "edilir, arıza belirtileri ve çalışma parametreleri "
        "kontrol edilerek sonuç değerlendirilir."
    ),

    "Elektriksel Müdahale": (
        "Elektriksel süreklilik, bağlantı durumu ve gerekli "
        "gerilim veya temas değerleri kontrol edilir; "
        "ardından sistem fonksiyon testi uygulanır."
    ),

    "Yazılım Güncellemesi": (
        "Yazılım sürümü doğrulanır ve güncelleme sonrası "
        "ilgili fonksiyonlar ile haberleşme davranışı "
        "fonksiyonel testlerle kontrol edilir."
    ),

    "Mekanik Müdahale": (
        "Mekanik bağlantı, hizalama, boşluk ve çalışma "
        "durumu kontrol edilir; ilgili sistem fonksiyonel "
        "olarak tekrar test edilir."
    ),

    "Bakım/Onarım": (
        "Bakım veya onarım sonrasında ilgili bileşenlerin "
        "temizlik, yağlama, bağlantı, hizalama ve çalışma "
        "durumu kontrol edilir; sistem çalışma koşullarında "
        "fonksiyonel olarak tekrar test edilir."
    ),

    "Parça Değişimi": (
        "Değiştirilen parçanın montaj ve teknik uygunluğu "
        "kontrol edilir; ardından ilgili sistem fonksiyonel "
        "olarak tekrar test edilir."
    ),

    "Akışkan/Kaçak İşlemi": (
        "Akışkan seviyesi, basınç ve sızdırmazlık koşulları "
        "kontrol edilir; sistem çalışma performansı "
        "fonksiyonel test ile doğrulanır."
    )
}

# --------------------------------------------------
# BUILD ACCEPTANCE CRITERION
# --------------------------------------------------

def build_acceptance_criterion(
    failure_mode_name
):

    return (

        f"Uygulanan kalıcı düzeltici aksiyon sonrasında "
        f"'{failure_mode_name}' problemi ilgili çalışma "
        f"ve fonksiyon testlerinde tekrar oluşmamalı; "
        f"sistem beklenen fonksiyonunu kararlı ve "
        f"güvenli biçimde sürdürmelidir."
    )

# --------------------------------------------------
# D6 OWNER
# --------------------------------------------------
#
# D6 saha doğrulamasını vaka lideri olan
# Saha Mühendisliği rolü yürütür.
#
# --------------------------------------------------

def get_d6_owners():

    cursor.execute("""
        SELECT
            case_id,
            role_name

        FROM eight_d_team_members

        WHERE
            is_team_lead = 1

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
                "Bir vaka için birden fazla "
                "8D takım lideri bulundu. "
                f"Case ID: {case_id}"
            )

        owners[
            case_id
        ] = role_name


    return owners


# --------------------------------------------------
# D6 ACTION STATUS
# --------------------------------------------------

def get_d6_action_status(
    step_status
):

    if step_status == "Devam Ediyor":

        return "Devam Ediyor"


    if step_status == "Tamamlandı":

        return "Tamamlandı"


    raise ValueError(
        "D6 için geçersiz step status: "
        f"{step_status}"
    )


# --------------------------------------------------
# D6 VERIFICATION STATUS
# --------------------------------------------------
#
# Mevcut sentetik süreç yapısında D6 tamamlanmadan
# D7 veya D8'e geçilemez.
#
# Bu nedenle:
#
# Devam Ediyor -> Bekliyor
# Tamamlandı   -> Başarılı
#
# Başarısız seçeneği şemada gerçek kullanım için
# korunmaktadır fakat sentetik süreçte rastgele
# başarısızlık üretilmemektedir.
#
# --------------------------------------------------

def get_d6_verification_status(
    step_status
):

    if step_status == "Devam Ediyor":

        return "Bekliyor"


    if step_status == "Tamamlandı":

        return "Başarılı"


    raise ValueError(
        "D6 doğrulaması için geçersiz "
        f"step status: {step_status}"
    )


# --------------------------------------------------
# BUILD D6 ACTION DESCRIPTION
# --------------------------------------------------

def build_d6_action_description(
    solution_name,
    verification_method
):

    return (

        f"{solution_name}: "
        f"{verification_method}"
    )


# --------------------------------------------------
# BUILD D6 VERIFICATION NOTE
# --------------------------------------------------

def build_d6_verification_note(
    verification_status,
    solution_name
):

    if verification_status == "Bekliyor":

        return (

            f"{solution_name} için doğrulama çalışması "
            "devam etmektedir. Tanımlanan kabul kriterinin "
            "sağlanıp sağlanmadığı henüz kesinleşmemiştir."
        )


    if verification_status == "Başarılı":

        return (

            f"{solution_name} için doğrulama kontrolleri "
            "tamamlanmış ve tanımlanan kabul kriterinin "
            "sağlandığı kabul edilmiştir."
        )


    if verification_status == "Başarısız":

        return (

            f"{solution_name} için doğrulama tamamlanmış "
            "ancak tanımlanan kabul kriteri sağlanamamıştır. "
            "Kalıcı düzeltici aksiyon yeniden "
            "değerlendirilmelidir."
        )


    raise ValueError(
        "Geçersiz D6 verification status: "
        f"{verification_status}"
    )


# --------------------------------------------------
# D6 DATA QUERY
# --------------------------------------------------
#
# D6 yalnızca:
#
# - D6 başlamış veya tamamlanmışsa,
# - D5 kalıcı aksiyonu mevcutsa,
# - D5 aksiyonu tamamlanmışsa
#
# oluşturulur.
#
# TRIZ analizine burada JOIN yapılmaz.
#
# Çünkü D5 artık seçilmiş TRIZ contradiction
# sonuçlarını kendi kalıcı aksiyon açıklamasında
# zaten taşımaktadır.
#
# Bir case için yalnızca bir D5 kalıcı aksiyonunun
# etkinliği doğrulanır.
#
# --------------------------------------------------

D6_QUERY = """
SELECT

    d6.case_id,

    edc.complaint_id,

    c.status,

    cc.category_name,

    fm.failure_mode_name,

    d5.action_id,

    d5.solution_id,

    s.solution_name,

    s.solution_type,

    d6.step_status,

    d6.started_date,

    d6.completed_date


FROM eight_d_steps AS d6


JOIN eight_d_cases AS edc

    ON edc.case_id =
        d6.case_id


JOIN complaints AS c

    ON c.complaint_id =
        edc.complaint_id


JOIN complaint_categories AS cc

    ON cc.category_id =
        c.category_id


JOIN failure_modes AS fm

    ON fm.failure_mode_id =
        c.failure_mode_id


JOIN eight_d_actions AS d5

    ON d5.case_id =
        d6.case_id

    AND d5.discipline_code =
        'D5'

    AND d5.action_type =
        'Kalıcı Düzeltici Aksiyon'


JOIN solutions AS s

    ON s.solution_id =
        d5.solution_id


WHERE

    d6.discipline_code = 'D6'

    AND d6.step_status IN (
        'Devam Ediyor',
        'Tamamlandı'
    )

    AND d5.action_status =
        'Tamamlandı'


ORDER BY
    d6.case_id;
"""

# --------------------------------------------------
# UPDATE D5 VERIFICATION RESULT
# --------------------------------------------------

def update_d5_verification(
    d5_action_id,
    verification_status,
    solution_name
):

    if verification_status == "Başarılı":

        verification_note = (

            f"{solution_name} kalıcı düzeltici aksiyonunun "
            "etkinliği D6 aşamasında başarıyla doğrulandı."
        )


    elif verification_status == "Bekliyor":

        verification_note = (

            f"{solution_name} kalıcı düzeltici aksiyonunun "
            "D6 etkinlik doğrulaması devam etmektedir."
        )


    elif verification_status == "Başarısız":

        verification_note = (

            f"{solution_name} kalıcı düzeltici aksiyonu "
            "D6 doğrulamasında beklenen etkinliği "
            "sağlayamamıştır."
        )


    else:

        raise ValueError(
            "D5 güncellemesi için geçersiz "
            "verification status: "
            f"{verification_status}"
        )


    cursor.execute("""
        UPDATE eight_d_actions

        SET
            verification_status = ?,
            verification_note = ?

        WHERE
            action_id = ?
    """, (

        verification_status,
        verification_note,
        d5_action_id
    ))


# --------------------------------------------------
# GENERATE D6 ACTIONS
# --------------------------------------------------

def generate_d6_actions():

    cursor.execute(
        D6_QUERY
    )


    d6_rows = (
        cursor.fetchall()
    )


    print(
        "\nD6 doğrulamasına ulaşmış vaka sayısı:",
        len(d6_rows)
    )


    d6_owners = (
        get_d6_owners()
    )


    action_count = 0


    for row in d6_rows:

        (
            case_id,
            complaint_id,
            complaint_status,
            category_name,
            failure_mode_name,
            d5_action_id,
            solution_id,
            solution_name,
            solution_type,
            step_status,
            started_date,
            completed_date
        ) = row


        # --------------------------------------------------
        # OWNER
        # --------------------------------------------------

        if case_id not in d6_owners:

            raise ValueError(
                "D6 doğrulama sorumlusu "
                "bulunamadı. "
                f"Case ID: {case_id}"
            )


        owner_role = (
            d6_owners[
                case_id
            ]
        )


        # --------------------------------------------------
        # VERIFICATION METHOD
        # --------------------------------------------------

        if (
            solution_type
            not in VERIFICATION_METHOD_BY_SOLUTION_TYPE
        ):

            raise ValueError(
                "D6 doğrulama yöntemi tanımlanmamış "
                "solution type: "
                f"{solution_type}"
            )


        verification_method = (
            VERIFICATION_METHOD_BY_SOLUTION_TYPE[
                solution_type
            ]
        )

        # --------------------------------------------------
        # ACCEPTANCE CRITERION
        # --------------------------------------------------

        acceptance_criterion = (
            build_acceptance_criterion(
                failure_mode_name
            )
        )


        # --------------------------------------------------
        # STATUS
        # --------------------------------------------------

        action_status = (
            get_d6_action_status(
                step_status
            )
        )


        verification_status = (
            get_d6_verification_status(
                step_status
            )
        )


        # --------------------------------------------------
        # DESCRIPTION
        # --------------------------------------------------

        action_description = (
            build_d6_action_description(

                solution_name,
                verification_method
            )
        )

        verification_note = (
            build_d6_verification_note(

                verification_status,
                solution_name
            )
        )


        # --------------------------------------------------
        # COMPLETION DATE
        # --------------------------------------------------

        if action_status == "Tamamlandı":

            completion_date = (
                completed_date
            )

        else:

            completion_date = None


        # --------------------------------------------------
        # INSERT D6 ACTION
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

            "D6",

            "Doğrulama Aksiyonu",

            action_description,

            owner_role,

            started_date,

            completion_date,

            action_status,

            solution_id,

            verification_method,

            acceptance_criterion,

            verification_status,

            verification_note
        ))


        # --------------------------------------------------
        # UPDATE D5 VERIFICATION
        # --------------------------------------------------

        update_d5_verification(

            d5_action_id,

            verification_status,

            solution_name
        )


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
            "Solution:",
            solution_name
        )

        print(
            "Solution Type:",
            solution_type
        )

        print(
            "Owner:",
            owner_role
        )

        print(
            "D6 Status:",
            action_status
        )

        print(
            "Verification:",
            verification_status
        )


    return action_count


# --------------------------------------------------
# MAIN
# --------------------------------------------------

try:

    # --------------------------------------------------
    # ENSURE D6 COLUMNS
    # --------------------------------------------------

    ensure_d6_schema()
    

    # --------------------------------------------------
    # CLEAR OLD D6 ACTIONS
    # --------------------------------------------------

    clear_existing_d6_action_data()


    # --------------------------------------------------
    # RESET D5 VERIFICATION STATE
    # --------------------------------------------------

    reset_d5_verification_before_d6()


    # --------------------------------------------------
    # GENERATE D6
    # --------------------------------------------------

    generated_action_count = (
        generate_d6_actions()
    )


    # --------------------------------------------------
    # COMMIT
    # --------------------------------------------------

    conn.commit()


    # --------------------------------------------------
    # SUMMARY
    # --------------------------------------------------

    print(
        "\nD6 doğrulama aksiyonu üretimi tamamlandı."
    )


    print(
        "Oluşturulan D6 aksiyon sayısı:",
        generated_action_count
    )


    cursor.execute("""
        SELECT

            verification_status,

            COUNT(*)

        FROM eight_d_actions

        WHERE
            discipline_code = 'D6'

        GROUP BY
            verification_status

        ORDER BY
            verification_status
    """)


    print(
        "\nD6 doğrulama durum dağılımı:"
    )


    for (
        verification_status,
        verification_count
    ) in cursor.fetchall():

        print(
            "-",
            verification_status,
            ":",
            verification_count
        )


    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_actions

        WHERE
            discipline_code = 'D5'

            AND verification_status =
                'Başarılı'
    """)


    verified_d5_count = (
        cursor.fetchone()[0]
    )


    print(
        "\nD6 tarafından başarıyla doğrulanan "
        "D5 aksiyon sayısı:",
        verified_d5_count
    )


    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_actions

        WHERE
            discipline_code = 'D5'

            AND verification_status =
                'Bekliyor'
    """)


    waiting_d5_count = (
        cursor.fetchone()[0]
    )


    print(
        "D6 doğrulaması devam eden "
        "D5 aksiyon sayısı:",
        waiting_d5_count
    )


except Exception as error:

    conn.rollback()


    print(
        "\nD6 doğrulama aksiyonları "
        "oluşturulamadı."
    )


    print(
        "Hata:",
        error
    )


finally:

    conn.close()
