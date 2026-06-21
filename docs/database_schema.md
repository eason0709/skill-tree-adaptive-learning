# 資料庫 Schema

本專案使用 SQLite 作為本機 demo 資料庫。正式部署時可改為 PostgreSQL。

| Table | 用途 |
|---|---|
| `users` | 儲存本機 demo 使用者 |
| `skills` | 儲存技能節點、子領域、前置技能與層級 |
| `questions` | 儲存正式題庫 |
| `user_skills` | 儲存每個使用者對每個技能的掌握度與複習時間 |
| `answers` | 儲存答題紀錄、是否答對與時間戳記 |

## 核心資料流

```text
skills_ml.json + question_bank_expanded.json
↓
python -m src.core.seed
↓
learning_app.db
↓
Streamlit pages
```

## 注意

`learning_app.db` 是本機執行產物，不應提交到 GitHub。需要重建時執行：

```bash
python scripts/reset_db.py
python -m src.core.seed
```
