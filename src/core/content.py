from typing import Dict


def generate_lesson(skill: Dict) -> str:
    """Deterministic lesson generator for MVP.

    之後可替換為 LLM API，但第一版先固定輸出，確保可重現與可測試。
    """
    name = skill["name"]
    description = skill["description"]
    prereqs = skill.get("prerequisites", [])
    prereq_text = "、".join(prereqs) if prereqs else "無"

    return f"""
## {name}

### 這個技能要解決什麼問題
{description}

### 前置技能
{prereq_text}

### 學習重點
- 先理解這個概念在整個 Machine Learning 流程中的位置。
- 再理解它的輸入、輸出與常見錯誤。
- 最後透過測驗確認是否真的能回憶與應用。

### 自我檢查
如果你只能看懂定義，但無法回答測驗或解釋錯誤原因，代表目前還不算掌握。
""".strip()
