"""Commandes d'administration (socle ; les commandes métier arrivent plus tard)."""

import argparse


def main() -> None:
    """Point d'entrée de `python -m app.cli`."""
    parser = argparse.ArgumentParser(description="Administration de la plateforme")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("seed", help="Données de démonstration (jalon M7)")
    subparsers.add_parser("create-superadmin", help="Premier compte (jalon M1)")
    args = parser.parse_args()

    if args.command == "seed":
        print("Jeu de données de démonstration : prévu au jalon M7.")
    elif args.command == "create-superadmin":
        print("Création du super-administrateur : prévue au jalon M1.")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
