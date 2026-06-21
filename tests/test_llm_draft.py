from src.core.llm_draft import build_question_generation_prompt, parse_llm_question_json


def test_build_question_generation_prompt_has_json_requirement():
    prompt = build_question_generation_prompt("資料前處理", "處理缺值與異常值", difficulty=5, question_count=3)
    assert "只輸出 JSON array" in prompt
    assert "資料前處理" in prompt


def test_parse_llm_question_json_parses_list():
    text = '[{"question_id":"q1","choices":["A","B"],"answer":"A"}]'
    parsed = parse_llm_question_json(text)
    assert parsed[0]["question_id"] == "q1"
