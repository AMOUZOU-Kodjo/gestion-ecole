"""Générer `docs/API.md` à partir du schéma OpenAPI de l'application."""

from pathlib import Path

from app.main import app

RACINE = Path(__file__).resolve().parents[2]
SORTIE = RACINE / "docs" / "API.md"


def generer_markdown() -> str:
    """Construire la documentation à partir du schéma OpenAPI."""
    schema = app.openapi()
    lignes = [
        "# API — référence",
        "",
        "> Ce fichier est généré depuis `/openapi.json` par `make api-docs`.",
        "> Ne pas le modifier à la main.",
        "",
        f"**Titre :** {schema['info']['title']}  ",
        f"**Version :** {schema['info']['version']}  ",
        "**Préfixe métier :** `/api/v1` (la route `/health` reste à la racine).",
        "",
        "## Routes disponibles",
        "",
        "| Méthode | Chemin | Résumé |",
        "| --- | --- | --- |",
    ]

    for chemin, operations in sorted(schema["paths"].items()):
        for methode, operation in sorted(operations.items()):
            resume = str(operation.get("summary", "")).replace("|", "\\|")
            lignes.append(f"| {methode.upper()} | `{chemin}` | {resume} |")

    lignes.extend(
        [
            "",
            "## Convention d'erreur",
            "",
            "```json",
            "{",
            '  "error": {',
            '    "code": "CODE_STABLE",',
            '    "message": "Message en français",',
            '    "details": {}',
            "  }",
            "}",
            "```",
            "",
            "Codes HTTP utilisés : 400, 401, 403, 404, 409, 422.",
            "",
            "## État des jalons",
            "",
            "M0 : socle technique (configuration, `/health`, format d'erreur).",
            "M1 : authentification, rôles, multi-écoles, audit, `/health/db`.",
            "M2 : structure scolaire, élèves, parents, import CSV avec rapport ligne par ligne.",
            "M3 : frais, barèmes, échéanciers idempotents et remises (arrondi entier).",
            "M4 : paiements, imputation, reçus numérotés vérifiables, annulation et clôture.",
            "M5 : impayés filtrables, relances et modèles de messages, promesses de paiement, "
            "tableau de bord du directeur et exports CSV/XLSX/PDF.",
            "M6 à M7 : ajout progressif des routes décrites dans `SKILL.md` §8.",
        ]
    )
    return "\n".join(lignes) + "\n"


def main() -> None:
    """Écrire le fichier de documentation."""
    SORTIE.write_text(generer_markdown(), encoding="utf-8")
    print(f"Documentation générée : {SORTIE}")


if __name__ == "__main__":
    main()
