# Smart Attendance Shortage Predictor & Recovery Planner

**Course:** Computational Thinking and Programming (`2026CSAE100`) — Bennett University  
**Tech Stack:** Pure Python 3 (Standard Library only: `csv`, `math`, `os`, `datetime`, `html`, `unittest`)

---

## Problem Overview
University students often track attendance mentally or via static spreadsheets and only discover a shortage below the **75% minimum requirement** right before exams—when recovery is mathematically impossible.

This project solves that problem using computational thinking:
1. **Exact Recovery & Safe-Bunk Math:** Calculates the exact number of consecutive classes needed to reach 75% (or any custom target) and the safe bunk margin when above target.
2. **Decision-Tree Risk Classification:** Categorizes every subject into `SAFE`, `BORDERLINE`, `MODERATE RISK`, `HIGH RISK`, or `CRITICAL` (mathematically unrecoverable).
3. **Interactive "What-If" Simulator:** Lets students simulate missing or attending upcoming classes before making decisions.
4. **Cohort Analytics & Exports:** Generates terminal ASCII charts, prioritized TXT recovery plans, and an interactive HTML/SVG dashboard.

---

## Project Structure
```text
attendance-shortage-predictor/
├── main.py                        # Menu-driven CLI & input validation
├── models.py                      # OOP hierarchy (Person -> Student, CourseComponent -> SubjectAttendance)
├── predictor.py                   # Prediction math, decision tree classifier & what-if simulator
├── storage.py                     # CSV load/save & TXT recovery report export
├── analytics.py                   # Cohort summary, pattern insights, ASCII & HTML/SVG charts
├── data/
│   └── attendance_records.csv     # Sample dataset of 4 students across 4 subjects
├── tests/
│   └── test_attendance.py         # Automated unit & integration tests (8 test cases)
├── exports/                       # Generated TXT reports & HTML analytics dashboard
└── docs/                          # Milestone 1 & 2 reports, PPT slides, GitHub/LinkedIn & Viva guides
```

---

## How to Run

### 1. Run the Interactive Application
```bash
python main.py
```

### 2. Run Automated Tests
```bash
python -m unittest discover -s tests -v
```

---

## Course Concepts & EL Activities Mapped
- **Activity 3 (Problem Decomposition):** Split into 5 focused modules and single-responsibility functions.
- **Activity 4 (Card Sorting & Data Structures):** Dictionaries for $O(1)$ roll-number & subject lookup, tuples for immutable risk ordering, sets for unique subject counts, lists for risk-sorted reports, CSV/TXT files for persistence.
- **Activity 5 (Decision Tree Design):** Nested `if-elif-else` classifier in `classify_risk_decision_tree()`.
- **Activity 6 (Object Modeling):** Inheritance (`Student(Person)`, `SubjectAttendance(CourseComponent)`) and encapsulation (`_classes_held`, `_classes_attended`, `_remaining_classes`).
- **Activity 7 (Data Interpretation):** Cohort tables, shortage rate insights, ASCII bar chart, and SVG dashboard.
