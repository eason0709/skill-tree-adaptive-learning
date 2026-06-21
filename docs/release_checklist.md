# Release Checklist

v1.0 發布 GitHub 前請確認：

- README 完整
- `requirements.txt` 可用
- `.gitignore` 排除 `.venv`、`.db`、cache
- `LICENSE` 存在
- 沒有提交 `learning_app.db`
- 沒有提交 `.venv`
- 沒有提交 `__pycache__`
- `pytest` 全通過
- `python -m compileall .` 無語法錯誤
- `python -m src.core.seed` 能從空資料庫建立 demo
- `streamlit run app.py` 能啟動
- `python scripts/audit_question_bank.py` 能產生報告
- `reports/question_sample_review.csv` 已抽樣檢查

建議 GitHub 發布前自行補上 `assets/` 截圖。
