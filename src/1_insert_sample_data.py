import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from project_config import (
        DATA_END_DATE,
        DATA_START_DATE,
        RANDOM_SEED,
        REFERENCE_DATE
)


# --------------------------------------------------
# DATABASE PATH
# --------------------------------------------------

current_folder = Path(__file__).resolve().parent

if current_folder.name == "src":
    project_folder = current_folder.parent
else:
    project_folder = current_folder

database_path = project_folder / "database" / "field_complaints.db"


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

conn = sqlite3.connect(database_path) # sql e bağlanır
cursor = conn.cursor() # sql komutlarını çalıştırır

cursor.execute("PRAGMA foreign_keys = ON") # foreign key kuralları aktif hale getirildi


# --------------------------------------------------
# EXPECTED DATABASE STRUCTURE
# --------------------------------------------------

expected_columns = {
    "system_parameters": {
        "parameter_name",
        "parameter_value",
        "description"
    },
    "failure_modes": {
        "failure_mode_id",
        "category_id",
        "failure_mode_name",
        "description",
        "safety_impact_score",
        "customer_impact_score",
        "is_active"
    },
    "vehicle_models": # tablo
    {
        "model_id",
        "model_name",
        "vehicle_type"
    }# degerleri 
    ,
    "complaint_categories": {
        "category_id",
        "category_name",
        "description"
    },
    "complaints": {
        "complaint_id",
        "failure_mode_id",
        "complaint_date",
        "resolution_date",
        "last_update_date",
        "model_id", # foreign key
        "category_id", # foreign key
        "complaint_description",
        "severity_level",
        "status",
        "complaint_source"
    },
    "root_causes": {
        "root_cause_id",
        "root_cause_name",
        "cause_type",
        "description"
    },
    "solutions": {
        "solution_id",
        "solution_name",
        "solution_type",
        "description"
    },
    "complaint_root_causes": {
        "complaint_id", # foreign key
        "root_cause_id",  # foreign key
        "confidence_score"
    },
    "root_cause_solutions": {
        "root_cause_id", # foreign key
        "solution_id", # foreign key
        "effectiveness_score"
    }
}
# bu bir dictionary mantığı -> anahtar : deger


# --------------------------------------------------
# SCHEMA VALIDATION
# --------------------------------------------------

def validate_schema(): # şema dogrulama fonksiyonu

    for table_name, required_columns in expected_columns.items():
        # expected_columns içerisindeki anahtar : deger leri tek tek dolasir

        cursor.execute(f"PRAGMA table_info({table_name})") # tablo yapısını anlatir

        table_columns = {
            row[1]
            for row in cursor.fetchall()
        }

        missing_columns = required_columns - table_columns

        if missing_columns:

            raise RuntimeError(
                f"{table_name} tablosunda eksik veya farklı isimli "
                f"sütunlar var: {missing_columns}"
            ) # hata oluşturur
# def fonksiyon tanımlar


# --------------------------------------------------
# CLEAR EXISTING SAMPLE DATA
# --------------------------------------------------

def clear_existing_data(): # veri temizleme fonksiyonu

    # Bu script proje tamamen üretildikten sonra da yeniden
    # çalıştırılabilir. Önce complaints tablosuna bağlı bütün
    # 8D/TRIZ türetilmiş verileri temizlenir.
    cursor.execute("DELETE FROM eight_d_triz_case_portfolio")
    cursor.execute("DELETE FROM eight_d_triz_analysis")
    cursor.execute("DELETE FROM eight_d_root_cause_analysis")
    cursor.execute("DELETE FROM eight_d_assessments")
    cursor.execute("DELETE FROM eight_d_actions")
    cursor.execute("DELETE FROM eight_d_team_members")
    cursor.execute("DELETE FROM eight_d_steps")
    cursor.execute("DELETE FROM eight_d_cases")

    cursor.execute("DELETE FROM root_cause_solutions")
    cursor.execute("DELETE FROM complaint_root_causes")

    cursor.execute("DELETE FROM complaints")
    cursor.execute("DELETE FROM failure_modes")
    cursor.execute("DELETE FROM root_causes")
    cursor.execute("DELETE FROM solutions")

    cursor.execute("DELETE FROM complaint_categories")
    cursor.execute("DELETE FROM vehicle_models")

    cursor.execute("""
        DELETE FROM sqlite_sequence
        WHERE name IN (
            'vehicle_models',
            'complaint_categories',
            'failure_modes',
            'complaints',
            'root_causes',
            'solutions',
            'eight_d_cases',
            'eight_d_team_members',
            'eight_d_actions',
            'eight_d_assessments',
            'eight_d_root_cause_analysis',
            'eight_d_triz_analysis',
            'eight_d_triz_case_portfolio'
        )
    """)
    # Önce child tablolar, sonra parent tablolar temizlenir.



# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def get_id(
    table_name,
    id_column,
    name_column,
    name_value
):

    query = f"""
        SELECT {id_column}
        FROM {table_name}
        WHERE {name_column} = ?
    """ # f-string süslü parantez içerisindeki değişkenin değerini metne yerleştiriyor
        # ? burada placeholder yani yer tutucu yani degerin sonra eklenecegini belirtiyor

    cursor.execute(
        query,
        (name_value,) # tek elemanlı tuple yapmak için böyle yapıldı
    ) # string olursa karakterlerden oluşan sequence gibi davranır

    result = cursor.fetchone() # fetchone() bir satırı tuple olarak getirir
    # burada select kısmında tek column seçtiğimiz için tek elemanlı tuple olur
    # o sütundaki istenilen satırın değerini döndürür, eger select de 2 column seçmiş olsak
    # o zaman 2 elemanlı tuple olur 2 deger verir ornegin (17, "Electric City Bus Model A")

    if result is None:

        raise ValueError(
            f"{table_name} tablosunda "
            f"'{name_value}' bulunamadı."
        ) # result yoksa hata verir

    return result[0]
    # result[0] index 0 yani ilk index

def get_failure_mode_id(
    category_id,
    failure_mode_name
):
    cursor.execute("""
        SELECT failure_mode_id
        FROM failure_modes
        WHERE category_id = ?
            AND failure_mode_name = ?
    """, (
        category_id,
        failure_mode_name
    ))

    result = cursor.fetchone()

    if result is None:

        raise ValueError(
            "failure_modes tablosunda "
            f"category_id={category_id} ve "
            f"failure_mode_name='{failure_mode_name}' "
            "eşleşmesi bulunamadı."
        )

    return result[0]
         
def validate_weight_map(
    map_name,
    weight_map,
    expected_total=100
):

    if not weight_map:

        raise ValueError(
            f"{map_name} boş olamaz."
        )

    invalid_weights = {
        item_name: weight
        for item_name, weight in weight_map.items()
        if (
            not isinstance(weight, (int, float))
            or weight <= 0
        )
    }

    if invalid_weights:

        raise ValueError(
            f"{map_name} içinde sıfır, negatif veya "
            f"sayısal olmayan ağırlıklar var: "
            f"{invalid_weights}"
        )

    total_weight = sum(
        weight_map.values()
    )

    if total_weight != expected_total:

        raise ValueError(
            f"{map_name} ağırlık toplamı "
            f"{expected_total} olmalı. "
            f"Mevcut toplam: {total_weight}"
        )

def validate_failure_mode_configuration():

    failure_modes_by_category = {}

    for (
        category_name,
        failure_mode_name,
        description,
        safety_impact_score,
        customer_impact_score
    ) in failure_modes:

        failure_modes_by_category.setdefault(
            category_name,
            set()
        ).add(
            failure_mode_name
        )

    defined_categories = set(
        failure_modes_by_category.keys()
    )

    weighted_categories = set(
        failure_mode_weights_by_category.keys()
    )

    missing_category_weights = (
        defined_categories
        - weighted_categories
    )

    extra_category_weights = (
        weighted_categories
        - defined_categories
    )

    if (
        missing_category_weights
        or extra_category_weights
    ):

        raise ValueError(
            "Kategori-arıza türü ağırlık eşleşmesi hatalı. "
            f"Ağırlığı olmayan kategoriler: "
            f"{missing_category_weights}. "
            f"Fazladan kategoriler: "
            f"{extra_category_weights}."
        )

    for (
        category_name,
        expected_failure_modes
    ) in failure_modes_by_category.items():

        weight_map = (
            failure_mode_weights_by_category[
                category_name
            ]
        )

        validate_weight_map(
            (
                "failure_mode_weights_by_category"
                f"['{category_name}']"
            ),
            weight_map
        )

        weighted_failure_modes = set(
            weight_map.keys()
        )

        missing_failure_modes = (
            expected_failure_modes
            - weighted_failure_modes
        )

        extra_failure_modes = (
            weighted_failure_modes
            - expected_failure_modes
        )

        if (
            missing_failure_modes
            or extra_failure_modes
        ):

            raise ValueError(
                f"'{category_name}' kategorisindeki "
                "arıza türü ağırlıkları hatalı. "
                f"Eksik arıza türleri: "
                f"{missing_failure_modes}. "
                f"Fazladan arıza türleri: "
                f"{extra_failure_modes}."
            )

def validate_root_cause_configuration():

    failure_mode_names = {
        failure_mode_name
        for (
            category_name,
            failure_mode_name,
            description,
            safety_impact_score,
            customer_impact_score
        ) in failure_modes
    }

    root_cause_names = {
        root_cause_name
        for (
            root_cause_name,
            cause_type,
            description
        ) in root_causes
    }

    mapped_failure_modes = set(
        root_cause_weights_by_failure_mode.keys()
    )

    missing_failure_modes = (
        failure_mode_names
        - mapped_failure_modes
    )

    extra_failure_modes = (
        mapped_failure_modes
        - failure_mode_names
    )

    if (
        missing_failure_modes
        or extra_failure_modes
    ):

        raise ValueError(
            "Arıza türü-kök neden eşleşmesi hatalı. "
            f"Kök neden eşleşmesi olmayan arıza türleri: "
            f"{missing_failure_modes}. "
            f"Fazladan arıza türleri: "
            f"{extra_failure_modes}."
        )

    for (
        failure_mode_name,
        root_cause_weight_map
    ) in root_cause_weights_by_failure_mode.items():

        validate_weight_map(
            (
                "root_cause_weights_by_failure_mode"
                f"['{failure_mode_name}']"
            ),
            root_cause_weight_map
        )

        mapped_root_causes = set(
            root_cause_weight_map.keys()
        )

        unknown_root_causes = (
            mapped_root_causes
            - root_cause_names
        )

        if unknown_root_causes:

            raise ValueError(
                f"'{failure_mode_name}' arıza türünde "
                "katalogda bulunmayan kök nedenler var: "
                f"{unknown_root_causes}"
            )

def validate_synthetic_rules():

    validate_failure_mode_configuration()

    validate_complaint_templates()

    validate_root_cause_configuration()

def validate_complaint_templates():

    failure_mode_names = {
        failure_mode_name
        for (
            category_name,
            failure_mode_name,
            description,
            safety_impact_score,
            customer_impact_score
        ) in failure_modes
    }

    template_failure_modes = set(
        complaint_templates_by_failure_mode.keys()
    )

    missing_templates = (
        failure_mode_names
        - template_failure_modes
    )

    extra_templates = (
        template_failure_modes
        - failure_mode_names
    )

    if missing_templates or extra_templates:

        raise ValueError(
            "Arıza türü-şikâyet açıklaması eşleşmesi hatalı. "
            f"Şablonu olmayan arıza türleri: "
            f"{missing_templates}. "
            f"Fazladan şablonlar: "
            f"{extra_templates}."
        )

    for (
        failure_mode_name,
        templates
    ) in complaint_templates_by_failure_mode.items():

        if not templates:

            raise ValueError(
                f"'{failure_mode_name}' için "
                "şikâyet açıklaması bulunmuyor."
            )

        invalid_templates = [
            template
            for template in templates
            if (
                not isinstance(template, str)
                or not template.strip()
            )
        ]

        if invalid_templates:

            raise ValueError(
                f"'{failure_mode_name}' içinde "
                "boş veya geçersiz açıklamalar var."
            )

        if len(templates) != len(set(templates)):

            raise ValueError(
                f"'{failure_mode_name}' içinde "
                "tekrarlanan şikâyet açıklamaları var."
            )
    
# --------------------------------------------------
# VEHICLE MODELS
# --------------------------------------------------

# Model adları gerçek ürün adlarıdır.
# Şikâyet kayıtları proje amacıyla oluşturulan sentetik verilerdir.
# Model adları proje paylaşımı için anonimleştirilmiştir.
vehicle_models = [
    ("Coach Model A", "Seyahat Otobüsü"),
    ("Coach Model B", "Seyahat Otobüsü"),
    ("Coach Model C", "Seyahat Otobüsü"),
    ("Coach Model D", "Seyahat Otobüsü"),
    ("Coach Model E", "Seyahat Otobüsü"),
    ("Coach Model F", "Seyahat Otobüsü"),
    ("Coach Model G", "Seyahat Otobüsü"),
    ("Coach Model H", "Seyahat Otobüsü"),
    ("Coach Model I", "Seyahat Otobüsü"),
    ("Coach Model J", "Seyahat Otobüsü"),
    ("Coach Model K", "Seyahat Otobüsü"),
    ("Coach Model L", "Seyahat Otobüsü"),
    ("Electric Coach Model A", "Elektrikli Seyahat Otobüsü"),
    ("Intercity Bus Model A", "Şehirlerarası Otobüs"),
    ("Electric Intercity Bus Model A", "Elektrikli Şehirlerarası Otobüs"),
    ("City Bus Model A", "Şehir İçi Otobüs"),
    ("Electric City Bus Model A", "Elektrikli Şehir İçi Otobüs"),
    ("Electric City Bus Model B", "Elektrikli Şehir İçi Otobüs"),
    ("Midibus Model A", "Midibüs")
]


# --------------------------------------------------
# COMPLAINT CATEGORIES
# --------------------------------------------------

complaint_categories = [
    (
        "Kapı Sistemi",
        "Yolcu kapılarının açılma, kapanma ve algılama problemleri"
    ),
    (
        "HVAC",
        "Isıtma, havalandırma ve iklimlendirme sistemi şikâyetleri"
    ),
    (
        "Elektrik ve Elektronik",
        "Elektrik bağlantıları ve elektronik bileşenlerle ilgili şikâyetler"
    ),
    (
        "Yazılım ve Haberleşme",
        "Araç yazılımı ve haberleşme ağı ile ilgili şikâyetler"
    ),
    (
        "Fren Sistemi",
        "Fren performansı ve fren bileşenleri ile ilgili şikâyetler"
    ),
    (
        "Gövde ve İç Trim",
        "İç trim, titreşim, ses ve gövde bağlantıları ile ilgili şikâyetler"
    ),
    (
        "Motor ve Aktarma Sistemi",
        "Tahrik, motor, aktarma ve ilgili soğutma sistemlerine ait şikâyetler"
    ),
    (
        "Batarya ve Şarj Sistemi",
        "Elektrikli araçlarda yüksek gerilim bataryası ve şarj sistemi şikâyetleri"
    )
]


# --------------------------------------------------
# FAILURE MODES
# --------------------------------------------------

# Arıza türleri, problemin araçta nasıl görüldüğünü ifade eder.
# Burada problemin kök nedeni değil, gözlenen arıza davranışı tanımlanır.
#
# Kayıt sırası:
# (
#     category_name,
#     failure_mode_name,
#     description,
#     safety_impact_score,
#     customer_impact_score
# )

failure_modes = [
    # --------------------------------------------------
    # KAPI SİSTEMİ — 4 ARIZA TÜRÜ
    # --------------------------------------------------
    (
        "Kapı Sistemi",
        "Kapının kapanma komutuna tepki vermemesi",
        (
            "Yolcu kapısının kapanma komutu verilmesine rağmen "
            "harekete başlamaması"
        ),
        4,
        5
    ),
    (
        "Kapı Sistemi",
        "Kapalı konum bilgisinin alınamaması",
        (
            "Kapı fiziksel olarak kapalı olmasına rağmen kontrol "
            "sisteminde kapalı konum bilgisinin oluşmaması"
        ),
        4,
        4
    ),
    (
        "Kapı Sistemi",
        "Kapı hareketinin yavaş veya düzensiz olması",
        (
            "Kapının açılma veya kapanma sırasında normalden yavaş "
            "ya da kesintili hareket etmesi"
        ),
        3,
        4
    ),
    (
        "Kapı Sistemi",
        "Kapı kapalıyken açık kapı uyarısı oluşması",
        (
            "Kapı fiziksel olarak kapalı olduğu hâlde gösterge veya "
            "kontrol sisteminde açık kapı uyarısının görülmesi"
        ),
        4,
        4
    ),

    # --------------------------------------------------
    # HVAC — 4 ARIZA TÜRÜ
    # --------------------------------------------------
    (
        "HVAC",
        "Yetersiz kabin soğutma performansı",
        (
            "İklimlendirme sisteminin kabin sıcaklığını hedeflenen "
            "seviyeye düşürememesi"
        ),
        2,
        5
    ),
    (
        "HVAC",
        "Yolcu hava kanallarında düşük hava debisi",
        (
            "Yolcu bölgesindeki hava kanallarından beklenenden daha "
            "düşük miktarda hava gelmesi"
        ),
        2,
        4
    ),
    (
        "HVAC",
        "Hedef kabin sıcaklığına geç ulaşılması",
        (
            "Kabin sıcaklığının ayarlanan değere normalden daha uzun "
            "sürede ulaşması"
        ),
        2,
        4
    ),
    (
        "HVAC",
        "İklimlendirme sisteminin aralıklı devre dışı kalması",
        (
            "İklimlendirme sisteminin çalışma sırasında geçici olarak "
            "durması ve daha sonra yeniden çalışması"
        ),
        3,
        5
    ),

    # --------------------------------------------------
    # ELEKTRİK VE ELEKTRONİK — 5 ARIZA TÜRÜ
    # --------------------------------------------------
    (
        "Elektrik ve Elektronik",
        "Aralıklı elektrik sistemi uyarısı",
        (
            "Gösterge veya kontrol sisteminde zaman zaman elektrik "
            "sistemiyle ilgili uyarı oluşması"
        ),
        3,
        4
    ),
    (
        "Elektrik ve Elektronik",
        "Elektronik bileşende geçici enerji kesintisi",
        (
            "Elektronik bir bileşenin çalışma sırasında kısa süreli "
            "olarak enerjisiz kalması"
        ),
        4,
        4
    ),
    (
        "Elektrik ve Elektronik",
        "Sensör besleme gerilimi uyarısı",
        (
            "Sensör besleme hattında beklenen çalışma aralığının "
            "dışında gerilim algılanması"
        ),
        3,
        3
    ),
    (
        "Elektrik ve Elektronik",
        "Gösterge veya kontrol panelinin geçici devre dışı kalması",
        (
            "Gösterge ya da kontrol panelinin geçici olarak kapanması "
            "ve daha sonra yeniden çalışması"
        ),
        4,
        5
    ),
    (
        "Elektrik ve Elektronik",
        "Yardımcı elektrik devresinde düzensiz çalışma",
        (
            "Aydınlatma veya diğer yardımcı elektrik sistemlerinden "
            "birinin aralıklı ya da kararsız çalışması"
        ),
        2,
        3
    ),

    # --------------------------------------------------
    # YAZILIM VE HABERLEŞME — 4 ARIZA TÜRÜ
    # --------------------------------------------------
    (
        "Yazılım ve Haberleşme",
        "Aralıklı CAN haberleşme kesintisi",
        (
            "Araç kontrol üniteleri arasındaki CAN iletişiminin "
            "zaman zaman kesilmesi"
        ),
        4,
        4
    ),
    (
        "Yazılım ve Haberleşme",
        "Kontrol üniteleri arasında yazılım uyumsuzluğu",
        (
            "Farklı kontrol ünitelerinde kullanılan yazılım "
            "sürümlerinin uyumlu çalışmaması"
        ),
        4,
        4
    ),
    (
        "Yazılım ve Haberleşme",
        "Yeniden başlatma sonrası kaybolan haberleşme hatası",
        (
            "Araç veya kontrol ünitesi yeniden başlatıldığında geçici "
            "olarak ortadan kalkan haberleşme hatası oluşması"
        ),
        3,
        3
    ),
    (
        "Yazılım ve Haberleşme",
        "Fonksiyonun yazılım komutuna gecikmeli veya hatalı tepki vermesi",
        (
            "Araç fonksiyonlarından birinin yazılım üzerinden verilen "
            "komuta geç ya da beklenenden farklı tepki vermesi"
        ),
        4,
        4
    ),

    # --------------------------------------------------
    # FREN SİSTEMİ — 4 ARIZA TÜRÜ
    # --------------------------------------------------
    (
        "Fren Sistemi",
        "Düşük hızda anormal fren sesi",
        (
            "Düşük hızdaki frenleme sırasında normal çalışma sesinden "
            "farklı bir ses oluşması"
        ),
        3,
        4
    ),
    (
        "Fren Sistemi",
        "Tekrarlı frenlemede titreşim veya düzensiz tepki",
        (
            "Ardışık frenleme işlemlerinde titreşim ya da kararsız "
            "fren tepkisi hissedilmesi"
        ),
        5,
        5
    ),
    (
        "Fren Sistemi",
        "Fren sensörü uyarısı veya sağ-sol ölçüm farkı",
        (
            "Fren sistemi sensörlerinde uyarı oluşması ya da sağ ve "
            "sol taraf ölçümleri arasında fark görülmesi"
        ),
        5,
        4
    ),
    (
        "Fren Sistemi",
        "Fren pedalında sertlik veya gecikmeli tepki",
        (
            "Fren pedalının normalden sert hissedilmesi ya da frenleme "
            "tepkisinin gecikmeli oluşması"
        ),
        5,
        5
    ),

    # --------------------------------------------------
    # GÖVDE VE İÇ TRİM — 3 ARIZA TÜRÜ
    # --------------------------------------------------
    (
        "Gövde ve İç Trim",
        "İç trim titreşim veya tıkırtı sesi",
        (
            "Araç hareketi sırasında iç trim parçalarından titreşim "
            "ya da tıkırtı sesi gelmesi"
        ),
        1,
        4
    ),
    (
        "Gövde ve İç Trim",
        "Panel temas veya sürtünme sesi",
        (
            "Komşu panel veya trim parçalarının birbirine temas etmesi "
            "sonucu sürtünme sesi oluşması"
        ),
        1,
        3
    ),
    (
        "Gövde ve İç Trim",
        "Bağlantı gevşekliğine bağlı gövde sesi",
        (
            "Bağlantı elemanlarındaki gevşeklik nedeniyle araç "
            "gövdesinden veya iç trimden ses gelmesi"
        ),
        2,
        4
    ),

    # --------------------------------------------------
    # MOTOR VE AKTARMA SİSTEMİ — 5 ARIZA TÜRÜ
    # --------------------------------------------------
    (
        "Motor ve Aktarma Sistemi",
        "Tahrik sistemi tepkisinde düzensizlik",
        (
            "Gaz veya tahrik talebine karşı motor ya da tahrik "
            "sistemi tepkisinin kararsız olması"
        ),
        4,
        5
    ),
    (
        "Motor ve Aktarma Sistemi",
        "Tahrik sistemi sıcaklık veya soğutma uyarısı",
        (
            "Motor veya aktarma sisteminde sıcaklık artışı ya da "
            "soğutma performansı uyarısı oluşması"
        ),
        5,
        5
    ),
    (
        "Motor ve Aktarma Sistemi",
        "Aktarma bağlantısında titreşim",
        (
            "Aktarma sistemi veya bağlantı elemanlarında sürüş "
            "sırasında anormal titreşim hissedilmesi"
        ),
        4,
        4
    ),
    (
        "Motor ve Aktarma Sistemi",
        "Motor veya tahrik sisteminde güç kaybı",
        (
            "Araç hızlanması sırasında beklenen motor ya da tahrik "
            "gücünün sağlanamaması"
        ),
        5,
        5
    ),
    (
        "Motor ve Aktarma Sistemi",
        "Motor veya aktarma bölgesinde sıvı kaçağı",
        (
            "Motor veya aktarma sistemi çevresinde yağ, soğutma "
            "sıvısı ya da benzeri bir sıvı kaçağı görülmesi"
        ),
        4,
        5
    ),

    # --------------------------------------------------
    # BATARYA VE ŞARJ SİSTEMİ — 4 ARIZA TÜRÜ
    # --------------------------------------------------
    (
        "Batarya ve Şarj Sistemi",
        "Şarj bağlantısı veya şarj başlangıç problemi",
        (
            "Şarj bağlantısı yapılmasına rağmen şarj işleminin "
            "başlayamaması veya bağlantının algılanmaması"
        ),
        4,
        5
    ),
    (
        "Batarya ve Şarj Sistemi",
        "Batarya sıcaklık sensörü ölçüm farkı",
        (
            "Batarya sıcaklık sensörleri arasında beklenen aralığın "
            "üzerinde ölçüm farkı oluşması"
        ),
        5,
        4
    ),
    (
        "Batarya ve Şarj Sistemi",
        "Şarj kontrol iletişimi veya yazılım problemi",
        (
            "Araç ile şarj sistemi arasında iletişim kesintisi ya da "
            "yazılım uyumsuzluğu oluşması"
        ),
        4,
        5
    ),
    (
        "Batarya ve Şarj Sistemi",
        "Batarya gerilim dengesizliği uyarısı",
        (
            "Batarya hücre veya modül grupları arasında beklenenin "
            "üzerinde gerilim farkı algılanması"
        ),
        5,
        5
    )
]

failure_mode_impact_by_key = {
    (
        category_name,
        failure_mode_name
    ): (
        safety_impact_score,
        customer_impact_score
    )
    for (
        category_name,
        failure_mode_name,
        description,
        safety_impact_score,
        customer_impact_score
    ) in failure_modes
}

# --------------------------------------------------
# FAILURE MODE SELECTION WEIGHTS
# --------------------------------------------------

# Bu değerler gerçek saha oranları değildir.
# Sentetik veride arıza türlerinin eşit ve yapay
# biçimde dağılmasını önlemek için kullanılır.

failure_mode_weights_by_category = {
    "Kapı Sistemi": {
        "Kapının kapanma komutuna tepki vermemesi": 30,
        "Kapalı konum bilgisinin alınamaması": 25,
        "Kapı hareketinin yavaş veya düzensiz olması": 30,
        "Kapı kapalıyken açık kapı uyarısı oluşması": 15
    },

    "HVAC": {
        "Yetersiz kabin soğutma performansı": 35,
        "Yolcu hava kanallarında düşük hava debisi": 25,
        "Hedef kabin sıcaklığına geç ulaşılması": 25,
        "İklimlendirme sisteminin aralıklı devre dışı kalması": 15
    },

    "Elektrik ve Elektronik": {
        "Aralıklı elektrik sistemi uyarısı": 28,
        "Elektronik bileşende geçici enerji kesintisi": 22,
        "Sensör besleme gerilimi uyarısı": 18,
        "Gösterge veya kontrol panelinin geçici devre dışı kalması": 17,
        "Yardımcı elektrik devresinde düzensiz çalışma": 15
    },

    "Yazılım ve Haberleşme": {
        "Aralıklı CAN haberleşme kesintisi": 35,
        "Kontrol üniteleri arasında yazılım uyumsuzluğu": 25,
        "Yeniden başlatma sonrası kaybolan haberleşme hatası": 20,
        "Fonksiyonun yazılım komutuna gecikmeli veya hatalı tepki vermesi": 20
    },

    "Fren Sistemi": {
        "Düşük hızda anormal fren sesi": 30,
        "Tekrarlı frenlemede titreşim veya düzensiz tepki": 25,
        "Fren sensörü uyarısı veya sağ-sol ölçüm farkı": 20,
        "Fren pedalında sertlik veya gecikmeli tepki": 25
    },

    "Gövde ve İç Trim": {
        "İç trim titreşim veya tıkırtı sesi": 45,
        "Panel temas veya sürtünme sesi": 30,
        "Bağlantı gevşekliğine bağlı gövde sesi": 25
    },

    "Motor ve Aktarma Sistemi": {
        "Tahrik sistemi tepkisinde düzensizlik": 25,
        "Tahrik sistemi sıcaklık veya soğutma uyarısı": 20,
        "Aktarma bağlantısında titreşim": 20,
        "Motor veya tahrik sisteminde güç kaybı": 20,
        "Motor veya aktarma bölgesinde sıvı kaçağı": 15
    },

    "Batarya ve Şarj Sistemi": {
        "Şarj bağlantısı veya şarj başlangıç problemi": 30,
        "Batarya sıcaklık sensörü ölçüm farkı": 25,
        "Şarj kontrol iletişimi veya yazılım problemi": 25,
        "Batarya gerilim dengesizliği uyarısı": 20
    }
}

# --------------------------------------------------
# ROOT CAUSES
# --------------------------------------------------

root_causes = [
    (
        "Kapı sensörü hizasızlığı",
        "Sensör/Kalibrasyon",
        "Kapı konum sensörünün beklenen hizalama aralığının dışında olması"
    ),
    (
        "Düşük pnömatik kapı basıncı",
        "Pnömatik/Hidrolik",
        "Pnömatik kapı sisteminde basınç kaybı veya hava kaçağı bulunması"
    ),
    (
        "Kapı mekanizması sürtünmesi",
        "Mekanik",
        "Kapı mekanizmasındaki mekanik sürtünmenin hareketi zorlaştırması"
    ),
    (
        "HVAC filtresi tıkanıklığı",
        "Bakım/Aşınma",
        "Filtre kirliliği nedeniyle hava akışının azalması"
    ),
    (
        "Düşük soğutucu akışkan seviyesi",
        "Termal/Akışkan",
        "HVAC devresindeki soğutucu akışkan seviyesinin yetersiz olması"
    ),
    (
        "HVAC sensörü ölçüm sapması",
        "Sensör/Kalibrasyon",
        "Sıcaklık veya basınç sensörünün beklenen aralığın dışında ölçüm üretmesi"
    ),
    (
        "Gevşek elektrik konnektörü",
        "Elektrik/Elektronik",
        "Konnektör gevşekliği nedeniyle elektriksel sürekliliğin bozulması"
    ),
    (
        "Kablo demeti temas problemi",
        "Elektrik/Elektronik",
        "Araç kablo demetinde aralıklı elektriksel temas problemi oluşması"
    ),
    (
        "Düşük besleme gerilimi",
        "Elektrik/Elektronik",
        "Elektronik bileşene ulaşan besleme geriliminin beklenen seviyenin altında olması"
    ),
    (
        "CAN haberleşme kesintisi",
        "Yazılım/Haberleşme",
        "CAN hattında geçici haberleşme kesintisi veya sinyal bozulması oluşması"
    ),
    (
        "Kontrol ünitesi yazılım uyumsuzluğu",
        "Yazılım/Haberleşme",
        "Elektronik kontrol üniteleri arasında yazılım sürümü uyumsuzluğu bulunması"
    ),
    (
        "Haberleşme hattı sonlandırma problemi",
        "Elektrik/Elektronik",
        "Haberleşme hattındaki sonlandırma direncinin beklenen değerden sapması"
    ),
    (
        "Düzensiz fren balatası aşınması",
        "Bakım/Aşınma",
        "Fren bileşenlerinde eşit olmayan aşınma meydana gelmesi"
    ),
    (
        "Fren sensörü kalibrasyon problemi",
        "Sensör/Kalibrasyon",
        "Fren sistemi sensörünün kalibrasyon değerlerinde sapma bulunması"
    ),
    (
        "Fren hattı basınç sapması",
        "Pnömatik/Hidrolik",
        "Fren hattı basıncının beklenen çalışma aralığından sapması"
    ),
    (
        "Gevşek iç trim bağlantısı",
        "Montaj/Tolerans",
        "Gevşek trim bağlantısının titreşim veya iç ortam sesine neden olması"
    ),
    (
        "Bağlantı elemanı tork yetersizliği",
        "Montaj/Tolerans",
        "Bağlantı elemanının hedef sıkma torkunun altında kalması"
    ),
    (
        "Panel temas ve tolerans problemi",
        "Montaj/Tolerans",
        "İki panel arasındaki temas veya tolerans farkının titreşim sesi oluşturması"
    ),
    (
        "Tahrik sensörü sinyal kararsızlığı",
        "Sensör/Kalibrasyon",
        "Motor veya aktarma sistemi sensör sinyalinde aralıklı kararsızlık oluşması"
    ),
    (
        "Soğutma devresi performans düşüşü",
        "Termal/Akışkan",
        "Motor veya tahrik sistemi soğutma devresinin yeterli performansı sağlayamaması"
    ),
    (
        "Aktarma bağlantısı ayar problemi",
        "Mekanik",
        "Aktarma sistemi bağlantı veya ayar değerlerinin hedef aralık dışında olması"
    ),
    (
        "Şarj konnektörü temas problemi",
        "Elektrik/Elektronik",
        "Şarj konnektörü veya terminal bölgesinde temas direncinin artması"
    ),
    (
        "Batarya sıcaklık sensörü sapması",
        "Sensör/Kalibrasyon",
        "Batarya sıcaklık sensörlerinden birinin beklenen aralığın dışında değer üretmesi"
    ),
    (
        "Şarj kontrol yazılım uyumsuzluğu",
        "Yazılım/Haberleşme",
        "Şarj kontrol sistemi yazılım sürümleri arasında uyumsuzluk bulunması"
    ),
    (
        "Sızdırmazlık elemanı veya hortum bağlantısı kaçağı",
        "Termal/Akışkan",
        "Motor, aktarma veya soğutma devresindeki conta, hortum ya da bağlantı noktasında sızdırmazlık kaybı oluşması"
    ),
    (
        "Batarya hücre veya modül dengesizliği",
        "Batarya/Elektrik",
        "Batarya hücreleri veya modülleri arasında gerilim ve kapasite bakımından beklenenin üzerinde fark oluşması"
    )
]


# --------------------------------------------------
# SOLUTIONS
# --------------------------------------------------

solutions = [
    (
        "Sensör kalibrasyonu ve mekanik hizalama",
        "Kalibrasyon/Ayar",
        "Sensörün kalibre edilmesi ve mekanik konumunun düzeltilmesi"
    ),
    (
        "Pnömatik kaçak kontrolü",
        "Akışkan/Kaçak İşlemi",
        "Pnömatik hatların kontrol edilmesi ve kaçak bulunan bağlantıların düzeltilmesi"
    ),
    (
        "Kapı mekanizması bakım ve hizalama işlemi",
        "Bakım/Onarım",
        "Kapı mekanizmasının temizlenmesi, yağlanması ve mekanik hizasının kontrol edilmesi"
    ),
    (
        "HVAC filtresi değişimi",
        "Parça Değişimi",
        "Kirlenmiş HVAC filtresinin yenisi ile değiştirilmesi"
    ),
    (
        "HVAC kaçak testi ve soğutucu akışkan dolumu",
        "Akışkan/Kaçak İşlemi",
        "HVAC devresinin kaçak açısından kontrol edilmesi ve akışkan seviyesinin tamamlanması"
    ),
    (
        "HVAC sensörü kontrolü ve kalibrasyonu",
        "Kalibrasyon/Ayar",
        "HVAC sensör değerlerinin ölçülmesi ve gerekli kalibrasyonun uygulanması"
    ),
    (
        "Konnektör temizliği ve terminal kontrolü",
        "Elektriksel Müdahale",
        "Konnektörün temizlenmesi ve terminal sıkılığının kontrol edilmesi"
    ),
    (
        "Kablo demeti onarımı",
        "Elektriksel Müdahale",
        "Hasarlı kablo bağlantılarının onarılması ve elektriksel yalıtımın yenilenmesi"
    ),
    (
        "Besleme gerilimi ölçümü ve bağlantı kontrolü",
        "Kontrol/Teşhis",
        "Besleme hattının ölçülmesi ve gerilim düşümüne neden olan bağlantıların kontrol edilmesi"
    ),
    (
        "CAN hattı ölçümü ve sonlandırma kontrolü",
        "Kontrol/Teşhis",
        "CAN sinyallerinin ölçülmesi ve sonlandırma direncinin kontrol edilmesi"
    ),
    (
        "Kontrol ünitesi yazılım güncellemesi",
        "Yazılım Güncellemesi",
        "Kontrol ünitesine uyumlu yazılım sürümünün yüklenmesi"
    ),
    (
        "Haberleşme hattı direnç kontrolü",
        "Kontrol/Teşhis",
        "Haberleşme hattındaki sonlandırma dirençlerinin ve bağlantıların kontrol edilmesi"
    ),
    (
        "Fren kontrolü ve balata değişimi",
        "Parça Değişimi",
        "Fren bileşenlerinin kontrol edilmesi ve aşınmış balataların değiştirilmesi"
    ),
    (
        "Fren sensörü kalibrasyonu",
        "Kalibrasyon/Ayar",
        "Fren sistemi sensörünün ölçülmesi ve kalibrasyon değerlerinin düzeltilmesi"
    ),
    (
        "Fren hattı basınç kontrolü",
        "Kontrol/Teşhis",
        "Fren hattı basıncının ölçülmesi ve basınç kaybına neden olan noktaların incelenmesi"
    ),
    (
        "Trim bağlantı sıkılık kontrolü",
        "Mekanik Müdahale",
        "İç trim bağlantı noktalarının kontrol edilmesi ve sabitlenmesi"
    ),
    (
        "Bağlantı elemanı tork düzeltmesi",
        "Kalibrasyon/Ayar",
        "Bağlantı elemanlarının hedef tork değerlerine göre yeniden sıkılması"
    ),
    (
        "Panel hizalama ve izolasyon uygulaması",
        "Mekanik Müdahale",
        "Panel temas noktalarının düzeltilmesi ve gerekli bölgelere izolasyon uygulanması"
    ),
    (
        "Tahrik sensörü ölçümü ve kalibrasyonu",
        "Kalibrasyon/Ayar",
        "Tahrik sistemi sensör sinyalinin ölçülmesi ve sensör kalibrasyonunun kontrol edilmesi"
    ),
    (
        "Soğutma devresi kontrolü",
        "Kontrol/Teşhis",
        "Soğutma devresinin akış, sıcaklık ve bağlantı noktaları açısından kontrol edilmesi"
    ),
    (
        "Aktarma bağlantısı ayar kontrolü",
        "Kalibrasyon/Ayar",
        "Aktarma sistemi bağlantılarının ve ayar değerlerinin kontrol edilmesi"
    ),
    (
        "Şarj konnektörü ve terminal kontrolü",
        "Elektriksel Müdahale",
        "Şarj konnektörünün temizlenmesi ve terminal temas değerlerinin kontrol edilmesi"
    ),
    (
        "Batarya sıcaklık sensörü kontrolü ve kalibrasyonu",
        "Kalibrasyon/Ayar",
        "Batarya sıcaklık sensörlerinin karşılaştırmalı olarak ölçülmesi ve kalibre edilmesi"
    ),
    (
        "Şarj kontrol yazılım güncellemesi",
        "Yazılım Güncellemesi",
        "Şarj kontrol sistemine uyumlu yazılım sürümünün yüklenmesi"
    ),
    (
        "Sızdırmazlık elemanı ve bağlantı yenileme işlemi",
        "Bakım/Onarım",
        "Kaçak bulunan conta, hortum veya bağlantı elemanının yenilenmesi ve sistemin sızdırmazlık açısından kontrol edilmesi"
    ),
    (
        "Batarya hücre dengeleme ve modül kontrolü",
        "Kontrol/Teşhis",
        "Batarya hücre ve modül gerilimlerinin karşılaştırılması, denge işleminin uygulanması ve uygunsuz modüllerin incelenmesi"
    )
]

# --------------------------------------------------
# ROOT CAUSE - SOLUTION RELATIONSHIPS
# --------------------------------------------------

root_cause_solution_data = [
    (
        "Kapı sensörü hizasızlığı",
        "Sensör kalibrasyonu ve mekanik hizalama",
        0.95
    ),
    (
        "Düşük pnömatik kapı basıncı",
        "Pnömatik kaçak kontrolü",
        0.94
    ),
    (
        "Kapı mekanizması sürtünmesi",
        "Kapı mekanizması bakım ve hizalama işlemi",
        0.95
    ),
    (
        "Kapı mekanizması sürtünmesi",
        "Sensör kalibrasyonu ve mekanik hizalama",
        0.68
    ),
    (
        "HVAC filtresi tıkanıklığı",
        "HVAC filtresi değişimi",
        0.95
    ),
    (
        "Düşük soğutucu akışkan seviyesi",
        "HVAC kaçak testi ve soğutucu akışkan dolumu",
        0.95
    ),
    (
        "HVAC sensörü ölçüm sapması",
        "HVAC sensörü kontrolü ve kalibrasyonu",
        0.94
    ),
    (
        "Gevşek elektrik konnektörü",
        "Konnektör temizliği ve terminal kontrolü",
        0.94
    ),
    (
        "Gevşek elektrik konnektörü",
        "Kablo demeti onarımı",
        0.74
    ),
    (
        "Kablo demeti temas problemi",
        "Kablo demeti onarımı",
        0.94
    ),
    (
        "Kablo demeti temas problemi",
        "Konnektör temizliği ve terminal kontrolü",
        0.78
    ),
    (
        "Düşük besleme gerilimi",
        "Besleme gerilimi ölçümü ve bağlantı kontrolü",
        0.93
    ),
    (
        "Düşük besleme gerilimi",
        "Konnektör temizliği ve terminal kontrolü",
        0.72
    ),
    (
        "CAN haberleşme kesintisi",
        "CAN hattı ölçümü ve sonlandırma kontrolü",
        0.94
    ),
    (
        "CAN haberleşme kesintisi",
        "Konnektör temizliği ve terminal kontrolü",
        0.76
    ),
    (
        "Kontrol ünitesi yazılım uyumsuzluğu",
        "Kontrol ünitesi yazılım güncellemesi",
        0.95
    ),
    (
        "Kontrol ünitesi yazılım uyumsuzluğu",
        "CAN hattı ölçümü ve sonlandırma kontrolü",
        0.66
    ),
    (
        "Haberleşme hattı sonlandırma problemi",
        "Haberleşme hattı direnç kontrolü",
        0.95
    ),
    (
        "Haberleşme hattı sonlandırma problemi",
        "CAN hattı ölçümü ve sonlandırma kontrolü",
        0.89
    ),
    (
        "Düzensiz fren balatası aşınması",
        "Fren kontrolü ve balata değişimi",
        0.95
    ),
    (
        "Fren sensörü kalibrasyon problemi",
        "Fren sensörü kalibrasyonu",
        0.95
    ),
    (
        "Fren hattı basınç sapması",
        "Fren hattı basınç kontrolü",
        0.94
    ),
    (
        "Gevşek iç trim bağlantısı",
        "Trim bağlantı sıkılık kontrolü",
        0.94
    ),
    (
        "Bağlantı elemanı tork yetersizliği",
        "Bağlantı elemanı tork düzeltmesi",
        0.95
    ),
    (
        "Panel temas ve tolerans problemi",
        "Panel hizalama ve izolasyon uygulaması",
        0.95
    ),
    (
        "Panel temas ve tolerans problemi",
        "Trim bağlantı sıkılık kontrolü",
        0.72
    ),
    (
        "Tahrik sensörü sinyal kararsızlığı",
        "Tahrik sensörü ölçümü ve kalibrasyonu",
        0.94
    ),
    (
        "Tahrik sensörü sinyal kararsızlığı",
        "Konnektör temizliği ve terminal kontrolü",
        0.73
    ),
    (
        "Soğutma devresi performans düşüşü",
        "Soğutma devresi kontrolü",
        0.93
    ),
    (
        "Aktarma bağlantısı ayar problemi",
        "Aktarma bağlantısı ayar kontrolü",
        0.94
    ),
    (
        "Şarj konnektörü temas problemi",
        "Şarj konnektörü ve terminal kontrolü",
        0.95
    ),
    (
        "Şarj konnektörü temas problemi",
        "Konnektör temizliği ve terminal kontrolü",
        0.81
    ),
    (
        "Batarya sıcaklık sensörü sapması",
        "Batarya sıcaklık sensörü kontrolü ve kalibrasyonu",
        0.95
    ),
    (
        "Şarj kontrol yazılım uyumsuzluğu",
        "Şarj kontrol yazılım güncellemesi",
        0.95
    ),
    (
        "Şarj kontrol yazılım uyumsuzluğu",
        "Kontrol ünitesi yazılım güncellemesi",
        0.86
    ),
    (
        "Sızdırmazlık elemanı veya hortum bağlantısı kaçağı",
        "Sızdırmazlık elemanı ve bağlantı yenileme işlemi",
        0.95
    ),
    (
        "Sızdırmazlık elemanı veya hortum bağlantısı kaçağı",
        "Soğutma devresi kontrolü",
        0.82
    ),
    (
        "Batarya hücre veya modül dengesizliği",
        "Batarya hücre dengeleme ve modül kontrolü",
        0.95
    )
]


# --------------------------------------------------
# COMPLAINT TEMPLATES BY FAILURE MODE
# --------------------------------------------------

# Şikâyet açıklamaları kategoriye değil,
# doğrudan seçilen arıza türüne bağlıdır.
#
# Böylece seçilen failure_mode_name ile
# complaint_description birbiriyle tutarlı olur.

complaint_templates_by_failure_mode = {
    # --------------------------------------------------
    # KAPI SİSTEMİ
    # --------------------------------------------------
    "Kapının kapanma komutuna tepki vermemesi": [
        (
            "Ön yolcu kapısı kapanma komutu verilmesine rağmen "
            "harekete başlamıyor."
        ),
        (
            "Arka yolcu kapısı bazı denemelerde kapanma komutuna "
            "tepki vermiyor."
        )
    ],

    "Kapalı konum bilgisinin alınamaması": [
        (
            "Orta yolcu kapısı kapandıktan sonra kapalı konum "
            "bilgisi sistem tarafından alınamıyor."
        ),
        (
            "Kapı fiziksel olarak kapanmasına rağmen kapalı konum "
            "sinyali aralıklı olarak oluşmuyor."
        )
    ],

    "Kapı hareketinin yavaş veya düzensiz olması": [
        (
            "Yolcu kapısının kapanma hareketi normalden yavaş "
            "gerçekleşiyor."
        ),
        (
            "Kapı açılma ve kapanma sırasında kesintili ve düzensiz "
            "hareket ediyor."
        )
    ],

    "Kapı kapalıyken açık kapı uyarısı oluşması": [
        (
            "Kapı tamamen kapalı olmasına rağmen gösterge panelinde "
            "açık kapı uyarısı devam ediyor."
        ),
        (
            "Seyir öncesi kapılar kontrol edildiğinde kapalı kapı için "
            "açık uyarısı görülüyor."
        )
    ],

    # --------------------------------------------------
    # HVAC
    # --------------------------------------------------
    "Yetersiz kabin soğutma performansı": [
        (
            "Yolcu bölmesindeki soğutma performansı beklenen seviyenin "
            "altında kalıyor."
        ),
        (
            "Yüksek ortam sıcaklığında klima sistemi kabini yeterince "
            "soğutamıyor."
        )
    ],

    "Yolcu hava kanallarında düşük hava debisi": [
        (
            "Yolcu bölgesindeki hava kanallarından düşük miktarda "
            "hava geliyor."
        ),
        (
            "Üst hava kanallarındaki hava debisi normal çalışma "
            "seviyesinin altında kalıyor."
        )
    ],

    "Hedef kabin sıcaklığına geç ulaşılması": [
        (
            "HVAC sistemi çalışmasına rağmen kabin hedef sıcaklığa "
            "gecikmeli ulaşıyor."
        ),
        (
            "Kabin sıcaklığının ayarlanan değere ulaşması normalden "
            "uzun sürüyor."
        )
    ],

    "İklimlendirme sisteminin aralıklı devre dışı kalması": [
        (
            "İklimlendirme sistemi çalışma sırasında geçici olarak "
            "duruyor ve daha sonra yeniden devreye giriyor."
        ),
        (
            "HVAC sistemi bazı çalışma koşullarında aralıklı olarak "
            "devre dışı kalıyor."
        )
    ],

    # --------------------------------------------------
    # ELEKTRİK VE ELEKTRONİK
    # --------------------------------------------------
    "Aralıklı elektrik sistemi uyarısı": [
        (
            "Gösterge panelinde aralıklı olarak elektrik sistemi "
            "uyarısı görülüyor."
        ),
        (
            "Elektrik sistemi uyarısı farklı sürüş koşullarında "
            "zaman zaman tekrar ediyor."
        )
    ],

    "Elektronik bileşende geçici enerji kesintisi": [
        (
            "Elektronik bir bileşen çalışma sırasında kısa süreli "
            "olarak enerjisiz kalıyor."
        ),
        (
            "Araçtaki elektronik ekipmanlardan biri aralıklı olarak "
            "kapanıp yeniden çalışıyor."
        )
    ],

    "Sensör besleme gerilimi uyarısı": [
        (
            "Sensör besleme gerilimiyle ilgili aralıklı hata kaydı "
            "oluşuyor."
        ),
        (
            "Kontrol sistemi sensör besleme hattında gerilim uyarısı "
            "gösteriyor."
        )
    ],

    "Gösterge veya kontrol panelinin geçici devre dışı kalması": [
        (
            "Gösterge paneli sürüş sırasında kısa süreli olarak "
            "kapanıp yeniden açılıyor."
        ),
        (
            "Kontrol paneli bazı durumlarda geçici olarak tepki "
            "vermiyor."
        )
    ],

    "Yardımcı elektrik devresinde düzensiz çalışma": [
        (
            "Yardımcı elektrik sistemlerinden biri aralıklı olarak "
            "çalışıyor."
        ),
        (
            "Araç içi yardımcı elektrik devresinde kararsız çalışma "
            "gözleniyor."
        )
    ],

    # --------------------------------------------------
    # YAZILIM VE HABERLEŞME
    # --------------------------------------------------
    "Aralıklı CAN haberleşme kesintisi": [
        (
            "Kontrol üniteleri arasında aralıklı CAN haberleşme "
            "kesintisi oluşuyor."
        ),
        (
            "CAN iletişim hatası sürüş sırasında zaman zaman arıza "
            "hafızasına kaydediliyor."
        )
    ],

    "Kontrol üniteleri arasında yazılım uyumsuzluğu": [
        (
            "Kontrol üniteleri arasında yazılım sürümü uyumsuzluğu "
            "uyarısı oluşuyor."
        ),
        (
            "Farklı kontrol üniteleri aynı fonksiyon için uyumsuz "
            "yazılım davranışı gösteriyor."
        )
    ],

    "Yeniden başlatma sonrası kaybolan haberleşme hatası": [
        (
            "Haberleşme hatası araç yeniden başlatıldığında geçici "
            "olarak kayboluyor."
        ),
        (
            "Kontrol ünitesindeki iletişim uyarısı sistemi yeniden "
            "başlatınca normale dönüyor."
        )
    ],

    "Fonksiyonun yazılım komutuna gecikmeli veya hatalı tepki vermesi": [
        (
            "Araç fonksiyonu yazılım üzerinden verilen komuta "
            "gecikmeli tepki veriyor."
        ),
        (
            "Kontrol edilen fonksiyon bazı komutlara beklenenden "
            "farklı şekilde tepki veriyor."
        )
    ],

    # --------------------------------------------------
    # FREN SİSTEMİ
    # --------------------------------------------------
    "Düşük hızda anormal fren sesi": [
        (
            "Düşük hızda frenleme sırasında normal dışı ses "
            "duyuluyor."
        ),
        (
            "Araç durmaya yaklaşırken fren bölgesinden anormal ses "
            "geliyor."
        )
    ],

    "Tekrarlı frenlemede titreşim veya düzensiz tepki": [
        (
            "Ardışık frenlemelerde araçta titreşim ve düzensiz fren "
            "tepkisi hissediliyor."
        ),
        (
            "Tekrarlı fren kullanımı sonrasında frenleme sırasında "
            "titreşim oluşuyor."
        )
    ],

    "Fren sensörü uyarısı veya sağ-sol ölçüm farkı": [
        (
            "Fren sensörleri arasında sağ ve sol taraf ölçüm farkı "
            "uyarısı oluşuyor."
        ),
        (
            "Fren sistemi sensör uyarısı aralıklı olarak arıza "
            "hafızasına kaydediliyor."
        )
    ],

    "Fren pedalında sertlik veya gecikmeli tepki": [
        (
            "Fren pedalı bazı kullanımlarda normalden sert "
            "hissediliyor."
        ),
        (
            "Pedala basıldıktan sonra frenleme tepkisi gecikmeli "
            "oluşuyor."
        )
    ],

    # --------------------------------------------------
    # GÖVDE VE İÇ TRİM
    # --------------------------------------------------
    "İç trim titreşim veya tıkırtı sesi": [
        (
            "Bozuk yol koşullarında iç trim bölgesinden tıkırtı sesi "
            "geliyor."
        ),
        (
            "Araç hareketi sırasında yolcu bölmesi trim parçalarında "
            "titreşim sesi oluşuyor."
        )
    ],

    "Panel temas veya sürtünme sesi": [
        (
            "Yan panel bölgesinden parçaların temasına bağlı sürtünme "
            "sesi duyuluyor."
        ),
        (
            "İç panel parçaları araç hareketi sırasında birbirine "
            "temas ederek ses oluşturuyor."
        )
    ],

    "Bağlantı gevşekliğine bağlı gövde sesi": [
        (
            "Gövde bağlantı bölgesinden bozuk yolda aralıklı ses "
            "geliyor."
        ),
        (
            "İç trim bağlantı noktalarından gevşekliğe bağlı titreşim "
            "sesi duyuluyor."
        )
    ],

    # --------------------------------------------------
    # MOTOR VE AKTARMA SİSTEMİ
    # --------------------------------------------------
    "Tahrik sistemi tepkisinde düzensizlik": [
        (
            "Gaz talebine karşı tahrik sistemi tepkisi zaman zaman "
            "düzensiz gerçekleşiyor."
        ),
        (
            "Araç hızlanması sırasında tahrik sistemi kararsız tepki "
            "veriyor."
        )
    ],

    "Tahrik sistemi sıcaklık veya soğutma uyarısı": [
        (
            "Uzun süreli kullanım sonrasında tahrik sistemi sıcaklık "
            "uyarısı oluşuyor."
        ),
        (
            "Motor veya aktarma soğutma sistemiyle ilgili performans "
            "uyarısı görülüyor."
        )
    ],

    "Aktarma bağlantısında titreşim": [
        (
            "Hızlanma sırasında aktarma bağlantısı bölgesinde anormal "
            "titreşim hissediliyor."
        ),
        (
            "Belirli hız aralığında aktarma sisteminden titreşim "
            "geliyor."
        )
    ],

    "Motor veya tahrik sisteminde güç kaybı": [
        (
            "Araç hızlanma sırasında beklenen tahrik gücünü "
            "sağlayamıyor."
        ),
        (
            "Motor veya tahrik performansında çalışma koşuluna bağlı "
            "geçici güç kaybı oluşuyor."
        )
    ],

    "Motor veya aktarma bölgesinde sıvı kaçağı": [
        (
            "Motor bölgesinde sıvı kaçağına ait izler görülüyor."
        ),
        (
            "Aktarma sistemi bağlantısı çevresinde yağ veya soğutma "
            "sıvısı kaçağı gözleniyor."
        )
    ],

    # --------------------------------------------------
    # BATARYA VE ŞARJ SİSTEMİ
    # --------------------------------------------------
    "Şarj bağlantısı veya şarj başlangıç problemi": [
        (
            "Şarj bağlantısı yapılmasına rağmen şarj işlemi bazı "
            "denemelerde başlamıyor."
        ),
        (
            "Araç şarj konnektörünü aralıklı olarak algılamıyor."
        )
    ],

    "Batarya sıcaklık sensörü ölçüm farkı": [
        (
            "Batarya sıcaklık sensörleri arasında ölçüm farkı uyarısı "
            "oluşuyor."
        ),
        (
            "Batarya modüllerinden birinde diğer sensörlerden farklı "
            "sıcaklık değeri görülüyor."
        )
    ],

    "Şarj kontrol iletişimi veya yazılım problemi": [
        (
            "Araç ile şarj sistemi arasında geçici iletişim kesintisi "
            "oluşuyor."
        ),
        (
            "Şarj kontrol sistemi yazılım veya haberleşme uyarısı "
            "nedeniyle işlemi durduruyor."
        )
    ],

    "Batarya gerilim dengesizliği uyarısı": [
        (
            "Batarya modülleri arasında gerilim farkı uyarısı "
            "kaydediliyor."
        ),
        (
            "Yüksek gerilim bataryasında hücre grupları arasında "
            "dengesizlik uyarısı oluşuyor."
        )
    ]
}



# --------------------------------------------------
# ROOT CAUSE WEIGHTS BY FAILURE MODE
# --------------------------------------------------

# Bu ağırlıklar gerçek TEMSA saha oranları değildir.
# Sentetik veride, seçilen arıza türü ile muhtemel
# kök nedenlerin mantıksal olarak uyumlu olmasını sağlar.

root_cause_weights_by_failure_mode = {
    # --------------------------------------------------
    # KAPI SİSTEMİ
    # --------------------------------------------------
    "Kapının kapanma komutuna tepki vermemesi": {
        "Düşük pnömatik kapı basıncı": 45,
        "Kapı mekanizması sürtünmesi": 35,
        "Kapı sensörü hizasızlığı": 20
    },

    "Kapalı konum bilgisinin alınamaması": {
        "Kapı sensörü hizasızlığı": 65,
        "Düşük pnömatik kapı basıncı": 20,
        "Kapı mekanizması sürtünmesi": 15
    },

    "Kapı hareketinin yavaş veya düzensiz olması": {
        "Kapı mekanizması sürtünmesi": 55,
        "Düşük pnömatik kapı basıncı": 30,
        "Kapı sensörü hizasızlığı": 15
    },

    "Kapı kapalıyken açık kapı uyarısı oluşması": {
        "Kapı sensörü hizasızlığı": 60,
        "Gevşek elektrik konnektörü": 25,
        "Kablo demeti temas problemi": 15
    },

    # --------------------------------------------------
    # HVAC
    # --------------------------------------------------
    "Yetersiz kabin soğutma performansı": {
        "Düşük soğutucu akışkan seviyesi": 50,
        "HVAC filtresi tıkanıklığı": 30,
        "HVAC sensörü ölçüm sapması": 20
    },

    "Yolcu hava kanallarında düşük hava debisi": {
        "HVAC filtresi tıkanıklığı": 65,
        "HVAC sensörü ölçüm sapması": 20,
        "Düşük soğutucu akışkan seviyesi": 15
    },

    "Hedef kabin sıcaklığına geç ulaşılması": {
        "Düşük soğutucu akışkan seviyesi": 40,
        "HVAC filtresi tıkanıklığı": 35,
        "HVAC sensörü ölçüm sapması": 25
    },

    "İklimlendirme sisteminin aralıklı devre dışı kalması": {
        "Gevşek elektrik konnektörü": 35,
        "Düşük besleme gerilimi": 30,
        "HVAC sensörü ölçüm sapması": 20,
        "Kablo demeti temas problemi": 15
    },

    # --------------------------------------------------
    # ELEKTRİK VE ELEKTRONİK
    # --------------------------------------------------
    "Aralıklı elektrik sistemi uyarısı": {
        "Gevşek elektrik konnektörü": 40,
        "Kablo demeti temas problemi": 35,
        "Düşük besleme gerilimi": 25
    },

    "Elektronik bileşende geçici enerji kesintisi": {
        "Kablo demeti temas problemi": 45,
        "Gevşek elektrik konnektörü": 40,
        "Düşük besleme gerilimi": 15
    },

    "Sensör besleme gerilimi uyarısı": {
        "Düşük besleme gerilimi": 55,
        "Gevşek elektrik konnektörü": 30,
        "Kablo demeti temas problemi": 15
    },

    "Gösterge veya kontrol panelinin geçici devre dışı kalması": {
        "Düşük besleme gerilimi": 40,
        "Gevşek elektrik konnektörü": 35,
        "Kablo demeti temas problemi": 25
    },

    "Yardımcı elektrik devresinde düzensiz çalışma": {
        "Kablo demeti temas problemi": 40,
        "Gevşek elektrik konnektörü": 35,
        "Düşük besleme gerilimi": 25
    },

    # --------------------------------------------------
    # YAZILIM VE HABERLEŞME
    # --------------------------------------------------
    "Aralıklı CAN haberleşme kesintisi": {
        "CAN haberleşme kesintisi": 55,
        "Haberleşme hattı sonlandırma problemi": 30,
        "Gevşek elektrik konnektörü": 15
    },

    "Kontrol üniteleri arasında yazılım uyumsuzluğu": {
        "Kontrol ünitesi yazılım uyumsuzluğu": 70,
        "CAN haberleşme kesintisi": 15,
        "Haberleşme hattı sonlandırma problemi": 15
    },

    "Yeniden başlatma sonrası kaybolan haberleşme hatası": {
        "Kontrol ünitesi yazılım uyumsuzluğu": 45,
        "CAN haberleşme kesintisi": 35,
        "Düşük besleme gerilimi": 20
    },

    "Fonksiyonun yazılım komutuna gecikmeli veya hatalı tepki vermesi": {
        "Kontrol ünitesi yazılım uyumsuzluğu": 50,
        "CAN haberleşme kesintisi": 30,
        "Haberleşme hattı sonlandırma problemi": 20
    },

    # --------------------------------------------------
    # FREN SİSTEMİ
    # --------------------------------------------------
    "Düşük hızda anormal fren sesi": {
        "Düzensiz fren balatası aşınması": 65,
        "Fren hattı basınç sapması": 20,
        "Fren sensörü kalibrasyon problemi": 15
    },

    "Tekrarlı frenlemede titreşim veya düzensiz tepki": {
        "Düzensiz fren balatası aşınması": 45,
        "Fren hattı basınç sapması": 35,
        "Fren sensörü kalibrasyon problemi": 20
    },

    "Fren sensörü uyarısı veya sağ-sol ölçüm farkı": {
        "Fren sensörü kalibrasyon problemi": 55,
        "Fren hattı basınç sapması": 30,
        "Düzensiz fren balatası aşınması": 15
    },

    "Fren pedalında sertlik veya gecikmeli tepki": {
        "Fren hattı basınç sapması": 60,
        "Fren sensörü kalibrasyon problemi": 25,
        "Düzensiz fren balatası aşınması": 15
    },

    # --------------------------------------------------
    # GÖVDE VE İÇ TRİM
    # --------------------------------------------------
    "İç trim titreşim veya tıkırtı sesi": {
        "Gevşek iç trim bağlantısı": 50,
        "Bağlantı elemanı tork yetersizliği": 30,
        "Panel temas ve tolerans problemi": 20
    },

    "Panel temas veya sürtünme sesi": {
        "Panel temas ve tolerans problemi": 60,
        "Gevşek iç trim bağlantısı": 25,
        "Bağlantı elemanı tork yetersizliği": 15
    },

    "Bağlantı gevşekliğine bağlı gövde sesi": {
        "Bağlantı elemanı tork yetersizliği": 50,
        "Gevşek iç trim bağlantısı": 35,
        "Panel temas ve tolerans problemi": 15
    },

    # --------------------------------------------------
    # MOTOR VE AKTARMA SİSTEMİ
    # --------------------------------------------------
    "Tahrik sistemi tepkisinde düzensizlik": {
        "Tahrik sensörü sinyal kararsızlığı": 50,
        "Aktarma bağlantısı ayar problemi": 30,
        "Soğutma devresi performans düşüşü": 20
    },

    "Tahrik sistemi sıcaklık veya soğutma uyarısı": {
        "Soğutma devresi performans düşüşü": 65,
        "Tahrik sensörü sinyal kararsızlığı": 20,
        "Sızdırmazlık elemanı veya hortum bağlantısı kaçağı": 15
    },

    "Aktarma bağlantısında titreşim": {
        "Aktarma bağlantısı ayar problemi": 60,
        "Tahrik sensörü sinyal kararsızlığı": 25,
        "Bağlantı elemanı tork yetersizliği": 15
    },

    "Motor veya tahrik sisteminde güç kaybı": {
        "Tahrik sensörü sinyal kararsızlığı": 40,
        "Soğutma devresi performans düşüşü": 35,
        "Aktarma bağlantısı ayar problemi": 25
    },

    "Motor veya aktarma bölgesinde sıvı kaçağı": {
        "Sızdırmazlık elemanı veya hortum bağlantısı kaçağı": 75,
        "Soğutma devresi performans düşüşü": 15,
        "Aktarma bağlantısı ayar problemi": 10
    },

    # --------------------------------------------------
    # BATARYA VE ŞARJ SİSTEMİ
    # --------------------------------------------------
    "Şarj bağlantısı veya şarj başlangıç problemi": {
        "Şarj konnektörü temas problemi": 55,
        "Şarj kontrol yazılım uyumsuzluğu": 30,
        "Gevşek elektrik konnektörü": 15
    },

    "Batarya sıcaklık sensörü ölçüm farkı": {
        "Batarya sıcaklık sensörü sapması": 70,
        "Gevşek elektrik konnektörü": 15,
        "Düşük besleme gerilimi": 15
    },

    "Şarj kontrol iletişimi veya yazılım problemi": {
        "Şarj kontrol yazılım uyumsuzluğu": 60,
        "Şarj konnektörü temas problemi": 25,
        "CAN haberleşme kesintisi": 15
    },

    "Batarya gerilim dengesizliği uyarısı": {
        "Batarya hücre veya modül dengesizliği": 75,
        "Batarya sıcaklık sensörü sapması": 15,
        "Şarj kontrol yazılım uyumsuzluğu": 10
    }
}


# --------------------------------------------------
# CATEGORY WEIGHTS BY VEHICLE TYPE
# --------------------------------------------------

category_weights_by_vehicle_type = {
    "Seyahat Otobüsü": {
        "Kapı Sistemi": 5,
        "HVAC": 20,
        "Elektrik ve Elektronik": 17,
        "Yazılım ve Haberleşme": 15,
        "Fren Sistemi": 10,
        "Gövde ve İç Trim": 17,
        "Motor ve Aktarma Sistemi": 16
    },

    "Elektrikli Seyahat Otobüsü": {
        "Kapı Sistemi": 5,
        "HVAC": 15,
        "Elektrik ve Elektronik": 15,
        "Yazılım ve Haberleşme": 15,
        "Fren Sistemi": 8,
        "Gövde ve İç Trim": 10,
        "Motor ve Aktarma Sistemi": 12,
        "Batarya ve Şarj Sistemi": 20
    },

    "Şehirlerarası Otobüs": {
        "Kapı Sistemi": 7,
        "HVAC": 18,
        "Elektrik ve Elektronik": 17,
        "Yazılım ve Haberleşme": 15,
        "Fren Sistemi": 12,
        "Gövde ve İç Trim": 13,
        "Motor ve Aktarma Sistemi": 18
    },

    "Elektrikli Şehirlerarası Otobüs": {
        "Kapı Sistemi": 5,
        "HVAC": 14,
        "Elektrik ve Elektronik": 15,
        "Yazılım ve Haberleşme": 16,
        "Fren Sistemi": 8,
        "Gövde ve İç Trim": 10,
        "Motor ve Aktarma Sistemi": 12,
        "Batarya ve Şarj Sistemi": 20
    },

    "Şehir İçi Otobüs": {
        "Kapı Sistemi": 30,
        "HVAC": 15,
        "Elektrik ve Elektronik": 15,
        "Yazılım ve Haberleşme": 14,
        "Fren Sistemi": 9,
        "Gövde ve İç Trim": 10,
        "Motor ve Aktarma Sistemi": 7
    },

    "Elektrikli Şehir İçi Otobüs": {
        "Kapı Sistemi": 25,
        "HVAC": 12,
        "Elektrik ve Elektronik": 14,
        "Yazılım ve Haberleşme": 15,
        "Fren Sistemi": 8,
        "Gövde ve İç Trim": 8,
        "Motor ve Aktarma Sistemi": 8,
        "Batarya ve Şarj Sistemi": 10
    },

    "Midibüs": {
        "Kapı Sistemi": 12,
        "HVAC": 16,
        "Elektrik ve Elektronik": 17,
        "Yazılım ve Haberleşme": 12,
        "Fren Sistemi": 14,
        "Gövde ve İç Trim": 14,
        "Motor ve Aktarma Sistemi": 15
    }
}

# --------------------------------------------------
# complaint_sources
# --------------------------------------------------

complaint_sources = [
    "Müşteri Bildirimi",
    "Yetkili Servis",
    "Saha Mühendisi",
    "Uzaktan Teşhis Sistemi"
]

complaint_source_weights_by_category = {

    "Kapı Sistemi": [
        50,  # Müşteri Bildirimi
        30,  # Yetkili Servis
        15,  # Saha Mühendisi
        5    # Uzaktan Teşhis Sistemi
    ],

    "HVAC": [
        50,
        30,
        15,
        5
    ],

    "Elektrik ve Elektronik": [
        25,
        30,
        20,
        25
    ],

    "Yazılım ve Haberleşme": [
        20,
        25,
        20,
        35
    ],

    "Fren Sistemi": [
        20,
        40,
        30,
        10
    ],

    "Gövde ve İç Trim": [
        60,
        25,
        15,
        0
    ],

    "Motor ve Aktarma Sistemi": [
        20,
        40,
        30,
        10
    ],

    "Batarya ve Şarj Sistemi": [
        20,
        30,
        25,
        25
    ]
}

# fonksiyonu yazıyoruz

def choose_complaint_source(category_name):

    source_weights = (
        complaint_source_weights_by_category[
            category_name
        ]
    ) # agirliklari source_weights e key:value dictionary yardimiyla atama

    return random.choices(
        complaint_sources, # complaint_source dondurulecek
        weights = source_weights, # agirlik atamasi
        k=1 # 1 secim yap
    )[0]

# --------------------------------------------------
# SYNTHETIC DATA GENERATION FUNCTIONS
# --------------------------------------------------

def generate_random_date(
    start_date,
    end_date
):

    day_difference = (
        end_date - start_date
    ).days

    random_day = random.randint(
        0,
        day_difference
    )

    return start_date + timedelta(
        days=random_day
    )
# start_date ile end_date arasında bir tarih üretir
# boylece 120 adet tarih uretilir


def choose_category(vehicle_type):

    category_weight_map = (
        category_weights_by_vehicle_type[
            vehicle_type
        ]
    ) # vehicle_type listesini olusturuyoruz ( icerideki dictionarye ulasiyoruz )
    
    category_names = list(
        category_weight_map.keys()
    ) # 2. dictionary nin anahtarini alir 

    category_weights = list(
        category_weight_map.values()
    ) # 2. dictionary nin degerlerini alir

    return random.choices(
        category_names,
        weights=category_weights, # agirlikli random sayi uretmek icin agirliklari alıyoruz
        k=1 # 1 secim yapar
    )[0] # sadece ilk indexi yazdırır

def choose_failure_mode(
    category_name
):
    
    failure_mode_weight_map = (
        failure_mode_weights_by_category[
            category_name
        ]
    )

    failure_mode_names = list(
        failure_mode_weight_map.keys()
    )

    failure_mode_weights = list(
        failure_mode_weight_map.values()
    )

    return random.choices(
        failure_mode_names,
        weights = failure_mode_weights,
        k=1
    )[0]

def choose_root_causes(
    failure_mode_name,
    root_cause_count
):

    root_cause_weight_map = (
        root_cause_weights_by_failure_mode[
            failure_mode_name
        ]
    )

    available_root_causes = list(
        root_cause_weight_map.keys()
    )

    available_weights = list(
        root_cause_weight_map.values()
    )

    selected_root_causes = []

    selection_count = min(
        root_cause_count,
        len(available_root_causes)
    )

    for _ in range(selection_count):

        selected_root_cause = random.choices(
            available_root_causes,
            weights=available_weights,
            k=1
        )[0]

        selected_index = (
            available_root_causes.index(
                selected_root_cause
            )
        )

        selected_root_causes.append(
            selected_root_cause
        )

        available_root_causes.pop(
            selected_index
        )

        available_weights.pop(
            selected_index
        )

    return selected_root_causes



def choose_severity(
    category_name,
    failure_mode_name
):

    impact_key = (
        category_name,
        failure_mode_name
    )

    if impact_key not in failure_mode_impact_by_key:

        raise ValueError(
            "Arıza türü etki puanı bulunamadı: "
            f"category_name='{category_name}', "
            f"failure_mode_name='{failure_mode_name}'"
        )

    (
        safety_impact_score,
        customer_impact_score
    ) = failure_mode_impact_by_key[
        impact_key
    ]

    combined_impact_score = (
        safety_impact_score * 0.70
        + customer_impact_score * 0.30
    )

    if combined_impact_score >= 4.50:

        severity_weights = [
            70,  # Yüksek
            25,  # Orta
            5    # Düşük
        ]

    elif combined_impact_score >= 3.80:

        severity_weights = [
            55,
            40,
            5
        ]

    elif combined_impact_score >= 3.00:

        severity_weights = [
            35,
            50,
            15
        ]

    elif combined_impact_score >= 2.20:

        severity_weights = [
            15,
            55,
            30
        ]

    else:

        severity_weights = [
            5,
            35,
            60
        ]

    return random.choices(
        [
            "Yüksek",
            "Orta",
            "Düşük"
        ],
        weights=severity_weights,
        k=1
    )[0]


def choose_status(
    severity_level,
    complaint_date,
    reference_date): # sikayetin önem derecesine gore cozulme agirligi

    complaint_age_days = (
        reference_date - complaint_date
        ).days # burada şikayetin kaç günlük olduğunu hesaplıyoruz

    if complaint_age_days < 0:
        raise ValueError(
            "Şikayet tarihi referans tarihinden sonra olamaz."
        )

    if complaint_age_days <= 15:
        if severity_level == "Yüksek":
            weights = [
                5, # cozuldu
                60, # inceleniyor
                35  # dogrulama bekliyor
            ]
        elif severity_level == "Orta":
            weights = [
                10,
                55,
                35
            ]
        else:
            weights = [
                15,
                60,
                25
            ]
    elif complaint_age_days <= 45:
        if severity_level == "Yüksek":
            weights = [
                30,
                45,
                25
            ]
        elif severity_level == "Orta":
            weights = [
                40,
                40,
                20
            ]
        else:
            weights = [
                50,
                35,
                15
            ]
    elif complaint_age_days <= 90:
        if severity_level == "Yüksek":
            weights = [
                45,
                35,
                20
            ]
        elif severity_level == "Orta":
            weights = [
                55,
                30,
                15
            ]
        else:
            weights = [
                70,
                20,
                10
            ]
    elif complaint_age_days <= 180:
        if severity_level == "Yüksek":
            weights = [
                80,
                20,
                0
            ]
        elif severity_level == "Orta":
            weights = [
                82,
                18,
                0
            ]
        else:
            weights = [
                95,
                5,
                0
            ]   
    else:
        if severity_level == "Yüksek":
            weights = [
                98,
                2,
                0
            ]
        elif severity_level == "Orta":
            weights = [
                98,
                2,
                0
            ]
        else:
            weights = [
                99,
                1,
                0
            ]

    return random.choices(
        [
            "Çözüldü",
            "İnceleniyor",
            "Doğrulama Bekliyor"
        ],
        weights = weights,
        k = 1
    )[0]


def generate_process_dates(
    complaint_date,
    status,
    reference_date
):
    complaint_age_days = (
        reference_date - complaint_date
    ).days

    if complaint_age_days < 0:
        raise ValueError(
            "Şikâyet tarihi referans tarihinden sonra olamaz."
        )

    resolution_date = None
    last_update_date = None

    if status == "Çözüldü":

        if complaint_age_days <= 15:
            age_group_upper_bound = 15

        elif complaint_age_days <= 45:
            age_group_upper_bound = 45

        elif complaint_age_days <= 90:
            age_group_upper_bound = 90

        elif complaint_age_days <= 180:
            age_group_upper_bound = 180

        else:
            age_group_upper_bound = 364

        maximum_resolution_days = (
            age_group_upper_bound
            - complaint_age_days
        )

        resolution_days = random.randint(
            0,
            maximum_resolution_days
        )

        resolution_date = (
            complaint_date
            + timedelta(days=resolution_days)
        )

        last_update_date = resolution_date

    elif status == "İnceleniyor":

        maximum_days_since_update = min(
            complaint_age_days,
            30
        )

        days_since_last_update = random.randint(
            0,
            maximum_days_since_update
        )

        last_update_date = (
            reference_date
            - timedelta(
                days=days_since_last_update
            )
        )

    elif status == "Doğrulama Bekliyor":

        maximum_days_since_update = min(
            complaint_age_days,
            15
        )

        days_since_last_update = random.randint(
            0,
            maximum_days_since_update
        )

        last_update_date = (
            reference_date
            - timedelta(
                days=days_since_last_update
            )
        )

    else:
        raise ValueError(
            f"Geçersiz şikâyet durumu: {status}"
        )

    return (
        resolution_date,
        last_update_date
    )

    
            

def generate_complaint_data(
    total_complaints=120
): # bana 120 sikayet uret , default olarak 120 parametreli veri uretir
   # ama 500 yazarsan 500 parametreli veri uretir 

    # Aynı kod her çalıştırıldığında
    # aynı sentetik veri üretilir.
    random.seed(RANDOM_SEED)

    start_date = DATA_START_DATE

    end_date = DATA_END_DATE

    reference_date = REFERENCE_DATE

    model_names = [
        model_name # yeni listeye eklenecek deger
        for model_name, vehicle_type # vehicle_models den çekilen degiskenler
        in vehicle_models # degiskenlerin geldigi yer
    ]

    model_type_by_name = dict(
        vehicle_models
    ) # dict -> dictionary yapısına donusturur ( anahtar : deger )
      # anahtarı girince degeri verir yani modelin adını girince tipini verir


    # Her modelin veri setinde en az bir kez
    # temsil edilmesini sağlıyoruz.

    assigned_models = model_names.copy() # tüm model isimlerini assigned_models e kopyalar


    # Model ağırlıkları gerçek TEMSA saha verisini
    # temsil etmez. Sentetik veri üretimi için
    # varsayımsal dağılım ağırlıklarıdır.

    model_weights = {
        "Coach Model A": 8,
        "Coach Model B": 9,
        "Coach Model C": 7,
        "Coach Model D": 8,
        "Coach Model E": 9,
        "Coach Model F": 4,
        "Coach Model G": 4,
        "Coach Model H": 3,
        "Coach Model I": 5,
        "Coach Model J": 5,
        "Coach Model K": 6,
        "Coach Model L": 7,
        "Electric Coach Model A": 5,
        "Intercity Bus Model A": 6,
        "Electric Intercity Bus Model A": 4,
        "City Bus Model A": 8,
        "Electric City Bus Model A": 6,
        "Electric City Bus Model B": 5,
        "Midibus Model A": 6
    } # agirlik verir


    remaining_complaints = (
        total_complaints - len(model_names)
    )


    additional_models = random.choices(
        model_names,
        weights=[
            model_weights[model_name_test]
            for model_name_test in model_names
            # model_names i dönerek model_name e atar, model_name degerlerine gore model_weights i yazar
        ],
        k=remaining_complaints
    ) # geri kalanları secmeyi saglar


    assigned_models.extend(
        additional_models
    )


    random.shuffle(
        assigned_models
    )

    generated_records = []

    for model_name in assigned_models:

        vehicle_type = (
            model_type_by_name[
                model_name
            ]
        )

        category_name = choose_category(
            vehicle_type
        )

        
        failure_mode_name = choose_failure_mode(
            category_name
        )

        complaint_description = random.choice(
            complaint_templates_by_failure_mode[
                failure_mode_name
            ]
        )


        severity_level = choose_severity(
            category_name,
            failure_mode_name
        )

        complaint_date = generate_random_date(
            start_date,
            end_date
        )

        status = choose_status(
            severity_level,
            complaint_date,
            reference_date
        )

        resolution_date, last_update_date = (
            generate_process_dates(
                complaint_date,
                status,
                reference_date
            )
        )

        complaint_source = choose_complaint_source(
            category_name
            )

        # Şikâyetlerin yaklaşık %20'sinde
        # iki muhtemel kök neden bulunur.

        if random.random() < 0.20:

            root_cause_count = 2

            root_cause_confidences = [
                round(
                    random.uniform(0.70, 0.95),
                    2
                ),
                round(
                    random.uniform(0.45, 0.75),
                    2
                )
            ]

        else:

            root_cause_count = 1

            root_cause_confidences = [
                round(
                    random.uniform(0.80, 0.98),
                    2
                )
            ]

        selected_root_causes = choose_root_causes(
            failure_mode_name,
            root_cause_count
        )

        generated_records.append({ # buradaki {} ler bilgileri key:value formatında tutar
            "complaint_date": complaint_date,
            "resolution_date": resolution_date,
            "last_update_date": last_update_date,
            "model_name": model_name,
            "category_name": category_name,
            "failure_mode_name": failure_mode_name,
            "complaint_description": complaint_description,
            "severity_level": severity_level,
            "status": status,
            "complaint_source": complaint_source,
            "root_causes": list(
                zip(
                    selected_root_causes,
                    root_cause_confidences
                ))
        }) #.append() bir liste metodudur, içine yazılan degeri listenin en sonuna
        # yeni bir eleman olarak ekler

    # Şikâyetleri tarih sırasına koyuyoruz.
    generated_records.sort(
        key=lambda record: # lambda kullan at fonksiyon
        record["complaint_date"]
    )

    complaints = []
    complaint_root_cause_data = []

    for complaint_number, record in enumerate(
        generated_records,
        start=1
    ):

        complaints.append((
            record[
                "complaint_date"
            ].isoformat(),
            (
                record["resolution_date"].isoformat()
                if record["resolution_date"] is not None
                else None
            ),

            (
                record["last_update_date"].isoformat()
                if record["last_update_date"] is not None
                else None
            ),
            record["model_name"],
            record["category_name"],
            record["failure_mode_name"],
            record["complaint_description"],
            record["severity_level"],
            record["status"],
            record["complaint_source"]
        ))

        for root_cause_name, confidence_score in record[
            "root_causes"
        ]:

            complaint_root_cause_data.append((
                complaint_number,
                root_cause_name,
                confidence_score
            ))

    return (
        complaints,
        complaint_root_cause_data
    )




# --------------------------------------------------
# INSERT SAMPLE DATA
# --------------------------------------------------

try:

    validate_schema()

    validate_synthetic_rules()

    complaints, complaint_root_cause_data = (
        generate_complaint_data(
            total_complaints=120
        )
    )

    clear_existing_data()


    # VEHICLE MODELS

    cursor.executemany("""
        INSERT INTO vehicle_models (
            model_name,
            vehicle_type
        )
        VALUES (?, ?)
    """, vehicle_models)


    # COMPLAINT CATEGORIES

    cursor.executemany("""
        INSERT INTO complaint_categories (
            category_name,
            description
        )
        VALUES (?, ?)
    """, complaint_categories)

    # FAILURE MODES

    for (
        category_name,
        failure_mode_name,
        description,
        safety_impact_score,
        customer_impact_score
    ) in failure_modes:

        category_id = get_id(
            "complaint_categories",
            "category_id",
            "category_name",
            category_name
        )

        cursor.execute("""
            INSERT INTO failure_modes (
                category_id,
                failure_mode_name,
                description,
                safety_impact_score,
                customer_impact_score
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            category_id,
            failure_mode_name,
            description,
            safety_impact_score,
            customer_impact_score
        ))


    # ROOT CAUSES

    cursor.executemany("""
        INSERT INTO root_causes (
            root_cause_name,
            cause_type,
            description
        )
        VALUES (?, ?, ?)
    """, root_causes)


    # SOLUTIONS

    cursor.executemany("""
        INSERT INTO solutions (
            solution_name,
            solution_type,
            description
        )
        VALUES (?, ?, ?)
    """, solutions)


    # COMPLAINTS

    complaint_ids = []

    for complaint in complaints:

        (
            complaint_date,
            resolution_date,
            last_update_date,
            model_name,
            category_name,
            failure_mode_name,
            complaint_description,
            severity_level,
            status,
            complaint_source
        ) = complaint


        model_id = get_id(
            "vehicle_models",
            "model_id",
            "model_name",
            model_name
        )


        category_id = get_id(
            "complaint_categories",
            "category_id",
            "category_name",
            category_name
        )

        failure_mode_id = get_failure_mode_id(
            category_id,
            failure_mode_name
        )


        cursor.execute("""
            INSERT INTO complaints (
                complaint_date,
                resolution_date,
                last_update_date,
                model_id,
                category_id,
                failure_mode_id,
                complaint_description,
                severity_level,
                status,
                complaint_source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            complaint_date,
            resolution_date,
            last_update_date,
            model_id,
            category_id,
            failure_mode_id,
            complaint_description,
            severity_level,
            status,
            complaint_source
        ))


        complaint_ids.append(
            cursor.lastrowid
        )


    # COMPLAINT - ROOT CAUSE RELATIONSHIPS

    for (
        complaint_number,
        root_cause_name,
        confidence_score
    ) in complaint_root_cause_data:

        complaint_id = complaint_ids[
            complaint_number - 1
        ]

        root_cause_id = get_id(
            "root_causes",
            "root_cause_id",
            "root_cause_name",
            root_cause_name
        )

        cursor.execute("""
            INSERT INTO complaint_root_causes (
                complaint_id,
                root_cause_id,
                confidence_score
            )
            VALUES (?, ?, ?)
        """, (
            complaint_id,
            root_cause_id,
            confidence_score
        ))


    # ROOT CAUSE - SOLUTION RELATIONSHIPS

    root_cause_solution_links = []

    for (
        root_cause_name,
        solution_name,
        effectiveness_score
    ) in root_cause_solution_data:

        root_cause_id = get_id(
            "root_causes",
            "root_cause_id",
            "root_cause_name",
            root_cause_name
        )

        solution_id = get_id(
            "solutions",
            "solution_id",
            "solution_name",
            solution_name
        )

        root_cause_solution_links.append((
            root_cause_id,
            solution_id,
            effectiveness_score
        ))

    cursor.executemany("""
        INSERT INTO root_cause_solutions (
            root_cause_id,
            solution_id,
            effectiveness_score
        )
        VALUES (?, ?, ?)
    """, root_cause_solution_links)

    # SAVE CHANGES

    conn.commit()

    print(
        "Örnek veriler başarıyla eklendi."
    )

    print(
        f"Araç modeli sayısı: "
        f"{len(vehicle_models)}"
    )

    print(
        f"Şikâyet sayısı: "
        f"{len(complaints)}"
    )

    print(
        "Şikâyet-kök neden ilişki sayısı: "
        f"{len(complaint_root_cause_data)}"
    )

    print(
        "Kök neden-çözüm ilişki sayısı: "
        f"{len(root_cause_solution_data)}"
    )

    print(
        "NOT: Şikâyet kayıtları sentetiktir "
        "ve gerçek TEMSA saha verisini temsil etmez."
    )


except Exception as error:

    conn.rollback()

    print(
        "Örnek veriler eklenemedi."
    )

    print(
        "Hata:",
        error
    )

    raise


finally:

    conn.close()
