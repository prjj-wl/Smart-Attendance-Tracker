"""
storage.py — Persistent CSV & TXT Storage Manager.

Handles loading and saving student attendance records in CSV format
and exporting human-readable shortage prediction reports to TXT files.
"""

import csv
import os
from datetime import datetime
from typing import Dict, List

from models import Student, SubjectAttendance
from predictor import generate_student_recovery_plan

CSV_COLUMNS: List[str] = [
    "roll_no",
    "student_name",
    "batch",
    "subject_code",
    "subject_title",
    "classes_held",
    "classes_attended",
    "remaining_classes",
    "target_pct",
]


def ensure_parent_dir(file_path: str) -> None:
    """Create parent directories if they do not exist."""
    parent = os.path.dirname(os.path.abspath(file_path))
    if parent:
        os.makedirs(parent, exist_ok=True)


def load_students_from_csv(csv_path: str) -> Dict[str, Student]:
    """
    Load students and their subject attendance records from a CSV file.
    Returns a dictionary mapping roll_no -> Student for O(1) lookup.
    """
    students: Dict[str, Student] = {}
    if not os.path.exists(csv_path):
        return students

    with open(csv_path, mode="r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            return students

        for row_num, row in enumerate(reader, start=2):
            try:
                roll_no = row["roll_no"].strip().upper()
                student_name = row["student_name"].strip()
                batch = row.get("batch", "G26").strip().upper() or "G26"
                code = row["subject_code"].strip().upper()
                title = row["subject_title"].strip()
                held = int(row["classes_held"])
                attended = int(row["classes_attended"])
                remaining = int(row["remaining_classes"])
                target_pct = float(row.get("target_pct", 75.0) or 75.0)

                if roll_no not in students:
                    students[roll_no] = Student(roll_no=roll_no, name=student_name, batch=batch)

                subject = SubjectAttendance(
                    code=code,
                    title=title,
                    classes_held=held,
                    classes_attended=attended,
                    remaining_classes=remaining,
                    target_pct=target_pct,
                )
                students[roll_no].add_or_update_subject(subject)
            except (KeyError, ValueError) as exc:
                print(f"[Warning] Skipped malformed CSV row {row_num}: {exc}")

    return students


def save_students_to_csv(students: Dict[str, Student], csv_path: str) -> int:
    """
    Persist all student and subject records to CSV.
    Returns total number of subject rows written.
    """
    ensure_parent_dir(csv_path)
    row_count = 0
    with open(csv_path, mode="w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for roll_no in sorted(students.keys()):
            student = students[roll_no]
            for code in sorted(student.subjects.keys()):
                subj = student.subjects[code]
                writer.writerow(subj.to_dict(student.roll_no, student.name, student.batch))
                row_count += 1
    return row_count


def export_student_report_txt(student: Student, txt_path: str) -> str:
    """Export a student's prioritized shortage prediction report to a TXT file."""
    ensure_parent_dir(txt_path)
    plan = generate_student_recovery_plan(student)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    lines = [
        "=" * 78,
        "SMART ATTENDANCE SHORTAGE PREDICTION & RECOVERY REPORT",
        f"Generated on : {timestamp}",
        f"Student      : {student.name} ({student.roll_no}) | Batch: {student.batch}",
        f"Overall Att. : {student.overall_attendance():.2f}%",
        "=" * 78,
        "",
    ]

    if not plan:
        lines.append("No subject records found for this student.")
    else:
        header = (
            f"{'Code':<12} {'Curr%':>6} {'Max%':>6} {'Tgt%':>5} "
            f"{'Need':>5} {'Bunk':>5} {'Risk':<14} {'Score':>5}"
        )
        lines.append(header)
        lines.append("-" * 78)
        for item in plan:
            lines.append(
                f"{item['code']:<12} "
                f"{item['current_pct']:>5.1f}% "
                f"{item['max_pct']:>5.1f}% "
                f"{item['target_pct']:>4.0f}% "
                f"{item['classes_needed']:>5} "
                f"{item['safe_bunks']:>5} "
                f"{item['risk_label']:<14} "
                f"{item['risk_score']:>5}"
            )
            lines.append(f"   -> Action: {item['advice']}")
        lines.append("-" * 78)

    content = "\n".join(lines) + "\n"
    with open(txt_path, mode="w", encoding="utf-8") as handle:
        handle.write(content)
    return txt_path
