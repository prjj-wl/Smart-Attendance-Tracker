"""
predictor.py — Computational Prediction, Decision Tree, and Simulation Engine.

Covers:
- Activity 3: Isolated single-purpose functions for prediction, recovery, simulation, and planning.
- Activity 4: Immutable tuple thresholds and dictionary-based prediction payloads.
- Activity 5: Multi-level Decision Tree classification using nested if-elif-else statements.
"""

import math
from typing import Dict, List, Tuple

from models import Student, SubjectAttendance

# Immutable tuple of risk severity ordering and labels (Activity 4: Tuple usage)
RISK_LEVELS: Tuple[str, ...] = (
    "CRITICAL",
    "HIGH RISK",
    "MODERATE RISK",
    "BORDERLINE",
    "SAFE",
    "NOT STARTED",
)


def calculate_classes_needed(subject: SubjectAttendance) -> int:
    """
    Calculate minimum consecutive classes to attend to reach target_pct.
    Uses exact O(1) algebraic formula instead of iterative simulation (Activity 4).
    """
    if subject.classes_held == 0:
        return 1
    if subject.current_percentage() >= subject.target_pct:
        return 0

    target = subject.target_pct
    held = subject.classes_held
    attended = subject.classes_attended

    numerator = (target * held) - (100.0 * attended)
    denominator = 100.0 - target
    needed = max(0, math.ceil((numerator - 1e-9) / denominator))

    # Guard against floating-point edge rounding
    while ((attended + needed) / (held + needed)) * 100.0 + 1e-9 < target:
        needed += 1
    return needed


def calculate_safe_bunks(subject: SubjectAttendance) -> int:
    """
    Calculate how many consecutive upcoming classes can be missed
    while still remaining at or above target_pct.
    """
    if subject.classes_held == 0 or subject.current_percentage() < subject.target_pct:
        return 0

    target = subject.target_pct
    held = subject.classes_held
    attended = subject.classes_attended

    margin = math.floor(((100.0 * attended) + 1e-9) / target - held)
    margin = max(0, margin)
    while margin > 0 and ((attended / (held + margin)) * 100.0 + 1e-9) < target:
        margin -= 1
    return margin


def project_trend_percentage(subject: SubjectAttendance) -> float:
    """
    Predict end-of-semester attendance % if the student maintains
    their current attendance rate across all remaining classes.
    """
    held = subject.classes_held
    remaining = subject.remaining_classes
    if held == 0:
        return 0.0
    total_planned = held + remaining
    if total_planned == 0:
        return subject.current_percentage()
    current_rate = subject.classes_attended / held
    expected_attended = subject.classes_attended + (current_rate * remaining)
    return round((expected_attended / total_planned) * 100.0, 2)


def classify_risk_decision_tree(subject: SubjectAttendance) -> Tuple[str, str, int]:
    """
    Activity 5: Decision Tree Design implemented with nested if-elif-else.

    Returns:
        (risk_label, action_advice, risk_score_0_to_100)
    """
    held = subject.classes_held
    remaining = subject.remaining_classes
    current_pct = subject.current_percentage()
    target_pct = subject.target_pct

    if held == 0:
        return (
            "NOT STARTED",
            "No classes held yet; attend initial lectures to build buffer.",
            10,
        )

    # Branch 1: Already meeting or exceeding target threshold
    if current_pct >= target_pct:
        safe_bunks = calculate_safe_bunks(subject)
        if safe_bunks >= 3:
            score = max(5, int(25 - min(safe_bunks, 10) * 2))
            return (
                "SAFE",
                f"On track. You can miss up to {safe_bunks} class(es) safely.",
                score,
            )
        else:
            score = 35 - safe_bunks * 3
            return (
                "BORDERLINE",
                f"Thin margin ({safe_bunks} safe bunk(s) left). Avoid skipping.",
                score,
            )

    # Branch 2: Below target threshold — check mathematical recoverability
    needed = calculate_classes_needed(subject)
    shortage_gap = target_pct - current_pct

    if needed <= remaining:
        urgency_ratio = needed / remaining if remaining > 0 else 1.0
        if urgency_ratio > 0.70:
            score = min(89, int(70 + shortage_gap * 0.8))
            return (
                "HIGH RISK",
                f"Attend next {needed} of {remaining} remaining class(es) urgently.",
                score,
            )
        else:
            score = min(69, int(45 + shortage_gap * 0.8))
            return (
                "MODERATE RISK",
                f"Recoverable: attend next {needed} class(es) to reach {target_pct:.0f}%.",
                score,
            )
    else:
        max_pct = subject.max_possible_percentage()
        score = min(100, int(88 + min(12, shortage_gap * 0.5)))
        return (
            "CRITICAL",
            f"Needs {needed} classes, only {remaining} left (max possible: {max_pct:.1f}%). Seek condonation.",
            score,
        )


def analyze_subject(subject: SubjectAttendance) -> Dict[str, object]:
    """Build a complete analytical prediction dictionary for a single subject."""
    current_pct = subject.current_percentage()
    trend_pct = project_trend_percentage(subject)
    max_pct = subject.max_possible_percentage()
    needed = calculate_classes_needed(subject)
    safe_bunks = calculate_safe_bunks(subject)
    risk_label, advice, risk_score = classify_risk_decision_tree(subject)

    return {
        "code": subject.code,
        "title": subject.title,
        "held": subject.classes_held,
        "attended": subject.classes_attended,
        "remaining": subject.remaining_classes,
        "target_pct": subject.target_pct,
        "current_pct": current_pct,
        "trend_pct": trend_pct,
        "max_pct": max_pct,
        "classes_needed": needed,
        "safe_bunks": safe_bunks,
        "risk_label": risk_label,
        "advice": advice,
        "risk_score": risk_score,
    }


def simulate_what_if(
    subject: SubjectAttendance, attend_next: int, miss_next: int
) -> Dict[str, object]:
    """
    Simulate future attendance if the student attends `attend_next`
    and misses `miss_next` upcoming classes.
    """
    if attend_next < 0 or miss_next < 0:
        raise ValueError("Simulated class counts cannot be negative.")
    total_delta = attend_next + miss_next
    if total_delta > subject.remaining_classes:
        raise ValueError(
            f"Simulated classes ({total_delta}) exceed remaining classes ({subject.remaining_classes})."
        )

    sim_subject = SubjectAttendance(
        code=subject.code,
        title=subject.title,
        classes_held=subject.classes_held + total_delta,
        classes_attended=subject.classes_attended + attend_next,
        remaining_classes=subject.remaining_classes - total_delta,
        target_pct=subject.target_pct,
    )
    return analyze_subject(sim_subject)


def generate_student_recovery_plan(student: Student) -> List[Dict[str, object]]:
    """
    Analyze all subjects of a student and rank them from highest risk to lowest risk.
    """
    reports = [analyze_subject(subj) for subj in student.subjects.values()]
    reports.sort(key=lambda item: (-int(item["risk_score"]), float(item["current_pct"])))
    return reports
