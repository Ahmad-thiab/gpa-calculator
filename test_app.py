"""Unit tests for the GPA calculator."""

import pytest

from app import calculate_gpa, letter_to_points, standing


def test_letter_to_points():
    assert letter_to_points("A") == 4.0
    assert letter_to_points("B") == 3.0
    assert letter_to_points("F") == 0.0


def test_letter_to_points_ignores_case_and_spaces():
    assert letter_to_points(" b+ ") == 3.3


def test_invalid_grade_raises_error():
    with pytest.raises(ValueError):
        letter_to_points("Z")


def test_gpa_is_weighted_by_credit_hours():
    courses = [("A", 3), ("B", 1)]
    assert calculate_gpa(courses) == pytest.approx(3.75)


def test_gpa_with_no_courses_is_zero():
    assert calculate_gpa([]) == 0.0


def test_gpa_with_zero_credit_hours_is_zero():
    assert calculate_gpa([("A", 0)]) == 0.0


def test_negative_credit_hours_raise_error():
    with pytest.raises(ValueError):
        calculate_gpa([("A", -3)])


def test_standing_at_each_boundary():
    assert standing(3.5) == "Dean's List"
    assert standing(3.49) == "Good Standing"
    assert standing(2.0) == "Good Standing"
    assert standing(1.99) == "Academic Probation"
