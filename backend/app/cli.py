"""Commandes d'administration."""

import argparse
import getpass

from sqlalchemy import select

from app.core.roles import Role
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.user import User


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


def main() -> None:
    """Point d'entrée de `python -m app.cli`."""
    parser = argparse.ArgumentParser(description="Administration de la plateforme")
    subparsers = parser.add_subparsers(dest="command")

    seed = subparsers.add_parser("seed", help="Données de démonstration (jalon M7)")
    seed.set_defaults(handler=lambda args: print("Jeu de données de démonstration : prévu au M7."))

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

    args = parser.parse_args()
    if not hasattr(args, "handler"):
        parser.print_help()
        return
    args.handler(args)


if __name__ == "__main__":
    main()
