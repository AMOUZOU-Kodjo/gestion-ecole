"""Messagerie et portail parent (Lot 4)."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.roles import Role
from app.models.guardian import Guardian, StudentGuardian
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


def test_message_history_and_parent_portal(client: TestClient, db_session: Session) -> None:
    school = make_school(db_session)
    director = make_user(db_session, school, Role.DIRECTOR, email="dir-msg@example.com")
    parent = make_user(
        db_session,
        school,
        Role.PARENT,
        email="parent-msg@example.com",
        phone="+22890001122",
    )
    year = make_academic_year(db_session, school)
    level = make_level(db_session, school)
    classroom = make_classroom(db_session, school, year, level)
    student = make_student(db_session, school, year)
    make_enrollment(db_session, school, student, year, classroom)
    guardian = Guardian(
        school_id=school.id,
        full_name="Parent Démo",
        phone=parent.phone,
        is_whatsapp=True,
        email=parent.email,
    )
    db_session.add(guardian)
    db_session.flush()
    db_session.add(
        StudentGuardian(
            school_id=school.id,
            student_id=student.id,
            guardian_id=guardian.id,
            relationship="Parent",
            is_primary=True,
        )
    )
    db_session.commit()

    h_dir = _headers(client, director.email, "motdepasse123")

    # sans config => message historisé non envoyé réellement
    msg = client.post(
        "/api/v1/messages",
        json={
            "student_id": str(student.id),
            "recipient_name": "Parent Démo",
            "recipient_phone": parent.phone,
            "channel": "sms",
            "body": "Bonjour, rappel de paiement.",
        },
        headers=h_dir,
    )
    assert msg.status_code == 201, msg.text
    body = msg.json()
    assert body["status"] == "not_configured"
    assert body["channel"] == "sms"

    listing = client.get("/api/v1/messages", headers=h_dir)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1

    # portail parent
    h_parent = _headers(client, parent.email, "motdepasse123")
    portal = client.get("/api/v1/portal/me", headers=h_parent)
    assert portal.status_code == 200, portal.text
    data = portal.json()
    assert len(data["students"]) == 1
    assert data["students"][0]["id"] == str(student.id)
    assert len(data["messages"]) == 1
    assert data["messages"][0]["body"] == "Bonjour, rappel de paiement."
