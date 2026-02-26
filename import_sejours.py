"""
Import séjours hospitaliers data from Excel file into PostgreSQL.
Usage: python import_sejours.py [path_to_excel]
"""

import sys
import openpyxl
from app import create_app
from extensions import db
from models import SejourHospitalier

DEFAULT_PATH = "data/Séjour_CategorieChambre_AMU.xlsx"


def run_sejours_import(excel_path: str):
    """Import séjours from Excel. Must be called within app context.
    Returns dict with import stats."""
    wb = openpyxl.load_workbook(excel_path)
    ws = wb["Table1"]

    rows = list(ws.iter_rows(min_row=2, values_only=True))

    deleted = SejourHospitalier.query.delete()

    count = 0
    for row in rows:
        type_prestataire, salle, libelle_duree, debut, fin, base_remb, taux = row

        if not type_prestataire or not salle:
            continue

        sejour = SejourHospitalier(
            type_prestataire=str(type_prestataire).strip(),
            salle_hospitalisation=str(salle).strip(),
            libelle_duree_sejour=str(libelle_duree).strip(),
            jour_debut=int(debut),
            jour_fin=int(fin) if fin and int(fin) != -1 else None,
            base_remboursement=float(base_remb) if base_remb else 0,
            taux_prise_en_charge=float(taux) if taux else 0,
        )
        db.session.add(sejour)
        count += 1

    db.session.commit()
    return {"imported": count, "deleted": deleted, "total": SejourHospitalier.query.count()}


def import_sejours(excel_path: str):
    app = create_app()
    with app.app_context():
        result = run_sejours_import(excel_path)
        print(f"Imported {result['imported']} séjours (deleted {result['deleted']}, total: {result['total']})")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PATH
    import_sejours(path)
