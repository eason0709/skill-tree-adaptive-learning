# 題庫審查報告
本報告由 `scripts/audit_question_bank.py` 自動產生，用於確認題庫分布、格式錯誤、重複風險與人工抽樣審查範圍。
## 摘要
- 題目總數：343
- 技能節點：38
- 子領域數：6
- 題型數：9
- 格式錯誤：0
- 高相似重複風險：0

## 子領域分布
| 項目 | 數量 |
|---|---:|
| ML 上線與維護 | 54 |
| Pandas 資料處理 | 54 |
| Python 基礎與資料結構 | 46 |
| 模型訓練與評估 | 81 |
| 統計與機率基礎 | 54 |
| 資料前處理與特徵工程 | 54 |

## 題型分布
| 項目 | 數量 |
|---|---:|
| code_bug | 38 |
| code_function | 38 |
| compare_methods | 38 |
| concept_check | 39 |
| data_case | 38 |
| error_message | 38 |
| evaluation_trap | 38 |
| failure_analysis | 38 |
| pipeline_choice | 38 |

## 難度分布
| 項目 | 數量 |
|---|---:|
| 1 | 39 |
| 3 | 76 |
| 4 | 114 |
| 5 | 114 |

## 正解位置分布
| 項目 | 數量 |
|---|---:|
| A | 78 |
| B | 69 |
| C | 106 |
| D | 90 |

## 技能題數分布
| 項目 | 數量 |
|---|---:|
| categorical_encoding | 9 |
| conditional_probability | 9 |
| confidence_interval | 9 |
| cross_validation | 9 |
| data_drift | 9 |
| data_leakage | 9 |
| data_preprocessing | 9 |
| decision_tree | 9 |
| descriptive_statistics | 9 |
| feature_engineering | 9 |
| feature_scaling | 9 |
| hypothesis_testing | 9 |
| linear_regression | 9 |
| logistic_regression | 9 |
| metrics_classification | 9 |
| metrics_regression | 9 |
| model_deployment | 9 |
| model_monitoring | 9 |
| overfitting_underfitting | 9 |
| pandas_apply_vectorization | 9 |
| pandas_datetime | 9 |
| pandas_groupby | 9 |
| pandas_merge | 9 |
| pandas_missing_values | 9 |
| pandas_selection | 9 |
| probability_basics | 9 |
| python_basics | 10 |
| python_error_handling | 9 |
| python_function | 9 |
| python_list_dict | 9 |
| python_loop_condition | 9 |
| random_forest | 9 |
| reproducibility | 9 |
| retraining_strategy | 9 |
| sampling_bias | 9 |
| schema_validation | 9 |
| train_valid_test_split | 9 |
| xgboost | 9 |

## 審查檔案
- `reports/question_audit_summary.csv`：摘要指標
- `reports/question_validation_errors.csv`：格式錯誤清單
- `reports/question_duplicate_risks.csv`：高相似題清單
- `reports/question_sample_review.csv`：每個子領域與題型抽樣 1 題，供人工檢查內容品質

## 人工抽樣審查建議
建議先檢查 `question_sample_review.csv`。它會從每個 `domain_name × question_type` 組合抽 1 題，因此不用逐題檢查完整題庫。
