# Skill Tree Adaptive Learning

Current Version: `v1.0`  
Status: GitHub Release Candidate

Skill Tree Adaptive Learning 是一個以技能樹為核心的自適應學習系統。它結合掌握度追蹤、間隔複習、錯題回顧、實務型 ML 題庫，以及可擴張的 Question Factory，用來建立比單純背題更接近工程實務的學習流程。

---

## 專案要解決的問題

許多學習工具偏向「收藏內容」或「單向教材」，但實際學習常見問題是：

| 問題 | 本專案的處理方式 |
|---|---|
| 不知道該學什麼 | 用 skill tree 與 prerequisite 判斷可學技能 |
| 不知道自己是否真的會 | 用測驗紀錄與 mastery score 追蹤掌握度 |
| 容易忘記 | 用 review queue 與錯題回顧安排複習 |
| 題目太單調 | 支援多題型，例如 code bug、data case、evaluation trap |
| 題庫難維護 | 用 Question Factory 產生、驗證、去重、匯入候選題 |
| 題庫品質不透明 | v1.0 新增題庫審查工具與抽樣報告 |

---

## 主要功能

| 功能 | 說明 |
|---|---|
| Today | 顯示今日任務、到期複習、建議技能與整體狀態 |
| Learn | 依子領域與技能開始練習回合，答對後自動進下一題 |
| Review | 回顧錯題、查看正解與解釋 |
| Progress | 檢查子領域掌握度、弱點技能、答題統計 |
| Question Factory | 生成候選題、驗證格式、去重、覆蓋率分析與匯入 |
| Audit Tool | 產生題庫審查報告與抽樣題目 CSV |

---

## 題庫範圍

v1.0 內建 v0.9 題庫。

| 項目 | 數量 |
|---|---:|
| 子領域 | 6 |
| 技能節點 | 38 |
| 正式題庫 | 343 題 |
| 題型 | 9 種 |

### 子領域

- Python 基礎與資料結構
- Pandas 資料處理
- 統計與機率基礎
- 資料前處理與特徵工程
- 模型訓練與評估
- ML 上線與維護

### 題型

README 使用介面上的中文名稱說明題型；括號內是程式內部使用的 `question_type`。

| 介面名稱 | 內部代碼 | 主要測量能力 | 題目形式 |
|---|---|---|---|
| 概念理解題 | `concept_check` | 是否理解基本定義與用途 | 問一個核心概念，例如 validation set 的用途 |
| 程式碼功能題 | `code_function` | 是否看得懂常見 Python、Pandas 或 ML 程式碼 | 給一段 code，問它在做什麼 |
| 程式碼除錯題 | `code_bug` | 是否能找出表面可執行但邏輯錯誤的程式 | 給一段有問題的 code，問錯在哪裡 |
| 資料情境題 | `data_case` | 是否能判斷資料處理情境中的風險 | 描述缺失值、新類別、資料分布改變等情境 |
| 評估陷阱題 | `evaluation_trap` | 是否理解模型評估何時不可信 | 給 validation 分數、accuracy、資料切分等情境，問問題在哪 |
| 流程選擇題 | `pipeline_choice` | 是否能安排正確的資料處理與建模順序 | 從多個 pipeline 中選出較合理流程 |
| 錯誤訊息題 | `error_message` | 是否能根據錯誤訊息判斷可能原因 | 給 `KeyError`、`SettingWithCopyWarning` 等錯誤或 warning |
| 方法比較題 | `compare_methods` | 是否能比較不同方法的適用情境 | 例如 mean vs median、decision tree vs random forest |
| 失敗分析題 | `failure_analysis` | 是否能分析模型或資料流程失敗原因 | 給上線失效、資料漂移、指標異常等案例 |

題型設計目標不是讓使用者背答案，而是逐步從「知道概念」進到「看懂程式」、「辨識錯誤」、「判斷實務流程」。

---

## 系統架構

```text
app.py
↓
pages/
├── 1_today.py
├── 2_learn.py
├── 3_review.py
├── 4_progress.py
└── 5_question_factory.py
↓
src/core/
├── learning_flow.py
├── mastery.py
├── scheduler.py
├── analytics.py
├── question_bank_tools.py
└── question_factory/
↓
SQLite database
↓
data/*.json
```

Question Factory 架構：

```text
question_factory/skill_specs
↓
question_factory/question_type_templates
↓
question_factory/source_materials
↓
src/core/question_factory/generator.py
↓
validator.py + deduplicator.py + coverage.py
↓
validated question candidates
↓
importer.py
↓
data/question_bank_expanded.json
```

---

## 專案結構

```text
skill-tree-adaptive-learning/
├── app.py
├── README.md
├── requirements.txt
├── .gitignore
├── LICENSE
├── assets/
├── data/
├── pages/
├── src/
├── question_factory/
├── scripts/
├── reports/
├── evaluation/
├── docs/
└── tests/
```

---

## 安裝與執行

### 建立虛擬環境

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\activate
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### 安裝套件

```bash
pip install -r requirements.txt
```

### 初始化資料庫

```bash
python -m src.core.seed
```

### 啟動 App

```bash
streamlit run app.py
```

---

## 共用 venv 的建議方式

如果你會測多個版本，不建議每個版本都建立 `.venv`。可以使用外層共用環境：

```powershell
cd C:\Users\user\learning_app_workspace
python -m venv .venv_shared
.venv_shared\Scripts\activate
cd .\skill_tree_adaptive_learning_v1_0
pip install -r requirements.txt
python -m src.core.seed
streamlit run app.py
```

---

## 重設資料庫

如果測試過程把資料庫弄亂，可以刪除本機 DB 後重新 seed。

```bash
python scripts/reset_db.py
python -m src.core.seed
```

`learning_app.db` 是執行產物，不應提交到 GitHub。

---

## 執行測試

```bash
pytest
```

或執行完整檢查：

```bash
python scripts/run_tests.py
```

---

## 題庫審查工具

v1.0 新增：

```bash
python scripts/audit_question_bank.py
```

會輸出：

| 檔案 | 用途 |
|---|---|
| `reports/question_audit_report.md` | 題庫審查摘要 |
| `reports/question_audit_summary.csv` | 題庫指標摘要 |
| `reports/question_validation_errors.csv` | 格式錯誤清單 |
| `reports/question_duplicate_risks.csv` | 高相似重複風險 |
| `reports/question_sample_review.csv` | 每個子領域與題型抽樣 1 題，供人工檢查內容品質 |

建議發布或擴充題庫前先跑 audit script。這比只看題目總數可靠，因為它能檢查格式錯誤、正解位置、題型分布、難度分布與重複風險。

---

## 如何確認題目內容

建議使用三層檢查：

### 自動檢查

```bash
python scripts/audit_question_bank.py
```

檢查項目包含：

- 必填欄位
- `answer` 是否存在於 `choices`
- `difficulty` 是否介於 1 到 5
- 題型是否合法
- 程式碼題是否含 `code`
- 題目是否高相似
- 正解位置分布是否集中

### 抽樣人工檢查

打開：

```text
reports/question_sample_review.csv
```

這份檔案會從每個 `domain_name × question_type` 組合抽 1 題。你不需要逐題看完整題庫，可以先檢查抽樣題是否合理。

### App 實際測試

建議每個子領域各做一個 Learn session，觀察：

- 題目是否太像
- 難度是否合理
- 答錯回饋是否有教學價值
- code 題是否像實務情境
- 是否一直抽到同一類題型

---

## 文件

| 文件 | 說明 |
|---|---|
| `docs/architecture.md` | 系統架構 |
| `docs/database_schema.md` | 資料庫 schema |
| `docs/question_factory.md` | Question Factory 流程 |
| `docs/evaluation.md` | 測試與題庫審查方式 |
| `docs/roadmap.md` | 後續版本方向 |
| `docs/release_checklist.md` | GitHub 發布前檢查表 |

---

## 介面截圖

如果圖片檔案放在 `assets/` 並使用下列檔名，GitHub 會直接在 README 顯示截圖，不需要進資料夾另外打開。

### Today：今日任務

![Today 頁面](assets/screenshot_today.png)

### Learn：練習回合

![Learn 頁面](assets/screenshot_learn.png)

### Progress：學習進度

![Progress 頁面](assets/screenshot_progress.png)

### Question Factory：題目工廠

![Question Factory 頁面](assets/screenshot_question_factory.png)

若 GitHub 沒有顯示圖片，通常是檔名或路徑不一致。請確認圖片放在：

```text
assets/screenshot_today.png
assets/screenshot_learn.png
assets/screenshot_progress.png
assets/screenshot_question_factory.png
```

路徑大小寫也要一致。GitHub 上的 Linux 環境會區分大小寫，例如 `Screenshot_Today.png` 不等於 `screenshot_today.png`。

---

## 版本演進

### v0.1 MVP

建立最小可行版本：技能樹、SQLite、題庫 seed、答題紀錄、掌握度更新與 Streamlit 單頁介面。

### v0.2 技能樹與複習

新增技能樹頁面、今日複習頁、學習統計頁、技能解鎖邏輯與初步學習分析。

### v0.3 高難度實務題

修正正解集中在第一選項的問題，新增選項隨機化、高難度實務題、題庫品質檢查與 Hard Practice 頁面。

### v0.4 錯題本與單元測驗

新增錯題本、單元測驗、coding 題模板、retention 分析、LLM 出題草稿頁，以及答錯後顯示正解與解釋。

### v0.5 UI 流程整合

將多個分散頁面整合成 Today、Learn、Review、Progress 四個主要入口，並把 coding 題模板改成程式碼理解題。

### v0.6a UI 與題目品質改善

加入卡片式 UI、progress bar、badge、題庫去重檢查、實務題排序與更多資料處理情境題。

### v0.6b 架構分層

新增 frontend、backend、database、ai_service 的分層目錄，保留 Streamlit 作為主要 demo 入口，同時提供 FastAPI 雛形。

### v0.7a Learn page 互動修正

修正答題流程，改成練習回合；答對後 3 秒自動跳下一題，顯示目前題號、完成數與答對數。

### v0.7a fix

修正 Streamlit session state 在 mastery 更新後重設 Learn progress 的問題。

### v0.8 Question Factory

建立 Question Factory：技能規格、題型模板、來源材料、候選題生成、格式驗證、重複檢查、覆蓋率分析與匯入流程。

### v0.8.1 Question Factory Diversity Fix

修正 template generator 只換 `question_id` 但內容重複的問題，加入 batch-level duplicate rejection 與來源材料變體化。

### v0.9 Multi-domain Question Bank Expansion

擴充為 6 個子領域、38 個技能節點、343 題正式題庫，並讓 Learn、Progress 與 Question Factory 支援 domain 層級。

### v1.0 GitHub Release Candidate

整理專案作為 GitHub 發布候選版。新增 LICENSE、修正 README、補 docs、補 reset/test scripts、加入題庫審查工具與題庫抽樣報告。

---

## 限制

- 目前是本機單人 demo，沒有登入系統。
- SQLite 適合本機測試，不適合多人正式服務。
- Question Factory v1.0 使用 template-based generator，尚未接 LLM API。
- 題目品質仍需要抽樣審查，不能只依賴自動檢查。
- 截圖需要使用者本機執行後自行補上。

---

## 後續方向

- v1.1：加入 LLM 候選題生成器，但仍需經過驗證與去重管線。
- v1.2：加入更完整的 retention analysis 與題目難度校準。
- v2.0：改為 FastAPI + PostgreSQL + 多使用者架構，支援雲端部署。

---

## License

MIT License
