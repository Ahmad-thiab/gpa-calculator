"""A small GPA calculator used to demonstrate a CI/CD pipeline."""

GRADE_POINTS = {
    "A": 4.0,
    "A-": 3.7,
    "B+": 3.3,
    "B": 3.0,
    "B-": 2.7,
    "C+": 2.3,
    "C": 2.0,
    "C-": 1.7,
    "D+": 1.3,
    "D": 1.0,
    "F": 0.0,
}


def letter_to_points(letter):
    """Convert a letter grade such as 'A' or 'b+' to grade points."""
    grade = letter.strip().upper()
    if grade not in GRADE_POINTS:
        raise ValueError(f"Invalid grade: {letter!r}")
    return GRADE_POINTS[grade]


def calculate_gpa(courses):
    """Return the weighted GPA for a list of (letter, credits) pairs.

    Returns 0.0 when there are no courses or no credit hours.
    """
    total_points = 0.0
    total_credits = 0

    for letter, credit_hours in courses:
        if credit_hours < 0:
            raise ValueError("Credit hours cannot be negative")
        total_points += letter_to_points(letter) * credit_hours
        total_credits += credit_hours

    if total_credits == 0:
        return 0.0
    return total_points / total_credits


def standing(gpa):
    """Return the academic standing for a GPA."""
    if gpa >= 3.5:
        return "Dean's List"
    if gpa >= 2.0:
        return "Good Standing"
    return "Academic Probation"


def main():
    courses = [("A", 3), ("B", 1)]
    gpa = calculate_gpa(courses)

    for letter, credit_hours in courses:
        print(f"Grade: {letter:<2}  Credits: {credit_hours}")
    print(f"GPA: {gpa:.2f}")
    print(f"Standing: {standing(gpa)}")


if __name__ == "__main__":
    main()
