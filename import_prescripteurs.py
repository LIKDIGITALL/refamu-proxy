"""
Import prescripteurs from Excel file into PostgreSQL.

Usage:
    python import_prescripteurs.py [--file path/to/file.xlsx]

Default file: data/BasePrescripteurs_18022024_INAM.xlsx
"""

import sys
import argparse
from datetime import datetime

import openpyxl
from app import create_app
from extensions import db
from models import Prescripteur


def run_prescripteurs_import(filepath: str):
    """Import prescripteurs from Excel. Must be called within app context.
    Returns dict with import stats."""
    wb = openpyxl.load_workbook(filepath, read_only=True)
    ws = wb.worksheets[0]

    rows = list(ws.iter_rows(min_row=2, values_only=True))
    total = len(rows)
    created = 0
    updated = 0
    skipped = 0

    for i, row in enumerate(rows):
        code = str(row[0]).strip() if row[0] else None
        if not code:
            skipped += 1
            continue

        nom = str(row[1]).strip() if row[1] else ""
        prenom = str(row[2]).strip() if row[2] else None
        specialite = str(row[3]).strip() if row[3] else None
        corps = str(row[4]).strip() if row[4] else None
        telephone = str(row[5]).strip() if row[5] else None
        telephone2 = str(row[6]).strip() if row[6] else None
        email = str(row[7]).strip() if row[7] else None
        adresse = str(row[8]).strip() if row[8] else None
        fax = str(row[9]).strip() if row[9] else None
        num_carte = str(row[10]).strip() if row[10] else None
        statut = int(float(row[11])) if row[11] is not None else 0

        # Clean up telephone2 if it's a float
        if telephone2 and telephone2.replace('.', '').replace('0', '').strip() == '':
            pass
        elif telephone2:
            try:
                val = float(telephone2)
                telephone2 = str(int(val))
            except (ValueError, OverflowError):
                pass

        # Skip invalid emails
        if email and email.upper() in ('INCONNU', 'NEANT', 'RAS', 'NONE', ''):
            email = None

        existing = Prescripteur.query.filter_by(code=code).first()
        if existing:
            existing.nom = nom
            existing.prenom = prenom
            existing.specialite = specialite
            existing.corps = corps
            existing.telephone = telephone
            existing.telephone2 = telephone2
            existing.email = email
            existing.adresse = adresse
            existing.fax = fax
            existing.num_carte_identite = num_carte
            existing.statut = statut
            updated += 1
        else:
            p = Prescripteur(
                code=code,
                nom=nom,
                prenom=prenom,
                specialite=specialite,
                corps=corps,
                telephone=telephone,
                telephone2=telephone2,
                email=email,
                adresse=adresse,
                fax=fax,
                num_carte_identite=num_carte,
                statut=statut,
                created_at=datetime.utcnow(),
            )
            db.session.add(p)
            created += 1

        if (i + 1) % 500 == 0:
            db.session.commit()

    db.session.commit()
    return {
        "created": created,
        "updated": updated,
        "skipped": skipped,
        "total_rows": total,
        "total_in_db": Prescripteur.query.count(),
    }


def import_prescripteurs(filepath: str):
    """Import prescripteurs from Excel file."""
    app = create_app()
    with app.app_context():
        result = run_prescripteurs_import(filepath)
        print(f"Done! Created: {result['created']}, Updated: {result['updated']}, Skipped: {result['skipped']}")
        print(f"Total prescripteurs in DB: {result['total_in_db']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import prescripteurs from Excel")
    parser.add_argument(
        "--file",
        default="data/BasePrescripteurs_18022024_INAM.xlsx",
        help="Path to Excel file",
    )
    args = parser.parse_args()
    import_prescripteurs(args.file)
