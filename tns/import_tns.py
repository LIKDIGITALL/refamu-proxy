"""TNS Référentiel — CLI import script.

Usage standalone:
    python -m tns.import_tns [--file-type all|hospitalisation|labo|non-ionisants|produits|specifiques]

Also registered as a Flask CLI command:
    flask import-tns --file-type all
"""

import os
import logging

logger = logging.getLogger(__name__)

# Default file mapping (relative to working directory)
TNS_DEFAULT_FILES = {
    "hospitalisation": "data/tns/ACTES HOSPITALISATION TNS AMU CNSS_VF Validée 15 01 2026.xlsx",
    "labo": "data/tns/ACTES LABO -IMAGERIE- SI-CONSULT TNS AMU CNSS_VF Validée 15 01 2026.xlsx",
    "non-ionisants": "data/tns/ACTES_NON_IONISANTS TNS AMU CNSS_VF Validée 15 01 2026.xlsx",
    "produits": "data/tns/LISTE DES PRODUITS DE SANTE REMBOURSABLES TNS AMU_VF Validée 15 01 2026.xlsx",
    "specifiques": "data/tns/BASES_DE_REMBOURSEMENT OXYGENO REA TNS AMU CNSS_VF Validée 15 01 2026.docx",
}


def run_import(file_type: str = "all"):
    """Run TNS data import inside a Flask app context."""
    from tns.import_service import ImportService

    svc = ImportService()
    results = {}

    importers = {
        "hospitalisation": ("hospitalisation", svc.import_hospitalisation),
        "labo": ("labo", svc.import_labo_imagerie),
        "non-ionisants": ("non-ionisants", svc.import_non_ionisants),
        "produits": ("produits", svc.import_produits_sante),
        "specifiques": ("specifiques", svc.import_actes_specifiques),
    }

    targets = importers.keys() if file_type == "all" else [file_type]

    for key in targets:
        if key not in importers:
            logger.warning(f"Unknown file type: {key}")
            continue

        label, fn = importers[key]
        fpath = TNS_DEFAULT_FILES.get(key)

        if not fpath or not os.path.exists(fpath):
            logger.warning(f"[{label}] File not found: {fpath}")
            results[label] = {"success": False, "error": "File not found"}
            continue

        logger.info(f"[{label}] Importing from {fpath} ...")
        try:
            result = fn(fpath)
            results[label] = result
            logger.info(f"[{label}] Done: {result}")
        except Exception as e:
            logger.error(f"[{label}] Error: {e}")
            results[label] = {"success": False, "error": str(e)}

    return results


def register_cli(app):
    """Register the import-tns CLI command on a Flask app."""
    import click

    @app.cli.command("import-tns")
    @click.option(
        "--file-type",
        type=click.Choice(["all", "hospitalisation", "labo", "non-ionisants", "produits", "specifiques"]),
        default="all",
        help="Type of file to import (default: all)",
    )
    def import_tns_cmd(file_type):
        """Import TNS referential data from Excel/Word files."""
        logging.basicConfig(level=logging.INFO)
        results = run_import(file_type)
        for label, result in results.items():
            status = "OK" if result.get("success") else "FAIL"
            click.echo(f"  {label}: {status} — {result}")


if __name__ == "__main__":
    import sys
    from app import create_app

    logging.basicConfig(level=logging.INFO)
    ft = sys.argv[1] if len(sys.argv) > 1 else "all"

    app = create_app()
    with app.app_context():
        run_import(ft)
