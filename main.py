"""
main.py — Interactive CLI Entry Point for Smart Attendance Shortage Predictor.

Menu Options (mapped to Features F1-F5):
1. View All Students & Overall Standing (F1)
2. Add Student / Add or Update Subject Attendance (F1)
3. Mark Newly Conducted Classes (Quick Update) (F1)
4. Predict Shortage & Generate Recovery Plan for a Student (F2 & F3)
5. Interactive "What-If" Bunk / Recovery Simulator (F4)
6. Cohort Analytics, ASCII Chart & Pattern Insights (F5 / Activity 7)
7. Export Reports (TXT Recovery Report + HTML/SVG Dashboard) (F5)
8. Save Data & Exit
"""

import os
from typing import Dict

from analytics import (
    build_cohort_summary,
    export_html_dashboard,
    render_ascii_bar_chart,
)
from models import Student, SubjectAttendance
from predictor import (
    analyze_subject,
    generate_student_recovery_plan,
    simulate_what_if,
)
from storage import (
    export_student_report_txt,
    load_students_from_csv,
    save_students_to_csv,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DATA_PATH = os.path.join(BASE_DIR, "data", "attendance_records.csv")
DEFAULT_EXPORT_DIR = os.path.join(BASE_DIR, "exports")


def prompt_non_empty(prompt_text: str) -> str:
    """Prompt until user enters a non-empty string."""
    while True:
        value = input(prompt_text).strip()
        if value:
            return value
        print("  [Error] Input cannot be empty. Please try again.")


def prompt_int(prompt_text: str, min_val: int = 0, max_val: int = 1000) -> int:
    """Prompt until user enters a valid integer within [min_val, max_val]."""
    while True:
        raw = input(prompt_text).strip()
        try:
            num = int(raw)
            if min_val <= num <= max_val:
                return num
            print(f"  [Error] Enter a whole number between {min_val} and {max_val}.")
        except ValueError:
            print("  [Error] Invalid number. Please enter digits only.")


def prompt_float(prompt_text: str, min_val: float, max_val: float, default: float) -> float:
    """Prompt for a floating-point value, accepting Enter for default."""
    while True:
        raw = input(prompt_text).strip()
        if raw == "":
            return default
        try:
            val = float(raw)
            if min_val <= val <= max_val:
                return val
            print(f"  [Error] Enter a value between {min_val} and {max_val}.")
        except ValueError:
            print("  [Error] Invalid decimal number. Please try again.")


def select_student(students: Dict[str, Student]) -> Student | None:
    """Display available students and let the user pick one by Roll No."""
    if not students:
        print("\n  No students found. Add a student first (Option 2).")
        return None
    print("\n  Available Students:")
    for roll in sorted(students.keys()):
        st = students[roll]
        print(f"   - {st.roll_no}: {st.name} ({st.overall_attendance():.1f}%)")
    roll_no = prompt_non_empty("\n  Enter Student Roll No: ").upper()
    if roll_no not in students:
        print(f"  [Error] Roll No '{roll_no}' not found.")
        return None
    return students[roll_no]


def handle_view_students(students: Dict[str, Student]) -> None:
    print("\n--- Registered Students ---")
    if not students:
        print("  No student records loaded.")
        return
    for roll in sorted(students.keys()):
        print("  " + students[roll].get_summary())


def handle_add_or_update(students: Dict[str, Student]) -> None:
    print("\n--- Add / Update Student & Subject Attendance ---")
    roll_no = prompt_non_empty("  Roll No (e.g., S26CSEU0041): ").upper()
    if roll_no in students:
        student = students[roll_no]
        print(f"  Existing student selected: {student.name} ({student.batch})")
    else:
        name = prompt_non_empty("  Student Full Name: ")
        batch = input("  Batch / Section [default G26]: ").strip().upper() or "G26"
        student = Student(roll_no=roll_no, name=name, batch=batch)
        students[roll_no] = student

    code = prompt_non_empty("  Subject Code (e.g., 2026CSAE100): ").upper()
    title = prompt_non_empty("  Subject Name: ")
    held = prompt_int("  Total Classes Held so far: ", min_val=0, max_val=500)
    attended = prompt_int(
        f"  Classes Attended (0 to {held}): ", min_val=0, max_val=held
    )
    remaining = prompt_int("  Remaining Planned Classes: ", min_val=0, max_val=500)
    target = prompt_float(
        "  Target Attendance % [Press Enter for 75]: ",
        min_val=1.0,
        max_val=99.0,
        default=75.0,
    )

    subject = SubjectAttendance(
        code=code,
        title=title,
        classes_held=held,
        classes_attended=attended,
        remaining_classes=remaining,
        target_pct=target,
    )
    student.add_or_update_subject(subject)
    print(
        f"  [Saved] {student.roll_no} -> {subject.code}: "
        f"{subject.classes_attended}/{subject.classes_held} ({subject.current_percentage():.2f}%)"
    )


def handle_mark_classes(students: Dict[str, Student]) -> None:
    print("\n--- Quick Update: Mark Newly Conducted Classes ---")
    student = select_student(students)
    if not student or not student.subjects:
        return
    print("\n  Subjects:")
    for subj in student.subjects.values():
        print(f"   - {subj.code}: {subj.title} ({subj.classes_attended}/{subj.classes_held})")
    code = prompt_non_empty("  Enter Subject Code: ").upper()
    if code not in student.subjects:
        print(f"  [Error] Subject '{code}' not found for {student.roll_no}.")
        return
    subj = student.subjects[code]
    held_delta = prompt_int("  How many new classes were held?: ", min_val=1, max_val=50)
    att_delta = prompt_int(
        f"  How many did {student.name} attend? (0 to {held_delta}): ",
        min_val=0,
        max_val=held_delta,
    )
    subj.mark_classes(held_delta, att_delta)
    report = analyze_subject(subj)
    print(
        f"  [Updated] {subj.code} is now {subj.classes_attended}/{subj.classes_held} "
        f"({report['current_pct']:.2f}%) -> Status: {report['risk_label']}"
    )


def handle_prediction_report(students: Dict[str, Student]) -> None:
    print("\n--- Attendance Shortage Prediction & Recovery Plan ---")
    student = select_student(students)
    if not student:
        return
    plan = generate_student_recovery_plan(student)
    if not plan:
        print("  No subjects recorded for this student.")
        return

    print(f"\n  Student: {student.name} ({student.roll_no}) | Overall: {student.overall_attendance():.2f}%")
    print("  " + "-" * 84)
    print(
        f"  {'Code':<12} {'Curr%':>6} {'Trend%':>7} {'Max%':>6} "
        f"{'Need':>5} {'Bunk':>5} {'Risk Level':<14} {'Score':>5}"
    )
    print("  " + "-" * 84)
    for item in plan:
        print(
            f"  {item['code']:<12} "
            f"{item['current_pct']:>5.1f}% "
            f"{item['trend_pct']:>6.1f}% "
            f"{item['max_pct']:>5.1f}% "
            f"{item['classes_needed']:>5} "
            f"{item['safe_bunks']:>5} "
            f"{item['risk_label']:<14} "
            f"{item['risk_score']:>5}"
        )
        print(f"     Action: {item['advice']}")
    print("  " + "-" * 84)


def handle_simulator(students: Dict[str, Student]) -> None:
    print("\n--- Interactive What-If Bunk / Recovery Simulator ---")
    student = select_student(students)
    if not student or not student.subjects:
        return
    for subj in student.subjects.values():
        print(
            f"   - {subj.code}: {subj.current_percentage():.1f}% "
            f"(Remaining classes: {subj.remaining_classes})"
        )
    code = prompt_non_empty("  Enter Subject Code to simulate: ").upper()
    if code not in student.subjects:
        print(f"  [Error] Subject '{code}' not found.")
        return
    subj = student.subjects[code]
    if subj.remaining_classes == 0:
        print("  No remaining classes left in this subject to simulate.")
        return

    attend_next = prompt_int(
        f"  Upcoming classes you plan to ATTEND (0 to {subj.remaining_classes}): ",
        min_val=0,
        max_val=subj.remaining_classes,
    )
    max_miss = subj.remaining_classes - attend_next
    miss_next = prompt_int(
        f"  Upcoming classes you plan to MISS (0 to {max_miss}): ",
        min_val=0,
        max_val=max_miss,
    )

    before = analyze_subject(subj)
    after = simulate_what_if(subj, attend_next=attend_next, miss_next=miss_next)
    print("\n  Simulation Result:")
    print(f"   Before : {before['current_pct']:.2f}% | Risk: {before['risk_label']}")
    print(f"   After  : {after['current_pct']:.2f}% | Risk: {after['risk_label']}")
    print(f"   Advice : {after['advice']}")


def handle_cohort_analytics(students: Dict[str, Student]) -> None:
    print("\n--- Cohort Analytics & Data Interpretation (Activity 7) ---")
    if not students:
        print("  No data loaded.")
        return
    summary = build_cohort_summary(students)
    print(
        f"  Students: {summary['total_students']} | "
        f"Unique Subjects: {summary['unique_subjects']} | "
        f"Enrollments: {summary['total_records']} | "
        f"Below Target: {summary['shortage_records']}"
    )
    print("\n  Subject-Wise Average Attendance (%):")
    print(render_ascii_bar_chart(summary["subject_averages"], "code", "avg_pct"))

    print("\n  Risk Distribution:")
    for label, count in summary["risk_counts"].items():
        if count > 0:
            print(f"   - {label:<14}: {count}")

    print("\n  Key Insights:")
    for insight in summary["insights"]:
        print(f"   * {insight}")


def handle_exports(students: Dict[str, Student]) -> None:
    print("\n--- Export Reports ---")
    if not students:
        print("  No data available to export.")
        return
    student = select_student(students)
    if student:
        txt_path = os.path.join(DEFAULT_EXPORT_DIR, f"{student.roll_no}_shortage_report.txt")
        export_student_report_txt(student, txt_path)
        print(f"  [Exported] TXT Report : {txt_path}")

    html_path = os.path.join(DEFAULT_EXPORT_DIR, "cohort_analytics_dashboard.html")
    export_html_dashboard(students, html_path)
    print(f"  [Exported] HTML Chart : {html_path}")


def print_banner() -> None:
    print("\n" + "=" * 64)
    print("   SMART ATTENDANCE SHORTAGE PREDICTOR & RECOVERY PLANNER")
    print("   Course: Computational Thinking and Programming (2026CSAE100)")
    print("=" * 64)
    print("  1. View All Students & Overall Attendance")
    print("  2. Add / Update Student & Subject Attendance")
    print("  3. Quick Update: Mark Newly Conducted Classes")
    print("  4. Predict Shortage & Generate Recovery Plan")
    print("  5. Interactive 'What-If' Bunk / Recovery Simulator")
    print("  6. Cohort Analytics & ASCII Chart (Activity 7)")
    print("  7. Export TXT Report & HTML/SVG Dashboard")
    print("  8. Save & Exit")
    print("-" * 64)


def main() -> None:
    students = load_students_from_csv(DEFAULT_DATA_PATH)
    print(f"[Loaded] {len(students)} student profile(s) from {DEFAULT_DATA_PATH}")

    while True:
        print_banner()
        choice = input("  Select an option (1-8): ").strip()

        if choice == "1":
            handle_view_students(students)
        elif choice == "2":
            handle_add_or_update(students)
        elif choice == "3":
            handle_mark_classes(students)
        elif choice == "4":
            handle_prediction_report(students)
        elif choice == "5":
            handle_simulator(students)
        elif choice == "6":
            handle_cohort_analytics(students)
        elif choice == "7":
            handle_exports(students)
        elif choice == "8":
            saved = save_students_to_csv(students, DEFAULT_DATA_PATH)
            print(f"\n[Saved] {saved} subject record(s) written to {DEFAULT_DATA_PATH}. Goodbye!")
            break
        else:
            print("  [Error] Invalid menu choice. Enter a number from 1 to 8.")


if __name__ == "__main__":
    main()
