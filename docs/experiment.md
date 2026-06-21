# 評估設計

## 目標

確認系統是否能以可量化方式追蹤學習狀態，而不是只做介面展示。

## 第一版指標

| 指標 | 說明 |
|---|---|
| average_mastery | 所有技能的平均掌握度 |
| mastered_count | 掌握度大於等於 85 的技能數 |
| min_mastery | 最弱技能掌握度 |
| answer_accuracy | 測驗答題正確率 |

## Baseline

| 方法 | 說明 |
|---|---|
| random_review | 隨機選擇技能練習 |
| fixed_order | 固定順序練習 |
| mastery_driven | 優先練習低掌握度技能 |

## 注意

目前 evaluation 是模擬資料，不代表真實學習效果。若要證明教育成效，需要使用者測試，例如前測、後測與延遲測驗。
