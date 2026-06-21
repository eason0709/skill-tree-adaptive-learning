from __future__ import annotations

from typing import Dict, List


def render_coding_prompt(template: Dict) -> str:
    """Render a coding-practice template into a readable prompt."""
    parts = [
        f"# {template['title']}",
        "",
        "## 情境",
        template["scenario"],
        "",
        "## 任務",
        template["task"],
        "",
        "## 輸入條件",
        "\n".join(f"- {item}" for item in template.get("inputs", [])),
        "",
        "## 要求",
        "\n".join(f"- {item}" for item in template.get("requirements", [])),
        "",
        "## 評分重點",
        "\n".join(f"- {item}" for item in template.get("rubric", [])),
    ]
    return "\n".join(parts).strip()


def validate_coding_templates(templates: List[Dict]) -> List[Dict]:
    issues: List[Dict] = []
    required = ["template_id", "skill_id", "title", "scenario", "task", "inputs", "requirements", "rubric"]
    seen = set()
    for template in templates:
        tid = template.get("template_id", "<missing>")
        if tid in seen:
            issues.append({"template_id": tid, "issue": "duplicate_id", "message": "template_id 重複。"})
        seen.add(tid)
        for key in required:
            if key not in template:
                issues.append({"template_id": tid, "issue": "missing_field", "message": f"缺少欄位：{key}"})
        if isinstance(template.get("rubric"), list) and len(template.get("rubric", [])) < 2:
            issues.append({"template_id": tid, "issue": "weak_rubric", "message": "rubric 太少，難以評估實作品質。"})
    return issues
