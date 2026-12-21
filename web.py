"""Flask web server for the GPA calculator."""

import logging
import os
import time

from flask import Flask, g, render_template, request

from app import GRADE_POINTS, MAX_CREDITS, calculate_gpa, standing

# Log to the terminal. In a container, "docker logs" shows these lines.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger("gpa-calculator")

app = Flask(__name__)

# deploy.sh sets APP_VERSION to the commit SHA it is deploying.
VERSION = os.environ.get("APP_VERSION", "development")

EXAMPLE_ROWS = [("A", "3"), ("A", "3"), ("A", "3"), ("B", "3")]


@app.before_request
def start_timer():
    g.start = time.perf_counter()


@app.after_request
def log_request(response):
    """Log the result and speed of every request except health checks."""
    if request.path != "/health":
        duration_ms = (time.perf_counter() - g.start) * 1000
        logger.info(
            "method=%s path=%r status=%s duration_ms=%.1f",
            request.method, request.path, response.status_code, duration_ms,
        )
    return response


def show_page(rows, status=200, **values):
    """Render the page. Every response needs the same basic values."""
    page = render_template(
        "index.html",
        rows=rows,
        grades=GRADE_POINTS,
        max_credits=MAX_CREDITS,
        version=VERSION[:7] if VERSION != "development" else VERSION,
        **values,
    )
    return page, status


@app.get("/")
def index():
    return show_page(EXAMPLE_ROWS)


@app.post("/")
def calculate():
    """Read the submitted courses and show the GPA."""
    letters = request.form.getlist("grade")
    credit_texts = request.form.getlist("credits")
    rows = list(zip(letters, credit_texts))

    try:
        courses = [(letter, parse_credits(text)) for letter, text in rows]
        # Round first, so the standing always matches the GPA on the page.
        gpa = round(calculate_gpa(courses), 2)
    except ValueError as error:
        logger.warning("Rejected input: %s", error)
        return show_page(rows or EXAMPLE_ROWS, status=400, error=str(error))

    return show_page(
        rows,
        gpa=gpa,
        standing=standing(gpa),
        total_points=sum(GRADE_POINTS[letter.strip().upper()] * credit_hours
                         for letter, credit_hours in courses),
        total_credits=sum(credit_hours for _, credit_hours in courses),
    )


def parse_credits(text):
    """Convert the text from a credits box to a number."""
    try:
        return float(text)
    except ValueError:
        raise ValueError("Credits must be a number") from None


@app.get("/health")
def health():
    """Tell deploy.sh and monitoring tools that the website is running."""
    return {"status": "ok", "version": VERSION}


if __name__ == "__main__":
    app.run(port=8000)
