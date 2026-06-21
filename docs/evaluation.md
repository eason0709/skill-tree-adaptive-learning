# 評估方式

本專案目前使用三種評估層級。

## 功能測試

```bash
pytest
python -m compileall .
```

## 題庫審查

```bash
python scripts/audit_question_bank.py
```

會產生：

| 檔案 | 用途 |
|---|---|
| `reports/question_audit_report.md` | 題庫摘要報告 |
| `reports/question_audit_summary.csv` | 指標摘要 |
| `reports/question_validation_errors.csv` | 格式錯誤 |
| `reports/question_duplicate_risks.csv` | 高相似重複風險 |
| `reports/question_sample_review.csv` | 抽樣題目，用於人工內容審查 |

## 學習效果評估

目前提供 retention analysis 與 baseline comparison 的初步工具。v1.1 後可加入真實使用者紀錄與 A/B test。
