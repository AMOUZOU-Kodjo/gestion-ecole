"""Inscription démo self-service (30 jours)."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import ApiError
from app.core.finance import CashDirection, PaymentMethod
from app.core.followup import PromiseStatus
from app.core.roles import Role
from app.core.security import hash_password
from app.models.academic import AcademicYear, Classroom, Level, Term
from app.models.cash import CashEntry
from app.models.fees import FeeSchedule, FeeScheduleLine, FeeType
from app.models.followup import PaymentPromise, ReminderTemplate
from app.models.grades import Attendance, AttendanceStatus, Grade, Subject
from app.models.guardian import Guardian, StudentGuardian
from app.models.messages import Message, MessageChannel, MessageStatus
from app.models.school import School
from app.models.student import Enrollment, MatriculeCounter, Student
from app.models.teacher import TeacherPayment, TeacherProfile, TimetableEntry
from app.models.user import User
from app.schemas.payments import PaymentCreate
from app.services.accounts import ensure_student_account
from app.services.fees import generate_fees
from app.services.payments import create_payment

DEMO_DAYS = 30
DEMO_YEAR_LABEL = "2026-2027"
DEMO_YEAR_START = date(2026, 9, 1)
DEMO_YEAR_END = date(2027, 6, 30)

ROLE_LABELS: dict[Role, str] = {
    Role.DIRECTOR: "Directeur",
    Role.ACCOUNTANT: "Comptable",
    Role.SECRETARY: "Secrétaire",
    Role.TEACHER: "Enseignant",
    Role.PARENT: "Parent",
    Role.STUDENT: "Élève",
}


@dataclass(frozen=True)
class DemoAccount:
    role: Role
    full_name: str
    identifier: str
    password: str


def _normalize_phone(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = "".join(ch for ch in value if ch.isdigit() or ch == "+").strip()
    return cleaned or None


def _slug(value: str) -> str:
    allowed = []
    for char in value.lower():
        if char.isalnum():
            allowed.append(char)
        elif allowed and allowed[-1] != "-":
            allowed.append("-")
    slug = "".join(allowed).strip("-")
    return slug[:20] or "ecole"


def _unique_email(db: Session, base: str) -> str:
    email = base
    index = 2
    while db.scalar(select(User.id).where(User.email == email)) is not None:
        local, domain = base.split("@", 1)
        email = f"{local}+{index}@{domain}"
        index += 1
    return email


def _unique_phone(db: Session, base_digits: str) -> str:
    phone = f"+228{base_digits}"
    index = 0
    while db.scalar(select(User.id).where(User.phone == phone)) is not None:
        index += 1
        phone = f"+228{base_digits}{index}"
    return phone


def create_demo_signup(
    db: Session,
    *,
    school_name: str,
    school_address: str | None,
    school_phone: str | None,
    director_name: str,
    director_email: str,
    director_phone: str | None,
    password: str,
) -> tuple[School, User, list[DemoAccount], datetime]:
    """Créer une école en essai + comptes démo. Les identifiants sont renvoyés une seule fois."""
    email = director_email.strip().lower()
    phone = _normalize_phone(director_phone)
    condition = or_(User.email == email, User.phone == phone) if phone else User.email == email
    conflict = db.scalar(select(User).where(condition))
    if conflict is not None:
        raise ApiError(409, "ACCOUNT_EXISTS", "Un compte utilise déjà cet e-mail ou ce téléphone.")

    trial_ends_at = datetime.now(UTC) + timedelta(days=DEMO_DAYS)
    school = School(
        name=school_name.strip(),
        address=school_address.strip() if school_address else None,
        phone=_normalize_phone(school_phone),
        trial_ends_at=trial_ends_at,
    )
    db.add(school)
    db.flush()

    year = AcademicYear(
        school_id=school.id,
        label=DEMO_YEAR_LABEL,
        start_date=DEMO_YEAR_START,
        end_date=DEMO_YEAR_END,
        is_current=True,
    )
    db.add(year)

    accounts: list[DemoAccount] = []
    director = User(
        school_id=school.id,
        full_name=director_name.strip(),
        email=email,
        phone=phone,
        password_hash=hash_password(password),
        role=Role.DIRECTOR,
    )
    db.add(director)
    accounts.append(DemoAccount(Role.DIRECTOR, director.full_name, email, password))

    slug = _slug(school_name)
    # deterministic-ish but unique per school by using school id fragment
    suffix = school.id.hex[:6]
    role_specs = [
        (Role.ACCOUNTANT, "comptable", "9001"),
        (Role.SECRETARY, "secretaire", "9002"),
        (Role.TEACHER, "enseignant", "9003"),
        (Role.PARENT, "parent", "9004"),
    ]
    for role, local_part, phone_seed in role_specs:
        generated_password = secrets.token_urlsafe(9)
        demo_email = _unique_email(db, f"{local_part}.{slug}.{suffix}@demo.sukufe.local")
        demo_phone = _unique_phone(db, f"{phone_seed}{suffix[:4]}")
        user = User(
            school_id=school.id,
            full_name=f"{ROLE_LABELS[role]} Démo ({school.name})",
            email=demo_email,
            phone=demo_phone,
            password_hash=hash_password(generated_password),
            role=role,
        )
        db.add(user)
        accounts.append(DemoAccount(role, user.full_name, demo_email, generated_password))

    db.flush()
    _seed_demo_data(db, school, year, director)
    return school, director, accounts, trial_ends_at


def _seed_demo_data(db: Session, school: School, year: AcademicYear, director: User) -> None:
    """Peupler l'école démo avec des données réalistes (tableaux de bord fonctionnels)."""
    levels = []
    for position, name in enumerate(["CP", "CE1", "CE2", "CM1", "CM2", "6ème"], start=1):
        level = Level(school_id=school.id, name=name, position=position)
        db.add(level)
        levels.append(level)
    db.flush()

    classrooms: list[Classroom] = []
    for level in levels:
        classroom = Classroom(
            school_id=school.id,
            academic_year_id=year.id,
            level_id=level.id,
            name=f"{level.name} A",
            capacity=40,
        )
        db.add(classroom)
        classrooms.append(classroom)
    db.flush()

    fee_scolarite = FeeType(school_id=school.id, name="Scolarité", code="SCOL")
    fee_inscription = FeeType(school_id=school.id, name="Inscription", code="INSC")
    db.add_all([fee_scolarite, fee_inscription])
    db.flush()

    schedule_specs = [
        (
            fee_scolarite,
            90000,
            [
                (0, date(2026, 10, 15), 30000),
                (1, date(2026, 12, 15), 30000),
                (2, date(2027, 2, 15), 30000),
            ],
        ),
        (fee_inscription, 10000, [(0, date(2026, 9, 30), 10000)]),
    ]
    for level in levels:
        for fee_type, total, lines in schedule_specs:
            schedule = FeeSchedule(
                school_id=school.id,
                academic_year_id=year.id,
                level_id=level.id,
                fee_type_id=fee_type.id,
                total_amount=total,
            )
            db.add(schedule)
            db.flush()
            for rank, due_date, amount in lines:
                db.add(
                    FeeScheduleLine(
                        school_id=school.id,
                        fee_schedule_id=schedule.id,
                        rank=rank,
                        due_date=due_date,
                        amount=amount,
                    )
                )
    db.flush()

    first_names = [
        "Koffi",
        "Afi",
        "Kodjo",
        "Ama",
        "Yao",
        "Akossiwa",
        "Komla",
        "Essi",
        "Mawuli",
        "Abla",
        "Kossi",
        "Adjoa",
        "Kokou",
        "Afiwa",
        "Yawo",
        "Dela",
        "Sena",
        "Eyram",
        "Kafui",
        "Akouvi",
        "Edem",
        "Abra",
        "Foli",
        "Mawunyo",
    ]
    last_names = [
        "Mensah",
        "Adjovi",
        "Agbodjan",
        "Kouassi",
        "Lawson",
        "Atayi",
        "Dzogbema",
        "Tchalla",
        "Sossou",
        "Amegah",
        "Kpeglo",
        "Amouzou",
        "Gaba",
        "Dogbe",
        "Yovo",
        "Baka",
        "Koffi",
        "Tete",
        "Agbe",
        "Dovi",
        "Sewu",
        "Nayo",
        "Kpodo",
        "Anani",
    ]
    students: list[Student] = []
    for index in range(24):
        matricule = f"2026-{index + 1:04d}"
        student = Student(
            school_id=school.id,
            academic_year_id=year.id,
            matricule=matricule,
            last_name=last_names[index],
            first_name=first_names[index],
            sex="F" if index % 2 else "M",
        )
        db.add(student)
        students.append(student)
    db.add(MatriculeCounter(school_id=school.id, academic_year_id=year.id, next_value=25))
    db.flush()

    enrollments: list[Enrollment] = []
    for index, student in enumerate(students):
        classroom = classrooms[index % len(classrooms)]
        enrollment = Enrollment(
            school_id=school.id,
            student_id=student.id,
            academic_year_id=year.id,
            classroom_id=classroom.id,
        )
        db.add(enrollment)
        enrollments.append(enrollment)
    db.flush()

    for enrollment in enrollments:
        generate_fees(db, enrollment, school.id)
    db.flush()

    # Paiements : mélanger payés/partiels/en retard pour un tableau de bord vivant.
    now = datetime.now(UTC)
    payment_specs = [
        (0, 40000, "cash", now - timedelta(days=20)),
        (1, 10000, "mobile_money", now - timedelta(days=15)),
        (2, 90000, "cash", now - timedelta(days=10)),
        (3, 30000, "mobile_money", now - timedelta(days=7)),
        (4, 70000, "cash", now - timedelta(days=3)),
        (5, 20000, "cash", now - timedelta(days=2)),
        (6, 100000, "bank", now - timedelta(days=1)),
        (7, 15000, "mobile_money", now - timedelta(hours=6)),
        (8, 40000, "cash", now - timedelta(hours=2)),
        (9, 10000, "cash", now - timedelta(days=25)),
        (12, 50000, "mobile_money", now - timedelta(days=5)),
        (14, 25000, "cash", now - timedelta(days=12)),
    ]
    for offset, (idx, amount, method, paid_at) in enumerate(payment_specs, start=1):
        enrollment = enrollments[idx]
        payload = PaymentCreate(
            enrollment_id=enrollment.id,
            amount=amount,
            method=PaymentMethod(method),
            reference=f"DEMO-{offset:04d}" if method == "mobile_money" else None,
            paid_at=paid_at,
            payer_name=f"Parent {students[idx].last_name}",
            allow_advance=False,
        )
        create_payment(
            db,
            school_id=school.id,
            user_id=director.id,
            key=f"demo-seed-{school.id.hex[:8]}-{offset}",
            payload=payload,
            ip="demo-seed",
        )
    db.flush()

    # Lien parent démo -> quelques élèves (vue parent réaliste).
    parent_user = db.scalar(
        select(User).where(User.school_id == school.id, User.role == Role.PARENT)
    )
    if parent_user is not None:
        guardian = Guardian(
            school_id=school.id,
            full_name=parent_user.full_name,
            phone=parent_user.phone or f"+2289000{school.id.hex[:4]}",
            is_whatsapp=True,
            email=parent_user.email,
        )
        db.add(guardian)
        db.flush()
        for index, student in enumerate(students[:4]):
            db.add(
                StudentGuardian(
                    school_id=school.id,
                    student_id=student.id,
                    guardian_id=guardian.id,
                    relationship="Parent",
                    is_primary=index == 0,
                )
            )
        db.flush()

    # Compte élève démo (identifiant = matricule, mot de passe = NOM + matricule).
    if students:
        ensure_student_account(db, students[0])
        db.flush()

    # Périodes (bulletins)
    term_specs = [
        ("Trimestre 1", date(2026, 9, 15), date(2026, 12, 20)),
        ("Trimestre 2", date(2027, 1, 5), date(2027, 3, 20)),
        ("Trimestre 3", date(2027, 4, 1), date(2027, 6, 30)),
    ]
    terms = [
        Term(
            school_id=school.id,
            academic_year_id=year.id,
            name=name,
            start_date=start,
            end_date=end,
        )
        for name, start, end in term_specs
    ]
    db.add_all(terms)
    db.flush()

    # Matières (par niveau)
    subject_names = [
        ("Français", 4),
        ("Mathématiques", 4),
        ("Sciences", 2),
        ("Histoire-Géo", 2),
        ("Anglais", 2),
    ]
    subjects_by_level: dict = {}
    for level in levels:
        subjects_by_level[level.id] = []
        for name, coef in subject_names:
            subj = Subject(
                school_id=school.id,
                academic_year_id=year.id,
                level_id=level.id,
                name=name,
                coefficient=coef,
            )
            db.add(subj)
            subjects_by_level[level.id].append(subj)
    db.flush()

    # Notes réalistes pour le trimestre 1 (tous les élèves, pour rendre les bulletins utiles)
    term1 = terms[0]
    base_values = [14.5, 12.0, 13.5, 11.0, 15.0]
    for idx, (student, _enrollment) in enumerate(zip(students, enrollments, strict=False)):
        classroom = classrooms[idx % len(classrooms)]
        level_subjects = subjects_by_level.get(classroom.level_id, [])
        for j, subj in enumerate(level_subjects):
            base = Decimal(str(base_values[j % len(base_values)]))
            # variation légère par élève
            variation = Decimal(str(((idx * 7 + j * 3) % 9) - 4)) / Decimal("2")  # -2.0 .. 2.0
            value = min(Decimal("19.50"), max(Decimal("6.00"), base + variation))
            value = (value * 2).quantize(Decimal("1")) / Decimal("2")  # pas de 0.5
            appreciation = None
            if value >= Decimal("16"):
                appreciation = "Très bon travail."
            elif value >= Decimal("12"):
                appreciation = "Bon ensemble."
            elif value >= Decimal("10"):
                appreciation = "Peut mieux faire."
            else:
                appreciation = "Des efforts nécessaires."
            db.add(
                Grade(
                    school_id=school.id,
                    academic_year_id=year.id,
                    term_id=term1.id,
                    student_id=student.id,
                    subject_id=subj.id,
                    value=value,
                    appreciation=appreciation,
                    recorded_by=director.id,
                )
            )
    db.flush()

    # Présences (quelques absences/retards récents)
    presence_days = [date(2026, 10, 7), date(2026, 10, 8), date(2026, 10, 9)]
    presence_specs = [
        (0, presence_days[0], AttendanceStatus.ABSENT, "Fièvre"),
        (1, presence_days[1], AttendanceStatus.LATE, "Retard transport"),
        (2, presence_days[2], AttendanceStatus.JUSTIFIED, "Rendez-vous médical"),
        (5, presence_days[0], AttendanceStatus.ABSENT, None),
        (8, presence_days[1], AttendanceStatus.LATE, "Pluie"),
        (12, presence_days[2], AttendanceStatus.ABSENT, "Voyage familial"),
    ]
    for idx, day, status, note in presence_specs:
        enrollment = enrollments[idx]
        db.add(
            Attendance(
                school_id=school.id,
                academic_year_id=year.id,
                classroom_id=enrollment.classroom_id,
                student_id=enrollment.student_id,
                date=day,
                status=status,
                note=note,
                recorded_by=director.id,
            )
        )
    db.flush()

    # Caisse (charges/recettes hors scolarité)
    cash_specs = [
        (
            CashDirection.OUT,
            15000,
            "Fournitures",
            "Achat craies et cahiers",
            now - timedelta(days=18),
        ),
        (CashDirection.OUT, 8000, "Entretien", "Nettoyage cour", now - timedelta(days=12)),
        (CashDirection.IN, 25000, "Cantine", "Recette cantine semaine 1", now - timedelta(days=9)),
        (CashDirection.OUT, 12000, "Électricité", "Facture CEET", now - timedelta(days=4)),
    ]
    for direction, amount, category, reason, happened_at in cash_specs:
        db.add(
            CashEntry(
                school_id=school.id,
                direction=direction,
                amount=amount,
                category=category,
                reason=reason,
                happened_at=happened_at,
                recorded_by=director.id,
            )
        )
    db.flush()

    # Relances / promesses (suivi)
    db.add(
        ReminderTemplate(
            school_id=school.id,
            name="Rappel échéance",
            body="Bonjour {parent}, le solde de {eleve} est de {solde} FCFA. Merci de régulariser.",
        )
    )
    if len(students) > 3:
        db.add(
            PaymentPromise(
                school_id=school.id,
                student_id=students[3].id,
                promised_date=date.today() + timedelta(days=7),
                amount=30000,
                status=PromiseStatus.PENDING,
                note="Promesse du parent (appel téléphonique).",
            )
        )
    db.flush()

    # Message (historique réaliste, non envoyé réellement)
    if parent_user is not None and students:
        db.add(
            Message(
                school_id=school.id,
                student_id=students[0].id,
                recipient_name=parent_user.full_name,
                recipient_phone=parent_user.phone or "+22890000000",
                channel=MessageChannel.SMS,
                body=(
                    f"Bonjour, le reçu de paiement de {students[0].first_name} "
                    f"{students[0].last_name} est disponible."
                ),
                status=MessageStatus.NOT_CONFIGURED,
                provider=None,
                created_by=director.id,
            )
        )
        db.flush()

    # Profil enseignant + paiement + emploi du temps
    teacher_user = db.scalar(
        select(User).where(User.school_id == school.id, User.role == Role.TEACHER)
    )
    if teacher_user is not None:
        db.add(
            TeacherProfile(
                school_id=school.id,
                user_id=teacher_user.id,
                education_level="Licence",
                diplomas="Licence en sciences de l'éducation ; CAP",
                notes="Enseignant titulaire du CM2 A (démo).",
            )
        )
        db.add(
            TeacherPayment(
                school_id=school.id,
                user_id=teacher_user.id,
                amount=Decimal("150000"),
                kind="salary",
                method="virement",
                reference="VIR-DEMO-001",
                note="Salaire du mois (exemple).",
                paid_at=now - timedelta(days=5),
                created_by_user_id=director.id,
            )
        )
        target_class = classrooms[4] if len(classrooms) > 4 else classrooms[-1]  # CM2 A
        target_subjects = subjects_by_level.get(target_class.level_id, [])
        slots = [
            (0, "08:00", "10:00", 0, "Salle 1"),
            (0, "10:15", "12:00", 1, "Salle 1"),
            (2, "08:00", "10:00", 2, "Salle 1"),
            (4, "10:15", "12:00", 3, "Salle 1"),
        ]
        for weekday, start, end, subj_idx, room in slots:
            subj = target_subjects[subj_idx] if subj_idx < len(target_subjects) else None
            db.add(
                TimetableEntry(
                    school_id=school.id,
                    academic_year_id=year.id,
                    classroom_id=target_class.id,
                    subject_id=subj.id if subj else None,
                    teacher_user_id=teacher_user.id,
                    weekday=weekday,
                    start_time=start,
                    end_time=end,
                    room=room,
                )
            )
        db.flush()


def _demo_bucket(now: datetime) -> str:
    # Se réinitialise toutes les 3 heures (bucket UTC).
    hour = (now.hour // 3) * 3
    return now.strftime(f"%Y%m%d-{hour:02d}")


def _demo_account_for_role(db: Session, school_id, role: Role) -> User:
    user = db.scalar(select(User).where(User.school_id == school_id, User.role == role))
    if user is None:
        raise ApiError(404, "DEMO_ACCOUNT_NOT_FOUND", "Compte démo introuvable.")
    return user


def create_instant_demo(
    db: Session, *, role: Role = Role.DIRECTOR
) -> tuple[School, User, datetime]:
    """Créer/réutiliser une école démo one-click (données réinitialisées toutes les 3h)."""
    allowed = {
        Role.DIRECTOR,
        Role.ACCOUNTANT,
        Role.SECRETARY,
        Role.TEACHER,
        Role.PARENT,
        Role.STUDENT,
    }
    if role not in allowed:
        raise ApiError(422, "INVALID_ROLE", "Rôle de démo invalide.")
    now = datetime.now(UTC)
    bucket = _demo_bucket(now)
    director_email = f"demo.directeur.{bucket}@demo.sukufe.local"
    existing = db.scalar(select(User).where(User.email == director_email))
    if existing is not None and existing.school_id is not None:
        school = db.get(School, existing.school_id)
        if school is not None:
            trial_ends_at = school.trial_ends_at or (now + timedelta(days=DEMO_DAYS))
            return school, _demo_account_for_role(db, school.id, role), trial_ends_at

    school_name = f"Ecole Démo Sukufe ({bucket})"
    school, _director, _accounts, trial_ends_at = create_demo_signup(
        db,
        school_name=school_name,
        school_address=None,
        school_phone=None,
        director_name="Directeur Démo",
        director_email=director_email,
        director_phone=None,
        password=secrets.token_urlsafe(16),
    )
    return school, _demo_account_for_role(db, school.id, role), trial_ends_at
