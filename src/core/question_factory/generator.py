from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, Iterable, List, Sequence

from .difficulty import estimate_difficulty
from .deduplicator import normalize_text


def load_json(path: Path | str):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def build_generation_prompt(skill_spec: Dict, question_template: Dict, source_material: Dict, difficulty: int) -> str:
    """Build a constrained prompt for an external LLM.

    The app does not call an LLM by default. This prompt can be copied into an
    LLM or later wired to an API. Generated output should be checked by the
    validator before import.
    """
    return f"""
你是題庫生成器。請只輸出單一 JSON object，不要輸出 markdown。

技能規格：
{json.dumps(skill_spec, ensure_ascii=False, indent=2)}

題型模板：
{json.dumps(question_template, ensure_ascii=False, indent=2)}

來源材料：
{json.dumps(source_material, ensure_ascii=False, indent=2)}

要求：
- difficulty = {difficulty}
- choices 必須剛好 4 個
- answer 必須完全等於 choices 其中一項
- explanation 必須說明錯誤原因或判斷理由
- 干擾選項要合理，不能明顯荒謬
- 若有 code 或 fixed_code，必須是有效 Python 語法
- 請避免只改 question_id 但題幹、程式碼、答案完全相同
""".strip()


def _stable_id(*parts: str) -> str:
    raw = "::".join(parts)
    digest = hashlib.md5(raw.encode("utf-8")).hexdigest()[:8]
    return digest


def _make_choices(answer: str, distractors: List[str], seed: str = "") -> List[str]:
    unique = []
    for item in [answer] + distractors:
        if item not in unique:
            unique.append(item)
    while len(unique) < 4:
        unique.append(f"不正確選項 {len(unique)}")
    choices = unique[:4]
    # Deterministic rotation so answer is not always first and remains stable.
    offset = int(hashlib.md5((answer + seed).encode("utf-8")).hexdigest(), 16) % 4
    return choices[offset:] + choices[:offset]


def _qid(skill_id: str, qtype: str, pattern: str, variant_id: str) -> str:
    return f"gen_{skill_id}_{qtype}_{pattern}_{variant_id}_{_stable_id(skill_id, qtype, pattern, variant_id)}"


def _tags(skill_spec: Dict, qtype: str, source: Dict) -> List[str]:
    skill_id = skill_spec["skill_id"]
    return sorted(set(source.get("tags", []) + [skill_id, qtype, source.get("bug_pattern", "general")]))


def _base(skill_spec: Dict, qtype: str, source: Dict, difficulty: int, variant_id: str) -> Dict:
    skill_id = skill_spec["skill_id"]
    pattern = source.get("bug_pattern", "general")
    return {
        "question_id": _qid(skill_id, qtype, pattern, variant_id),
        "skill_id": skill_id,
        "question_type": qtype,
        "difficulty": difficulty,
        "tags": _tags(skill_spec, qtype, source),
    }


def _fit_transform_variants(skill_spec: Dict, qtype: str, source: Dict, difficulty: int) -> List[Dict]:
    answer = "validation data 不應重新 fit scaler，應該使用 training data fit 好的 scaler.transform"
    common = [
        "StandardScaler 不能用在 validation data",
        "X_train 不應該使用 fit_transform",
        "這段程式沒有問題，validation 本來就要重新 fit",
    ]
    variants: List[Dict] = []

    q = _base(skill_spec, "code_bug", source, max(4, difficulty), "scaler_valid")
    q.update({
        "context": "你已經切分好 X_train 與 X_valid，準備對數值欄位做標準化。",
        "code": "scaler = StandardScaler()\nX_train_scaled = scaler.fit_transform(X_train)\nX_valid_scaled = scaler.fit_transform(X_valid)",
        "question": "這段程式最大的問題是什麼？",
        "choices": _make_choices(answer, common, q["question_id"]),
        "answer": answer,
        "explanation": "scaler 只能在 training data fit。validation/test data 應使用同一個已 fit 的 scaler 進行 transform，否則前處理規則不一致，評估結果不可信。",
        "fixed_code": "scaler = StandardScaler()\nX_train_scaled = scaler.fit_transform(X_train)\nX_valid_scaled = scaler.transform(X_valid)",
    })
    variants.append(q)

    answer2 = "Pipeline 應只在 training data fit，再對 validation data predict 或 transform"
    q = _base(skill_spec, "pipeline_choice", source, max(5, difficulty), "pipeline_order")
    q.update({
        "context": "你要建立一個可重現的 scikit-learn pipeline，並用 validation set 評估模型。",
        "question": "以下哪個流程最能避免 validation 前處理洩漏或不一致？",
        "choices": _make_choices(answer2, [
            "先在全部資料 fit scaler，再切分 train/valid",
            "train 與 validation 各自 fit 一個 scaler，保持兩邊獨立",
            "先預測 validation，再決定 scaler 的平均值與標準差",
        ], q["question_id"]),
        "answer": answer2,
        "explanation": "前處理器與模型都應只從 training data 學參數。validation 只能用訓練好的流程轉換與預測，否則評估會失真。",
    })
    variants.append(q)

    answer3 = "這段 code 的主要功能是用 training set 的統計量標準化 train 與 validation"
    q = _base(skill_spec, "code_function", source, max(3, difficulty - 1), "correct_function")
    q.update({
        "context": "你看到一段較合理的 validation 前處理程式。",
        "code": "scaler = StandardScaler()\nX_train_scaled = scaler.fit_transform(X_train)\nX_valid_scaled = scaler.transform(X_valid)",
        "question": "這段程式主要在做什麼？",
        "choices": _make_choices(answer3, [
            "讓 validation data 重新估計自己的平均值與標準差",
            "把 validation data 合併回 training data",
            "刪除所有數值欄位避免 scale 問題",
        ], q["question_id"]),
        "answer": answer3,
        "explanation": "fit_transform 用在 training data，transform 用在 validation data，代表 validation 使用 training 的 scaling 規則。",
    })
    variants.append(q)

    answer4 = "validation 分數可能不可信，因為前處理規則沒有固定在 training data 上"
    q = _base(skill_spec, "evaluation_trap", source, max(4, difficulty), "score_trap")
    q.update({
        "context": "模型在 validation 上表現不穩，同一份資料換一次切分就差很多。檢查後發現每個 split 都對 validation 重新 fit scaler。",
        "question": "這最可能造成什麼評估問題？",
        "choices": _make_choices(answer4, [
            "validation 會因此變成 training data 的完全複製",
            "scaler 會自動修正所有資料洩漏問題",
            "只要模型是 tree model 就一定會報錯",
        ], q["question_id"]),
        "answer": answer4,
        "explanation": "每個 validation fold 都用自己的統計量轉換，代表評估流程與實際推論流程不一致。合理做法是只在 train fold fit。",
    })
    variants.append(q)
    return variants


def _pre_split_variants(skill_spec: Dict, qtype: str, source: Dict, difficulty: int) -> List[Dict]:
    variants: List[Dict] = []
    answer = "在切分資料前 fit 前處理器，可能讓 validation 資訊進入 preprocessing 統計量"
    q = _base(skill_spec, "data_case", source, max(4, difficulty), "imputer_full_data")
    q.update({
        "context": "你在建立表格資料模型時，先對整份資料補缺失值與標準化，再切成 train/valid。validation 分數明顯偏高。",
        "question": "這個流程最主要的風險是什麼？",
        "choices": _make_choices(answer, ["只要 validation 分數高，就代表模型一定可上線", "缺失值補值一定不能用在機器學習", "標準化會讓所有模型失效"], q["question_id"]),
        "answer": answer,
        "explanation": "imputer、scaler 等前處理若在全資料 fit，會使用到 validation 的分布資訊。正確流程通常是先 split，再只在 training data fit 前處理器。",
    })
    variants.append(q)

    answer2 = "應先切分 train/valid，再只用 train fit imputer 與 scaler"
    q = _base(skill_spec, "pipeline_choice", source, max(5, difficulty), "safe_order")
    q.update({
        "context": "資料包含缺失值與數值欄位，需要補值、標準化、訓練模型並評估。",
        "question": "下列哪個流程最合理？",
        "choices": _make_choices(answer2, ["先補值與標準化全資料，再切分 train/valid", "先用 validation fit preprocessing，再套用到 train", "先訓練模型，再回頭決定缺失值補值方式"], q["question_id"]),
        "answer": answer2,
        "explanation": "能從資料學參數的前處理步驟都應只在 training data fit，validation 只負責檢查泛化能力。",
    })
    variants.append(q)

    answer3 = "全資料 median 已經使用 validation 分布，應改成 train fit 後 transform valid"
    q = _base(skill_spec, "code_bug", source, max(4, difficulty), "median_before_split")
    q.update({
        "context": "你準備處理 age 缺失值後評估模型。",
        "code": "df['age'] = df['age'].fillna(df['age'].median())\nX_train, X_valid, y_train, y_valid = train_test_split(X, y)",
        "question": "這段流程的主要問題是什麼？",
        "choices": _make_choices(answer3, ["fillna 不能處理數值欄位", "train_test_split 不能放在第二行", "median 一定會造成模型 overfit"], q["question_id"]),
        "answer": answer3,
        "explanation": "在切分前用全資料計算 median，會讓 validation 的分布影響補值統計量。應先切分，並用 training data 的 median 補 validation。",
        "fixed_code": "X_train, X_valid, y_train, y_valid = train_test_split(X, y)\nmedian_age = X_train['age'].median()\nX_train['age'] = X_train['age'].fillna(median_age)\nX_valid['age'] = X_valid['age'].fillna(median_age)",
    })
    variants.append(q)

    answer4 = "validation 表現可能被高估，因為評估資料已影響特徵轉換"
    q = _base(skill_spec, "evaluation_trap", source, max(5, difficulty), "high_score")
    q.update({
        "context": "某模型 validation accuracy 從 0.78 提升到 0.91。檢查後發現 preprocessing 在資料切分前已對全資料 fit。",
        "question": "這個提升最需要先懷疑什麼？",
        "choices": _make_choices(answer4, ["accuracy 提升必定代表模型架構更好", "validation set 太大一定會讓分數偏低", "只要沒有使用 target 就不可能有任何洩漏"], q["question_id"]),
        "answer": answer4,
        "explanation": "即使沒有直接使用 label，只要 preprocessing 從 validation 特徵分布學到參數，就會讓評估不再完全獨立。",
    })
    variants.append(q)
    return variants


def _unknown_category_variants(skill_spec: Dict, qtype: str, source: Dict, difficulty: int) -> List[Dict]:
    variants: List[Dict] = []
    answer = "推論資料出現訓練時沒看過的類別，encoder 若未處理 unknown category 可能報錯"
    q = _base(skill_spec, "error_message", source, max(4, difficulty), "seoul_error")
    q.update({
        "context": "訓練資料 city 欄位只有 Taipei、Tokyo、Osaka，但上線資料第一次出現 Seoul。",
        "error_message": "ValueError: Found unknown categories ['Seoul'] in column 0 during transform",
        "question": "這個問題最合理的解釋是什麼？",
        "choices": _make_choices(answer, ["OneHotEncoder 只能處理數值欄位，不能處理任何文字欄位", "模型已經 overfit，所以不能讀取 Seoul", "train_test_split 會自動刪除 Seoul"], q["question_id"]),
        "answer": answer,
        "explanation": "categorical encoder 在 fit 階段只看過 training 類別。若 transform 時遇到新類別且未設定 handle_unknown='ignore' 或相應策略，就可能報錯。",
    })
    variants.append(q)

    answer2 = "設定 handle_unknown='ignore'，並確保 encoder 只在 training data fit"
    q = _base(skill_spec, "pipeline_choice", source, max(4, difficulty), "safe_encoder")
    q.update({
        "context": "產品上線後，類別欄位可能出現訓練時沒看過的新值。",
        "question": "下列哪個處理方向較合理？",
        "choices": _make_choices(answer2, ["部署前刪除所有包含類別欄位的資料", "讓模型在每次推論時重新 fit encoder", "遇到新類別時直接把該筆資料的 label 改掉"], q["question_id"]),
        "answer": answer2,
        "explanation": "推論階段不能重新 fit encoder。比較穩定的方式是在訓練階段設定未知類別處理策略，並保持 train-serving preprocessing 一致。",
    })
    variants.append(q)

    answer3 = "這段程式建立能忽略未知類別的 one-hot encoder"
    q = _base(skill_spec, "code_function", source, max(3, difficulty - 1), "encoder_function")
    q.update({
        "context": "你看到以下類別欄位前處理設定。",
        "code": "encoder = OneHotEncoder(handle_unknown='ignore')\nencoder.fit(X_train[['city']])\nX_valid_city = encoder.transform(X_valid[['city']])",
        "question": "這段程式的主要目的為何？",
        "choices": _make_choices(answer3, ["讓 validation 重新學習所有 city 類別", "把 city 欄位轉成連續數值大小順序", "刪除 validation 中所有新城市"], q["question_id"]),
        "answer": answer3,
        "explanation": "handle_unknown='ignore' 讓 transform 遇到新類別時不直接報錯，適合部署或 validation 可能出現 unseen category 的情境。",
    })
    variants.append(q)

    answer4 = "需要在 validation 或模擬上線資料中測試未知類別處理是否穩定"
    q = _base(skill_spec, "data_case", source, max(4, difficulty), "production_category")
    q.update({
        "context": "你的模型處理店家類別欄位。訓練資料只有 restaurant、cafe，但上線後出現 bakery。",
        "question": "在正式部署前，最應該補哪個檢查？",
        "choices": _make_choices(answer4, ["只檢查 training accuracy 是否大於 95%", "把所有新類別都手動改成 restaurant", "刪除模型中的所有 preprocessing 步驟"], q["question_id"]),
        "answer": answer4,
        "explanation": "類別欄位在實務上常有新值。部署前應用 holdout 或測試案例確認 encoder 與 pipeline 可處理 unknown category。",
    })
    variants.append(q)
    return variants


def _setting_copy_variants(skill_spec: Dict, qtype: str, source: Dict, difficulty: int) -> List[Dict]:
    variants: List[Dict] = []
    answer = "這可能是 chained assignment，修改結果不一定會寫回原本 DataFrame"
    q = _base(skill_spec, "error_message", source, max(3, difficulty), "warning_meaning")
    q.update({
        "context": "你在清理 pandas DataFrame 時，先篩選子資料表再直接改欄位。",
        "error_message": "SettingWithCopyWarning: A value is trying to be set on a copy of a slice from a DataFrame",
        "question": "這個 warning 最可能代表什麼？",
        "choices": _make_choices(answer, ["pandas 不允許任何欄位賦值", "這表示模型 accuracy 太低", "這只是排版警告，不會影響資料處理"], q["question_id"]),
        "answer": answer,
        "explanation": "篩選後的 DataFrame 可能是 view 或 copy，直接賦值可能不會改到預期資料。較安全的做法是使用 .loc 或明確 copy。",
    })
    variants.append(q)

    answer2 = "df[df['age'] > 18]['income'] = 0 是 chained assignment，應改用 .loc"
    q = _base(skill_spec, "code_bug", source, max(4, difficulty), "chained_assignment")
    q.update({
        "context": "你想把成年使用者中 income 缺失的值先設成 0。",
        "code": "df[df['age'] > 18]['income'] = 0",
        "question": "這段 pandas 程式最主要的風險是什麼？",
        "choices": _make_choices(answer2, ["age 欄位不能用大於比較", "income 不能被指定為 0", "pandas 不能同時篩選和賦值"], q["question_id"]),
        "answer": answer2,
        "explanation": "這是常見 chained assignment，可能改到暫時 copy 而不是原始 df。應使用 df.loc[mask, 'income'] = 0。",
        "fixed_code": "df.loc[df['age'] > 18, 'income'] = 0",
    })
    variants.append(q)

    answer3 = "用 .loc 明確指定列與欄，降低 view/copy 模糊性"
    q = _base(skill_spec, "code_function", source, max(3, difficulty - 1), "loc_function")
    q.update({
        "context": "你看到以下修正版 pandas 程式。",
        "code": "mask = df['age'] > 18\ndf.loc[mask, 'income'] = 0",
        "question": "這段程式的主要功能與好處是什麼？",
        "choices": _make_choices(answer3, ["把 DataFrame 轉成 NumPy array", "隨機抽樣 age 大於 18 的資料", "在賦值前刪除所有 income 欄位"], q["question_id"]),
        "answer": answer3,
        "explanation": ".loc 用明確的 row mask 與 column name 指定賦值位置，通常比 chained assignment 更可預期。",
    })
    variants.append(q)

    answer4 = "需要確認清理結果是否真的寫回原始 DataFrame，而不是只改到暫時切片"
    q = _base(skill_spec, "data_case", source, max(4, difficulty), "silent_failure")
    q.update({
        "context": "你執行資料清理後沒有報錯，但後續檢查發現缺失值數量沒有下降。過程中曾看到 SettingWithCopyWarning。",
        "question": "最合理的調查方向是什麼？",
        "choices": _make_choices(answer4, ["模型訓練次數太少造成缺失值變多", "accuracy 指標會自動還原缺失值", "所有 pandas warning 都可以直接忽略"], q["question_id"]),
        "answer": answer4,
        "explanation": "SettingWithCopyWarning 可能代表賦值沒有作用在原始資料上。應檢查賦值方式並改用 .loc 或明確 copy。",
    })
    variants.append(q)
    return variants


def _merge_variants(skill_spec: Dict, qtype: str, source: Dict, difficulty: int) -> List[Dict]:
    variants: List[Dict] = []
    answer = "join key 不唯一時 merge 可能造成列數倍增，改變訓練資料分布"
    q = _base(skill_spec, "code_bug", source, max(4, difficulty), "row_multiply")
    q.update({
        "context": "你把交易資料與使用者特徵表依 user_id 合併後，發現資料列數突然大幅增加。",
        "code": "train = transactions.merge(user_features, on='user_id', how='left')",
        "question": "最需要優先檢查什麼？",
        "choices": _make_choices(answer, ["merge 一定會刪除重複列，所以列數增加不可能發生", "how='left' 不能用在訓練資料", "user_id 必須先轉成浮點數才能 merge"], q["question_id"]),
        "answer": answer,
        "explanation": "如果右表 user_features 的 user_id 不是唯一，left join 會形成一對多合併，使資料列倍增，進而扭曲訓練分布。",
        "fixed_code": "assert user_features['user_id'].is_unique\ntrain = transactions.merge(user_features, on='user_id', how='left')",
    })
    variants.append(q)

    answer2 = "這段程式用 assert 先檢查 user_id 是否唯一，再進行合併"
    q = _base(skill_spec, "code_function", source, max(3, difficulty - 1), "unique_check")
    q.update({
        "context": "你看到某個資料合併流程前多了一行檢查。",
        "code": "assert user_features['user_id'].is_unique\ntrain = transactions.merge(user_features, on='user_id', how='left')",
        "question": "這段檢查主要在避免什麼？",
        "choices": _make_choices(answer2, ["避免 user_id 被轉成字串", "讓 merge 自動改成 inner join", "讓模型自動處理所有缺失值"], q["question_id"]),
        "answer": answer2,
        "explanation": "如果 user_features 中 user_id 不唯一，left join 可能讓交易資料列倍增。assert 可在合併前及早中止。",
    })
    variants.append(q)

    answer3 = "應檢查合併前後列數、key 唯一性與重複比例"
    q = _base(skill_spec, "data_case", source, max(4, difficulty), "row_count_check")
    q.update({
        "context": "合併 user profile 後，訓練資料列數從 100 萬變成 180 萬，模型 validation 分數異常變高。",
        "question": "最合理的第一步檢查是什麼？",
        "choices": _make_choices(answer3, ["立即把模型改成深度學習", "刪除 validation set 避免分數波動", "把所有 user_id 改成同一個值"], q["question_id"]),
        "answer": answer3,
        "explanation": "資料合併造成列數變化通常代表 key 關係與預期不同。必須檢查 key 是否唯一、一對多關係是否合理，以及是否扭曲樣本分布。",
    })
    variants.append(q)

    answer4 = "先確認特徵表粒度與主表粒度是否一致，再決定聚合或去重策略"
    q = _base(skill_spec, "pipeline_choice", source, max(5, difficulty), "grain_alignment")
    q.update({
        "context": "transactions 是交易粒度資料，user_features 其實是 user_id + month 粒度資料，但你只用 user_id 合併。",
        "question": "較合理的處理方向是什麼？",
        "choices": _make_choices(answer4, ["不管粒度，直接 left join 最完整", "把所有 month 欄位刪除就能保證正確", "只要列數增加就代表模型資料變多、效果一定更好"], q["question_id"]),
        "answer": answer4,
        "explanation": "合併前要確認資料 grain。如果右表是 user-month 粒度，僅用 user_id 合併會一對多倍增，應先聚合或用完整 key。",
    })
    variants.append(q)
    return variants


def _schema_variants(skill_spec: Dict, qtype: str, source: Dict, difficulty: int) -> List[Dict]:
    variants: List[Dict] = []
    answer = "上線資料缺少訓練 pipeline 期待的欄位或欄位型態不同"
    q = _base(skill_spec, "error_message", source, max(4, difficulty), "missing_age")
    q.update({
        "context": "模型在線上推論時失敗，但訓練 notebook 中表現正常。",
        "error_message": "KeyError: \"['age'] not in index\"",
        "question": "最可能的原因是什麼？",
        "choices": _make_choices(answer, ["模型權重一定損壞", "accuracy 指標不能用在分類問題", "Python 版本不同一定會造成 KeyError"], q["question_id"]),
        "answer": answer,
        "explanation": "KeyError 指出 pipeline 嘗試讀取不存在的欄位。部署前應建立 schema validation，檢查欄位存在、型態、順序與缺失狀態。",
    })
    variants.append(q)

    answer2 = "應在推論前加入 schema validation，檢查欄位名稱、型態與順序"
    q = _base(skill_spec, "pipeline_choice", source, max(5, difficulty), "schema_validation")
    q.update({
        "context": "訓練資料欄位是 age、income、city。上線 API 可能收到 Age、income_usd、city_name。",
        "question": "部署前較合理的防呆設計是什麼？",
        "choices": _make_choices(answer2, ["讓模型自動猜測欄位名稱", "把 API 收到的所有欄位都直接丟進模型", "只在 notebook 裡印出 accuracy 即可"], q["question_id"]),
        "answer": answer2,
        "explanation": "train-serving schema 不一致會造成錯誤或錯誤預測。應在模型前加入明確 schema validation 與欄位 mapping。",
    })
    variants.append(q)

    answer3 = "這段程式檢查推論資料是否包含模型需要的欄位"
    q = _base(skill_spec, "code_function", source, max(3, difficulty - 1), "required_columns")
    q.update({
        "context": "你看到部署 pipeline 前的一段檢查。",
        "code": "required = {'age', 'income', 'city'}\nmissing = required - set(input_df.columns)\nif missing:\n    raise ValueError(f'Missing columns: {missing}')",
        "question": "這段程式主要在做什麼？",
        "choices": _make_choices(answer3, ["自動訓練新的模型", "把缺失欄位補成隨機數", "計算模型的 validation accuracy"], q["question_id"]),
        "answer": answer3,
        "explanation": "這是部署前常見的 schema 檢查，可避免資料欄位缺失時讓後續 pipeline 出現難追蹤的錯誤。",
    })
    variants.append(q)

    answer4 = "訓練與上線資料 schema 不一致會造成 train-serving skew 或直接推論失敗"
    q = _base(skill_spec, "data_case", source, max(4, difficulty), "serving_skew")
    q.update({
        "context": "模型離線測試正常，但上線後 city 欄位從字串變成數字代碼，且 age 欄位名稱改成 user_age。",
        "question": "這最像哪一類問題？",
        "choices": _make_choices(answer4, ["模型一定 underfit", "validation set 太小所以不能計算分數", "資料越多欄位名稱越不重要"], q["question_id"]),
        "answer": answer4,
        "explanation": "上線輸入格式與訓練格式不同時，模型可能讀不到欄位或使用錯誤特徵。這屬於部署資料契約與 train-serving skew 問題。",
    })
    variants.append(q)
    return variants


def _general_variants(skill_spec: Dict, qtype: str, source: Dict, difficulty: int) -> List[Dict]:
    answer = "需要先確認資料切分、前處理 fit 範圍與評估資料是否獨立"
    q = _base(skill_spec, qtype, source, difficulty, "general_check")
    q.update({
        "context": source.get("summary", "給定一個機器學習流程。"),
        "question": "面對這個流程時，最重要的檢查點是什麼？",
        "choices": _make_choices(answer, ["只要模型能訓練完成就不需要檢查", "優先增加模型層數", "先刪除所有類別欄位"], q["question_id"]),
        "answer": answer,
        "explanation": "多數實務問題不是模型語法錯，而是資料切分、前處理與評估流程不可信。",
        "tags": _tags(skill_spec, qtype, source),
    })
    return [q]


_PATTERN_BUILDERS = {
    "fit_transform_on_validation": _fit_transform_variants,
    "preprocessing_before_split": _pre_split_variants,
    "unknown_category": _unknown_category_variants,
    "setting_with_copy": _setting_copy_variants,
    "merge_row_multiplication": _merge_variants,
    "schema_mismatch": _schema_variants,
}


def _filter_compatible_sources(skill_spec: Dict, qtype: str, sources: Sequence[Dict]) -> List[Dict]:
    skill_id = skill_spec["skill_id"]
    compatible = []
    for source in sources:
        source_skills = set(source.get("skills", []))
        source_types = set(source.get("question_types", []))
        skill_ok = not source_skills or skill_id in source_skills
        type_ok = not source_types or qtype in source_types
        if skill_ok and type_ok:
            compatible.append(source)
    # Prefer sources that explicitly support the selected question type, but keep
    # same-skill sources as fallback so large batches can still be diverse.
    skill_compatible = [s for s in sources if not s.get("skills") or skill_id in set(s.get("skills", []))]
    if compatible:
        seen = {s.get("source_id") for s in compatible}
        return compatible + [s for s in skill_compatible if s.get("source_id") not in seen]
    return skill_compatible or list(sources)


def _source_variants(skill_spec: Dict, qtype: str, source: Dict, difficulty: int) -> List[Dict]:
    pattern = source.get("bug_pattern", "general")
    builder = _PATTERN_BUILDERS.get(pattern, _general_variants)
    variants = builder(skill_spec, qtype, source, difficulty)
    # Prefer selected qtype when available, but keep valid alternatives to support diversity.
    selected_first = [q for q in variants if q.get("question_type") == qtype]
    others = [q for q in variants if q.get("question_type") != qtype]
    return selected_first + others


def _signature(question: Dict) -> str:
    parts = [
        question.get("skill_id", ""),
        question.get("question_type", ""),
        question.get("context", ""),
        question.get("error_message", ""),
        question.get("code", ""),
        question.get("question", ""),
        question.get("answer", ""),
    ]
    return normalize_text(" ".join(str(p) for p in parts))


def generate_drafts(skill_spec: Dict, question_template: Dict, source_materials: Iterable[Dict], difficulty: int = 4, count: int = 5) -> List[Dict]:
    """Generate draft questions from specs/templates/source materials.

    v0.8.1 changes:
    - A batch no longer repeats the same source template with only a new id.
    - Each source material exposes several variants, such as code bug, function
      reading, data case, and pipeline choice.
    - Duplicate signatures are skipped during generation.
    - generation_meta records source_id and variant_id so the UI can explain
      why a question was accepted or rejected.
    """
    qtype = question_template.get("question_type", "data_case")
    allowed = set(skill_spec.get("allowed_question_types", []))
    if allowed and qtype not in allowed:
        qtype = sorted(allowed)[0]

    sources = list(source_materials)
    if not sources:
        sources = [{"source_id": "generic", "summary": "No source material provided.", "bug_pattern": "general", "tags": []}]
    sources = _filter_compatible_sources(skill_spec, qtype, sources)

    # Build a round-robin pool: source0 variant0, source1 variant0, ..., source0 variant1, ...
    per_source = [_source_variants(skill_spec, qtype, s, difficulty) for s in sources]
    max_variants = max((len(vs) for vs in per_source), default=0)
    ordered: List[Dict] = []
    for variant_index in range(max_variants):
        for source, variants in zip(sources, per_source):
            if variant_index < len(variants):
                q = dict(variants[variant_index])
                variant_id = q.get("question_id", "").split("_")[-2] if "question_id" in q else str(variant_index)
                q["difficulty"] = estimate_difficulty(q)
                q["generation_meta"] = {
                    "mode": "template_generator",
                    "source_id": source.get("source_id"),
                    "bug_pattern": source.get("bug_pattern"),
                    "template": qtype,
                    "variant_id": variant_id,
                }
                ordered.append(q)

    drafts: List[Dict] = []
    seen_signatures = set()
    for q in ordered:
        sig = _signature(q)
        if sig in seen_signatures:
            continue
        seen_signatures.add(sig)
        drafts.append(q)
        if len(drafts) >= max(1, count):
            break
    return drafts
