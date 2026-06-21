from __future__ import annotations

import json
from typing import Dict, List


def build_question_generation_prompt(
    skill_name: str,
    skill_description: str,
    difficulty: int = 4,
    question_count: int = 5,
    practical: bool = True,
) -> str:
    """Build a prompt for drafting high-quality questions with an LLM.

    This module intentionally does not call any external API. It generates a prompt
    and a strict JSON schema so the user can paste it into any LLM and inspect the
    result before importing it.
    """
    practical_instruction = "題目必須偏實務情境，例如資料清洗、debug、validation、deployment 或 coding pipeline。" if practical else "題目可以是概念題或應用題。"
    schema = {
        "question_id": "string, unique id",
        "skill_id": "string, existing skill_id",
        "question_type": "mcq",
        "difficulty": "integer 1-5",
        "question": "string",
        "choices": ["option A", "option B", "option C", "option D"],
        "answer": "one exact item from choices",
        "explanation": "why answer is correct and why common wrong answers fail",
    }
    return f"""你是嚴格的機器學習課程出題助理。請針對下列技能產生 {question_count} 題選擇題草稿。\n\n技能：{skill_name}\n技能說明：{skill_description}\n目標難度：{difficulty}/5\n出題要求：{practical_instruction}\n\n品質要求：\n- 每題 4 個選項。\n- 正確答案不要固定在同一個位置。\n- 避免只考名詞定義。\n- 優先考實務判斷、錯誤排查、資料處理與模型評估。\n- explanation 必須說明為什麼正確，以及其他常見錯法的問題。\n- 只輸出 JSON array，不要輸出 markdown。\n\nJSON schema 範例：\n{json.dumps(schema, ensure_ascii=False, indent=2)}\n""".strip()


def parse_llm_question_json(text: str) -> List[Dict]:
    """Parse pasted LLM output as a JSON list of question dicts."""
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("LLM output must be a JSON array.")
    return data
