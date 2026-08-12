import sqlite3
from pathlib import Path

from project_config import REFERENCE_DATE


# --------------------------------------------------
# DATABASE PATH
# --------------------------------------------------

project_folder = Path(__file__).resolve().parent.parent # dosya klasorunu belirle
database_folder = project_folder / "database" # database in yeri
database_path = database_folder / "field_complaints.db" # bu dosyayi database in icine atacağız

database_folder.mkdir(exist_ok=True) # dosya açma


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

conn = sqlite3.connect(database_path) #database_path i sql veri tabanina baglar
cursor = conn.cursor() # veritabanina sql komutlari gonderir

cursor.execute("PRAGMA foreign_keys = ON") # foreign key kurallarını aktif eder
#yani sikayete bakarken model_id arac modellerinde yoksa baglayamaz

# --------------------------------------------------
# SYSTEM PARAMETERS TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS system_parameters(
    parameter_name TEXT PRIMARY KEY,
    parameter_value TEXT NOT NULL,
    description TEXT
)
""")

cursor.execute("""
INSERT INTO system_parameters (
    parameter_name,
    parameter_value,
    description
)
VALUES (?, ?, ?)
ON CONFLICT(parameter_name)
DO UPDATE SET
    parameter_value = excluded.parameter_value,
    description = excluded.description 
""", ## yeni veri girildiginde çakışmayı onler bekleyen veriyi yeni verinin uzerine yazar
    (
    "reference_date",
    REFERENCE_DATE.isoformat(),
    "Sentetik veri ve analizlerde kullanılan referans tarih"
))
# --------------------------------------------------
# VEHICLE MODELS TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS vehicle_models (
    model_id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_name TEXT NOT NULL UNIQUE,
    vehicle_type TEXT
)
""")
# CREATE TABLE IF NOT EXISTS vehicle_models tablo yoksa tablo olustur varsa elleme

# model_id INTEGER PRIMARY KEY AUTOINCREMENT model_id kolonu integer ile sayı tutar
# primary key ile her satırı benzersiz olarak tanımlar ,autoincrement ile id'yi otomatik arttırır

# model_name TEXT NOT NULL UNIQUE column text tutar ve boş bırakılamaz ve aynı deger ikinci defa girilemez

# vehicle_type TEXT araç tipi text olarak tutulur



# --------------------------------------------------
# COMPLAINT CATEGORIES TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS complaint_categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name TEXT NOT NULL UNIQUE,
    description TEXT
)
""")

# --------------------------------------------------
# FAILURE MODES TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS failure_modes (
    failure_mode_id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_id INTEGER NOT NULL,
    failure_mode_name TEXT NOT NULL,
    description TEXT,
    safety_impact_score INTEGER NOT NULL
        CHECK (safety_impact_score BETWEEN 1 AND 5),
    customer_impact_score INTEGER NOT NULL
        CHECK (customer_impact_score BETWEEN 1 AND 5),
    is_active INTEGER NOT NULL DEFAULT 1
        CHECK (is_active IN (0,1)),

    UNIQUE(
        category_id, failure_mode_name
    ),

    UNIQUE (
        failure_mode_id,
        category_id
    ),

    FOREIGN KEY (category_id)
        REFERENCES complaint_categories(category_id)
)
""")

# --------------------------------------------------
# COMPLAINTS TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS complaints (
    complaint_id INTEGER PRIMARY KEY AUTOINCREMENT,
    model_id INTEGER NOT NULL,
    category_id INTEGER NOT NULL,
    failure_mode_id INTEGER NOT NULL,
    complaint_date TEXT NOT NULL,
    resolution_date TEXT,
    last_update_date TEXT NOT NULL,
    complaint_description TEXT NOT NULL,
    severity_level TEXT,
    status TEXT,
    complaint_source TEXT,

    FOREIGN KEY (model_id)
        REFERENCES vehicle_models(model_id),

    FOREIGN KEY (category_id)
        REFERENCES complaint_categories(category_id),

    FOREIGN KEY (
        failure_mode_id,
        category_id
    )
    REFERENCES failure_modes (
        failure_mode_id,
        category_id
    )
)
""")
# FOREIGN KEY (model_id) REFERENCES vehicle_models(model_id), model_id vehicle_models den çekiliyor
# complaint_source sikayetin nereden geldigi


# --------------------------------------------------
# ROOT CAUSES TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS root_causes (
    root_cause_id INTEGER PRIMARY KEY AUTOINCREMENT,
    root_cause_name TEXT NOT NULL,
    cause_type TEXT,
    description TEXT
)
""")


# --------------------------------------------------
# SOLUTIONS TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS solutions (
    solution_id INTEGER PRIMARY KEY AUTOINCREMENT,
    solution_name TEXT NOT NULL,
    solution_type TEXT,
    description TEXT
)
""")


# --------------------------------------------------
# COMPLAINT - ROOT CAUSE RELATION
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS complaint_root_causes (
    complaint_id INTEGER NOT NULL,
    root_cause_id INTEGER NOT NULL,
    confidence_score REAL,

    PRIMARY KEY (complaint_id, root_cause_id),

    FOREIGN KEY (complaint_id)
        REFERENCES complaints(complaint_id),

    FOREIGN KEY (root_cause_id)
        REFERENCES root_causes(root_cause_id)
)
""")
# PRIMARY KEY (complaint_id, root_cause_id), ikiliyi primary key yapıyor
# Aynı complaint–root cause çiftini ikinci kez ekleyemezsin.

# --------------------------------------------------
# ROOT CAUSE - SOLUTION RELATION
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS root_cause_solutions (
    root_cause_id INTEGER NOT NULL,
    solution_id INTEGER NOT NULL,
    effectiveness_score REAL,

    PRIMARY KEY (root_cause_id, solution_id),

    FOREIGN KEY (root_cause_id)
        REFERENCES root_causes(root_cause_id),

    FOREIGN KEY (solution_id)
        REFERENCES solutions(solution_id)
)
""")
# PRIMARY KEY (root_cause_id, solution_id), ikiliyi primary key yapıyor

# |||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||||

# --------------------------------------------------
# 8D CASES TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS eight_d_cases (
    case_id INTEGER PRIMARY KEY AUTOINCREMENT,

    complaint_id INTEGER NOT NULL UNIQUE,

    case_open_date TEXT NOT NULL,

    current_discipline TEXT NOT NULL
        CHECK (
            current_discipline IN (
                'D1',
                'D2',
                'D3',
                'D4',
                'D5',
                'D6',
                'D7',
                'D8'
            )
        ),

    case_status TEXT NOT NULL
        CHECK (
            case_status IN (
                'Devam Ediyor',
                'Kapatıldı'
            )
        ),

    problem_statement TEXT,

    closure_date TEXT,

    stage_summary TEXT,

    closure_summary TEXT,

    team_recognition_note TEXT,

    CHECK (
        (
            current_discipline = 'D8'
            AND case_status = 'Kapatıldı'
            AND closure_date IS NOT NULL
        )
        OR
        (
            current_discipline <> 'D8'
            AND case_status = 'Devam Ediyor'
            AND closure_date IS NULL
        )
    ),

    FOREIGN KEY (complaint_id)
        REFERENCES complaints(complaint_id)
)
""")

# --------------------------------------------------
# 8D STEPS TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS eight_d_steps (
    case_id INTEGER NOT NULL,

    discipline_code TEXT NOT NULL
        CHECK (
            discipline_code IN (
                'D1',
                'D2',
                'D3',
                'D4',
                'D5',
                'D6',
                'D7',
                'D8'
            )
        ),

    step_status TEXT NOT NULL
        CHECK (
            step_status IN (
                'Başlanmadı',
                'Devam Ediyor',
                'Tamamlandı'
            )
        ),

    started_date TEXT,

    completed_date TEXT,

    notes TEXT,

    CHECK (
        completed_date IS NULL
        OR started_date IS NULL
        OR date(completed_date) >= date(started_date)
    ),

    PRIMARY KEY (
        case_id,
        discipline_code
    ),

    FOREIGN KEY (case_id)
        REFERENCES eight_d_cases(case_id)
)
""")

# --------------------------------------------------
# 8D TEAM MEMBERS TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS eight_d_team_members (
    team_member_id INTEGER PRIMARY KEY AUTOINCREMENT,

    case_id INTEGER NOT NULL,

    department_name TEXT NOT NULL,

    role_name TEXT NOT NULL,

    is_team_lead INTEGER NOT NULL DEFAULT 0
        CHECK (
            is_team_lead IN (0, 1)
        ),

    FOREIGN KEY (case_id)
        REFERENCES eight_d_cases(case_id)
)
""")


# --------------------------------------------------
# 8D ACTIONS TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS eight_d_actions (
    action_id INTEGER PRIMARY KEY AUTOINCREMENT,

    case_id INTEGER NOT NULL,

    discipline_code TEXT NOT NULL
        CHECK (
            discipline_code IN (
                'D3',
                'D5',
                'D6',
                'D7'
            )
        ),

    action_type TEXT NOT NULL
        CHECK (
            action_type IN (
                'Geçici Aksiyon',
                'Kalıcı Düzeltici Aksiyon',
                'Doğrulama Aksiyonu',
                'Önleyici Aksiyon'
            )
        ),

    action_description TEXT NOT NULL,

    owner_role TEXT,

    planned_date TEXT,

    completion_date TEXT,

    action_status TEXT NOT NULL
        CHECK (
            action_status IN (
                'Planlandı',
                'Devam Ediyor',
                'Tamamlandı'
            )
        ),

    solution_id INTEGER,

    verification_method TEXT,

    acceptance_criterion TEXT,

    verification_status TEXT
        CHECK (
            verification_status IS NULL
            OR verification_status IN (
                'Bekliyor',
                'Başarılı',
                'Başarısız'
            )
        ),

    verification_note TEXT,

    CHECK (
        (
            discipline_code = 'D3'
            AND action_type = 'Geçici Aksiyon'
        )
        OR
        (
            discipline_code = 'D5'
            AND action_type = 'Kalıcı Düzeltici Aksiyon'
        )
        OR
        (
            discipline_code = 'D6'
            AND action_type = 'Doğrulama Aksiyonu'
        )
        OR
        (
            discipline_code = 'D7'
            AND action_type = 'Önleyici Aksiyon'
        )
    ),

    FOREIGN KEY (
        case_id,
        discipline_code
    )
    REFERENCES eight_d_steps (
        case_id,
        discipline_code
    ),

    FOREIGN KEY (solution_id)
        REFERENCES solutions(solution_id)
)
""")

# --------------------------------------------------
# 8D ASSESSMENTS TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS eight_d_assessments (
    assessment_id INTEGER PRIMARY KEY AUTOINCREMENT,

    case_id INTEGER NOT NULL UNIQUE,

    brand_value_score INTEGER NOT NULL
        CHECK (brand_value_score BETWEEN 1 AND 5),

    homologation_safety_score INTEGER NOT NULL
        CHECK (homologation_safety_score BETWEEN 1 AND 5),

    vor_function_loss_score INTEGER NOT NULL
        CHECK (vor_function_loss_score BETWEEN 1 AND 5),

    delivery_impact_score INTEGER NOT NULL
        CHECK (delivery_impact_score BETWEEN 1 AND 5),

    sales_impact_score INTEGER NOT NULL
        CHECK (sales_impact_score BETWEEN 1 AND 5),

    cost_score INTEGER NOT NULL
        CHECK (cost_score BETWEEN 1 AND 5),

    perceived_quality_score INTEGER NOT NULL
        CHECK (perceived_quality_score BETWEEN 1 AND 5),

    frequency_count INTEGER NOT NULL
        CHECK (frequency_count >= 1),

    frequency_score INTEGER NOT NULL
        CHECK (frequency_score BETWEEN 1 AND 5),

    recurrence_count INTEGER NOT NULL
        CHECK (recurrence_count >= 1),

    recurrence_status TEXT NOT NULL
        CHECK (
            recurrence_status IN (
                'Tekil',
                'Düşük Tekrar',
                'Orta Tekrar',
                'Yüksek Tekrar',
                'Kronik Tekrar'
            )
        ),

    recurrence_score INTEGER NOT NULL
        CHECK (recurrence_score BETWEEN 1 AND 5),

    FOREIGN KEY (case_id)
        REFERENCES eight_d_cases(case_id)
)
""")


# --------------------------------------------------
# 8D ROOT CAUSE ANALYSIS TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS eight_d_root_cause_analysis (
    analysis_id INTEGER PRIMARY KEY AUTOINCREMENT,

    case_id INTEGER NOT NULL,

    discipline_code TEXT NOT NULL DEFAULT 'D4'
        CHECK (
            discipline_code = 'D4'
        ),

    root_cause_id INTEGER NOT NULL,

    fishbone_branch TEXT NOT NULL
        CHECK (
            fishbone_branch IN (
                'İnsan',
                'Makine',
                'Metot',
                'Malzeme',
                'Ölçüm',
                'Çevre'
            )
        ),

    priority_score REAL
        CHECK (
            priority_score IS NULL
            OR priority_score >= 0
        ),

    verification_status TEXT NOT NULL DEFAULT 'Bekliyor'
        CHECK (
            verification_status IN (
                'Bekliyor',
                'Doğrulanıyor',
                'Doğrulandı',
                'Elendi'
            )
        ),

    verification_method TEXT,

    verification_result TEXT,

    verified_date TEXT,

    is_primary_root_cause INTEGER NOT NULL DEFAULT 0
        CHECK (
            is_primary_root_cause IN (0, 1)
        ),

    notes TEXT,

    UNIQUE (
        case_id,
        root_cause_id
    ),

    FOREIGN KEY (
        case_id,
        discipline_code
    )
    REFERENCES eight_d_steps (
        case_id,
        discipline_code
    ),

    FOREIGN KEY (root_cause_id)
        REFERENCES root_causes(root_cause_id)
)
""")

# --------------------------------------------------
# TRIZ V2.3 TABLES
# --------------------------------------------------
#
# V2.3 keeps the contradiction-level V2.2 analysis and
# adds a case-level portfolio summary. The 39 classical
# engineering parameters and the 39x39 contradiction
# matrix are stored explicitly for traceability.
#
# --------------------------------------------------

# --------------------------------------------------
# TRIZ PRINCIPLES TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS triz_principles (
    principle_id INTEGER PRIMARY KEY AUTOINCREMENT,

    principle_number INTEGER NOT NULL UNIQUE
        CHECK (principle_number BETWEEN 1 AND 40),

    principle_name TEXT NOT NULL UNIQUE,
    description TEXT
)
""")

# --------------------------------------------------
# TRIZ ENGINEERING PARAMETERS TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS triz_engineering_parameters (
    parameter_id INTEGER PRIMARY KEY
        CHECK (parameter_id BETWEEN 1 AND 39),

    parameter_name TEXT NOT NULL UNIQUE,
    parameter_name_tr TEXT NOT NULL
)
""")

# --------------------------------------------------
# TRIZ CONTRADICTION MATRIX CELLS TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS triz_contradiction_matrix_cells (
    matrix_cell_id INTEGER PRIMARY KEY AUTOINCREMENT,

    improving_parameter_id INTEGER NOT NULL,
    worsening_parameter_id INTEGER NOT NULL,

    is_empty INTEGER NOT NULL
        CHECK (is_empty IN (0, 1)),

    source_name TEXT NOT NULL DEFAULT 'Classical Altshuller Matrix',

    UNIQUE (
        improving_parameter_id,
        worsening_parameter_id
    ),

    FOREIGN KEY (improving_parameter_id)
        REFERENCES triz_engineering_parameters(parameter_id),

    FOREIGN KEY (worsening_parameter_id)
        REFERENCES triz_engineering_parameters(parameter_id)
)
""")

# --------------------------------------------------
# TRIZ CONTRADICTION MATRIX PRINCIPLES TABLE
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS triz_contradiction_matrix_principles (
    matrix_cell_id INTEGER NOT NULL,
    principle_id INTEGER NOT NULL,

    matrix_order INTEGER NOT NULL
        CHECK (matrix_order BETWEEN 1 AND 4),

    PRIMARY KEY (
        matrix_cell_id,
        principle_id
    ),

    UNIQUE (
        matrix_cell_id,
        matrix_order
    ),

    FOREIGN KEY (matrix_cell_id)
        REFERENCES triz_contradiction_matrix_cells(matrix_cell_id)
        ON DELETE CASCADE,

    FOREIGN KEY (principle_id)
        REFERENCES triz_principles(principle_id)
)
""")

# --------------------------------------------------
# 8D TRIZ V2.2/V2.3 CONTRADICTION-LEVEL ANALYSIS
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS eight_d_triz_analysis (
    triz_analysis_id INTEGER PRIMARY KEY AUTOINCREMENT,

    case_id INTEGER NOT NULL,

    discipline_code TEXT NOT NULL DEFAULT 'D5'
        CHECK (discipline_code = 'D5'),

    root_cause_id INTEGER NOT NULL,
    contradiction_code TEXT NOT NULL,
    principle_id INTEGER NOT NULL,

    contradiction_statement TEXT NOT NULL,
    improvement_target TEXT NOT NULL,
    improving_attribute TEXT NOT NULL,
    worsening_attribute TEXT NOT NULL,
    harmful_effect TEXT NOT NULL,
    cause_type TEXT NOT NULL,

    matrix_hit_count INTEGER NOT NULL
        CHECK (matrix_hit_count >= 0),

    mapping_count INTEGER NOT NULL
        CHECK (mapping_count >= 1),

    matrix_support_score REAL NOT NULL
        CHECK (matrix_support_score BETWEEN 0 AND 1),

    contradiction_fit INTEGER NOT NULL
        CHECK (contradiction_fit BETWEEN 1 AND 5),

    contradiction_fit_note TEXT NOT NULL,

    root_cause_fit INTEGER NOT NULL
        CHECK (root_cause_fit BETWEEN 1 AND 5),

    solution_compatibility INTEGER NOT NULL
        CHECK (solution_compatibility BETWEEN 1 AND 5),

    recurrence_prevention INTEGER NOT NULL
        CHECK (recurrence_prevention BETWEEN 1 AND 5),

    evaluation_source TEXT NOT NULL
        CHECK (
            evaluation_source IN (
                'ROOT_CAUSE_SPECIFIC',
                'CAUSE_TYPE_PROFILE',
                'NEUTRAL_FALLBACK'
            )
        ),

    relevance_score REAL NOT NULL
        CHECK (relevance_score BETWEEN 0 AND 1),

    principle_rank INTEGER NOT NULL
        CHECK (principle_rank >= 1),

    selection_status TEXT NOT NULL
        CHECK (
            selection_status IN (
                'PRIMARY',
                'SUPPORTING',
                'CANDIDATE'
            )
        ),

    is_selected INTEGER NOT NULL DEFAULT 0
        CHECK (is_selected IN (0, 1)),

    solution_concept TEXT NOT NULL,
    source_mappings TEXT NOT NULL,
    notes TEXT,

    UNIQUE (
        case_id,
        root_cause_id,
        contradiction_code,
        principle_id
    ),

    FOREIGN KEY (
        case_id,
        discipline_code
    )
    REFERENCES eight_d_steps (
        case_id,
        discipline_code
    ),

    FOREIGN KEY (root_cause_id)
        REFERENCES root_causes(root_cause_id),

    FOREIGN KEY (principle_id)
        REFERENCES triz_principles(principle_id)
)
""")

# --------------------------------------------------
# 8D TRIZ V2.3 CASE-LEVEL PORTFOLIO
# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS eight_d_triz_case_portfolio (
    case_portfolio_id INTEGER PRIMARY KEY AUTOINCREMENT,

    case_id INTEGER NOT NULL,

    discipline_code TEXT NOT NULL DEFAULT 'D5'
        CHECK (discipline_code = 'D5'),

    root_cause_id INTEGER NOT NULL,
    principle_id INTEGER NOT NULL,

    total_contradiction_count INTEGER NOT NULL
        CHECK (total_contradiction_count >= 1),

    principle_contradiction_count INTEGER NOT NULL
        CHECK (principle_contradiction_count >= 1),

    active_contradiction_count INTEGER NOT NULL
        CHECK (active_contradiction_count >= 0),

    contradiction_coverage_score REAL NOT NULL
        CHECK (contradiction_coverage_score BETWEEN 0 AND 1),

    primary_count INTEGER NOT NULL
        CHECK (primary_count >= 0),

    supporting_count INTEGER NOT NULL
        CHECK (supporting_count >= 0),

    candidate_count INTEGER NOT NULL
        CHECK (candidate_count >= 0),

    average_relevance_score REAL NOT NULL
        CHECK (average_relevance_score BETWEEN 0 AND 1),

    max_relevance_score REAL NOT NULL
        CHECK (max_relevance_score BETWEEN 0 AND 1),

    case_rank INTEGER NOT NULL
        CHECK (case_rank >= 1),

    case_selection_status TEXT NOT NULL
        CHECK (
            case_selection_status IN (
                'CASE_PRIMARY',
                'CASE_SUPPORTING',
                'CASE_CANDIDATE'
            )
        ),

    is_case_selected INTEGER NOT NULL DEFAULT 0
        CHECK (is_case_selected IN (0, 1)),

    supported_contradictions TEXT NOT NULL,
    portfolio_reason TEXT NOT NULL,

    UNIQUE (
        case_id,
        root_cause_id,
        principle_id
    ),

    FOREIGN KEY (
        case_id,
        discipline_code
    )
    REFERENCES eight_d_steps (
        case_id,
        discipline_code
    ),

    FOREIGN KEY (root_cause_id)
        REFERENCES root_causes(root_cause_id),

    FOREIGN KEY (principle_id)
        REFERENCES triz_principles(principle_id)
)
""")

# --------------------------------------------------
# SAVE AND CLOSE DATABASE
# --------------------------------------------------

conn.commit()
conn.close()


print("Database and tables created successfully.")
print("Database location:", database_path)
