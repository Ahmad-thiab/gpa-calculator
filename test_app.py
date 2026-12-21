"""Unit tests for the GPA logic and endpoint tests for the website."""

import pytest

from app import calculate_gpa, letter_to_points, standing
from web import app


# --- GPA logic ---

def test_letter_to_points():
    assert letter_to_points("A") == 4.0
    assert letter_to_points("B") == 3.0
    assert letter_to_points("F") == 0.0


def test_letter_to_points_ignores_case_and_spaces():
    assert letter_to_points(" b+ ") == 3.3


def test_invalid_grade_raises_error():
    with pytest.raises(ValueError):
        letter_to_points("Z")


def test_gpa_weighted():
    courses = [("A", 3), ("B", 1)]
    assert calculate_gpa(courses) == 3.75


def test_empty_input_raises_error():
    with pytest.raises(ValueError):
        calculate_gpa([])


@pytest.mark.parametrize("credit_hours", [0, -3, 31, float("nan")])
def test_invalid_credits_raise_error(credit_hours):
    with pytest.raises(ValueError):
        calculate_gpa([("A", credit_hours)])


def test_standing_at_each_boundary():
    assert standing(3.5) == "Dean's List"
    assert standing(3.49) == "Good Standing"
    assert standing(2.0) == "Good Standing"
    assert standing(1.99) == "Academic Probation"


# --- Website ---

@pytest.fixture
def client():
    """A pretend browser that calls the website without starting a server."""
    return app.test_client()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json["status"] == "ok"


def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "GPA Calculator" in response.text


def test_form_shows_gpa_and_standing(client):
    form = {"grade": ["A", "B"], "credits": ["3", "1"]}
    response = client.post("/", data=form)
    assert response.status_code == 200
    assert "3.75" in response.text
    assert "Dean&#39;s List" in response.text


@pytest.mark.parametrize("form", [
    {},
    {"grade": "Z", "credits": "3"},
    {"grade": "A", "credits": "0"},
    {"grade": "A", "credits": "three"},
])
def test_form_rejects_invalid_input(client, form):
    response = client.post("/", data=form)
    assert response.status_code == 400
    assert 'role="alert"' in response.text
