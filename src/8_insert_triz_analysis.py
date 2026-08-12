# --------------------------------------------------
# LIBRARIES
# --------------------------------------------------

import csv
import sqlite3
from pathlib import Path


# --------------------------------------------------
# TRIZ KNOWLEDGE BASE
# --------------------------------------------------

from triz_knowledge_base import (
    TRIZ_PRINCIPLES,
    TRIZ_ENGINEERING_PARAMETERS,
    TRIZ_CONTEXT_BY_FAILURE_MODE,
    TRIZ_PARAMETER_FOCUS_GROUPS,
    TRIZ_PRINCIPLE_FOCUS_GROUPS,
)

# Migration compatibility:
# V2.1 name is TRIZ_PRINCIPLE_EVALUATION_BY_ROOT_CAUSE.
# If the knowledge-base file still uses the previous name,
# the old data is imported under the new semantic name.
try:
    from triz_knowledge_base import (
        TRIZ_PRINCIPLE_EVALUATION_BY_ROOT_CAUSE,
    )
except ImportError:
    from triz_knowledge_base import (
        TRIZ_CANDIDATES_BY_ROOT_CAUSE
        as TRIZ_PRINCIPLE_EVALUATION_BY_ROOT_CAUSE,
    )


# --------------------------------------------------
# DATABASE / MATRIX PATHS
# --------------------------------------------------

project_folder = (
    Path(__file__).resolve().parent.parent
)

database_path = (
    project_folder
    / "database"
    / "field_complaints.db"
)

triz_matrix_path = (
    Path(__file__).resolve().parent
    / "triz_contradiction_matrix.csv"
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
# V2.3 SCORING + CASE PORTFOLIO METHODOLOGY
# --------------------------------------------------
#
# This score is NOT a canonical TRIZ score.
#
# V2.3 keeps the V2.2 contradiction-level architecture
# and adds the corrected fallback + case-level portfolio summary.
# V2.2 evaluation still uses:
#
# 1. contradiction_fit
#    Measures whether the principle's project-specific
#    engineering focus groups match the improving and
#    worsening parameter groups of the contradiction.
#
# 2. cause-type fallback
#    When a matrix-produced principle has no explicit
#    evaluation for the current root cause, evaluations
#    from other root causes of the same cause_type are
#    aggregated into a reusable profile. If no such
#    profile exists, a neutral 3/3/3 evaluation is used.
#
# relevance_score =
#
#       matrix_support_score           * 0.20
#     + (contradiction_fit / 5)        * 0.25
#     + (root_cause_fit / 5)           * 0.25
#     + (solution_compatibility / 5)   * 0.15
#     + (recurrence_prevention / 5)    * 0.15
#
# Final range: 0.00 - 1.00
#
# Matrix order is preserved for traceability but is NOT
# used as a ranking score.
#
# Portfolio remains:
#     1 PRIMARY
#     up to 2 SUPPORTING
#     remaining principles CANDIDATE
#
# For D5 compatibility:
#     PRIMARY / SUPPORTING -> is_selected = 1
#     CANDIDATE            -> is_selected = 0
#
# --------------------------------------------------


# --------------------------------------------------
# ENSURE TRIZ DATABASE SCHEMA
# --------------------------------------------------

def ensure_triz_schema():

    # --------------------------------------------------
    # 40 TRIZ PRINCIPLES
    # --------------------------------------------------

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS triz_principles (

        principle_id INTEGER PRIMARY KEY AUTOINCREMENT,

        principle_number INTEGER NOT NULL UNIQUE
            CHECK (
                principle_number BETWEEN 1 AND 40
            ),

        principle_name TEXT NOT NULL UNIQUE,

        description TEXT NOT NULL
    )
    """)


    # --------------------------------------------------
    # 39 TRIZ ENGINEERING PARAMETERS
    # --------------------------------------------------

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS triz_engineering_parameters (

        parameter_id INTEGER PRIMARY KEY
            CHECK (
                parameter_id BETWEEN 1 AND 39
            ),

        parameter_name TEXT NOT NULL UNIQUE,

        parameter_name_tr TEXT NOT NULL
    )
    """)


    # --------------------------------------------------
    # CONTRADICTION MATRIX CELLS
    # --------------------------------------------------

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS triz_contradiction_matrix_cells (

        matrix_cell_id INTEGER PRIMARY KEY AUTOINCREMENT,

        improving_parameter_id INTEGER NOT NULL,

        worsening_parameter_id INTEGER NOT NULL,

        is_empty INTEGER NOT NULL
            CHECK (
                is_empty IN (0, 1)
            ),

        source_name TEXT NOT NULL DEFAULT
            'Classical Altshuller Matrix',

        UNIQUE (
            improving_parameter_id,
            worsening_parameter_id
        ),

        FOREIGN KEY (
            improving_parameter_id
        )
        REFERENCES triz_engineering_parameters(
            parameter_id
        ),

        FOREIGN KEY (
            worsening_parameter_id
        )
        REFERENCES triz_engineering_parameters(
            parameter_id
        )
    )
    """)


    # --------------------------------------------------
    # CONTRADICTION MATRIX PRINCIPLES
    # --------------------------------------------------

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS
        triz_contradiction_matrix_principles (

        matrix_cell_id INTEGER NOT NULL,

        principle_id INTEGER NOT NULL,

        matrix_order INTEGER NOT NULL
            CHECK (
                matrix_order BETWEEN 1 AND 4
            ),

        PRIMARY KEY (
            matrix_cell_id,
            principle_id
        ),

        UNIQUE (
            matrix_cell_id,
            matrix_order
        ),

        FOREIGN KEY (
            matrix_cell_id
        )
        REFERENCES triz_contradiction_matrix_cells(
            matrix_cell_id
        )
        ON DELETE CASCADE,

        FOREIGN KEY (
            principle_id
        )
        REFERENCES triz_principles(
            principle_id
        )
    )
    """)


    # --------------------------------------------------
    # V2.3 CONTRADICTION-LEVEL TRIZ ANALYSIS
    # --------------------------------------------------
    #
    # This table is derived output. Rebuilding it is
    # intentional, because the V2.0 technical_target /
    # target_fit architecture is no longer used.
    #
    # --------------------------------------------------

    cursor.execute("""
        DROP TABLE IF EXISTS eight_d_triz_case_portfolio
    """)


    cursor.execute("""
        DROP TABLE IF EXISTS eight_d_triz_analysis
    """)


    cursor.execute("""
    CREATE TABLE eight_d_triz_analysis (

        triz_analysis_id INTEGER PRIMARY KEY AUTOINCREMENT,

        case_id INTEGER NOT NULL,

        discipline_code TEXT NOT NULL DEFAULT 'D5'
            CHECK (
                discipline_code = 'D5'
            ),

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
            CHECK (
                matrix_hit_count >= 0
            ),

        mapping_count INTEGER NOT NULL
            CHECK (
                mapping_count >= 1
            ),

        matrix_support_score REAL NOT NULL
            CHECK (
                matrix_support_score BETWEEN 0 AND 1
            ),

        contradiction_fit INTEGER NOT NULL
            CHECK (
                contradiction_fit BETWEEN 1 AND 5
            ),

        contradiction_fit_note TEXT NOT NULL,

        root_cause_fit INTEGER NOT NULL
            CHECK (
                root_cause_fit BETWEEN 1 AND 5
            ),

        solution_compatibility INTEGER NOT NULL
            CHECK (
                solution_compatibility BETWEEN 1 AND 5
            ),

        recurrence_prevention INTEGER NOT NULL
            CHECK (
                recurrence_prevention BETWEEN 1 AND 5
            ),

        evaluation_source TEXT NOT NULL
            CHECK (
                evaluation_source IN (
                    'ROOT_CAUSE_SPECIFIC',
                    'CAUSE_TYPE_PROFILE',
                    'NEUTRAL_FALLBACK'
                )
            ),

        relevance_score REAL NOT NULL
            CHECK (
                relevance_score BETWEEN 0 AND 1
            ),

        principle_rank INTEGER NOT NULL
            CHECK (
                principle_rank >= 1
            ),

        selection_status TEXT NOT NULL
            CHECK (
                selection_status IN (
                    'PRIMARY',
                    'SUPPORTING',
                    'CANDIDATE'
                )
            ),

        is_selected INTEGER NOT NULL DEFAULT 0
            CHECK (
                is_selected IN (0, 1)
            ),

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
        REFERENCES eight_d_steps(
            case_id,
            discipline_code
        ),

        FOREIGN KEY (
            root_cause_id
        )
        REFERENCES root_causes(
            root_cause_id
        ),

        FOREIGN KEY (
            principle_id
        )
        REFERENCES triz_principles(
            principle_id
        )
    )
    """)


    # --------------------------------------------------
    # V2.3 CASE-LEVEL TRIZ PORTFOLIO
    # --------------------------------------------------
    #
    # This table summarizes the contradiction-level
    # portfolio without replacing it. No new weighted
    # score is introduced at case level.
    #
    # Ranking evidence:
    #   1. PRIMARY count
    #   2. active contradiction coverage
    #   3. average V2.2 relevance
    #   4. maximum V2.2 relevance
    #   5. principle number (deterministic tie-break)
    #
    # --------------------------------------------------

    cursor.execute("""
    CREATE TABLE eight_d_triz_case_portfolio (

        case_portfolio_id INTEGER PRIMARY KEY AUTOINCREMENT,

        case_id INTEGER NOT NULL,

        discipline_code TEXT NOT NULL DEFAULT 'D5'
            CHECK (
                discipline_code = 'D5'
            ),

        root_cause_id INTEGER NOT NULL,

        principle_id INTEGER NOT NULL,

        total_contradiction_count INTEGER NOT NULL
            CHECK (
                total_contradiction_count >= 1
            ),

        principle_contradiction_count INTEGER NOT NULL
            CHECK (
                principle_contradiction_count >= 1
            ),

        active_contradiction_count INTEGER NOT NULL
            CHECK (
                active_contradiction_count >= 0
            ),

        contradiction_coverage_score REAL NOT NULL
            CHECK (
                contradiction_coverage_score BETWEEN 0 AND 1
            ),

        primary_count INTEGER NOT NULL
            CHECK (
                primary_count >= 0
            ),

        supporting_count INTEGER NOT NULL
            CHECK (
                supporting_count >= 0
            ),

        candidate_count INTEGER NOT NULL
            CHECK (
                candidate_count >= 0
            ),

        average_relevance_score REAL NOT NULL
            CHECK (
                average_relevance_score BETWEEN 0 AND 1
            ),

        max_relevance_score REAL NOT NULL
            CHECK (
                max_relevance_score BETWEEN 0 AND 1
            ),

        case_rank INTEGER NOT NULL
            CHECK (
                case_rank >= 1
            ),

        case_selection_status TEXT NOT NULL
            CHECK (
                case_selection_status IN (
                    'CASE_PRIMARY',
                    'CASE_SUPPORTING',
                    'CASE_CANDIDATE'
                )
            ),

        is_case_selected INTEGER NOT NULL DEFAULT 0
            CHECK (
                is_case_selected IN (0, 1)
            ),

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
        REFERENCES eight_d_steps(
            case_id,
            discipline_code
        ),

        FOREIGN KEY (
            root_cause_id
        )
        REFERENCES root_causes(
            root_cause_id
        ),

        FOREIGN KEY (
            principle_id
        )
        REFERENCES triz_principles(
            principle_id
        )
    )
    """)


# --------------------------------------------------
# CONFIGURATION VALIDATION
# --------------------------------------------------

def validate_triz_configuration():

    # --------------------------------------------------
    # 40 PRINCIPLES
    # --------------------------------------------------

    principle_numbers = [
        principle_number
        for (
            principle_number,
            principle_name,
            description
        )
        in TRIZ_PRINCIPLES
    ]


    if len(principle_numbers) != 40:

        raise ValueError(
            "TRIZ prensip sayısı 40 olmalıdır. "
            f"Mevcut: {len(principle_numbers)}"
        )


    if set(principle_numbers) != set(
        range(1, 41)
    ):

        raise ValueError(
            "TRIZ principle_number değerleri "
            "1-40 arasında eksiksiz olmalıdır."
        )


    valid_principle_numbers = set(
        principle_numbers
    )


    # --------------------------------------------------
    # 39 ENGINEERING PARAMETERS
    # --------------------------------------------------

    parameter_ids = [
        parameter_id
        for (
            parameter_id,
            parameter_name,
            parameter_name_tr
        )
        in TRIZ_ENGINEERING_PARAMETERS
    ]


    if len(parameter_ids) != 39:

        raise ValueError(
            "TRIZ engineering parameter sayısı "
            "39 olmalıdır. "
            f"Mevcut: {len(parameter_ids)}"
        )


    if set(parameter_ids) != set(
        range(1, 40)
    ):

        raise ValueError(
            "TRIZ engineering parameter ID'leri "
            "1-39 arasında eksiksiz olmalıdır."
        )


    # --------------------------------------------------
    # V2.2 FOCUS GROUP CONFIGURATION
    # --------------------------------------------------

    expected_focus_groups = {
        "STRUCTURE_GEOMETRY",
        "FORCE_MOTION",
        "ENERGY_THERMAL_FLOW",
        "INFORMATION_CONTROL",
        "RELIABILITY_OPERATION",
        "MATERIAL_SURFACE",
        "MANUFACTURING_SERVICE",
        "HARMFUL_EFFECT_PROTECTION",
    }


    if set(TRIZ_PARAMETER_FOCUS_GROUPS) != set(range(1, 40)):

        raise ValueError(
            "V2.2 parameter focus group map "
            "1-39 arasında eksiksiz olmalıdır."
        )


    if set(TRIZ_PRINCIPLE_FOCUS_GROUPS) != set(range(1, 41)):

        raise ValueError(
            "V2.2 principle focus group map "
            "1-40 arasında eksiksiz olmalıdır."
        )


    for mapping_name, mapping_data in (
        ("Parameter", TRIZ_PARAMETER_FOCUS_GROUPS),
        ("Principle", TRIZ_PRINCIPLE_FOCUS_GROUPS),
    ):

        for item_id, focus_groups in mapping_data.items():

            if not isinstance(focus_groups, (tuple, list, set)) or not focus_groups:

                raise ValueError(
                    f"{mapping_name} focus groups boş olamaz. "
                    f"ID: {item_id}"
                )


            invalid_groups = set(focus_groups) - expected_focus_groups


            if invalid_groups:

                raise ValueError(
                    f"{mapping_name} focus group içinde "
                    f"tanımsız değer var. ID: {item_id}, "
                    f"Değerler: {sorted(invalid_groups)}"
                )


    # --------------------------------------------------
    # FAILURE MODE CONTEXTS
    # --------------------------------------------------

    required_contradiction_fields = {
        "contradiction_code",
        "contradiction_statement",
        "improvement_target",
        "improving_attribute",
        "worsening_attribute",
        "parameter_mappings",
    }


    required_mapping_fields = {
        "mapping_code",
        "improving_parameter_id",
        "worsening_parameter_id",
        "mapping_rationale",
    }


    for (
        failure_mode_name,
        context
    ) in TRIZ_CONTEXT_BY_FAILURE_MODE.items():

        harmful_effect = context.get(
            "harmful_effect"
        )

        if (
            not isinstance(harmful_effect, str)
            or
            not harmful_effect.strip()
        ):

            raise ValueError(
                "harmful_effect eksik veya boş. "
                f"Failure Mode: {failure_mode_name}"
            )


        contradictions = context.get(
            "contradictions"
        )

        if (
            not isinstance(contradictions, list)
            or
            not contradictions
        ):

            raise ValueError(
                "V2.2 contradiction listesi eksik. "
                f"Failure Mode: {failure_mode_name}"
            )


        seen_contradiction_codes = set()


        for contradiction in contradictions:

            missing_fields = (
                required_contradiction_fields
                -
                set(contradiction)
            )


            if missing_fields:

                raise ValueError(
                    "Contradiction alanları eksik. "
                    f"Failure Mode: {failure_mode_name}, "
                    f"Eksik: {sorted(missing_fields)}"
                )


            contradiction_code = (
                contradiction[
                    "contradiction_code"
                ]
            )


            if contradiction_code in (
                seen_contradiction_codes
            ):

                raise ValueError(
                    "Aynı failure mode içinde "
                    "tekrarlı contradiction code var. "
                    f"Failure Mode: {failure_mode_name}, "
                    f"Code: {contradiction_code}"
                )


            seen_contradiction_codes.add(
                contradiction_code
            )


            for text_field in (
                "contradiction_statement",
                "improvement_target",
                "improving_attribute",
                "worsening_attribute",
            ):

                value = contradiction[
                    text_field
                ]

                if (
                    not isinstance(value, str)
                    or
                    not value.strip()
                ):

                    raise ValueError(
                        "Contradiction metin alanı "
                        "boş olamaz. "
                        f"Failure Mode: {failure_mode_name}, "
                        f"Contradiction: {contradiction_code}, "
                        f"Alan: {text_field}"
                    )


            mappings = contradiction[
                "parameter_mappings"
            ]


            if (
                not isinstance(mappings, list)
                or
                not mappings
            ):

                raise ValueError(
                    "Contradiction için en az bir "
                    "parameter mapping gereklidir. "
                    f"Failure Mode: {failure_mode_name}, "
                    f"Contradiction: {contradiction_code}"
                )


            seen_mapping_codes = set()


            for mapping in mappings:

                missing_mapping_fields = (
                    required_mapping_fields
                    -
                    set(mapping)
                )


                if missing_mapping_fields:

                    raise ValueError(
                        "Parameter mapping alanları "
                        "eksik. "
                        f"Failure Mode: {failure_mode_name}, "
                        f"Contradiction: {contradiction_code}, "
                        f"Eksik: "
                        f"{sorted(missing_mapping_fields)}"
                    )


                mapping_code = mapping[
                    "mapping_code"
                ]


                if mapping_code in (
                    seen_mapping_codes
                ):

                    raise ValueError(
                        "Aynı contradiction içinde "
                        "tekrarlı mapping_code var. "
                        f"Failure Mode: {failure_mode_name}, "
                        f"Contradiction: {contradiction_code}, "
                        f"Mapping: {mapping_code}"
                    )


                seen_mapping_codes.add(
                    mapping_code
                )


                improving_parameter_id = (
                    mapping[
                        "improving_parameter_id"
                    ]
                )

                worsening_parameter_id = (
                    mapping[
                        "worsening_parameter_id"
                    ]
                )


                if improving_parameter_id not in (
                    range(1, 40)
                ):

                    raise ValueError(
                        "Geçersiz improving parameter. "
                        f"Failure Mode: {failure_mode_name}, "
                        f"Contradiction: {contradiction_code}, "
                        f"Parameter: "
                        f"{improving_parameter_id}"
                    )


                if worsening_parameter_id not in (
                    range(1, 40)
                ):

                    raise ValueError(
                        "Geçersiz worsening parameter. "
                        f"Failure Mode: {failure_mode_name}, "
                        f"Contradiction: {contradiction_code}, "
                        f"Parameter: "
                        f"{worsening_parameter_id}"
                    )


                if (
                    improving_parameter_id
                    ==
                    worsening_parameter_id
                ):

                    raise ValueError(
                        "Engineering contradiction "
                        "aynı improving ve worsening "
                        "parameter'ı kullanamaz. "
                        f"Failure Mode: {failure_mode_name}, "
                        f"Contradiction: {contradiction_code}, "
                        f"Mapping: {mapping_code}"
                    )


                rationale = mapping[
                    "mapping_rationale"
                ]


                if (
                    not isinstance(rationale, str)
                    or
                    not rationale.strip()
                ):

                    raise ValueError(
                        "mapping_rationale boş olamaz. "
                        f"Failure Mode: {failure_mode_name}, "
                        f"Contradiction: {contradiction_code}, "
                        f"Mapping: {mapping_code}"
                    )


    # --------------------------------------------------
    # ROOT-CAUSE PRINCIPLE EVALUATIONS
    # --------------------------------------------------

    if not (
        TRIZ_PRINCIPLE_EVALUATION_BY_ROOT_CAUSE
    ):

        raise ValueError(
            "Root-cause TRIZ evaluation "
            "kütüphanesi boş."
        )


    for (
        root_cause_name,
        evaluations
    ) in (
        TRIZ_PRINCIPLE_EVALUATION_BY_ROOT_CAUSE
        .items()
    ):

        if (
            not isinstance(evaluations, list)
            or
            not evaluations
        ):

            raise ValueError(
                "Root-cause evaluation listesi "
                "boş. "
                f"Root Cause: {root_cause_name}"
            )


        seen_principles = set()


        for evaluation in evaluations:

            required_fields = {
                "principle_number",
                "root_cause_fit",
                "solution_compatibility",
                "recurrence_prevention",
                "solution_concept",
            }


            missing_fields = (
                required_fields
                -
                set(evaluation)
            )


            if missing_fields:

                raise ValueError(
                    "Root-cause TRIZ evaluation "
                    "alanları eksik. "
                    f"Root Cause: {root_cause_name}, "
                    f"Eksik: {sorted(missing_fields)}"
                )


            principle_number = (
                evaluation[
                    "principle_number"
                ]
            )


            if principle_number not in (
                valid_principle_numbers
            ):

                raise ValueError(
                    "Root-cause evaluation içinde "
                    "geçersiz TRIZ prensibi var. "
                    f"Root Cause: {root_cause_name}, "
                    f"Principle: {principle_number}"
                )


            if principle_number in (
                seen_principles
            ):

                raise ValueError(
                    "Aynı root cause içinde "
                    "tekrarlı principle evaluation var. "
                    f"Root Cause: {root_cause_name}, "
                    f"Principle: {principle_number}"
                )


            seen_principles.add(
                principle_number
            )


            for score_name in (
                "root_cause_fit",
                "solution_compatibility",
                "recurrence_prevention",
            ):

                score = evaluation[
                    score_name
                ]

                if not 1 <= score <= 5:

                    raise ValueError(
                        "TRIZ evaluation score "
                        "1-5 arasında olmalıdır. "
                        f"Root Cause: {root_cause_name}, "
                        f"Alan: {score_name}, "
                        f"Değer: {score}"
                    )


            solution_concept = evaluation[
                "solution_concept"
            ]


            if (
                not isinstance(solution_concept, str)
                or
                not solution_concept.strip()
            ):

                raise ValueError(
                    "solution_concept boş olamaz. "
                    f"Root Cause: {root_cause_name}, "
                    f"Principle: {principle_number}"
                )


# --------------------------------------------------
# INSERT / UPDATE 39 ENGINEERING PARAMETERS
# --------------------------------------------------

def insert_triz_engineering_parameters():

    cursor.executemany("""
        INSERT INTO triz_engineering_parameters (

            parameter_id,
            parameter_name,
            parameter_name_tr
        )

        VALUES (
            ?, ?, ?
        )

        ON CONFLICT(parameter_id)

        DO UPDATE SET

            parameter_name =
                excluded.parameter_name,

            parameter_name_tr =
                excluded.parameter_name_tr
    """, TRIZ_ENGINEERING_PARAMETERS)


# --------------------------------------------------
# INSERT / UPDATE 40 TRIZ PRINCIPLES
# --------------------------------------------------

def insert_triz_principles():

    cursor.executemany("""
        INSERT INTO triz_principles (

            principle_number,
            principle_name,
            description
        )

        VALUES (
            ?, ?, ?
        )

        ON CONFLICT(principle_number)

        DO UPDATE SET

            principle_name =
                excluded.principle_name,

            description =
                excluded.description
    """, TRIZ_PRINCIPLES)


# --------------------------------------------------
# PRINCIPLE ID MAP
# --------------------------------------------------

def get_principle_id_map():

    cursor.execute("""
        SELECT
            principle_number,
            principle_id

        FROM triz_principles
    """)


    return {
        principle_number: principle_id
        for (
            principle_number,
            principle_id
        )
        in cursor.fetchall()
    }


# --------------------------------------------------
# LOAD CLASSICAL CONTRADICTION MATRIX CSV
# --------------------------------------------------

def load_triz_contradiction_matrix_data():

    if not triz_matrix_path.exists():

        raise FileNotFoundError(
            "TRIZ contradiction matrix "
            "veri dosyası bulunamadı: "
            f"{triz_matrix_path}"
        )


    matrix_data = []


    with open(
        triz_matrix_path,
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as matrix_file:

        reader = csv.DictReader(
            matrix_file
        )


        required_columns = {
            "improving",
            "worsening",
            "principles",
        }


        if (
            set(reader.fieldnames or [])
            !=
            required_columns
        ):

            raise ValueError(
                "TRIZ matrix CSV kolonları "
                "beklenen yapıyla uyuşmuyor. "
                f"Beklenen: "
                f"{sorted(required_columns)}, "
                f"Mevcut: {reader.fieldnames}"
            )


        for row in reader:

            improving_parameter_id = int(
                row["improving"]
            )

            worsening_parameter_id = int(
                row["worsening"]
            )


            principles_text = (
                row["principles"].strip()
            )


            raw_principle_numbers = [
                int(value)
                for value in (
                    principles_text.split(";")
                )
                if value.strip()
            ]


            # The source matrix contains at least one
            # duplicated principle occurrence.
            # Preserve source order while deduplicating.

            principle_numbers = list(
                dict.fromkeys(
                    raw_principle_numbers
                )
            )


            matrix_data.append({

                "improving_parameter_id":
                    improving_parameter_id,

                "worsening_parameter_id":
                    worsening_parameter_id,

                "principle_numbers":
                    principle_numbers,
            })


    return matrix_data


# --------------------------------------------------
# VALIDATE MATRIX DATASET
# --------------------------------------------------

def validate_triz_matrix_data(
    matrix_data
):

    valid_parameters = set(
        range(1, 40)
    )


    valid_principles = {
        principle_number
        for (
            principle_number,
            principle_name,
            description
        )
        in TRIZ_PRINCIPLES
    }


    seen_pairs = set()


    for cell in matrix_data:

        improving_parameter_id = (
            cell[
                "improving_parameter_id"
            ]
        )

        worsening_parameter_id = (
            cell[
                "worsening_parameter_id"
            ]
        )

        principle_numbers = (
            cell[
                "principle_numbers"
            ]
        )


        pair = (
            improving_parameter_id,
            worsening_parameter_id
        )


        if (
            improving_parameter_id
            not in valid_parameters
        ):

            raise ValueError(
                "Geçersiz improving parameter: "
                f"{improving_parameter_id}"
            )


        if (
            worsening_parameter_id
            not in valid_parameters
        ):

            raise ValueError(
                "Geçersiz worsening parameter: "
                f"{worsening_parameter_id}"
            )


        if (
            improving_parameter_id
            ==
            worsening_parameter_id
        ):

            raise ValueError(
                "Sparse engineering contradiction "
                "matrix aynı parametre çiftini "
                "içeremez. "
                f"Pair: {pair}"
            )


        if pair in seen_pairs:

            raise ValueError(
                "TRIZ matrix içinde tekrarlı "
                "parameter pair bulundu: "
                f"{pair}"
            )


        seen_pairs.add(
            pair
        )


        if not principle_numbers:

            raise ValueError(
                "Sparse matrix dataset içinde "
                "prensipsiz satır bulunmamalıdır. "
                f"Pair: {pair}"
            )


        if len(principle_numbers) > 4:

            raise ValueError(
                "TRIZ matrix hücresinde "
                "4'ten fazla prensip var. "
                f"Pair: {pair}"
            )


        if (
            len(principle_numbers)
            !=
            len(set(principle_numbers))
        ):

            raise ValueError(
                "Matrix deduplication sonrasında "
                "tekrarlı prensip kaldı. "
                f"Pair: {pair}"
            )


        for principle_number in (
            principle_numbers
        ):

            if (
                principle_number
                not in valid_principles
            ):

                raise ValueError(
                    "Matrix hücresinde geçersiz "
                    "TRIZ prensibi var. "
                    f"Pair: {pair}, "
                    f"Principle: "
                    f"{principle_number}"
                )


    # Source-specific integrity control:
    # sparse CSV contains 1,248 populated cells.

    expected_populated_cell_count = 1248


    if (
        len(seen_pairs)
        !=
        expected_populated_cell_count
    ):

        raise ValueError(
            "TRIZ matrix populated cell sayısı "
            "beklenen değerle uyuşmuyor. "
            f"Beklenen: "
            f"{expected_populated_cell_count}, "
            f"Mevcut: {len(seen_pairs)}"
        )


# --------------------------------------------------
# INSERT FULL 39 x 39 MATRIX
# --------------------------------------------------

def insert_triz_contradiction_matrix(
    matrix_data,
    principle_id_map
):

    matrix_lookup = {
        (
            cell[
                "improving_parameter_id"
            ],
            cell[
                "worsening_parameter_id"
            ],
        ):
        cell[
            "principle_numbers"
        ]
        for cell in matrix_data
    }


    cursor.execute("""
        DELETE FROM
            triz_contradiction_matrix_principles
    """)


    cursor.execute("""
        DELETE FROM
            triz_contradiction_matrix_cells
    """)


    cursor.execute("""
        DELETE FROM sqlite_sequence
        WHERE name =
            'triz_contradiction_matrix_cells'
    """)


    for improving_parameter_id in range(
        1,
        40
    ):

        for worsening_parameter_id in range(
            1,
            40
        ):

            pair = (
                improving_parameter_id,
                worsening_parameter_id
            )


            principle_numbers = (
                matrix_lookup.get(
                    pair,
                    []
                )
            )


            is_empty = (
                0
                if principle_numbers
                else 1
            )


            cursor.execute("""
                INSERT INTO
                    triz_contradiction_matrix_cells (

                    improving_parameter_id,

                    worsening_parameter_id,

                    is_empty,

                    source_name
                )

                VALUES (
                    ?, ?, ?, ?
                )
            """, (

                improving_parameter_id,

                worsening_parameter_id,

                is_empty,

                "Classical Altshuller Matrix",
            ))


            matrix_cell_id = (
                cursor.lastrowid
            )


            for (
                matrix_order,
                principle_number
            ) in enumerate(
                principle_numbers,
                start=1
            ):

                cursor.execute("""
                    INSERT INTO
                        triz_contradiction_matrix_principles (

                        matrix_cell_id,

                        principle_id,

                        matrix_order
                    )

                    VALUES (
                        ?, ?, ?
                    )
                """, (

                    matrix_cell_id,

                    principle_id_map[
                        principle_number
                    ],

                    matrix_order,
                ))


# --------------------------------------------------
# VALIDATE MATRIX DATABASE
# --------------------------------------------------

def validate_matrix_database():

    cursor.execute("""
        SELECT COUNT(*)
        FROM triz_contradiction_matrix_cells
    """)


    total_cells = (
        cursor.fetchone()[0]
    )


    cursor.execute("""
        SELECT COUNT(*)
        FROM triz_contradiction_matrix_cells
        WHERE is_empty = 0
    """)


    populated_cells = (
        cursor.fetchone()[0]
    )


    cursor.execute("""
        SELECT COUNT(*)
        FROM triz_contradiction_matrix_cells
        WHERE is_empty = 1
    """)


    empty_cells = (
        cursor.fetchone()[0]
    )


    if total_cells != 1521:

        raise ValueError(
            "TRIZ matrix database hücre sayısı "
            "1521 olmalıdır. "
            f"Mevcut: {total_cells}"
        )


    if populated_cells != 1248:

        raise ValueError(
            "TRIZ matrix populated hücre sayısı "
            "1248 olmalıdır. "
            f"Mevcut: {populated_cells}"
        )


    if empty_cells != 273:

        raise ValueError(
            "TRIZ matrix boş hücre sayısı "
            "273 olmalıdır. "
            f"Mevcut: {empty_cells}"
        )


# --------------------------------------------------
# GET MATRIX PRINCIPLES
# --------------------------------------------------

def get_matrix_principles(
    improving_parameter_id,
    worsening_parameter_id
):

    if not 1 <= improving_parameter_id <= 39:

        raise ValueError(
            "Improving parameter 1-39 "
            "arasında olmalıdır."
        )


    if not 1 <= worsening_parameter_id <= 39:

        raise ValueError(
            "Worsening parameter 1-39 "
            "arasında olmalıdır."
        )


    if (
        improving_parameter_id
        ==
        worsening_parameter_id
    ):

        # Same-property conflict belongs to the
        # Physical Contradiction layer, not V2.1
        # engineering contradiction lookup.

        return []


    cursor.execute("""
        SELECT
            matrix_cell_id,
            is_empty

        FROM
            triz_contradiction_matrix_cells

        WHERE
            improving_parameter_id = ?

            AND worsening_parameter_id = ?
    """, (

        improving_parameter_id,
        worsening_parameter_id,
    ))


    cell_row = cursor.fetchone()


    if cell_row is None:

        raise ValueError(
            "TRIZ matrix hücresi bulunamadı. "
            f"Pair: "
            f"{improving_parameter_id} -> "
            f"{worsening_parameter_id}"
        )


    matrix_cell_id = (
        cell_row[0]
    )

    is_empty = (
        cell_row[1]
    )


    if is_empty:

        return []


    cursor.execute("""
        SELECT

            tp.principle_number,

            tp.principle_name,

            cmp.matrix_order

        FROM
            triz_contradiction_matrix_principles
            AS cmp

        JOIN triz_principles AS tp

            ON tp.principle_id =
                cmp.principle_id

        WHERE
            cmp.matrix_cell_id = ?

        ORDER BY
            cmp.matrix_order
    """, (

        matrix_cell_id,

    ))


    return [
        {
            "principle_number":
                principle_number,

            "principle_name":
                principle_name,

            "matrix_order":
                matrix_order,
        }
        for (
            principle_number,
            principle_name,
            matrix_order
        )
        in cursor.fetchall()
    ]


# --------------------------------------------------
# MATRIX LOOKUP SMOKE TEST
# --------------------------------------------------

def validate_matrix_lookup_engine():

    results = (
        get_matrix_principles(
            1,
            3
        )
    )


    principle_numbers = [
        result[
            "principle_number"
        ]
        for result in results
    ]


    expected = [
        15,
        8,
        29,
        34,
    ]


    if principle_numbers != expected:

        raise ValueError(
            "TRIZ matrix lookup smoke test "
            "başarısız. "
            f"Beklenen: {expected}, "
            f"Mevcut: {principle_numbers}"
        )


# --------------------------------------------------
# BUILD PRINCIPLE POOL FROM PARAMETER MAPPINGS
# --------------------------------------------------

def build_matrix_principle_pool(
    parameter_mappings
):

    if not parameter_mappings:

        raise ValueError(
            "Contradiction için "
            "parameter_mappings boş."
        )


    principle_pool = {}

    mapping_count = len(
        parameter_mappings
    )


    for mapping in parameter_mappings:

        mapping_code = (
            mapping[
                "mapping_code"
            ]
        )

        improving_parameter_id = (
            mapping[
                "improving_parameter_id"
            ]
        )

        worsening_parameter_id = (
            mapping[
                "worsening_parameter_id"
            ]
        )


        source_mapping = (
            f"{mapping_code}:"
            f"{improving_parameter_id}->"
            f"{worsening_parameter_id}"
        )


        matrix_results = (
            get_matrix_principles(
                improving_parameter_id,
                worsening_parameter_id
            )
        )


        for result in matrix_results:

            principle_number = (
                result[
                    "principle_number"
                ]
            )


            if (
                principle_number
                not in principle_pool
            ):

                principle_pool[
                    principle_number
                ] = {

                    "principle_number":
                        principle_number,

                    "principle_name":
                        result[
                            "principle_name"
                        ],

                    "matrix_hit_count":
                        0,

                    "mapping_count":
                        mapping_count,

                    "source_mappings":
                        [],

                    "matrix_orders":
                        [],
                }


            candidate = (
                principle_pool[
                    principle_number
                ]
            )


            candidate[
                "matrix_hit_count"
            ] += 1


            candidate[
                "source_mappings"
            ].append(
                source_mapping
            )


            candidate[
                "matrix_orders"
            ].append(
                result[
                    "matrix_order"
                ]
            )


    for candidate in (
        principle_pool.values()
    ):

        candidate[
            "matrix_support_score"
        ] = round(
            candidate[
                "matrix_hit_count"
            ]
            /
            mapping_count,
            4
        )


    return list(
        principle_pool.values()
    )


# --------------------------------------------------
# V2.2 CONTRADICTION FIT
# --------------------------------------------------

def calculate_contradiction_fit(
    principle_number,
    parameter_mappings
):

    principle_groups = set(
        TRIZ_PRINCIPLE_FOCUS_GROUPS[
            principle_number
        ]
    )


    improving_groups = set()
    worsening_groups = set()


    for mapping in parameter_mappings:

        improving_groups.update(
            TRIZ_PARAMETER_FOCUS_GROUPS[
                mapping[
                    "improving_parameter_id"
                ]
            ]
        )

        worsening_groups.update(
            TRIZ_PARAMETER_FOCUS_GROUPS[
                mapping[
                    "worsening_parameter_id"
                ]
            ]
        )


    improving_matches = sorted(
        principle_groups
        &
        improving_groups
    )

    worsening_matches = sorted(
        principle_groups
        &
        worsening_groups
    )


    if improving_matches and worsening_matches:

        contradiction_fit = 5

        fit_basis = (
            "Prensip odak grupları contradiction'ın "
            "hem iyileştirilen hem kötüleşen tarafıyla "
            "eşleşiyor."
        )


    elif improving_matches or worsening_matches:

        contradiction_fit = 4

        fit_basis = (
            "Prensip odak grupları contradiction'ın "
            "tek tarafıyla doğrudan eşleşiyor."
        )


    else:

        contradiction_fit = 3

        fit_basis = (
            "Prensip matrix tarafından aday üretilmiş "
            "olmasına rağmen proje odak gruplarında "
            "doğrudan parameter-group eşleşmesi yok."
        )


    contradiction_fit_note = (
        f"Principle groups: "
        f"{', '.join(sorted(principle_groups))}. "
        f"Improving matches: "
        f"{', '.join(improving_matches) if improving_matches else 'None'}. "
        f"Worsening matches: "
        f"{', '.join(worsening_matches) if worsening_matches else 'None'}. "
        f"{fit_basis}"
    )


    return (
        contradiction_fit,
        contradiction_fit_note
    )


# --------------------------------------------------
# V2.2 CAUSE-TYPE EVALUATION PROFILES
# --------------------------------------------------
#
# No new manual score table is introduced here.
# Existing root-cause-specific engineering evaluations
# are aggregated by cause_type. These profiles are only
# used when the current matrix principle has no explicit
# evaluation for the current root cause.
#
# IMPORTANT:
# Cause-type profiles can be based on only a few explicit
# root-cause evaluations. To avoid treating a one-sample
# 5/5/5 result as a strong general rule for the whole
# cause type, the raw mean is shrunk toward the neutral
# score 3 before it is rounded to the 1-5 scale.
#
# One neutral pseudo-observation is used:
#
#   shrunk_mean = (observed_total + 3) / (sample_count + 1)
#
# Therefore:
# - one 5/5 observation becomes 4/5,
# - two 5/5 observations still become 4/5,
# - stronger evidence is required before a cause-type
#   profile reaches the extreme score 5/5.
#
# Root-cause-specific evaluations are never shrunk.
#
# --------------------------------------------------

CAUSE_TYPE_PROFILE_NEUTRAL_SCORE = 3.0
CAUSE_TYPE_PROFILE_PRIOR_STRENGTH = 1.0


def build_cause_type_principle_profiles():

    cursor.execute("""
        SELECT
            root_cause_name,
            cause_type
        FROM root_causes
    """)


    cause_type_by_root_cause = {
        root_cause_name: cause_type
        for (
            root_cause_name,
            cause_type
        )
        in cursor.fetchall()
    }


    aggregate = {}


    for (
        root_cause_name,
        evaluations
    ) in (
        TRIZ_PRINCIPLE_EVALUATION_BY_ROOT_CAUSE
        .items()
    ):

        if root_cause_name not in cause_type_by_root_cause:

            raise ValueError(
                "Knowledge base root cause veritabanında "
                "bulunamadı: "
                f"{root_cause_name}"
            )


        cause_type = (
            cause_type_by_root_cause[
                root_cause_name
            ]
        )


        for evaluation in evaluations:

            principle_number = (
                evaluation[
                    "principle_number"
                ]
            )


            key = (
                cause_type,
                principle_number
            )


            profile = aggregate.setdefault(
                key,
                {
                    "root_cause_fit_total": 0,
                    "solution_compatibility_total": 0,
                    "recurrence_prevention_total": 0,
                    "sample_count": 0,
                }
            )


            profile[
                "root_cause_fit_total"
            ] += evaluation[
                "root_cause_fit"
            ]

            profile[
                "solution_compatibility_total"
            ] += evaluation[
                "solution_compatibility"
            ]

            profile[
                "recurrence_prevention_total"
            ] += evaluation[
                "recurrence_prevention"
            ]

            profile[
                "sample_count"
            ] += 1


    profiles = {}


    for (
        cause_type,
        principle_number
    ), values in aggregate.items():

        sample_count = values[
            "sample_count"
        ]


        def shrunk_rounded_average(total):

            shrunk_mean = (
                total
                + (
                    CAUSE_TYPE_PROFILE_NEUTRAL_SCORE
                    * CAUSE_TYPE_PROFILE_PRIOR_STRENGTH
                )
            ) / (
                sample_count
                + CAUSE_TYPE_PROFILE_PRIOR_STRENGTH
            )


            return max(
                1,
                min(
                    5,
                    int(
                        shrunk_mean
                        + 0.5
                    )
                )
            )


        profiles.setdefault(
            cause_type,
            {}
        )[principle_number] = {

            "root_cause_fit": shrunk_rounded_average(
                values[
                    "root_cause_fit_total"
                ]
            ),

            "solution_compatibility": shrunk_rounded_average(
                values[
                    "solution_compatibility_total"
                ]
            ),

            "recurrence_prevention": shrunk_rounded_average(
                values[
                    "recurrence_prevention_total"
                ]
            ),

            "sample_count": sample_count,

            "profile_prior_strength":
                CAUSE_TYPE_PROFILE_PRIOR_STRENGTH,

            "profile_neutral_score":
                CAUSE_TYPE_PROFILE_NEUTRAL_SCORE,
        }


    return profiles


# --------------------------------------------------
# ROOT-CAUSE / CAUSE-TYPE PRINCIPLE EVALUATION
# --------------------------------------------------

def get_root_cause_principle_evaluation(
    root_cause_name,
    cause_type,
    principle_number,
    cause_type_profiles
):

    evaluations = (
        TRIZ_PRINCIPLE_EVALUATION_BY_ROOT_CAUSE
        .get(
            root_cause_name,
            []
        )
    )


    for evaluation in evaluations:

        if (
            evaluation[
                "principle_number"
            ]
            ==
            principle_number
        ):

            return {

                "root_cause_fit":
                    evaluation[
                        "root_cause_fit"
                    ],

                "solution_compatibility":
                    evaluation[
                        "solution_compatibility"
                    ],

                "recurrence_prevention":
                    evaluation[
                        "recurrence_prevention"
                    ],

                "solution_concept":
                    evaluation[
                        "solution_concept"
                    ],

                "has_root_cause_evaluation":
                    True,

                "evaluation_source":
                    "ROOT_CAUSE_SPECIFIC",

                "evaluation_source_priority":
                    3,
            }


    principle_info = next(
        (
            (
                number,
                name,
                description
            )
            for (
                number,
                name,
                description
            )
            in TRIZ_PRINCIPLES
            if number == principle_number
        ),
        None
    )


    if principle_info is None:

        raise ValueError(
            "TRIZ prensibi bulunamadı: "
            f"{principle_number}"
        )


    (
        principle_number,
        principle_name,
        principle_description
    ) = principle_info


    cause_type_profile = (
        cause_type_profiles
        .get(
            cause_type,
            {}
        )
        .get(
            principle_number
        )
    )


    if cause_type_profile is not None:

        sample_count = (
            cause_type_profile[
                "sample_count"
            ]
        )


        return {

            "root_cause_fit":
                cause_type_profile[
                    "root_cause_fit"
                ],

            "solution_compatibility":
                cause_type_profile[
                    "solution_compatibility"
                ],

            "recurrence_prevention":
                cause_type_profile[
                    "recurrence_prevention"
                ],

            "solution_concept": (
                f"TRIZ {principle_number} - "
                f"{principle_name} yaklaşımı, "
                f"'{cause_type}' cause type içindeki "
                f"{sample_count} benzer değerlendirmeden "
                "üretilen ve az örnek etkisini sınırlamak "
                "için nötr 3/5 değerine doğru düzenlenen "
                "V2.2 cause-type profili doğrultusunda "
                f"'{root_cause_name}' kök nedeni için "
                "mühendislik çözüm yönü olarak değerlendirilir. "
                f"Prensip özeti: {principle_description}"
            ),

            "has_root_cause_evaluation":
                False,

            "evaluation_source":
                "CAUSE_TYPE_PROFILE",

            "evaluation_source_priority":
                2,
        }


    return {

        "root_cause_fit": 3,

        "solution_compatibility": 3,

        "recurrence_prevention": 3,

        "solution_concept": (
            f"TRIZ {principle_number} - "
            f"{principle_name} yaklaşımı, "
            f"'{root_cause_name}' kök nedeni için "
            "matrix kaynaklı ve nötr V2.2 değerlendirme "
            "ile çözüm yönü olarak korunur. "
            f"Prensip özeti: {principle_description}"
        ),

        "has_root_cause_evaluation":
            False,

        "evaluation_source":
            "NEUTRAL_FALLBACK",

        "evaluation_source_priority":
            1,
    }


# --------------------------------------------------
# EMPTY-MATRIX FALLBACK POOL
# --------------------------------------------------
#
# A blank classical matrix cell means the matrix does
# not express a specific preference. It does not mean
# that no inventive principle can be used.
#
# If every mapping of a contradiction is empty, use
# the project-specific root-cause evaluation library
# only as a fallback candidate source.
#
# --------------------------------------------------

def build_empty_matrix_fallback_pool(
    root_cause_name,
    mapping_count
):

    evaluations = (
        TRIZ_PRINCIPLE_EVALUATION_BY_ROOT_CAUSE
        .get(
            root_cause_name
        )
    )


    if not evaluations:

        raise ValueError(
            "Boş matrix fallback için "
            "root-cause evaluation bulunamadı. "
            f"Root Cause: {root_cause_name}"
        )


    principle_name_map = {
        principle_number: principle_name
        for (
            principle_number,
            principle_name,
            description
        )
        in TRIZ_PRINCIPLES
    }


    return [
        {
            "principle_number":
                evaluation[
                    "principle_number"
                ],

            "principle_name":
                principle_name_map[
                    evaluation[
                        "principle_number"
                    ]
                ],

            "matrix_hit_count":
                0,

            "mapping_count":
                mapping_count,

            "matrix_support_score":
                0.0,

            "source_mappings": [
                "MATRIX_EMPTY_ROOT_CAUSE_FALLBACK"
            ],

            "matrix_orders": [],
        }
        for evaluation in evaluations
    ]


# --------------------------------------------------
# CALCULATE V2.2 RELEVANCE SCORE
# --------------------------------------------------

def calculate_triz_relevance_score(
    matrix_support_score,
    contradiction_fit,
    root_cause_fit,
    solution_compatibility,
    recurrence_prevention
):

    if not (
        0
        <=
        matrix_support_score
        <=
        1
    ):

        raise ValueError(
            "Matrix support score "
            "0-1 arasında olmalıdır."
        )


    for score_name, score in (
        ("contradiction_fit", contradiction_fit),
        ("root_cause_fit", root_cause_fit),
        ("solution_compatibility", solution_compatibility),
        ("recurrence_prevention", recurrence_prevention),
    ):

        if not 1 <= score <= 5:

            raise ValueError(
                "TRIZ V2.2 değerlendirme puanı "
                "1-5 arasında olmalıdır. "
                f"Alan: {score_name}, Değer: {score}"
            )


    relevance_score = (

        matrix_support_score
        * 0.20

        + (
            contradiction_fit
            /
            5
        )
        * 0.25

        + (
            root_cause_fit
            /
            5
        )
        * 0.25

        + (
            solution_compatibility
            /
            5
        )
        * 0.15

        + (
            recurrence_prevention
            /
            5
        )
        * 0.15
    )


    return round(
        relevance_score,
        4
    )


# --------------------------------------------------
# BUILD PRINCIPLE PORTFOLIO
# --------------------------------------------------

def build_principle_portfolio(
    scored_candidates
):

    if not scored_candidates:

        return []


    ranked_candidates = sorted(

        scored_candidates,

        key=lambda candidate: (

            -candidate[
                "relevance_score"
            ],

            -candidate[
                "evaluation_source_priority"
            ],

            -candidate[
                "contradiction_fit"
            ],

            -candidate[
                "root_cause_fit"
            ],

            -candidate[
                "matrix_hit_count"
            ],

            candidate[
                "principle_number"
            ],
        )
    )


    primary_score = (
        ranked_candidates[0][
            "relevance_score"
        ]
    )


    supporting_threshold = max(
        0.50,
        primary_score - 0.15
    )


    supporting_count = 0


    for (
        principle_rank,
        candidate
    ) in enumerate(
        ranked_candidates,
        start=1
    ):

        if principle_rank == 1:

            selection_status = (
                "PRIMARY"
            )


        elif (
            supporting_count < 2
            and
            candidate[
                "relevance_score"
            ]
            >=
            supporting_threshold
        ):

            selection_status = (
                "SUPPORTING"
            )

            supporting_count += 1


        else:

            selection_status = (
                "CANDIDATE"
            )


        candidate[
            "principle_rank"
        ] = principle_rank


        candidate[
            "selection_status"
        ] = selection_status


        candidate[
            "is_selected"
        ] = (
            1
            if selection_status in (
                "PRIMARY",
                "SUPPORTING",
            )
            else 0
        )


    return ranked_candidates


# --------------------------------------------------
# CLEAR PREVIOUS TRIZ ANALYSIS
# --------------------------------------------------

def clear_existing_triz_analysis():

    cursor.execute("""
        DELETE FROM eight_d_triz_case_portfolio
    """)


    cursor.execute("""
        DELETE FROM eight_d_triz_analysis
    """)


    cursor.execute("""
        DELETE FROM sqlite_sequence
        WHERE name IN (
            'eight_d_triz_case_portfolio',
            'eight_d_triz_analysis'
        )
    """)


# --------------------------------------------------
# BUILD V2.3 CASE-LEVEL TRIZ PORTFOLIO
# --------------------------------------------------

def build_case_level_triz_portfolio():

    cursor.execute("""
        SELECT

            eta.case_id,

            eta.root_cause_id,

            eta.contradiction_code,

            eta.principle_id,

            tp.principle_number,

            tp.principle_name,

            eta.selection_status,

            eta.relevance_score

        FROM eight_d_triz_analysis AS eta

        JOIN triz_principles AS tp

            ON tp.principle_id =
                eta.principle_id

        ORDER BY

            eta.case_id,

            eta.root_cause_id,

            eta.contradiction_code,

            tp.principle_number
    """)


    analysis_rows = cursor.fetchall()


    if not analysis_rows:

        raise ValueError(
            "V2.3 case portfolio için "
            "contradiction-level TRIZ kaydı yok."
        )


    case_contradictions = {}

    principle_evidence = {}


    for row in analysis_rows:

        (
            case_id,
            root_cause_id,
            contradiction_code,
            principle_id,
            principle_number,
            principle_name,
            selection_status,
            relevance_score,
        ) = row


        case_key = (
            case_id,
            root_cause_id,
        )


        case_contradictions.setdefault(
            case_key,
            set(),
        ).add(
            contradiction_code
        )


        principle_key = (
            case_id,
            root_cause_id,
            principle_id,
        )


        if principle_key not in principle_evidence:

            principle_evidence[principle_key] = {

                "case_id": case_id,

                "root_cause_id": root_cause_id,

                "principle_id": principle_id,

                "principle_number": principle_number,

                "principle_name": principle_name,

                "all_contradictions": set(),

                "active_contradictions": set(),

                "primary_count": 0,

                "supporting_count": 0,

                "candidate_count": 0,

                "relevance_scores": [],
            }


        evidence = principle_evidence[
            principle_key
        ]


        evidence[
            "all_contradictions"
        ].add(
            contradiction_code
        )


        evidence[
            "relevance_scores"
        ].append(
            relevance_score
        )


        if selection_status == "PRIMARY":

            evidence[
                "primary_count"
            ] += 1

            evidence[
                "active_contradictions"
            ].add(
                contradiction_code
            )


        elif selection_status == "SUPPORTING":

            evidence[
                "supporting_count"
            ] += 1

            evidence[
                "active_contradictions"
            ].add(
                contradiction_code
            )


        elif selection_status == "CANDIDATE":

            evidence[
                "candidate_count"
            ] += 1


        else:

            raise ValueError(
                "V2.3 için geçersiz contradiction "
                "selection status: "
                f"{selection_status}"
            )


    portfolios_by_case = {}


    for evidence in principle_evidence.values():

        case_key = (
            evidence["case_id"],
            evidence["root_cause_id"],
        )


        total_contradiction_count = len(
            case_contradictions[
                case_key
            ]
        )


        principle_contradiction_count = len(
            evidence[
                "all_contradictions"
            ]
        )


        active_contradiction_count = len(
            evidence[
                "active_contradictions"
            ]
        )


        contradiction_coverage_score = round(
            active_contradiction_count
            /
            total_contradiction_count,
            4,
        )


        average_relevance_score = round(
            sum(
                evidence[
                    "relevance_scores"
                ]
            )
            /
            len(
                evidence[
                    "relevance_scores"
                ]
            ),
            4,
        )


        max_relevance_score = max(
            evidence[
                "relevance_scores"
            ]
        )


        portfolio_item = {

            **evidence,

            "total_contradiction_count":
                total_contradiction_count,

            "principle_contradiction_count":
                principle_contradiction_count,

            "active_contradiction_count":
                active_contradiction_count,

            "contradiction_coverage_score":
                contradiction_coverage_score,

            "average_relevance_score":
                average_relevance_score,

            "max_relevance_score":
                max_relevance_score,
        }


        portfolios_by_case.setdefault(
            case_key,
            [],
        ).append(
            portfolio_item
        )


    portfolio_records = []


    for case_key in sorted(
        portfolios_by_case
    ):

        portfolio_items = sorted(

            portfolios_by_case[
                case_key
            ],

            # V2.3 case-level ranking hierarchy:
            #
            # 1. A principle that was PRIMARY in more
            #    contradiction-level evaluations must
            #    outrank a principle that merely appears
            #    as SUPPORTING across more contradictions.
            # 2. Among equal PRIMARY evidence, broader
            #    active contradiction coverage is preferred.
            # 3. Existing V2.2 relevance is used only after
            #    those evidence counts.
            #
            # This prevents a principle with zero/fewer
            # contradiction-level PRIMARY selections from
            # becoming CASE_PRIMARY only because it occurs
            # as SUPPORTING in more contradictions.
            key=lambda item: (

                -item[
                    "primary_count"
                ],

                -item[
                    "active_contradiction_count"
                ],

                -item[
                    "average_relevance_score"
                ],

                -item[
                    "max_relevance_score"
                ],

                item[
                    "principle_number"
                ],
            )
        )


        supporting_used = 0


        for (
            case_rank,
            item,
        ) in enumerate(
            portfolio_items,
            start=1,
        ):

            if case_rank == 1:

                case_selection_status = (
                    "CASE_PRIMARY"
                )


            elif (
                supporting_used < 2
                and
                item[
                    "active_contradiction_count"
                ] > 0
            ):

                case_selection_status = (
                    "CASE_SUPPORTING"
                )

                supporting_used += 1


            else:

                case_selection_status = (
                    "CASE_CANDIDATE"
                )


            is_case_selected = (
                1
                if case_selection_status in (
                    "CASE_PRIMARY",
                    "CASE_SUPPORTING",
                )
                else 0
            )


            active_contradictions = sorted(
                item[
                    "active_contradictions"
                ]
            )


            supported_contradictions = (
                " | ".join(
                    active_contradictions
                )
                if active_contradictions
                else "Yok"
            )


            portfolio_reason = (

                f"{item['active_contradiction_count']}/"
                f"{item['total_contradiction_count']} "
                "contradiction tarafından aktif "
                "olarak desteklendi. "

                f"PRIMARY: "
                f"{item['primary_count']}, "

                f"SUPPORTING: "
                f"{item['supporting_count']}, "

                f"CANDIDATE: "
                f"{item['candidate_count']}. "

                f"Ortalama V2.2 relevance: "
                f"{item['average_relevance_score']:.4f}. "

                f"Maksimum V2.2 relevance: "
                f"{item['max_relevance_score']:.4f}."
            )


            portfolio_records.append((

                item[
                    "case_id"
                ],

                "D5",

                item[
                    "root_cause_id"
                ],

                item[
                    "principle_id"
                ],

                item[
                    "total_contradiction_count"
                ],

                item[
                    "principle_contradiction_count"
                ],

                item[
                    "active_contradiction_count"
                ],

                item[
                    "contradiction_coverage_score"
                ],

                item[
                    "primary_count"
                ],

                item[
                    "supporting_count"
                ],

                item[
                    "candidate_count"
                ],

                item[
                    "average_relevance_score"
                ],

                item[
                    "max_relevance_score"
                ],

                case_rank,

                case_selection_status,

                is_case_selected,

                supported_contradictions,

                portfolio_reason,
            ))


    cursor.executemany("""
        INSERT INTO eight_d_triz_case_portfolio (

            case_id,

            discipline_code,

            root_cause_id,

            principle_id,

            total_contradiction_count,

            principle_contradiction_count,

            active_contradiction_count,

            contradiction_coverage_score,

            primary_count,

            supporting_count,

            candidate_count,

            average_relevance_score,

            max_relevance_score,

            case_rank,

            case_selection_status,

            is_case_selected,

            supported_contradictions,

            portfolio_reason
        )

        VALUES (
            ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?
        )
    """, portfolio_records)


    validate_case_level_triz_portfolio()


    return (
        len(portfolio_records),
        len(portfolios_by_case),
    )


# --------------------------------------------------
# VALIDATE V2.3 CASE-LEVEL PORTFOLIO
# --------------------------------------------------

def validate_case_level_triz_portfolio():

    # Exactly one CASE_PRIMARY per case/root cause.

    cursor.execute("""
        SELECT

            case_id,

            root_cause_id,

            SUM(
                CASE
                    WHEN case_selection_status =
                        'CASE_PRIMARY'
                    THEN 1
                    ELSE 0
                END
            ) AS case_primary_total

        FROM eight_d_triz_case_portfolio

        GROUP BY
            case_id,
            root_cause_id

        HAVING case_primary_total != 1
    """)


    invalid_primary_groups = (
        cursor.fetchall()
    )


    if invalid_primary_groups:

        raise ValueError(
            "Her vaka/root cause için tam olarak "
            "bir CASE_PRIMARY olmalıdır. "
            f"Hatalı gruplar: "
            f"{invalid_primary_groups}"
        )


    # CASE_PRIMARY must be supported by at least one
    # contradiction-level PRIMARY selection.

    cursor.execute("""
        SELECT
            case_id,
            root_cause_id,
            principle_id,
            primary_count

        FROM eight_d_triz_case_portfolio

        WHERE
            case_selection_status = 'CASE_PRIMARY'
            AND primary_count < 1
    """)


    unsupported_case_primaries = cursor.fetchall()


    if unsupported_case_primaries:

        raise ValueError(
            "CASE_PRIMARY en az bir contradiction-level "
            "PRIMARY desteğine sahip olmalıdır. "
            f"Hatalı kayıtlar: {unsupported_case_primaries}"
        )


    # CASE_PRIMARY must also have the highest PRIMARY count
    # available in its case/root-cause portfolio.

    cursor.execute("""
        SELECT
            cp.case_id,
            cp.root_cause_id,
            cp.principle_id,
            cp.primary_count,
            MAX(other.primary_count) AS max_primary_count

        FROM eight_d_triz_case_portfolio cp

        JOIN eight_d_triz_case_portfolio other
            ON other.case_id = cp.case_id
            AND other.root_cause_id = cp.root_cause_id

        WHERE
            cp.case_selection_status = 'CASE_PRIMARY'

        GROUP BY
            cp.case_id,
            cp.root_cause_id,
            cp.principle_id,
            cp.primary_count

        HAVING
            cp.primary_count != MAX(other.primary_count)
    """)


    non_max_primary_case_rows = cursor.fetchall()


    if non_max_primary_case_rows:

        raise ValueError(
            "CASE_PRIMARY, vaka/root cause içindeki en yüksek "
            "primary_count değerine sahip olmalıdır. "
            f"Hatalı kayıtlar: {non_max_primary_case_rows}"
        )


    # Maximum two CASE_SUPPORTING per case/root cause.

    cursor.execute("""
        SELECT

            case_id,

            root_cause_id,

            SUM(
                CASE
                    WHEN case_selection_status =
                        'CASE_SUPPORTING'
                    THEN 1
                    ELSE 0
                END
            ) AS case_supporting_total

        FROM eight_d_triz_case_portfolio

        GROUP BY
            case_id,
            root_cause_id

        HAVING case_supporting_total > 2
    """)


    invalid_supporting_groups = (
        cursor.fetchall()
    )


    if invalid_supporting_groups:

        raise ValueError(
            "Bir vaka/root cause için en fazla "
            "iki CASE_SUPPORTING olabilir. "
            f"Hatalı gruplar: "
            f"{invalid_supporting_groups}"
        )


    # Status and binary selection flag must agree.

    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_triz_case_portfolio

        WHERE

            (
                case_selection_status IN (
                    'CASE_PRIMARY',
                    'CASE_SUPPORTING'
                )

                AND is_case_selected != 1
            )

            OR

            (
                case_selection_status =
                    'CASE_CANDIDATE'

                AND is_case_selected != 0
            )
    """)


    inconsistent_selection_count = (
        cursor.fetchone()[0]
    )


    if inconsistent_selection_count != 0:

        raise ValueError(
            "V2.3 case_selection_status ile "
            "is_case_selected tutarsız. "
            f"Kayıt sayısı: "
            f"{inconsistent_selection_count}"
        )


    # Coverage cannot exceed the number of contradictions.

    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_triz_case_portfolio

        WHERE
            active_contradiction_count >
                total_contradiction_count

            OR
            principle_contradiction_count >
                total_contradiction_count

            OR
            active_contradiction_count >
                principle_contradiction_count
    """)


    invalid_coverage_count = (
        cursor.fetchone()[0]
    )


    if invalid_coverage_count != 0:

        raise ValueError(
            "V2.3 contradiction coverage "
            "tutarsız kayıt içeriyor. "
            f"Kayıt sayısı: "
            f"{invalid_coverage_count}"
        )


    # case_rank must be unique within each case/root cause.

    cursor.execute("""
        SELECT

            case_id,

            root_cause_id,

            case_rank,

            COUNT(*)

        FROM eight_d_triz_case_portfolio

        GROUP BY
            case_id,
            root_cause_id,
            case_rank

        HAVING COUNT(*) > 1
    """)


    duplicate_ranks = cursor.fetchall()


    if duplicate_ranks:

        raise ValueError(
            "V2.3 case rank tekrarı bulundu. "
            f"Kayıtlar: {duplicate_ranks}"
        )


# --------------------------------------------------
# READ VERIFIED D4 PRIMARY ROOT CAUSES
# --------------------------------------------------

TRIZ_QUERY = """
SELECT

    edc.case_id,

    c.complaint_id,

    fm.failure_mode_name,

    rca.root_cause_id,

    rc.root_cause_name,

    rc.cause_type,

    rca.priority_score,

    d5.step_status

FROM eight_d_root_cause_analysis AS rca


JOIN eight_d_cases AS edc

    ON edc.case_id =
        rca.case_id


JOIN complaints AS c

    ON c.complaint_id =
        edc.complaint_id


JOIN failure_modes AS fm

    ON fm.failure_mode_id =
        c.failure_mode_id


JOIN root_causes AS rc

    ON rc.root_cause_id =
        rca.root_cause_id


JOIN eight_d_steps AS d4

    ON d4.case_id =
        rca.case_id

    AND d4.discipline_code = 'D4'


JOIN eight_d_steps AS d5

    ON d5.case_id =
        rca.case_id

    AND d5.discipline_code = 'D5'


WHERE

    d4.step_status = 'Tamamlandı'

    AND rca.verification_status =
        'Doğrulandı'

    AND rca.is_primary_root_cause = 1

    AND d5.step_status IN (
        'Devam Ediyor',
        'Tamamlandı'
    )


ORDER BY
    edc.case_id;
"""


# --------------------------------------------------
# MAIN PROCESS
# --------------------------------------------------

try:

    # --------------------------------------------------
    # SCHEMA + STATIC CONFIGURATION
    # --------------------------------------------------

    ensure_triz_schema()

    validate_triz_configuration()


    # --------------------------------------------------
    # LOAD STATIC TRIZ KNOWLEDGE INTO DB
    # --------------------------------------------------

    insert_triz_engineering_parameters()

    insert_triz_principles()


    principle_id_map = (
        get_principle_id_map()
    )


    # --------------------------------------------------
    # LOAD + VALIDATE CLASSICAL MATRIX
    # --------------------------------------------------

    matrix_data = (
        load_triz_contradiction_matrix_data()
    )


    validate_triz_matrix_data(
        matrix_data
    )


    insert_triz_contradiction_matrix(
        matrix_data,
        principle_id_map
    )


    validate_matrix_database()

    validate_matrix_lookup_engine()


    # --------------------------------------------------
    # READ D4 RESULTS
    # --------------------------------------------------

    cursor.execute(
        TRIZ_QUERY
    )


    triz_rows = (
        cursor.fetchall()
    )


    if not triz_rows:

        raise ValueError(
            "TRIZ V2.3 analizi için uygun "
            "D4/D5 vakası bulunamadı."
        )


    # --------------------------------------------------
    # DATABASE DATA CONTROL
    # --------------------------------------------------

    for row in triz_rows:

        failure_mode_name = row[2]
        root_cause_name = row[4]
        cause_type = row[5]


        if (
            failure_mode_name
            not in TRIZ_CONTEXT_BY_FAILURE_MODE
        ):

            raise ValueError(
                "Veritabanındaki failure mode "
                "TRIZ V2.3 knowledge base içinde "
                "tanımlı değil: "
                f"{failure_mode_name}"
            )


        if (
            not isinstance(cause_type, str)
            or
            not cause_type.strip()
        ):

            raise ValueError(
                "Primary root cause için cause_type "
                "eksik. "
                f"Root Cause: {root_cause_name}"
            )


    # --------------------------------------------------
    # BUILD V2.2 CAUSE-TYPE PROFILES
    # --------------------------------------------------

    cause_type_profiles = (
        build_cause_type_principle_profiles()
    )


    # --------------------------------------------------
    # CLEAR OLD RESULTS
    # --------------------------------------------------

    clear_existing_triz_analysis()


    triz_analysis_records = []


    # --------------------------------------------------
    # CASE LOOP
    # --------------------------------------------------

    for row in triz_rows:

        (
            case_id,
            complaint_id,
            failure_mode_name,
            root_cause_id,
            root_cause_name,
            cause_type,
            priority_score,
            d5_step_status
        ) = row


        context = (
            TRIZ_CONTEXT_BY_FAILURE_MODE[
                failure_mode_name
            ]
        )


        harmful_effect = (
            context[
                "harmful_effect"
            ]
        )


        contradictions = (
            context[
                "contradictions"
            ]
        )


        case_record_count = 0


        # --------------------------------------------------
        # CONTRADICTION LOOP
        # --------------------------------------------------

        for contradiction in contradictions:

            contradiction_code = (
                contradiction[
                    "contradiction_code"
                ]
            )


            parameter_mappings = (
                contradiction[
                    "parameter_mappings"
                ]
            )


            matrix_pool = (
                build_matrix_principle_pool(
                    parameter_mappings
                )
            )


            # Classical matrix may have no preferred
            # principle for all mappings of a given
            # contradiction. Keep the contradiction
            # analyzable through root-cause fallback.

            if not matrix_pool:

                matrix_pool = (
                    build_empty_matrix_fallback_pool(
                        root_cause_name,
                        len(parameter_mappings)
                    )
                )


            scored_candidates = []


            # --------------------------------------------------
            # SCORE PRINCIPLE POOL
            # --------------------------------------------------

            for matrix_candidate in (
                matrix_pool
            ):

                principle_number = (
                    matrix_candidate[
                        "principle_number"
                    ]
                )


                (
                    contradiction_fit,
                    contradiction_fit_note
                ) = calculate_contradiction_fit(
                    principle_number,
                    parameter_mappings
                )


                evaluation = (
                    get_root_cause_principle_evaluation(
                        root_cause_name,
                        cause_type,
                        principle_number,
                        cause_type_profiles
                    )
                )


                relevance_score = (
                    calculate_triz_relevance_score(

                        matrix_candidate[
                            "matrix_support_score"
                        ],

                        contradiction_fit,

                        evaluation[
                            "root_cause_fit"
                        ],

                        evaluation[
                            "solution_compatibility"
                        ],

                        evaluation[
                            "recurrence_prevention"
                        ]
                    )
                )


                scored_candidates.append({

                    **matrix_candidate,

                    **evaluation,

                    "contradiction_fit":
                        contradiction_fit,

                    "contradiction_fit_note":
                        contradiction_fit_note,

                    "relevance_score":
                        relevance_score,
                })


            portfolio = (
                build_principle_portfolio(
                    scored_candidates
                )
            )


            if not portfolio:

                raise ValueError(
                    "Contradiction için TRIZ "
                    "portfolio üretilemedi. "
                    f"Case: {case_id}, "
                    f"Failure Mode: "
                    f"{failure_mode_name}, "
                    f"Contradiction: "
                    f"{contradiction_code}"
                )


            # --------------------------------------------------
            # CREATE DATABASE RECORDS
            # --------------------------------------------------

            for candidate in portfolio:

                principle_number = (
                    candidate[
                        "principle_number"
                    ]
                )


                principle_id = (
                    principle_id_map[
                        principle_number
                    ]
                )


                source_mappings = (
                    " | ".join(
                        candidate[
                            "source_mappings"
                        ]
                    )
                )


                matrix_orders = (
                    ",".join(
                        str(order)
                        for order in (
                            candidate[
                                "matrix_orders"
                            ]
                        )
                    )
                    if candidate[
                        "matrix_orders"
                    ]
                    else "N/A"
                )


                if priority_score is None:

                    priority_text = (
                        "N/A"
                    )

                else:

                    priority_text = (
                        f"{priority_score:.2f}"
                    )


                evaluation_source = (
                    candidate[
                        "evaluation_source"
                    ]
                )


                notes = (

                    f"Şikayet ID: {complaint_id}. "

                    f"Failure Mode: "
                    f"{failure_mode_name}. "

                    f"Contradiction: "
                    f"{contradiction_code}. "

                    f"Doğrulanmış kök neden: "
                    f"{root_cause_name}. "

                    f"Cause Type: "
                    f"{cause_type}. "

                    f"D4 kök neden öncelik puanı: "
                    f"{priority_text}. "

                    f"Matrix hits: "
                    f"{candidate['matrix_hit_count']}/"
                    f"{candidate['mapping_count']}. "

                    f"Matrix support: "
                    f"{candidate['matrix_support_score']:.4f}. "

                    f"Contradiction Fit: "
                    f"{candidate['contradiction_fit']}/5. "

                    f"Contradiction Fit Basis: "
                    f"{candidate['contradiction_fit_note']} "

                    f"Matrix orders: "
                    f"{matrix_orders}. "

                    f"Root Cause Fit: "
                    f"{candidate['root_cause_fit']}/5. "

                    f"Solution Compatibility: "
                    f"{candidate['solution_compatibility']}/5. "

                    f"Recurrence Prevention: "
                    f"{candidate['recurrence_prevention']}/5. "

                    f"Evaluation source: "
                    f"{evaluation_source}. "

                    f"Portfolio rank: "
                    f"{candidate['principle_rank']}. "

                    f"Selection status: "
                    f"{candidate['selection_status']}. "

                    f"TRIZ relevance score: "
                    f"{candidate['relevance_score']:.4f}. "

                    f"D5 durumu: "
                    f"{d5_step_status}."
                )


                triz_analysis_records.append((

                    case_id,

                    "D5",

                    root_cause_id,

                    contradiction_code,

                    principle_id,

                    contradiction[
                        "contradiction_statement"
                    ],

                    contradiction[
                        "improvement_target"
                    ],

                    contradiction[
                        "improving_attribute"
                    ],

                    contradiction[
                        "worsening_attribute"
                    ],

                    harmful_effect,

                    cause_type,

                    candidate[
                        "matrix_hit_count"
                    ],

                    candidate[
                        "mapping_count"
                    ],

                    candidate[
                        "matrix_support_score"
                    ],

                    candidate[
                        "contradiction_fit"
                    ],

                    candidate[
                        "contradiction_fit_note"
                    ],

                    candidate[
                        "root_cause_fit"
                    ],

                    candidate[
                        "solution_compatibility"
                    ],

                    candidate[
                        "recurrence_prevention"
                    ],

                    candidate[
                        "evaluation_source"
                    ],

                    candidate[
                        "relevance_score"
                    ],

                    candidate[
                        "principle_rank"
                    ],

                    candidate[
                        "selection_status"
                    ],

                    candidate[
                        "is_selected"
                    ],

                    candidate[
                        "solution_concept"
                    ],

                    source_mappings,

                    notes,
                ))


                case_record_count += 1


        if case_record_count == 0:

            raise ValueError(
                "Vaka için hiçbir TRIZ V2.3 "
                "analiz kaydı üretilemedi. "
                f"Case: {case_id}"
            )


    # --------------------------------------------------
    # INSERT CONTRADICTION-LEVEL TRIZ ANALYSIS
    # --------------------------------------------------

    cursor.executemany("""
        INSERT INTO eight_d_triz_analysis (

            case_id,

            discipline_code,

            root_cause_id,

            contradiction_code,

            principle_id,

            contradiction_statement,

            improvement_target,

            improving_attribute,

            worsening_attribute,

            harmful_effect,

            cause_type,

            matrix_hit_count,

            mapping_count,

            matrix_support_score,

            contradiction_fit,

            contradiction_fit_note,

            root_cause_fit,

            solution_compatibility,

            recurrence_prevention,

            evaluation_source,

            relevance_score,

            principle_rank,

            selection_status,

            is_selected,

            solution_concept,

            source_mappings,

            notes
        )

        VALUES (
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?,
            ?, ?
        )
    """, triz_analysis_records)


    # --------------------------------------------------
    # POST-INSERT INTEGRITY CONTROLS
    # --------------------------------------------------

    # Exactly one PRIMARY per
    # case/root-cause/contradiction.

    cursor.execute("""
        SELECT

            case_id,

            root_cause_id,

            contradiction_code,

            SUM(
                CASE
                    WHEN selection_status = 'PRIMARY'
                    THEN 1
                    ELSE 0
                END
            ) AS primary_count

        FROM eight_d_triz_analysis

        GROUP BY

            case_id,

            root_cause_id,

            contradiction_code

        HAVING primary_count != 1
    """)


    invalid_primary_groups = (
        cursor.fetchall()
    )


    if invalid_primary_groups:

        raise ValueError(
            "Her contradiction için tam olarak "
            "bir PRIMARY prensip olmalıdır. "
            f"Hatalı gruplar: "
            f"{invalid_primary_groups}"
        )


    # Maximum two SUPPORTING per group.

    cursor.execute("""
        SELECT

            case_id,

            root_cause_id,

            contradiction_code,

            SUM(
                CASE
                    WHEN selection_status =
                        'SUPPORTING'
                    THEN 1
                    ELSE 0
                END
            ) AS supporting_count

        FROM eight_d_triz_analysis

        GROUP BY

            case_id,

            root_cause_id,

            contradiction_code

        HAVING supporting_count > 2
    """)


    invalid_supporting_groups = (
        cursor.fetchall()
    )


    if invalid_supporting_groups:

        raise ValueError(
            "Bir contradiction için en fazla "
            "iki SUPPORTING prensip olabilir. "
            f"Hatalı gruplar: "
            f"{invalid_supporting_groups}"
        )


    # is_selected and selection_status must agree.

    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_triz_analysis

        WHERE

            (
                selection_status IN (
                    'PRIMARY',
                    'SUPPORTING'
                )

                AND is_selected != 1
            )

            OR

            (
                selection_status = 'CANDIDATE'

                AND is_selected != 0
            )
    """)


    inconsistent_selection_count = (
        cursor.fetchone()[0]
    )


    if inconsistent_selection_count != 0:

        raise ValueError(
            "selection_status ile is_selected "
            "arasında tutarsız kayıt var. "
            f"Kayıt sayısı: "
            f"{inconsistent_selection_count}"
        )


    # --------------------------------------------------
    # BUILD V2.3 CASE-LEVEL PORTFOLIO
    # --------------------------------------------------

    (
        case_portfolio_record_count,
        case_portfolio_case_count,
    ) = build_case_level_triz_portfolio()


    # --------------------------------------------------
    # COMMIT
    # --------------------------------------------------

    conn.commit()


    # --------------------------------------------------
    # RESULT SUMMARY
    # --------------------------------------------------

    print(
        "TRIZ V2.3 analizi başarıyla oluşturuldu."
    )


    print(
        "TRIZ analizine giren vaka sayısı:",
        len(triz_rows)
    )


    print(
        "Toplam TRIZ portfolio kaydı:",
        len(triz_analysis_records)
    )


    print(
        "V2.3 case-level portfolio vaka sayısı:",
        case_portfolio_case_count
    )


    print(
        "V2.3 case-level portfolio kayıt sayısı:",
        case_portfolio_record_count
    )


    print(
        "Contradiction matrix hücreleri: "
        "1521 toplam / 1248 dolu / 273 boş"
    )


    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_triz_analysis

        WHERE selection_status = 'PRIMARY'
    """)


    primary_count = (
        cursor.fetchone()[0]
    )


    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_triz_analysis

        WHERE selection_status = 'SUPPORTING'
    """)


    supporting_count = (
        cursor.fetchone()[0]
    )


    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_triz_analysis

        WHERE selection_status = 'CANDIDATE'
    """)


    candidate_count = (
        cursor.fetchone()[0]
    )


    print(
        "PRIMARY yaklaşım sayısı:",
        primary_count
    )


    print(
        "SUPPORTING yaklaşım sayısı:",
        supporting_count
    )


    print(
        "CANDIDATE yaklaşım sayısı:",
        candidate_count
    )


    cursor.execute("""
        SELECT COUNT(*)

        FROM eight_d_triz_analysis

        WHERE is_selected = 1
    """)


    selected_count = (
        cursor.fetchone()[0]
    )


    print(
        "D5 için aktif TRIZ yaklaşımı "
        "(PRIMARY + SUPPORTING):",
        selected_count
    )


    cursor.execute("""
        SELECT COUNT(*)
        FROM triz_principles
    """)


    principle_count = (
        cursor.fetchone()[0]
    )


    cursor.execute("""
        SELECT COUNT(*)
        FROM triz_engineering_parameters
    """)


    parameter_count = (
        cursor.fetchone()[0]
    )


    print(
        "TRIZ prensip kütüphanesi:",
        principle_count
    )


    print(
        "TRIZ engineering parameter kütüphanesi:",
        parameter_count
    )


    cursor.execute("""
        SELECT

            MIN(relevance_score),

            MAX(relevance_score),

            AVG(relevance_score)

        FROM eight_d_triz_analysis
    """)


    (
        min_score,
        max_score,
        avg_score
    ) = cursor.fetchone()


    print(
        "Minimum relevance score:",
        min_score
    )


    print(
        "Maksimum relevance score:",
        max_score
    )


    print(
        "Ortalama relevance score:",
        round(avg_score, 4)
        if avg_score is not None
        else None
    )


    # --------------------------------------------------
    # PORTFOLIO DISTRIBUTION
    # --------------------------------------------------

    print(
        "\nPortfolio dağılımı:"
    )


    cursor.execute("""
        SELECT

            selection_status,

            COUNT(*)

        FROM eight_d_triz_analysis

        GROUP BY selection_status

        ORDER BY

            CASE selection_status
                WHEN 'PRIMARY' THEN 1
                WHEN 'SUPPORTING' THEN 2
                WHEN 'CANDIDATE' THEN 3
                ELSE 4
            END
    """)


    for (
        selection_status,
        record_count
    ) in cursor.fetchall():

        print(
            "-",
            selection_status,
            ":",
            record_count
        )


    # --------------------------------------------------
    # V2.3 CASE-LEVEL PORTFOLIO DISTRIBUTION
    # --------------------------------------------------

    print(
        "\nV2.3 case-level portfolio dağılımı:"
    )


    cursor.execute("""
        SELECT

            case_selection_status,

            COUNT(*)

        FROM eight_d_triz_case_portfolio

        GROUP BY case_selection_status

        ORDER BY

            CASE case_selection_status
                WHEN 'CASE_PRIMARY' THEN 1
                WHEN 'CASE_SUPPORTING' THEN 2
                WHEN 'CASE_CANDIDATE' THEN 3
                ELSE 4
            END
    """)


    for (
        case_selection_status,
        record_count,
    ) in cursor.fetchall():

        print(
            "-",
            case_selection_status,
            ":",
            record_count
        )


    print(
        "\nV2.3 CASE_PRIMARY prensipleri:"
    )


    cursor.execute("""
        SELECT

            tp.principle_number,

            tp.principle_name,

            COUNT(*) AS case_count

        FROM eight_d_triz_case_portfolio AS cp

        JOIN triz_principles AS tp

            ON tp.principle_id =
                cp.principle_id

        WHERE
            cp.case_selection_status =
                'CASE_PRIMARY'

        GROUP BY
            tp.principle_number,
            tp.principle_name

        ORDER BY
            case_count DESC,
            tp.principle_number
    """)


    for (
        principle_number,
        principle_name,
        case_count,
    ) in cursor.fetchall():

        print(
            f"- {principle_number} "
            f"{principle_name}: "
            f"{case_count}"
        )


    cursor.execute("""
        SELECT
            AVG(contradiction_coverage_score)

        FROM eight_d_triz_case_portfolio

        WHERE
            case_selection_status =
                'CASE_PRIMARY'
    """)


    average_primary_coverage = (
        cursor.fetchone()[0]
    )


    print(
        "Ortalama CASE_PRIMARY contradiction coverage:",
        round(average_primary_coverage, 4)
        if average_primary_coverage is not None
        else None
    )


    # --------------------------------------------------
    # ACTIVE PRINCIPLE DISTRIBUTION
    # --------------------------------------------------

    print(
        "\nAktif TRIZ prensipleri "
        "(PRIMARY + SUPPORTING):"
    )


    cursor.execute("""
        SELECT

            tp.principle_number,

            tp.principle_name,

            COUNT(*) AS usage_count

        FROM eight_d_triz_analysis AS eta

        JOIN triz_principles AS tp

            ON tp.principle_id =
                eta.principle_id

        WHERE
            eta.is_selected = 1

        GROUP BY

            tp.principle_number,

            tp.principle_name

        ORDER BY

            usage_count DESC,

            tp.principle_number
    """)


    for (
        principle_number,
        principle_name,
        usage_count
    ) in cursor.fetchall():

        print(
            f"- {principle_number} "
            f"{principle_name}: "
            f"{usage_count}"
        )


    # --------------------------------------------------
    # V2.2 EVALUATION SOURCE DISTRIBUTION
    # --------------------------------------------------

    print(
        "\nV2.2 evaluation source dağılımı:"
    )


    cursor.execute("""
        SELECT
            evaluation_source,
            COUNT(*)
        FROM eight_d_triz_analysis
        GROUP BY evaluation_source
        ORDER BY
            CASE evaluation_source
                WHEN 'ROOT_CAUSE_SPECIFIC' THEN 1
                WHEN 'CAUSE_TYPE_PROFILE' THEN 2
                WHEN 'NEUTRAL_FALLBACK' THEN 3
                ELSE 4
            END
    """)


    for (
        evaluation_source,
        evaluation_count
    ) in cursor.fetchall():

        print(
            "-",
            evaluation_source,
            ":",
            evaluation_count
        )


    # --------------------------------------------------
    # CONTRADICTION FIT DISTRIBUTION
    # --------------------------------------------------

    print(
        "\nContradiction fit dağılımı:"
    )


    cursor.execute("""
        SELECT
            contradiction_fit,
            COUNT(*)
        FROM eight_d_triz_analysis
        GROUP BY contradiction_fit
        ORDER BY contradiction_fit DESC
    """)


    for (
        contradiction_fit,
        fit_count
    ) in cursor.fetchall():

        print(
            f"- {contradiction_fit}/5: {fit_count}"
        )


except Exception as error:

    conn.rollback()


    print(
        "TRIZ V2.3 analizi oluşturulamadı."
    )


    print(
        "Hata:",
        error
    )


finally:

    conn.close()
