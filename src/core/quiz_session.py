from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Sequence


@dataclass
class QuizState:
    question_ids: List[str]
    current_index: int = 0
    results: List[Dict] = field(default_factory=list)

    @property
    def is_finished(self) -> bool:
        return self.current_index >= len(self.question_ids)

    @property
    def current_question_id(self) -> str | None:
        if self.is_finished:
            return None
        return self.question_ids[self.current_index]

    def add_result(self, question_id: str, selected_answer: str, is_correct: bool) -> None:
        self.results.append(
            {
                "question_id": question_id,
                "selected_answer": selected_answer,
                "is_correct": bool(is_correct),
            }
        )
        self.current_index += 1

    def score(self) -> Dict:
        total = len(self.results)
        correct = sum(1 for r in self.results if r["is_correct"])
        return {
            "total": total,
            "correct": correct,
            "accuracy": correct / total if total else 0.0,
        }


def build_quiz_question_ids(
    questions: Sequence[Dict],
    num_questions: int = 10,
    min_difficulty: int = 1,
    practical_only: bool = False,
    seed: int | str | None = None,
) -> List[str]:
    """Choose question ids for a unit test."""
    candidates = [q for q in questions if int(q.get("difficulty", 1)) >= int(min_difficulty)]
    if practical_only:
        keywords = ["實務", "專案", "資料", "程式", "部署", "錯誤", "pipeline", "production", "validation"]
        practical = [q for q in candidates if any(k in q.get("question", "") for k in keywords)]
        if practical:
            candidates = practical
    if not candidates:
        candidates = list(questions)
    rng = random.Random(seed)
    shuffled = list(candidates)
    rng.shuffle(shuffled)
    return [q["question_id"] for q in shuffled[: max(1, int(num_questions))]]
