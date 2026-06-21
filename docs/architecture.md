# 系統架構

## 第一版架構

```text
Streamlit UI
    |
    v
Core Logic
    |-- mastery.py        掌握度更新
    |-- scheduler.py      複習排程
    |-- recommender.py    下一個技能推薦
    |-- content.py        教材產生
    |-- progress.py       答題紀錄更新
    v
SQLite Database
```

## 設計原則

- 第一版先不依賴 LLM API，降低不可重現性。
- 教材與題目使用固定資料，方便測試。
- 掌握度與複習排程先用 rule-based 方法，未來再替換成更複雜模型。
