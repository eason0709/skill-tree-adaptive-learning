# Question Factory

Question Factory 是本專案的題庫擴張管線，目標是降低人工寫題成本，同時避免低品質與重複題目進入正式題庫。

## 流程

```text
skill_specs
↓
question_type_templates
↓
source_materials
↓
generator
↓
validator
↓
deduplicator
↓
coverage report
↓
importer
↓
official question bank
```

## 主要資料夾

| 路徑 | 用途 |
|---|---|
| `question_factory/skill_specs/` | 定義子領域、技能、學習目標與常見錯誤 |
| `question_factory/question_type_templates/` | 定義題型約束 |
| `question_factory/source_materials/` | 題目生成依據 |
| `question_factory/generated_drafts/` | 生成草稿，不建議提交 |
| `question_factory/rejected_questions/` | 被拒絕題目，不建議提交 |
| `question_factory/reports/` | 題目工廠產生的暫存報告 |

## v1.0 狀態

v1.0 使用本機 template-based generator，不需要 API key。LLM 可以在後續版本作為候選題生成器，但不應直接寫入正式題庫。
