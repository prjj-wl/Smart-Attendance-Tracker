"""
analytics.py — Cohort Data Interpretation, ASCII Charts, and HTML/SVG Export.

Covers Activity 7 (Data Interpretation Challenge):
- Computes summary tables across students and subjects.
- Identifies patterns (weakest subject, shortage rate, risk distribution).
- Renders pure-Python ASCII bar charts in terminal and standalone HTML/SVG charts.
"""

import html
from typing import Dict, List, Set

from models import Student
from predictor import RISK_LEVELS, analyze_subject
from storage import ensure_parent_dir


def build_cohort_summary(students: Dict[str, Student]) -> Dict[str, object]:
    """
    Aggregate cohort-wide statistics across all loaded students and subjects.
    Uses sets for unique subject tracking and dictionaries for grouped aggregation.
    """
    unique_subjects: Set[str] = set()
    risk_counts: Dict[str, int] = {label: 0 for label in RISK_LEVELS}
    subject_totals: Dict[str, Dict[str, float]] = {}
    student_summaries: List[Dict[str, object]] = []
    at_risk_entries: List[Dict[str, object]] = []

    total_records = 0
    shortage_records = 0

    for student in students.values():
        short_count = 0
        critical_count = 0
        for subj in student.subjects.values():
            total_records += 1
            unique_subjects.add(subj.code)
            report = analyze_subject(subj)
            risk_label = str(report["risk_label"])
            risk_counts[risk_label] = risk_counts.get(risk_label, 0) + 1

            if float(report["current_pct"]) < float(report["target_pct"]):
                shortage_records += 1
                short_count += 1
                at_risk_entries.append(
                    {
                        "roll_no": student.roll_no,
                        "student_name": student.name,
                        "code": subj.code,
                        "current_pct": report["current_pct"],
                        "risk_label": risk_label,
                        "classes_needed": report["classes_needed"],
                    }
                )
            if risk_label == "CRITICAL":
                critical_count += 1

            bucket = subject_totals.setdefault(
                subj.code,
                {"title": subj.title, "pct_sum": 0.0, "count": 0, "short": 0},
            )
            bucket["pct_sum"] = float(bucket["pct_sum"]) + float(report["current_pct"])
            bucket["count"] = int(bucket["count"]) + 1
            if float(report["current_pct"]) < float(report["target_pct"]):
                bucket["short"] = int(bucket["short"]) + 1

        student_summaries.append(
            {
                "roll_no": student.roll_no,
                "name": student.name,
                "batch": student.batch,
                "overall_pct": student.overall_attendance(),
                "subject_count": len(student.subjects),
                "short_subjects": short_count,
                "critical_subjects": critical_count,
            }
        )

    subject_averages: List[Dict[str, object]] = []
    for code, data in sorted(subject_totals.items()):
        count = int(data["count"])
        avg_pct = round(float(data["pct_sum"]) / count, 2) if count else 0.0
        subject_averages.append(
            {
                "code": code,
                "title": data["title"],
                "avg_pct": avg_pct,
                "student_count": count,
                "short_count": int(data["short"]),
            }
        )

    subject_averages.sort(key=lambda item: float(item["avg_pct"]))
    student_summaries.sort(key=lambda item: float(item["overall_pct"]))
    at_risk_entries.sort(key=lambda item: float(item["current_pct"]))

    insights: List[str] = []
    if total_records > 0:
        shortage_rate = round((shortage_records / total_records) * 100.0, 1)
        insights.append(
            f"{shortage_records} of {total_records} subject enrollments ({shortage_rate}%) are currently below target attendance."
        )
    if subject_averages:
        weakest = subject_averages[0]
        strongest = subject_averages[-1]
        insights.append(
            f"Lowest average attendance is in {weakest['code']} ({weakest['avg_pct']:.1f}%); highest is {strongest['code']} ({strongest['avg_pct']:.1f}%)."
        )
    if risk_counts.get("CRITICAL", 0) > 0:
        insights.append(
            f"{risk_counts['CRITICAL']} enrollment(s) are CRITICAL (mathematically unrecoverable without condonation)."
        )
    if risk_counts.get("BORDERLINE", 0) > 0:
        insights.append(
            f"{risk_counts['BORDERLINE']} enrollment(s) are BORDERLINE (< 3 safe bunks left) and could drop into shortage next week."
        )

    return {
        "total_students": len(students),
        "unique_subjects": len(unique_subjects),
        "total_records": total_records,
        "shortage_records": shortage_records,
        "risk_counts": risk_counts,
        "subject_averages": subject_averages,
        "student_summaries": student_summaries,
        "at_risk_entries": at_risk_entries,
        "insights": insights,
    }


def render_ascii_bar_chart(
    items: List[Dict[str, object]], label_key: str, value_key: str, max_width: int = 30
) -> str:
    """Create a clean horizontal ASCII bar chart for terminal display."""
    if not items:
        return "  (No data available for chart.)"
    lines: List[str] = []
    for item in items:
        label = str(item[label_key])[:12].ljust(12)
        value = float(item[value_key])
        filled = int(round((min(max(value, 0.0), 100.0) / 100.0) * max_width))
        bar = "#" * filled + "-" * (max_width - filled)
        marker = "!" if value < 75.0 else " "
        lines.append(f"  {label} |{bar}| {value:5.1f}% {marker}")
    lines.append("  (! indicates below 75.0% threshold)")
    return "\n".join(lines)


def export_html_dashboard(students: Dict[str, Student], html_path: str) -> str:
    """
    Generate a self-contained HTML + inline SVG analytics dashboard
    using zero external dependencies (ideal for Activity 7 visual evidence).
    """
    ensure_parent_dir(html_path)
    summary = build_cohort_summary(students)
    subj_avgs = summary["subject_averages"]
    risk_counts = summary["risk_counts"]

    svg_bars = []
    bar_y = 20
    for item in subj_avgs:
        pct = float(item["avg_pct"])
        bar_w = max(4.0, (pct / 100.0) * 340.0)
        color = "#dc2626" if pct < 75.0 else "#16a34a"
        code_esc = html.escape(str(item["code"]))
        svg_bars.append(
            f'<text x="10" y="{bar_y + 16}" font-size="12" fill="#1e293b">{code_esc}</text>'
            f'<rect x="130" y="{bar_y}" width="{bar_w:.1f}" height="22" rx="4" fill="{color}"/>'
            f'<text x="{138 + bar_w:.1f}" y="{bar_y + 16}" font-size="12" fill="#0f172a">{pct:.1f}%</text>'
        )
        bar_y += 34

    threshold_x = 130 + (0.75 * 340.0)
    svg_height = max(120, bar_y + 20)
    svg_chart = (
        f'<svg width="560" height="{svg_height}" xmlns="http://www.w3.org/2000/svg">'
        f'<line x1="{threshold_x:.1f}" y1="10" x2="{threshold_x:.1f}" y2="{svg_height - 15}" '
        f'stroke="#f59e0b" stroke-width="2" stroke-dasharray="4,4"/>'
        f'<text x="{threshold_x - 28:.1f}" y="{svg_height - 2}" font-size="10" fill="#b45309">75% Target</text>'
        + "".join(svg_bars)
        + "</svg>"
    )

    student_rows = []
    for st in summary["student_summaries"]:
        badge_color = "#dc2626" if float(st["overall_pct"]) < 75.0 else "#16a34a"
        student_rows.append(
            "<tr>"
            f"<td>{html.escape(str(st['roll_no']))}</td>"
            f"<td>{html.escape(str(st['name']))}</td>"
            f"<td>{st['subject_count']}</td>"
            f"<td style='color:{badge_color};font-weight:bold'>{float(st['overall_pct']):.2f}%</td>"
            f"<td>{st['short_subjects']}</td>"
            f"<td>{st['critical_subjects']}</td>"
            "</tr>"
        )

    risk_cards = []
    for label in ("CRITICAL", "HIGH RISK", "MODERATE RISK", "BORDERLINE", "SAFE"):
        cnt = risk_counts.get(label, 0)
        risk_cards.append(f"<div class='card'><div class='num'>{cnt}</div><div>{label}</div></div>")

    insights_li = "".join(f"<li>{html.escape(ins)}</li>" for ins in summary["insights"])

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Attendance Shortage Predictor — Analytics Dashboard</title>
<style>
  body {{ font-family: Segoe UI, Arial, sans-serif; margin: 28px; background: #f8fafc; color: #0f172a; }}
  h1, h2 {{ color: #1e3a8a; }}
  .cards {{ display: flex; gap: 12px; flex-wrap: wrap; margin: 16px 0; }}
  .card {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px 18px; min-width: 110px; text-align: center; }}
  .num {{ font-size: 24px; font-weight: 700; color: #1e40af; }}
  .panel {{ background: #fff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 18px; margin-bottom: 18px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 8px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 8px 10px; text-align: left; font-size: 13px; }}
  th {{ background: #eff6ff; }}
</style>
</head>
<body>
  <h1>Smart Attendance Shortage Predictor — Cohort Analytics</h1>
  <p>Students: <b>{summary['total_students']}</b> | Unique Subjects: <b>{summary['unique_subjects']}</b> | Enrollments: <b>{summary['total_records']}</b></p>
  <div class="cards">{''.join(risk_cards)}</div>
  <div class="panel">
    <h2>Subject-Wise Average Attendance (%)</h2>
    {svg_chart}
  </div>
  <div class="panel">
    <h2>Key Data Insights (Activity 7)</h2>
    <ul>{insights_li or '<li>No records loaded.</li>'}</ul>
  </div>
  <div class="panel">
    <h2>Student Summary Table</h2>
    <table>
      <tr><th>Roll No</th><th>Name</th><th>Subjects</th><th>Overall %</th><th>Short</th><th>Critical</th></tr>
      {''.join(student_rows)}
    </table>
  </div>
</body>
</html>"""

    with open(html_path, mode="w", encoding="utf-8") as handle:
        handle.write(doc)
    return html_path
