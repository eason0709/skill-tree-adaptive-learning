from src.core.coding_question import render_coding_prompt, validate_coding_templates


def test_render_coding_prompt_contains_sections():
    template = {
        "template_id": "t1",
        "skill_id": "data_preprocessing",
        "title": "測試題",
        "scenario": "資料有缺值。",
        "task": "寫函式處理缺值。",
        "inputs": ["DataFrame"],
        "requirements": ["不可刪除全部缺值"],
        "rubric": ["處理邊界", "有測試"],
    }
    text = render_coding_prompt(template)
    assert "## 情境" in text
    assert "## 評分重點" in text


def test_validate_coding_templates_detects_missing_field():
    issues = validate_coding_templates([{"template_id": "bad"}])
    assert any(issue["issue"] == "missing_field" for issue in issues)
