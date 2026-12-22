"""Notes, bulletins et présences (Lot 3)."""

from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.roles import Role
from app.models.academic import Term
from tests.factories import (
    make_academic_year,
    make_classroom,
    make_enrollment,
    make_level,
    make_school,
    make_student,
    make_user,
)


def _headers(client: TestClient, identifiant: str, mot_de_passe: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/login", json={"identifier": identifiant, "password": mot_de_passe}
    )
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_grades_bulletin_et_presence(client: TestClient, db_session: Session) -> None:
    school = make_school(db_session)
    teacher = make_user(db_session, school, Role.TEACHER)
    year = make_academic_year(db_session, school)
    level = make_level(db_session, school, name="CM1")
    classroom = make_classroom(db_session, school, year, level, name="CM1 A")
    s1 = make_student(db_session, school, year, last_name="A", first_name="Un")
    s2 = make_student(db_session, school, year, last_name="B", first_name="Deux")
    s3 = make_student(db_session, school, year, last_name="C", first_name="Trois")
    for s in (s1, s2, s3):
        make_enrollment(db_session, school, s, year, classroom)
    term = Term(
        school_id=school.id,
        academic_year_id=year.id,
        name="Trimestre 1",
        start_date=date(2026, 9, 1),
        end_date=date(2026, 12, 15),
    )
    db_session.add(term)
    db_session.commit()

    headers = _headers(client, teacher.email, "motdepasse123")

    # matières (niveau)
    math = client.post(
        "/api/v1/subjects",
        json={
            "academic_year_id": str(year.id),
            "name": "Maths",
            "coefficient": 3,
            "level_id": str(level.id),
        },
        headers=headers,
    )
    assert math.status_code == 201, math.text
    fr = client.post(
        "/api/v1/subjects",
        json={
            "academic_year_id": str(year.id),
            "name": "Français",
            "coefficient": 2,
            "level_id": str(level.id),
        },
        headers=headers,
    )
    assert fr.status_code == 201, fr.text
    math_id = math.json()["id"]
    fr_id = fr.json()["id"]

    # notes : s1 moyenne 14, s2 moyenne 14 (ex-aequo), s3 moyenne 10
    def put_grade(student_id, subject_id, value):
        r = client.post(
            "/api/v1/grades",
            json={
                "term_id": str(term.id),
                "student_id": str(student_id),
                "subject_id": subject_id,
                "value": value,
            },
            headers=headers,
        )
        assert r.status_code == 200, r.text

    put_grade(s1.id, math_id, 14)
    put_grade(s1.id, fr_id, 14)
    put_grade(s2.id, math_id, 14)
    put_grade(s2.id, fr_id, 14)
    put_grade(s3.id, math_id, 10)
    put_grade(s3.id, fr_id, 10)

    card = client.get(
        f"/api/v1/report-cards/{s1.id}", params={"term_id": str(term.id)}, headers=headers
    )
    assert card.status_code == 200, card.text
    body = card.json()
    assert body["average"] == "14.00"
    assert body["rank"] == 1
    assert body["class_size"] == 3
    assert body["general_appreciation"] == "Bien"
    assert len(body["lines"]) == 2

    card2 = client.get(
        f"/api/v1/report-cards/{s2.id}", params={"term_id": str(term.id)}, headers=headers
    )
    assert card2.status_code == 200
    assert card2.json()["rank"] == 1  # ex-aequo

    card3 = client.get(
        f"/api/v1/report-cards/{s3.id}", params={"term_id": str(term.id)}, headers=headers
    )
    assert card3.status_code == 200
    assert card3.json()["rank"] == 3

    pdf = client.get(
        f"/api/v1/report-cards/{s1.id}/pdf", params={"term_id": str(term.id)}, headers=headers
    )
    assert pdf.status_code == 200
    assert pdf.headers["content-type"].startswith("application/pdf")
    assert pdf.content.startswith(b"%PDF")

    # présence
    att = client.post(
        "/api/v1/attendances",
        json={
            "academic_year_id": str(year.id),
            "classroom_id": str(classroom.id),
            "student_id": str(s1.id),
            "date": "2026-10-01",
            "status": "absent",
            "note": "Non justifié",
        },
        headers=headers,
    )
    assert att.status_code == 200, att.text
    assert att.json()["status"] == "absent"

    listing = client.get("/api/v1/attendances", params={"student_id": str(s1.id)}, headers=headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
