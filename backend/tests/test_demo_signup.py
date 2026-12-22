"""Inscription démo publique et mode lecture seule à expiration."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.roles import Role
from app.core.security import create_access_token, hash_password
from app.models.academic import AcademicYear
from app.models.school import School
from app.models.user import User


def _payload() -> dict:
    return {
        "school_name": "Ecole Test Demo",
        "school_address": "Lome",
        "school_phone": "+22890001122",
        "director_name": "Directrice Demo",
        "director_email": "directrice.demo@example.tg",
        "director_phone": "+22890001123",
        "password": "DemoPass123!",
    }


def test_demo_signup_cree_ecole_annee_et_comptes(client: TestClient, db_session: Session) -> None:
    response = client.post("/api/v1/public/demo-signup", json=_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["school"]["name"] == "Ecole Test Demo"
    assert body["school"]["trial_ends_at"] is not None
    assert body["director_identifier"] == "directrice.demo@example.tg"
    roles = {compte["role"] for compte in body["demo_accounts"]}
    assert roles == {"director", "accountant", "secretary", "teacher", "parent"}
    passwords = [compte["password"] for compte in body["demo_accounts"]]
    assert len(passwords) == 5
    assert all(passwords)

    school = db_session.scalar(select(School).where(School.name == "Ecole Test Demo"))
    assert school is not None
    assert school.trial_ends_at is not None
    assert school.trial_ends_at > datetime.now(UTC)
    year = db_session.scalar(select(AcademicYear).where(AcademicYear.school_id == school.id))
    assert year is not None
    assert year.label == "2026-2027"
    assert year.is_current is True
    users = list(db_session.scalars(select(User).where(User.school_id == school.id)))
    # 5 comptes démo + 1 compte élève auto créé pour le premier élève (D051).
    assert len(users) == 6
    assert {u.role for u in users} == {
        Role.DIRECTOR,
        Role.ACCOUNTANT,
        Role.SECRETARY,
        Role.TEACHER,
        Role.PARENT,
        Role.STUDENT,
    }


def test_demo_signup_refuse_un_email_deja_utilise(client: TestClient, db_session: Session) -> None:
    db_session.add(
        User(
            full_name="Existe",
            email="directrice.demo@example.tg",
            password_hash=hash_password("DemoPass123!"),
            role=Role.SUPER_ADMIN,
        )
    )
    db_session.commit()

    response = client.post("/api/v1/public/demo-signup", json=_payload())

    assert response.status_code == 409


def test_essai_expire_passe_en_lecture_seule(client: TestClient, db_session: Session) -> None:
    school = School(name="Expiree", trial_ends_at=datetime.now(UTC) - timedelta(days=1))
    db_session.add(school)
    db_session.flush()
    director = User(
        school_id=school.id,
        full_name="Dir",
        email="dir.expiree@example.tg",
        password_hash=hash_password("DemoPass123!"),
        role=Role.DIRECTOR,
    )
    db_session.add(director)
    db_session.commit()

    token = create_access_token(director)
    headers = {"Authorization": f"Bearer {token}"}

    lecture = client.get("/api/v1/school", headers=headers)
    ecriture = client.patch("/api/v1/school", headers=headers, json={"name": "Nouveau nom"})

    assert lecture.status_code == 200
    assert ecriture.status_code == 403
    assert ecriture.json()["error"]["code"] == "TRIAL_EXPIRED"


def test_super_admin_peut_prolonger_l_essai(client: TestClient, db_session: Session) -> None:
    school = School(name="A prolonger", trial_ends_at=datetime.now(UTC) - timedelta(days=1))
    db_session.add(school)
    db_session.flush()
    admin = User(
        full_name="Admin",
        email="admin.extend@example.tg",
        password_hash=hash_password("DemoPass123!"),
        role=Role.SUPER_ADMIN,
    )
    db_session.add(admin)
    db_session.commit()

    token = create_access_token(admin)
    response = client.post(
        f"/api/v1/schools/{school.id}/trial/extend",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["trial_ends_at"] is not None
    fin = datetime.fromisoformat(body["trial_ends_at"])
    assert fin > datetime.now(UTC) + timedelta(days=29)


def test_demo_instant_cree_et_connecte(client: TestClient, db_session: Session) -> None:
    response = client.post("/api/v1/public/demo-instant")

    assert response.status_code == 201
    body = response.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"

    me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    profil = me.json()
    assert profil["role"] == "director"
    assert profil["school_id"] is not None

    school = db_session.get(School, profil["school_id"])
    assert school is not None
    assert school.trial_ends_at is not None

    # La démo doit être pré-remplie (tableaux de bord fonctionnels).
    from app.models.academic import Term
    from app.models.cash import CashEntry
    from app.models.fees import StudentFee
    from app.models.followup import PaymentPromise, ReminderTemplate
    from app.models.grades import Attendance, Grade, Subject
    from app.models.messages import Message
    from app.models.payments import Payment
    from app.models.student import Student
    from app.models.teacher import TeacherPayment, TeacherProfile, TimetableEntry

    students = list(db_session.scalars(select(Student).where(Student.school_id == school.id)))
    fees = list(db_session.scalars(select(StudentFee).where(StudentFee.school_id == school.id)))
    payments = list(db_session.scalars(select(Payment).where(Payment.school_id == school.id)))
    terms = list(db_session.scalars(select(Term).where(Term.school_id == school.id)))
    subjects = list(db_session.scalars(select(Subject).where(Subject.school_id == school.id)))
    grades = list(db_session.scalars(select(Grade).where(Grade.school_id == school.id)))
    attendances = list(
        db_session.scalars(select(Attendance).where(Attendance.school_id == school.id))
    )
    cash_entries = list(
        db_session.scalars(select(CashEntry).where(CashEntry.school_id == school.id))
    )
    promises = list(
        db_session.scalars(select(PaymentPromise).where(PaymentPromise.school_id == school.id))
    )
    templates = list(
        db_session.scalars(select(ReminderTemplate).where(ReminderTemplate.school_id == school.id))
    )
    messages = list(db_session.scalars(select(Message).where(Message.school_id == school.id)))
    profiles = list(
        db_session.scalars(select(TeacherProfile).where(TeacherProfile.school_id == school.id))
    )
    teacher_payments = list(
        db_session.scalars(select(TeacherPayment).where(TeacherPayment.school_id == school.id))
    )
    timetable = list(
        db_session.scalars(select(TimetableEntry).where(TimetableEntry.school_id == school.id))
    )
    assert len(students) >= 20
    assert len(fees) > 0
    assert len(payments) > 0
    assert len(terms) == 3
    assert len(subjects) >= 30
    assert len(grades) >= 100
    assert len(attendances) >= 5
    assert len(cash_entries) >= 3
    assert len(promises) >= 1
    assert len(templates) >= 1
    assert len(messages) >= 1
    assert len(profiles) == 1
    assert len(teacher_payments) >= 1
    assert len(timetable) >= 3


def test_demo_instant_supporte_tous_les_roles(client: TestClient, db_session: Session) -> None:
    school_id = None
    for role in ["director", "accountant", "secretary", "teacher", "parent", "student"]:
        response = client.post(f"/api/v1/public/demo-instant?role={role}")
        assert response.status_code == 201
        token = response.json()["access_token"]
        me = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        profil = me.json()
        assert profil["role"] == role
        if school_id is None:
            school_id = profil["school_id"]
        else:
            assert profil["school_id"] == school_id

    from app.models.guardian import StudentGuardian

    links = list(
        db_session.scalars(select(StudentGuardian).where(StudentGuardian.school_id == school_id))
    )
    assert len(links) >= 1
