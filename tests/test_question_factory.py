from src.core.question_factory.coverage import build_coverage_report
from src.core.question_factory.deduplicator import find_duplicate_risks, split_unique_candidates
from src.core.question_factory.generator import generate_drafts
from src.core.question_factory.importer import import_validated_questions
from src.core.question_factory.schema import normalize_question_for_db
from src.core.question_factory.validator import validate_question, validate_questions


def sample_skill_spec():
    return {
        "skill_id": "data_preprocessing",
        "allowed_question_types": ["code_bug", "data_case", "error_message"],
    }


def sample_template():
    return {"question_type": "code_bug", "default_difficulty": 4}


def sample_source():
    return [{
        "source_id": "s1",
        "bug_pattern": "fit_transform_on_validation",
        "tags": ["preprocessing", "validation"],
    }]


def test_generator_creates_valid_drafts():
    drafts = generate_drafts(sample_skill_spec(), sample_template(), sample_source(), difficulty=4, count=2)
    assert len(drafts) == 2
    assert drafts[0]["skill_id"] == "data_preprocessing"
    assert drafts[0]["question_type"] == "code_bug"
    assert drafts[0]["answer"] in drafts[0]["choices"]
    rows = validate_questions(drafts)
    assert all(row["status"] == "pass" for row in rows)


def test_validator_rejects_missing_answer():
    question = generate_drafts(sample_skill_spec(), sample_template(), sample_source(), difficulty=4, count=1)[0]
    question["answer"] = "not in choices"
    issues = validate_question(question)
    assert any(issue["field"] == "answer" and issue["level"] == "error" for issue in issues)


def test_deduplicator_flags_similar_questions():
    drafts = generate_drafts(sample_skill_spec(), sample_template(), sample_source(), difficulty=4, count=1)
    other = dict(drafts[0])
    other["question_id"] = "different_id"
    risks = find_duplicate_risks(drafts, [other], threshold=0.7)
    assert risks


def test_coverage_report_counts_types_and_hard_questions():
    drafts = generate_drafts(sample_skill_spec(), sample_template(), sample_source(), difficulty=4, count=3)
    report = build_coverage_report(drafts)
    assert report["total_questions"] == 3
    assert report["skill_coverage"][0]["hard_questions"] >= 2
    assert sum(report["question_type_counts"].values()) == 3


def test_generator_does_not_clone_same_text_when_count_exceeds_sources():
    drafts = generate_drafts(sample_skill_spec(), sample_template(), sample_source(), difficulty=4, count=4)
    texts = {q["question"] + q.get("code", "") + q.get("context", "") for q in drafts}
    assert len(texts) == len(drafts)


def test_split_unique_candidates_rejects_later_duplicate():
    drafts = generate_drafts(sample_skill_spec(), sample_template(), sample_source(), difficulty=4, count=1)
    clone = dict(drafts[0])
    clone["question_id"] = "clone_id"
    result = split_unique_candidates(drafts + [clone], [], threshold=0.88)
    assert len(result["accepted"]) == 1
    assert len(result["rejected"]) == 1
    assert result["rejected"][0]["rejection_reason"]


def test_normalize_question_for_db_keeps_core_fields():
    question = generate_drafts(sample_skill_spec(), sample_template(), sample_source(), difficulty=4, count=1)[0]
    normalized = normalize_question_for_db(question)
    assert normalized["question_id"] == question["question_id"]
    assert "程式碼" in normalized["question"]
    assert "修正版程式碼" in normalized["explanation"]


def test_import_validated_questions(tmp_path):
    question = generate_drafts(sample_skill_spec(), sample_template(), sample_source(), difficulty=4, count=1)[0]
    bank = tmp_path / "bank.json"
    bank.write_text("[]", encoding="utf-8")
    result = import_validated_questions([question], bank)
    assert result["imported_count"] == 1
    assert result["rejected_count"] == 0
