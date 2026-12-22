"""Élèves, inscriptions, import CSV et recherche rapide."""

import csv
from datetime import UTC, date, datetime
from io import BytesIO, StringIO
from typing import Annotated, Any, NamedTuple, cast
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile, status
from openpyxl import load_workbook
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import log_audit
from app.core.deps import current_school_id, get_db, require_roles, require_writable_school
from app.core.errors import ApiError
from app.core.matricule import allocate_matricule, allocate_matricules, preview_matricules
from app.core.pagination import Paginated, paginate
from app.core.scoping import get_scoped
from app.core.structure import STRUCTURE_MANAGERS, EnrollmentStatus, StudentStatus
from app.models.academic import AcademicYear, Classroom, Level
from app.models.guardian import Guardian, StudentGuardian
from app.models.student import Enrollment, Student
from app.models.user import User
from app.schemas.student import (
    EnrollmentCreate,
    EnrollmentOut,
    EnrollmentUpdate,
    ImportLineError,
    ImportLineOut,
    StudentAccountCreatedOut,
    StudentAccountOut,
    StudentCreate,
    StudentEnrollmentCreate,
    StudentImportReport,
    StudentOut,
    StudentUpdate,
)
from app.services.accounts import ensure_student_account
from app.services.fees import recalculate_unpaid

router = APIRouter(tags=["students"])
DbSession = Annotated[Session, Depends(get_db)]
Manager = Annotated[User, Depends(require_roles(*STRUCTURE_MANAGERS))]
SchoolId = Annotated[UUID, Depends(current_school_id)]
WritableSchool = Annotated[User, Depends(require_writable_school)]

CSV_COLUMNS = ("last_name", "first_name", "birth_date", "sex", "classroom", "status")
CSV_DELIMITER = ";"


class _ParsedLine(NamedTuple):
    """Ligne CSV validée, prête à être créée."""

    line: int
    last_name: str
    first_name: str
    birth_date: date | None
    sex: str | None
    classroom: Classroom
    status: StudentStatus


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "inconnu"


def _scoped(db: Session, model: type[Any], entity_id: UUID, school_id: UUID, code: str) -> Any:
    """Résolveur local avec un code d'erreur par ressource."""
    return get_scoped(db, model, entity_id, school_id, code)


def _validated_classroom(
    db: Session, classroom_id: UUID, academic_year_id: UUID, school_id: UUID
) -> Classroom:
    """La classe doit appartenir à l'école et à l'année demandée."""
    classroom = _scoped(db, Classroom, classroom_id, school_id, "CLASSROOM_NOT_FOUND")
    if classroom.academic_year_id != academic_year_id:
        raise ApiError(422, "CLASSROOM_YEAR_MISMATCH", "La classe n'appartient pas à cette année")
    return classroom


def _student_out(
    db: Session,
    student: Student,
    school_id: UUID,
    enrollment: Enrollment | None = None,
    account: StudentAccountOut | None = None,
) -> StudentOut:
    enr = enrollment or db.scalar(
        select(Enrollment)
        .where(Enrollment.school_id == school_id, Enrollment.student_id == student.id)
        .order_by(Enrollment.created_at.desc(), Enrollment.id)
    )
    classroom = db.get(Classroom, enr.classroom_id) if enr is not None else None
    level = db.get(Level, classroom.level_id) if classroom is not None else None
    return StudentOut(
        id=student.id,
        school_id=student.school_id,
        academic_year_id=student.academic_year_id,
        matricule=student.matricule,
        last_name=student.last_name,
        first_name=student.first_name,
        birth_date=student.birth_date,
        sex=student.sex,
        status=student.status,
        archived_at=student.archived_at,
        classroom_id=classroom.id if classroom else None,
        classroom_name=classroom.name if classroom else None,
        level_id=level.id if level else None,
        level_name=level.name if level else None,
        account=account,
    )


def _erreur_ligne(line: int, field: str, code: str, message: str) -> ImportLineError:
    return ImportLineError(line=line, field=field, code=code, message=message)


def _parse_rows(
    rows: list[dict[str, str]], classes: dict[str, list[Classroom]]
) -> tuple[list[_ParsedLine], list[ImportLineError], int]:
    valides: list[_ParsedLine] = []
    erreurs: list[ImportLineError] = []
    total = 0
    for index, ligne in enumerate(rows, start=2):
        total += 1
        numero = index
        local: list[ImportLineError] = []

        nom = (ligne.get("last_name") or "").strip()
        prenom = (ligne.get("first_name") or "").strip()
        classe = (ligne.get("classroom") or "").strip()
        if not nom:
            local.append(_erreur_ligne(numero, "last_name", "REQUIRED", "Nom obligatoire"))
        if not prenom:
            local.append(_erreur_ligne(numero, "first_name", "REQUIRED", "Prénom obligatoire"))
        if not classe:
            local.append(_erreur_ligne(numero, "classroom", "REQUIRED", "Classe obligatoire"))

        naissance: date | None = None
        brute_naissance = (ligne.get("birth_date") or "").strip()
        if brute_naissance:
            try:
                naissance = date.fromisoformat(brute_naissance)
            except ValueError:
                local.append(
                    _erreur_ligne(
                        numero,
                        "birth_date",
                        "DATE_INVALID",
                        "Date attendue au format AAAA-MM-JJ",
                    )
                )

        sexe = (ligne.get("sex") or "").strip() or None
        if sexe is not None and len(sexe) > 10:
            local.append(
                _erreur_ligne(numero, "sex", "TOO_LONG", "Le sexe ne dépasse pas 10 caractères")
            )

        brut_statut = (ligne.get("status") or "").strip()
        try:
            statut = StudentStatus(brut_statut) if brut_statut else StudentStatus.ENROLLED
        except ValueError:
            statut = StudentStatus.ENROLLED
            local.append(
                _erreur_ligne(
                    numero,
                    "status",
                    "STATUS_INVALID",
                    f"Statuts acceptés : {', '.join(item.value for item in StudentStatus)}",
                )
            )

        candidats = classes.get(classe, [])
        salle: Classroom | None = None
        if classe and not candidats:
            local.append(
                _erreur_ligne(numero, "classroom", "CLASSROOM_NOT_FOUND", "Classe introuvable")
            )
        elif len(candidats) > 1:
            local.append(
                _erreur_ligne(
                    numero, "classroom", "CLASSROOM_AMBIGUOUS", "Plusieurs classes portent ce nom"
                )
            )
        elif candidats:
            salle = candidats[0]

        if local:
            erreurs.extend(local)
        elif salle is not None:
            valides.append(_ParsedLine(numero, nom, prenom, naissance, sexe, salle, statut))
    return valides, erreurs, total


def _parse_csv(
    contenu: str, classes: dict[str, list[Classroom]]
) -> tuple[list[_ParsedLine], list[ImportLineError], int]:
    """Valider chaque ligne sans toucher à la base."""
    lecteur = csv.DictReader(StringIO(contenu), delimiter=CSV_DELIMITER)
    if tuple(lecteur.fieldnames or ()) != CSV_COLUMNS:
        raise ApiError(
            422,
            "CSV_INVALID_HEADER",
            "Les en-têtes du CSV ne correspondent pas au format attendu",
            {"expected": list(CSV_COLUMNS), "received": lecteur.fieldnames or []},
        )
    rows = [{k: (v or "") for k, v in ligne.items()} for ligne in lecteur]
    # conserver numéros de ligne CSV (DictReader.line_num commence à 2)
    valides: list[_ParsedLine] = []
    erreurs: list[ImportLineError] = []
    total = 0
    for numero, ligne in enumerate(rows, start=2):
        parsed, line_errors, _ = _parse_rows([ligne], classes)
        # _parse_rows renvoie des numéros à partir de 2 ; corriger
        for err in line_errors:
            erreurs.append(
                ImportLineError(line=numero, field=err.field, code=err.code, message=err.message)
            )
        for item in parsed:
            valides.append(
                _ParsedLine(
                    numero,
                    item.last_name,
                    item.first_name,
                    item.birth_date,
                    item.sex,
                    item.classroom,
                    item.status,
                )
            )
        total += 1
    return valides, erreurs, total


def _parse_xlsx(
    contenu: bytes, classes: dict[str, list[Classroom]]
) -> tuple[list[_ParsedLine], list[ImportLineError], int]:
    wb = load_workbook(BytesIO(contenu), read_only=True, data_only=True)
    ws = wb.active
    rows_iter = ws.iter_rows(values_only=True)
    try:
        header = next(rows_iter)
    except StopIteration as exc:
        raise ApiError(
            422,
            "CSV_INVALID_HEADER",
            "Le fichier est vide",
            {"expected": list(CSV_COLUMNS)},
        ) from exc
    normalized = tuple(str(v).strip() if v is not None else "" for v in (header or ()))
    if normalized != CSV_COLUMNS:
        raise ApiError(
            422,
            "CSV_INVALID_HEADER",
            "Les en-têtes du fichier ne correspondent pas au format attendu",
            {"expected": list(CSV_COLUMNS), "received": list(normalized)},
        )
    rows: list[dict[str, str]] = []
    for row in rows_iter:
        values = list(row or ())
        if all(v is None or str(v).strip() == "" for v in values):
            continue
        item: dict[str, str] = {}
        for idx, col in enumerate(CSV_COLUMNS):
            value = values[idx] if idx < len(values) else None
            if isinstance(value, datetime):
                item[col] = value.date().isoformat()
            elif isinstance(value, date):
                item[col] = value.isoformat()
            elif value is None:
                item[col] = ""
            else:
                item[col] = str(value).strip()
        rows.append(item)
    return _parse_rows(rows, classes)


@router.post(
    "/students",
    response_model=StudentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un élève",
)
def create_student(
    payload: StudentCreate,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> StudentOut:
    """Créer l'élève, son matricule et son inscription dans une transaction."""
    year = _scoped(db, AcademicYear, payload.academic_year_id, school_id, "YEAR_NOT_FOUND")
    if year.closed_at is not None:
        raise ApiError(409, "YEAR_CLOSED", "Cette année scolaire est clôturée")
    _validated_classroom(db, payload.classroom_id, year.id, school_id)
    matricule = allocate_matricule(
        db, school_id=school_id, academic_year_id=year.id, start_year=year.start_date.year
    )
    student = Student(
        school_id=school_id,
        academic_year_id=year.id,
        matricule=matricule,
        **payload.model_dump(exclude={"academic_year_id", "classroom_id"}),
    )
    try:
        db.add(student)
        db.flush()
        enrollment = Enrollment(
            school_id=school_id,
            student_id=student.id,
            academic_year_id=year.id,
            classroom_id=payload.classroom_id,
            status=EnrollmentStatus.ACTIVE,
        )
        db.add(enrollment)
        db.flush()
        account_user, account_password = ensure_student_account(db, student)
        log_audit(
            db,
            action="STUDENT_CREATED",
            entity="student",
            entity_id=str(student.id),
            user_id=manager.id,
            school_id=school_id,
            ip=_client_ip(request),
            after={
                "matricule": matricule,
                "classroom_id": str(payload.classroom_id),
                "student_account": True,
            },
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "STUDENT_EXISTS", "Cet élève existe déjà") from exc
    db.refresh(student)
    account = (
        StudentAccountOut(
            username=account_user.phone or student.matricule, password=account_password
        )
        if account_password
        else None
    )
    return _student_out(db, student, school_id, enrollment, account=account)


@router.get("/students", response_model=Paginated[StudentOut], summary="Lister les élèves")
def list_students(
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    include_archived: bool = False,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[StudentOut]:
    """Lister les élèves de l'école, archivés exclus par défaut."""
    statement = select(Student).where(Student.school_id == school_id)
    if not include_archived:
        statement = statement.where(Student.archived_at.is_(None))
    resultat = paginate(
        db, statement.order_by(Student.last_name, Student.first_name), page, page_size
    )
    return Paginated[StudentOut](
        items=[_student_out(db, s, school_id) for s in resultat.items],
        total=resultat.total,
        page=resultat.page,
        page_size=resultat.page_size,
    )


@router.get("/students/search", response_model=Paginated[StudentOut], summary="Rechercher un élève")
def search_students(
    q: Annotated[str, Query(min_length=1, max_length=100)],
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[StudentOut]:
    """Recherche rapide par nom, matricule ou téléphone d'un parent (F3.4)."""
    motif = f"%{q.strip()}%"
    statement = (
        select(Student)
        .distinct()
        .outerjoin(StudentGuardian, StudentGuardian.student_id == Student.id)
        .outerjoin(Guardian, Guardian.id == StudentGuardian.guardian_id)
        .where(
            Student.school_id == school_id,
            or_(
                Student.last_name.ilike(motif),
                Student.first_name.ilike(motif),
                Student.matricule.ilike(motif),
                Guardian.phone.ilike(motif),
            ),
        )
    )
    resultat = paginate(
        db, statement.order_by(Student.last_name, Student.first_name), page, page_size
    )
    return Paginated[StudentOut](
        items=[_student_out(db, s, school_id) for s in resultat.items],
        total=resultat.total,
        page=resultat.page,
        page_size=resultat.page_size,
    )


@router.post(
    "/students/import",
    response_model=StudentImportReport,
    summary="Importer des élèves depuis un CSV ou un fichier Excel",
)
async def import_students(
    fichier: Annotated[UploadFile, File(...)],
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    dry_run: Annotated[bool, Query()] = False,
) -> StudentImportReport:
    """Importer les élèves d'une année courante, avec rapport ligne par ligne."""
    brut = await fichier.read()
    nom = (fichier.filename or "").lower()
    is_xlsx = nom.endswith(".xlsx")
    contenu = ""
    if not is_xlsx:
        try:
            contenu = brut.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ApiError(400, "CSV_ENCODING", "Le fichier CSV doit être encodé en UTF-8") from exc

    year = db.scalar(
        select(AcademicYear).where(
            AcademicYear.school_id == school_id,
            AcademicYear.is_current.is_(True),
            AcademicYear.closed_at.is_(None),
        )
    )
    if year is None:
        raise ApiError(409, "NO_CURRENT_YEAR", "Aucune année scolaire courante n'est ouverte")

    classes = db.scalars(
        select(Classroom).where(
            Classroom.school_id == school_id, Classroom.academic_year_id == year.id
        )
    ).all()
    index: dict[str, list[Classroom]] = {}
    for salle in classes:
        index.setdefault(salle.name, []).append(salle)

    if is_xlsx:
        valides, erreurs, total = _parse_xlsx(brut, index)
    else:
        valides, erreurs, total = _parse_csv(contenu, index)
    if dry_run:
        matricules = preview_matricules(
            db,
            school_id=school_id,
            academic_year_id=year.id,
            start_year=year.start_date.year,
            count=len(valides),
        )
    else:
        matricules = allocate_matricules(
            db,
            school_id=school_id,
            academic_year_id=year.id,
            start_year=year.start_date.year,
            count=len(valides),
        )

    lignes: list[ImportLineOut] = []
    comptes: list[dict[str, str]] = []
    for ligne, matricule in zip(valides, matricules, strict=True):
        identifiant: UUID | None = None
        if not dry_run:
            eleve = Student(
                school_id=school_id,
                academic_year_id=year.id,
                matricule=matricule,
                last_name=ligne.last_name,
                first_name=ligne.first_name,
                birth_date=ligne.birth_date,
                sex=ligne.sex,
                status=ligne.status,
            )
            db.add(eleve)
            db.flush()
            enrollment = Enrollment(
                school_id=school_id,
                student_id=eleve.id,
                academic_year_id=year.id,
                classroom_id=ligne.classroom.id,
                status=EnrollmentStatus.ACTIVE,
            )
            db.add(enrollment)
            db.flush()
            compte, mdp = ensure_student_account(db, eleve)
            identifiant = eleve.id
            if mdp:
                comptes.append(
                    {
                        "matricule": matricule,
                        "username": compte.phone or matricule,
                        "password": mdp,
                        "name": f"{eleve.last_name} {eleve.first_name}".strip(),
                    }
                )
        lignes.append(
            ImportLineOut(
                line=ligne.line,
                matricule=matricule,
                last_name=ligne.last_name,
                first_name=ligne.first_name,
                classroom=ligne.classroom.name,
                status=ligne.status,
                id=identifiant,
            )
        )

    if not dry_run:
        log_audit(
            db,
            action="STUDENTS_IMPORTED",
            entity="student",
            user_id=manager.id,
            school_id=school_id,
            ip=_client_ip(request),
            after={"total": total, "created": len(lignes), "failed": total - len(valides)},
        )
        db.commit()

    return StudentImportReport(
        dry_run=dry_run,
        total=total,
        created=0 if dry_run else len(lignes),
        failed=total - len(valides),
        errors=erreurs,
        lines=lignes,
        accounts=[StudentAccountCreatedOut(**c) for c in comptes],
    )


@router.get(
    "/students/{student_id}/enrollments",
    response_model=Paginated[EnrollmentOut],
    summary="Lister les inscriptions d'un élève",
)
def list_student_enrollments(
    student_id: UUID,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[EnrollmentOut]:
    """Inscriptions d'un élève, dans la limite de son école."""
    student = _scoped(db, Student, student_id, school_id, "STUDENT_NOT_FOUND")
    statement = select(Enrollment).where(
        Enrollment.school_id == school_id, Enrollment.student_id == student.id
    )
    resultat = paginate(
        db, statement.order_by(Enrollment.created_at, Enrollment.id), page, page_size
    )
    return cast(Paginated[EnrollmentOut], resultat)


@router.post(
    "/students/{student_id}/enrollments",
    response_model=EnrollmentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Inscrire un élève",
)
def create_student_enrollment(
    student_id: UUID,
    payload: StudentEnrollmentCreate,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> Enrollment:
    """Créer une inscription depuis la fiche de l'élève."""
    return create_enrollment(
        EnrollmentCreate(student_id=student_id, **payload.model_dump()),
        db=db,
        manager=manager,
        school_id=school_id,
        _writable=_writable,
    )


@router.get("/students/{student_id}", response_model=StudentOut, summary="Lire un élève")
def get_student(
    student_id: UUID, db: DbSession, manager: Manager, school_id: SchoolId
) -> StudentOut:
    """Détail d'un élève de l'école courante."""
    student = _scoped(db, Student, student_id, school_id, "STUDENT_NOT_FOUND")
    return _student_out(db, student, school_id)


@router.patch("/students/{student_id}", response_model=StudentOut, summary="Modifier un élève")
def update_student(
    student_id: UUID,
    payload: StudentUpdate,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> StudentOut:
    """Modifier l'élève ; le matricule reste immuable."""
    student = _scoped(db, Student, student_id, school_id, "STUDENT_NOT_FOUND")
    data = payload.model_dump(exclude_unset=True)
    archive = data.pop("archive", None)
    before = {field: getattr(student, field) for field in data}
    for field, value in data.items():
        setattr(student, field, value)
    if archive is True:
        student.archived_at = datetime.now(UTC)
    if archive is False:
        student.archived_at = None
    log_audit(
        db,
        action="STUDENT_UPDATED",
        entity="student",
        entity_id=str(student.id),
        user_id=manager.id,
        school_id=school_id,
        ip=_client_ip(request),
        before=before,
        after={**data, **({"archived": archive} if archive is not None else {})},
    )
    db.commit()
    db.refresh(student)
    return _student_out(db, student, school_id)


@router.post(
    "/enrollments",
    response_model=EnrollmentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Inscrire un élève",
)
def create_enrollment(
    payload: EnrollmentCreate,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> Enrollment:
    """Créer l'inscription unique d'un élève pour une année."""
    student = _scoped(db, Student, payload.student_id, school_id, "STUDENT_NOT_FOUND")
    _scoped(db, AcademicYear, payload.academic_year_id, school_id, "YEAR_NOT_FOUND")
    _validated_classroom(db, payload.classroom_id, payload.academic_year_id, school_id)
    enrollment = Enrollment(
        school_id=school_id,
        student_id=student.id,
        **payload.model_dump(exclude={"student_id"}),
    )
    try:
        db.add(enrollment)
        db.flush()
        log_audit(
            db,
            action="ENROLLMENT_CREATED",
            entity="enrollment",
            entity_id=str(enrollment.id),
            user_id=manager.id,
            school_id=school_id,
            after={"student_id": str(student.id)},
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise ApiError(409, "ENROLLMENT_EXISTS", "Cet élève est déjà inscrit cette année") from exc
    db.refresh(enrollment)
    return enrollment


@router.get(
    "/enrollments", response_model=Paginated[EnrollmentOut], summary="Lister les inscriptions"
)
def list_enrollments(
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    student_id: UUID | None = None,
    academic_year_id: UUID | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> Paginated[EnrollmentOut]:
    """Lister les inscriptions avec filtres élève et année."""
    statement = select(Enrollment).where(Enrollment.school_id == school_id)
    if student_id is not None:
        statement = statement.where(Enrollment.student_id == student_id)
    if academic_year_id is not None:
        statement = statement.where(Enrollment.academic_year_id == academic_year_id)
    resultat = paginate(
        db, statement.order_by(Enrollment.created_at, Enrollment.id), page, page_size
    )
    return cast(Paginated[EnrollmentOut], resultat)


@router.patch(
    "/enrollments/{enrollment_id}", response_model=EnrollmentOut, summary="Modifier une inscription"
)
def update_enrollment(
    enrollment_id: UUID,
    payload: EnrollmentUpdate,
    request: Request,
    db: DbSession,
    manager: Manager,
    school_id: SchoolId,
    _writable: WritableSchool,
) -> Enrollment:
    """Changer de classe ou de statut d'inscription."""
    enrollment = _scoped(db, Enrollment, enrollment_id, school_id, "ENROLLMENT_NOT_FOUND")
    data = payload.model_dump(exclude_unset=True)
    if "classroom_id" in data:
        _validated_classroom(db, data["classroom_id"], enrollment.academic_year_id, school_id)
    before = {}
    for field in data:
        valeur = getattr(enrollment, field)
        before[field] = str(valeur) if isinstance(valeur, UUID) else valeur
    ancienne_classe_id = enrollment.classroom_id
    for field, value in data.items():
        setattr(enrollment, field, value)
    recalcule = False
    if "classroom_id" in data and data["classroom_id"] != ancienne_classe_id:
        ancienne_classe = db.get(Classroom, ancienne_classe_id)
        nouvelle_classe = db.get(Classroom, data["classroom_id"])
        if (
            ancienne_classe is not None
            and nouvelle_classe is not None
            and ancienne_classe.level_id != nouvelle_classe.level_id
        ):
            recalculate_unpaid(db, enrollment, school_id)
            recalcule = True
    log_audit(
        db,
        action="ENROLLMENT_UPDATED",
        entity="enrollment",
        entity_id=str(enrollment.id),
        user_id=manager.id,
        school_id=school_id,
        ip=_client_ip(request),
        before=before,
        after={
            **{
                key: str(value) if isinstance(value, UUID) else value for key, value in data.items()
            },
            "fees_recalculated": recalcule,
        },
    )
    if recalcule:
        log_audit(
            db,
            action="FEES_RECALCULATED",
            entity="enrollment",
            entity_id=str(enrollment.id),
            user_id=manager.id,
            school_id=school_id,
            ip=_client_ip(request),
            after={"reason": "classroom_level_changed"},
        )
    db.commit()
    db.refresh(enrollment)
    return enrollment
