"""
models.py — Domain Models for the Smart Attendance Shortage Predictor.

Implements Object-Oriented Programming concepts (Activity 6):
- Inheritance: Student inherits from Person; SubjectAttendance inherits from CourseComponent.
- Encapsulation: Attendance counts (_classes_held, _classes_attended, _remaining_classes)
  are protected and validated via property getters/setters to prevent invalid states.
"""

from typing import Dict


class Person:
    """Base class representing a person in the academic system."""

    def __init__(self, name: str, person_id: str) -> None:
        cleaned_name = name.strip()
        cleaned_id = person_id.strip().upper()
        if not cleaned_name:
            raise ValueError("Name cannot be empty.")
        if not cleaned_id:
            raise ValueError("ID cannot be empty.")
        self._name = cleaned_name
        self._person_id = cleaned_id

    @property
    def name(self) -> str:
        return self._name

    @property
    def person_id(self) -> str:
        return self._person_id

    def get_summary(self) -> str:
        return f"{self._name} ({self._person_id})"


class CourseComponent:
    """Base class representing an academic course or subject component."""

    def __init__(self, code: str, title: str, target_pct: float = 75.0) -> None:
        cleaned_code = code.strip().upper()
        cleaned_title = title.strip()
        if not cleaned_code:
            raise ValueError("Subject code cannot be empty.")
        if not cleaned_title:
            raise ValueError("Subject title cannot be empty.")
        if not (1.0 <= target_pct < 100.0):
            raise ValueError("Target percentage must be between 1 and 99.9.")
        self._code = cleaned_code
        self._title = cleaned_title
        self._target_pct = float(target_pct)

    @property
    def code(self) -> str:
        return self._code

    @property
    def title(self) -> str:
        return self._title

    @property
    def target_pct(self) -> float:
        return self._target_pct

    @target_pct.setter
    def target_pct(self, value: float) -> None:
        if not (1.0 <= value < 100.0):
            raise ValueError("Target percentage must be between 1 and 99.9.")
        self._target_pct = float(value)


class SubjectAttendance(CourseComponent):
    """
    Represents attendance tracking for a single subject of a student.
    Inherits subject metadata from CourseComponent and encapsulates counts.
    """

    def __init__(
        self,
        code: str,
        title: str,
        classes_held: int,
        classes_attended: int,
        remaining_classes: int,
        target_pct: float = 75.0,
    ) -> None:
        super().__init__(code, title, target_pct)
        self._classes_held = 0
        self._classes_attended = 0
        self._remaining_classes = 0
        self.update_counts(classes_held, classes_attended, remaining_classes)

    @property
    def classes_held(self) -> int:
        return self._classes_held

    @property
    def classes_attended(self) -> int:
        return self._classes_attended

    @property
    def remaining_classes(self) -> int:
        return self._remaining_classes

    def update_counts(
        self, classes_held: int, classes_attended: int, remaining_classes: int
    ) -> None:
        """Validate and store attendance counts consistently."""
        if classes_held < 0 or classes_attended < 0 or remaining_classes < 0:
            raise ValueError("Class counts cannot be negative.")
        if classes_attended > classes_held:
            raise ValueError("Classes attended cannot exceed classes held.")
        self._classes_held = int(classes_held)
        self._classes_attended = int(classes_attended)
        self._remaining_classes = int(remaining_classes)

    def mark_classes(self, held_delta: int, attended_delta: int) -> None:
        """Record newly conducted classes and reduce remaining classes accordingly."""
        if held_delta < 0 or attended_delta < 0:
            raise ValueError("New class counts cannot be negative.")
        if attended_delta > held_delta:
            raise ValueError("Attended classes cannot exceed newly held classes.")
        new_held = self._classes_held + held_delta
        new_attended = self._classes_attended + attended_delta
        new_remaining = max(0, self._remaining_classes - held_delta)
        self.update_counts(new_held, new_attended, new_remaining)

    def current_percentage(self) -> float:
        """Return current attendance percentage (0.0 if no classes held yet)."""
        if self._classes_held == 0:
            return 0.0
        return round((self._classes_attended / self._classes_held) * 100.0, 2)

    def max_possible_percentage(self) -> float:
        """Return percentage if the student attends every remaining class."""
        total = self._classes_held + self._remaining_classes
        if total == 0:
            return 0.0
        return round(((self._classes_attended + self._remaining_classes) / total) * 100.0, 2)

    def to_dict(self, roll_no: str, student_name: str, batch: str) -> Dict[str, object]:
        """Serialize record as a dictionary for CSV export."""
        return {
            "roll_no": roll_no,
            "student_name": student_name,
            "batch": batch,
            "subject_code": self._code,
            "subject_title": self._title,
            "classes_held": self._classes_held,
            "classes_attended": self._classes_attended,
            "remaining_classes": self._remaining_classes,
            "target_pct": self._target_pct,
        }


class Student(Person):
    """
    Represents a student with multiple SubjectAttendance records.
    Uses a dictionary keyed by subject_code for O(1) subject lookup.
    """

    def __init__(self, roll_no: str, name: str, batch: str = "G26") -> None:
        super().__init__(name=name, person_id=roll_no)
        self._batch = batch.strip().upper() or "G26"
        self._subjects: Dict[str, SubjectAttendance] = {}

    @property
    def roll_no(self) -> str:
        return self._person_id

    @property
    def batch(self) -> str:
        return self._batch

    @property
    def subjects(self) -> Dict[str, SubjectAttendance]:
        return self._subjects

    def add_or_update_subject(self, subject: SubjectAttendance) -> None:
        self._subjects[subject.code] = subject

    def remove_subject(self, code: str) -> bool:
        cleaned = code.strip().upper()
        if cleaned in self._subjects:
            del self._subjects[cleaned]
            return True
        return False

    def overall_attendance(self) -> float:
        """Compute weighted overall attendance percentage across all subjects."""
        total_held = sum(s.classes_held for s in self._subjects.values())
        if total_held == 0:
            return 0.0
        total_attended = sum(s.classes_attended for s in self._subjects.values())
        return round((total_attended / total_held) * 100.0, 2)

    def get_summary(self) -> str:
        return (
            f"{self.name} | Roll: {self.roll_no} | Batch: {self.batch} | "
            f"Subjects: {len(self._subjects)} | Overall: {self.overall_attendance():.2f}%"
        )
