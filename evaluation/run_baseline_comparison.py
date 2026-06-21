"""Baseline comparison for review scheduling strategies.

This script simulates learners and compares three strategies:
- random_review: randomly pick any skill
- fixed_order: always follow the predefined skill order
- mastery_driven: choose the lowest-mastery unlocked skill

The simulation is intentionally simple. It is not evidence that the system improves real learning.
It only verifies that the recommendation logic can be evaluated with reproducible metrics.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
SKILLS_PATH = ROOT / "data" / "skills_ml.json"


def load_skills():
    with open(SKILLS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def update_score(score: float, correct: bool) -> float:
    return max(0.0, min(100.0, score + (10.0 if correct else -7.0)))


def simulate(strategy: str, steps: int = 80, seed: int = 42) -> dict:
    random.seed(seed)
    skills = load_skills()
    scores = {s["skill_id"]: 0.0 for s in skills}

    for step in range(steps):
        if strategy == "random_review":
            selected = random.choice(skills)
        elif strategy == "fixed_order":
            selected = skills[step % len(skills)]
        elif strategy == "mastery_driven":
            selected = sorted(skills, key=lambda s: (scores[s["skill_id"]], s["level"]))[0]
        else:
            raise ValueError(f"Unknown strategy: {strategy}")

        skill_id = selected["skill_id"]
        current = scores[skill_id]
        # Higher mastery gives higher probability of answering correctly.
        correct_prob = 0.35 + 0.55 * (current / 100)
        correct = random.random() < correct_prob
        scores[skill_id] = update_score(current, correct)

    return {
        "strategy": strategy,
        "average_mastery": mean(scores.values()),
        "mastered_count": sum(1 for v in scores.values() if v >= 85),
        "min_mastery": min(scores.values()),
        "max_mastery": max(scores.values()),
    }


def main():
    strategies = ["random_review", "fixed_order", "mastery_driven"]
    results = [simulate(strategy) for strategy in strategies]
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
