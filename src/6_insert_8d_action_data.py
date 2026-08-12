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
# CLEAR EXISTING ACTION DATA
# --------------------------------------------------

def clear_existing_action_data():

    cursor.execute(
        "DELETE FROM eight_d_actions"
    )

    cursor.execute("""
        DELETE FROM sqlite_sequence
        WHERE name = 'eight_d_actions'
    """)

# --------------------------------------------------
# D3 ACTION DATA
# --------------------------------------------------

d3_query = """
SELECT
    edc.case_id,
    c.complaint_id,
    cc.category_name,
    fm.failure_mode_name,
    eds.step_status,
    eds.started_date,
    eds.completed_date

FROM eight_d_cases AS edc

JOIN complaints AS c
    ON c.complaint_id = edc.complaint_id

JOIN complaint_categories AS cc
    ON cc.category_id = c.category_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = c.category_id

JOIN eight_d_steps AS eds
    ON eds.case_id = edc.case_id
    AND eds.discipline_code = 'D3'

WHERE eds.step_status IN (
    'Devam Ediyor',
    'Tamamlandı'
)

ORDER BY
    edc.case_id;
"""

# --------------------------------------------------
# TEMPORARY ACTIONS BY FAILURE MODE
# --------------------------------------------------

TEMPORARY_ACTION_BY_FAILURE_MODE = {

    # KAPI SISTEMI
    "Kapının kapanma komutuna tepki vermemesi": (
        "Kapı mekanizması, kontrol sinyali ve aktüatör çalışması "
        "kontrol edilerek kapının güvenli şekilde çalışmasını sağlayacak "
        "geçici saha önlemi uygulanır."
    ),

    "Kapalı konum bilgisinin alınamaması": (
        "Kapı konum sensörü ve bağlantıları kontrol edilerek "
        "kapalı konum bilgisinin güvenilir şekilde izlenmesini sağlayacak "
        "geçici kontrol uygulanır."
    ),

    "Kapı hareketinin yavaş veya düzensiz olması": (
        "Kapı mekanizması, hareket direnci ve tahrik sistemi kontrol edilerek "
        "kapı hareketini geçici olarak kararlı hale getirecek ayar veya "
        "kontrol işlemi uygulanır."
    ),

    "Kapı kapalıyken açık kapı uyarısı oluşması": (
        "Kapı konum sensörü ve sinyal bağlantıları kontrol edilerek "
        "yanlış açık kapı uyarısının etkisini sınırlandıracak "
        "geçici saha kontrolü uygulanır."
    ),


    # HVAC
    "Yetersiz kabin soğutma performansı": (
        "HVAC sıcaklık, basınç ve çalışma parametreleri kontrol edilerek "
        "kabin soğutma performansını geçici olarak iyileştirecek "
        "işletim önlemi uygulanır."
    ),

    "Yolcu hava kanallarında düşük hava debisi": (
        "Hava kanalları, filtreler ve fan çalışma durumu kontrol edilerek "
        "hava debisini sınırlandıran koşullar geçici olarak giderilir."
    ),

    "Hedef kabin sıcaklığına geç ulaşılması": (
        "HVAC çalışma ayarları ve sıcaklık sensörleri kontrol edilerek "
        "hedef sıcaklığa ulaşma süresini iyileştirecek geçici "
        "işletim ayarı uygulanır."
    ),

    "İklimlendirme sisteminin aralıklı devre dışı kalması": (
        "HVAC kontrol sistemi ve hata kayıtları incelenerek "
        "sistemin devre dışı kalmasına neden olan koşul izlenir ve "
        "çalışmayı sürdürecek geçici önlem uygulanır."
    ),


    # ELEKTRIK VE ELEKTRONIK
    "Aralıklı elektrik sistemi uyarısı": (
        "İlgili elektrik devresi, hata kayıtları ve bağlantılar "
        "kontrol edilerek uyarının tekrar oluşmasını izlemeye yönelik "
        "geçici saha kontrolü uygulanır."
    ),

    "Elektronik bileşende geçici enerji kesintisi": (
        "Bileşenin besleme gerilimi, sigorta ve bağlantıları kontrol edilerek "
        "enerji sürekliliğini geçici olarak sağlayacak önlem uygulanır."
    ),

    "Sensör besleme gerilimi uyarısı": (
        "Sensör besleme hattı, bağlantılar ve gerilim değerleri kontrol edilerek "
        "sensörün güvenilir şekilde çalışmasını sağlayacak geçici "
        "elektriksel kontrol uygulanır."
    ),

    "Gösterge veya kontrol panelinin geçici devre dışı kalması": (
        "Panel beslemesi, haberleşme bağlantıları ve hata kayıtları kontrol edilerek "
        "fonksiyonun yeniden kullanılmasını sağlayacak geçici sistem önlemi uygulanır."
    ),

    "Yardımcı elektrik devresinde düzensiz çalışma": (
        "Yardımcı elektrik devresi ve bağlantıları kontrol edilerek "
        "düzensiz çalışmanın etkisini sınırlandıracak geçici "
        "elektriksel önlem uygulanır."
    ),


    # YAZILIM VE HABERLESME
    "Aralıklı CAN haberleşme kesintisi": (
        "CAN hattı hata kayıtları ve bağlantı durumu kontrol edilerek "
        "haberleşmenin sürekliliğini izlemeye ve kesintinin etkisini "
        "sınırlandırmaya yönelik geçici önlem uygulanır."
    ),

    "Kontrol üniteleri arasında yazılım uyumsuzluğu": (
        "Kontrol ünitelerinin yazılım ve konfigürasyon bilgileri kontrol edilerek "
        "uyumsuz fonksiyonların etkisini sınırlandıracak geçici "
        "konfigürasyon önlemi uygulanır."
    ),

    "Yeniden başlatma sonrası kaybolan haberleşme hatası": (
        "Hata kayıtları alınarak haberleşme sistemi izlemeye alınır ve "
        "problem tekrar oluşana kadar kontrollü yeniden başlatma yöntemi "
        "geçici önlem olarak uygulanır."
    ),

    "Fonksiyonun yazılım komutuna gecikmeli veya hatalı tepki vermesi": (
        "Komut, sinyal ve yazılım hata kayıtları kontrol edilerek "
        "fonksiyonun güvenli kullanımını sürdürecek geçici "
        "işletim veya parametre önlemi uygulanır."
    ),


    # FREN SISTEMI
    "Düşük hızda anormal fren sesi": (
        "Fren bileşenleri görsel ve fonksiyonel olarak kontrol edilerek "
        "sesin güvenlik etkisi değerlendirilir ve araç izlemeye alınır."
    ),

    "Tekrarlı frenlemede titreşim veya düzensiz tepki": (
        "Fren sistemi güvenlik kontrolüne alınarak titreşim ve frenleme "
        "davranışı değerlendirilir; gerekli görülürse araç kullanımı "
        "geçici olarak sınırlandırılır."
    ),

    "Fren sensörü uyarısı veya sağ-sol ölçüm farkı": (
        "Fren sensörleri ve sağ-sol ölçüm değerleri kontrol edilerek "
        "güvenilir olmayan ölçümün etkisini sınırlandıracak "
        "geçici kontrol uygulanır."
    ),

    "Fren pedalında sertlik veya gecikmeli tepki": (
        "Fren sistemi ve pedal tepkisi güvenlik açısından kontrol edilerek "
        "problem doğrulanana kadar aracın kullanımına yönelik gerekli "
        "geçici güvenlik önlemi uygulanır."
    ),


    # GOVDE VE IC TRIM
    "İç trim titreşim veya tıkırtı sesi": (
        "Ses kaynağı belirlenerek ilgili trim bağlantıları kontrol edilir ve "
        "şikâyeti geçici olarak azaltacak sabitleme uygulanır."
    ),

    "Panel temas veya sürtünme sesi": (
        "Temas eden panel bölgeleri belirlenerek sürtünmeyi azaltacak "
        "geçici ayırma veya sabitleme işlemi uygulanır."
    ),

    "Bağlantı gevşekliğine bağlı gövde sesi": (
        "İlgili bağlantılar kontrol edilerek gevşek bağlantının etkisini "
        "sınırlandıracak geçici sıkma veya sabitleme işlemi uygulanır."
    ),


    # MOTOR VE AKTARMA
    "Tahrik sistemi tepkisinde düzensizlik": (
        "Tahrik sistemi çalışma değerleri ve hata kayıtları kontrol edilerek "
        "düzensiz tepkinin etkisini sınırlandıracak geçici "
        "işletim önlemi uygulanır."
    ),

    "Tahrik sistemi sıcaklık veya soğutma uyarısı": (
        "Sıcaklık ve soğutma sistemi değerleri kontrol edilerek "
        "sistem güvenli çalışma sınırlarında tutulur ve gerekli "
        "geçici kullanım kısıtlaması uygulanır."
    ),

    "Aktarma bağlantısında titreşim": (
        "Aktarma bağlantıları ve titreşim davranışı kontrol edilerek "
        "problemin ilerlemesini sınırlandıracak geçici kontrol veya "
        "kullanım önlemi uygulanır."
    ),

    "Motor veya tahrik sisteminde güç kaybı": (
        "Motor ve tahrik sistemi hata kayıtları ile çalışma değerleri "
        "kontrol edilerek güç kaybının güvenli kullanıma etkisi değerlendirilir "
        "ve gerekli geçici kullanım önlemi uygulanır."
    ),

    "Motor veya aktarma bölgesinde sıvı kaçağı": (
        "Kaçağın kaynağı ve seviyesi kontrol edilerek sıvı kaybının "
        "ilerlemesini önleyecek geçici sızdırmazlık veya kullanım "
        "önlemi uygulanır."
    ),


    # BATARYA VE SARJ
    "Şarj bağlantısı veya şarj başlangıç problemi": (
        "Şarj bağlantısı, konnektör ve sistem durumu kontrol edilerek "
        "güvenli şarj işlemini sağlayacak geçici bağlantı veya "
        "işletim önlemi uygulanır."
    ),

    "Batarya sıcaklık sensörü ölçüm farkı": (
        "Batarya sıcaklık sensörlerinin ölçümleri karşılaştırılarak "
        "güvenilir olmayan verinin etkisini sınırlandıracak "
        "geçici izleme önlemi uygulanır."
    ),

    "Şarj kontrol iletişimi veya yazılım problemi": (
        "Şarj kontrol haberleşmesi ve hata kayıtları incelenerek "
        "şarj fonksiyonunun güvenli çalışmasını sağlayacak geçici "
        "sistem veya yazılım önlemi uygulanır."
    ),

    "Batarya gerilim dengesizliği uyarısı": (
        "Batarya hücre ve modül gerilimleri kontrol edilerek "
        "dengesizliğin güvenli çalışma üzerindeki etkisi değerlendirilir "
        "ve gerekli geçici kullanım veya şarj kısıtlaması uygulanır."
    )
}

# --------------------------------------------------
# TEAM LEAD DATA
# --------------------------------------------------

def get_team_leads():

    cursor.execute("""
        SELECT
            case_id,
            role_name

        FROM eight_d_team_members

        WHERE
            department_name = 'Saha Mühendisliği'
            AND is_team_lead = 1
    """)

    return {
        case_id: role_name

        for (
            case_id,
            role_name
        ) in cursor.fetchall()
    }

# --------------------------------------------------
# ACTION STATUS
# --------------------------------------------------

def get_action_status(
    step_status
):

    if step_status == "Tamamlandı":
        return "Tamamlandı"

    if step_status == "Devam Ediyor":
        return "Devam Ediyor"

    raise ValueError(
        "D3 için geçersiz step status: "
        f"{step_status}"
    )

# --------------------------------------------------
# GENERATE D3 ACTIONS
# --------------------------------------------------

def generate_d3_actions():

    cursor.execute(
        d3_query
    )

    d3_rows = (
        cursor.fetchall()
    )

    print(
        "\nD3 aşamasına ulaşmış vaka sayısı:",
        len(d3_rows)
    )


    team_leads = (
        get_team_leads()
    )


    action_count = 0


    for row in d3_rows:

        (
            case_id,
            complaint_id,
            category_name,
            failure_mode_name,
            step_status,
            started_date,
            completed_date
        ) = row


        # Arızaya özel geçici aksiyon
        action_description = (
            TEMPORARY_ACTION_BY_FAILURE_MODE[
                failure_mode_name
            ]
        )


        # D1'de belirlenen Saha Mühendisliği lideri
        owner_role = (
            team_leads[
                case_id
            ]
        )


        # D3 step durumu -> action durumu
        action_status = (
            get_action_status(
                step_status
            )
        )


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
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            case_id,
            "D3",
            "Geçici Aksiyon",
            action_description,
            owner_role,
            started_date,
            completed_date,
            action_status,
            None,
            None,
            None
        ))


        action_count += 1


    return action_count


# --------------------------------------------------
# MAIN
# --------------------------------------------------

try:

    clear_existing_action_data()

    generated_action_count = (
        generate_d3_actions()
    ) # parantezler fonksiyona git ve şu an çalıştır anlamına geliyor

    conn.commit()

    print(
        "\nD3 geçici aksiyon üretimi tamamlandı."
    )

    print(
        "Oluşturulan D3 aksiyon sayısı:",
        generated_action_count
    )


except Exception:

    conn.rollback()

    raise


finally:

    conn.close()
