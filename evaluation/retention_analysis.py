from __future__ import annotations

import pandas as pd

from src.core.retention import get_repeat_question_retention, summarize_retention
from src.core.runtime import USER_ID, get_connection


def main() -> None:
    conn = get_connection()
    rows = get_repeat_question_retention(conn, USER_ID)
    summary = summarize_retention(rows)
    print("Retention summary")
    print(summary)
    if rows:
        df = pd.DataFrame(rows)
        output_path = "evaluation/retention_report.csv"
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
        print(f"Saved: {output_path}")
    else:
        print("No repeated question attempts yet.")


if __name__ == "__main__":
    main()
