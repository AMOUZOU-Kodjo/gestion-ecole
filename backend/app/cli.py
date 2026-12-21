"""Commandes d'administration."""

import argparse
import getpass
from uuid import UUID

from sqlalchemy import select

from app.core.config import settings
from app.core.roles import Role
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.school import School
from app.models.user import User
from app.seeding import seed_demo


def create_superadmin(full_name: str, email: str, phone: str | None, password: str) -> None:
    """Créer le premier compte : aucun compte par défaut dans le dépôt."""
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == email)) is not None:
            raise SystemExit(f"Un compte utilise déjà l'e-mail {email}")
        admin = User(
            school_id=None,
            full_name=full_name,
            email=email,
            phone=phone,
            password_hash=hash_password(password),
            role=Role.SUPER_ADMIN,
        )
        db.add(admin)
        db.commit()
        print(f"Super-administrateur créé : {email}")


def create_school_director(
    full_name: str, email: str, phone: str | None, password: str, school_id: UUID
) -> None:
    """Créer le premier directeur d'une école, sans changer les droits de l'API."""
    with SessionLocal() as db:
        if db.get(School, school_id) is None:
            raise SystemExit(f"École introuvable : {school_id}")
        if db.scalar(select(User).where(User.email == email)) is not None:
            raise SystemExit(f"Un compte utilise déjà l'e-mail {email}")
        if phone and db.scalar(select(User).where(User.phone == phone)) is not None:
            raise SystemExit(f"Un compte utilise déjà le téléphone {phone}")
        director = User(
            school_id=school_id,
            full_name=full_name,
            email=email,
            phone=phone,
            password_hash=hash_password(password),
            role=Role.DIRECTOR,
        )
        db.add(director)
        db.commit()
        print(f"Directeur créé : {email}")


def seed_demo_data(*, force: bool = False) -> None:
    """Créer le jeu de démonstration, sans toucher aux autres données."""
    if settings.app_env == "production" and not force:
        raise SystemExit(
            "Refus de créer des données de démonstration en production. "
            "Utilisez --force uniquement sur une base de test."
        )
    with SessionLocal() as db:
        cree = seed_demo(db)
    if cree:
        print("Jeu de données de démonstration créé.")
    else:
        print("Jeu de données de démonstration déjà présent : aucune modification.")


def main() -> None:
    """Point d'entrée de `python -m app.cli`."""
    parser = argparse.ArgumentParser(description="Administration de la plateforme")
    subparsers = parser.add_subparsers(dest="command")

    seed = subparsers.add_parser("seed", help="Données de démonstration")
    seed.add_argument(
        "--force", action="store_true", help="Autoriser l'exécution en environnement production"
    )
    seed.set_defaults(handler=lambda args: seed_demo_data(force=args.force))

    admin = subparsers.add_parser("create-superadmin", help="Créer le premier compte")
    admin.add_argument("--full-name", required=True)
    admin.add_argument("--email", required=True)
    admin.add_argument("--phone")
    admin.add_argument("--password", help="Laisser vide pour une saisie masquée")
    admin.set_defaults(
        handler=lambda args: create_superadmin(
            args.full_name,
            args.email,
            args.phone,
            args.password or getpass.getpass("Mot de passe : "),
        )
    )

    director = subparsers.add_parser("create-director", help="Créer le directeur d'une école")
    director.add_argument("--full-name", required=True)
    director.add_argument("--email", required=True)
    director.add_argument("--phone")
    director.add_argument("--school-id", required=True, type=UUID)
    director.add_argument("--password", help="Laisser vide pour une saisie masquée")
    director.set_defaults(
        handler=lambda args: create_school_director(
            args.full_name,
            args.email,
            args.phone,
            args.password or getpass.getpass("Mot de passe : "),
            args.school_id,
        )
    )

    args = parser.parse_args()
    if not hasattr(args, "handler"):
        parser.print_help()
        return
    args.handler(args)


if __name__ == "__main__":
    main()
