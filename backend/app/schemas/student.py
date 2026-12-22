"""Schémas des élèves, inscriptions et parents."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.core.structure import EnrollmentStatus, StudentStatus
from app.schemas.auth import StrictModel


class StudentCreate(StrictModel):
    """Création d'un élève avec son inscription initiale."""

    academic_year_id: UUID
    classroom_id: UUID
    last_name: str = Field(min_length=1, max_length=120)
    first_name: str = Field(min_length=1, max_length=120)
    birth_date: date | None = None
    sex: str | None = Field(default=None, max_length=10)
    status: StudentStatus = StudentStatus.ENROLLED


class StudentUpdate(StrictModel):
    """Modification partielle ; le matricule n'est jamais modifiable."""

    last_name: str | None = Field(default=None, min_length=1, max_length=120)
    first_name: str | None = Field(default=None, min_length=1, max_length=120)
    birth_date: date | None = None
    sex: str | None = Field(default=None, max_length=10)
    status: StudentStatus | None = None
    archive: bool | None = None


class StudentAccountOut(StrictModel):
    username: str
    password: str


class StudentOut(BaseModel):
    """Élève renvoyé par l'API (aucune suppression physique)."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    academic_year_id: UUID
    matricule: str
    last_name: str
    first_name: str
    birth_date: date | None
    sex: str | None
    status: StudentStatus
    archived_at: datetime | None
    classroom_id: UUID | None = None
    classroom_name: str | None = None
    level_id: UUID | None = None
    level_name: str | None = None
    account: StudentAccountOut | None = None


class EnrollmentCreate(StrictModel):
    """Inscription d'un élève existant dans une classe."""

    student_id: UUID
    academic_year_id: UUID
    classroom_id: UUID
    status: EnrollmentStatus = EnrollmentStatus.ACTIVE


class StudentEnrollmentCreate(StrictModel):
    """Inscription d'un élève depuis sa fiche ; l'élève vient de l'URL."""

    academic_year_id: UUID
    classroom_id: UUID
    status: EnrollmentStatus = EnrollmentStatus.ACTIVE


class EnrollmentUpdate(StrictModel):
    """Changement de classe ou de statut d'inscription."""

    classroom_id: UUID | None = None
    status: EnrollmentStatus | None = None


class EnrollmentOut(BaseModel):
    """Inscription renvoyée par l'API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    student_id: UUID
    academic_year_id: UUID
    classroom_id: UUID
    status: EnrollmentStatus


class GuardianCreate(StrictModel):
    """Création d'un parent ou tuteur."""

    full_name: str = Field(min_length=1, max_length=200)
    phone: str = Field(min_length=1, max_length=30)
    is_whatsapp: bool = False
    email: str | None = Field(default=None, max_length=255)


class GuardianUpdate(StrictModel):
    """Modification partielle d'un parent."""

    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    phone: str | None = Field(default=None, min_length=1, max_length=30)
    is_whatsapp: bool | None = None
    email: str | None = Field(default=None, max_length=255)


class GuardianOut(BaseModel):
    """Parent renvoyé par l'API."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    full_name: str
    phone: str
    is_whatsapp: bool
    email: str | None


class StudentGuardianCreate(StrictModel):
    """Lien entre un élève et un parent."""

    guardian_id: UUID
    relationship: str | None = Field(default=None, max_length=50)
    is_primary: bool = False


class AccountCredentialsOut(StrictModel):
    username: str
    password: str


class StudentGuardianOut(BaseModel):
    """Lien renvoyé par l'API, avec le parent incorporé."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    school_id: UUID
    student_id: UUID
    guardian_id: UUID
    relationship: str | None
    is_primary: bool
    account: AccountCredentialsOut | None = None


class ImportLineError(BaseModel):
    """Erreur d'une ligne du CSV d'import."""

    line: int
    field: str
    code: str
    message: str


class ImportLineOut(BaseModel):
    """Élève importé ou simulé, avec son matricule."""

    line: int
    matricule: str
    last_name: str
    first_name: str
    classroom: str
    status: StudentStatus
    id: UUID | None = None


class StudentAccountCreatedOut(BaseModel):
    matricule: str
    name: str
    username: str
    password: str


class StudentImportReport(BaseModel):
    """Rapport ligne par ligne d'un import (D009, P014)."""

    dry_run: bool
    total: int
    created: int
    failed: int
    errors: list[ImportLineError]
    lines: list[ImportLineOut]
    accounts: list[StudentAccountCreatedOut] = []
