from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional


@dataclass(frozen=True)
class Skill:
    skill_id: str
    name: str
    description: str
    prerequisites: List[str]
    level: int


@dataclass(frozen=True)
class Question:
    question_id: str
    skill_id: str
    question_type: str
    difficulty: int
    question: str
    choices: List[str]
    answer: str
    explanation: str


@dataclass
class UserSkillState:
    user_id: str
    skill_id: str
    mastery_score: float = 0.0
    attempts: int = 0
    correct_attempts: int = 0
    last_review: Optional[datetime] = None
    next_review: Optional[datetime] = None
    review_interval_days: int = 1
