"""Seed idempotent du découpage administratif togolais.

5 régions + 39 préfectures (source : decoupage administratif officiel).
Les communes (117 depuis la décentralisation 2019) sont laissées vides
en attendant un fichier de référence officiel.

Usage:
    flask seed-togo-admin
"""
import click
from flask.cli import with_appcontext

from extensions import db
from models import Region, Prefecture


# Code région : préfixe 2 lettres
TOGO_DIVISIONS = {
    "MAR": {
        "name": "Maritime",
        "prefectures": [
            ("MAR-GLF", "Golfe"),
            ("MAR-AGO", "Agoè-Nyivé"),
            ("MAR-LAC", "Lacs"),
            ("MAR-VOG", "Vo"),
            ("MAR-YOT", "Yoto"),
            ("MAR-ZIO", "Zio"),
            ("MAR-AVE", "Avé"),
            ("MAR-BKO", "Bas-Mono"),
        ],
    },
    "PLT": {
        "name": "Plateaux",
        "prefectures": [
            ("PLT-OGO", "Ogou"),
            ("PLT-AGN", "Agou"),
            ("PLT-AKE", "Akébou"),
            ("PLT-AML", "Amou"),
            ("PLT-AYE", "Anié"),
            ("PLT-DAN", "Danyi"),
            ("PLT-EST", "Est-Mono"),
            ("PLT-HAH", "Haho"),
            ("PLT-KLO", "Kloto"),
            ("PLT-KPL", "Kpélé"),
            ("PLT-MOY", "Moyen-Mono"),
            ("PLT-WAW", "Wawa"),
        ],
    },
    "CEN": {
        "name": "Centrale",
        "prefectures": [
            ("CEN-TCH", "Tchaoudjo"),
            ("CEN-BLT", "Blitta"),
            ("CEN-SOT", "Sotouboua"),
            ("CEN-MOI", "Mô"),
            ("CEN-TCJ", "Tchamba"),
        ],
    },
    "KAR": {
        "name": "Kara",
        "prefectures": [
            ("KAR-KOZ", "Kozah"),
            ("KAR-AS",  "Assoli"),
            ("KAR-BSR", "Bassar"),
            ("KAR-BNH", "Binah"),
            ("KAR-DKP", "Dankpen"),
            ("KAR-DOU", "Doufelgou"),
            ("KAR-KER", "Kéran"),
        ],
    },
    "SAV": {
        "name": "Savanes",
        "prefectures": [
            ("SAV-TON", "Tône"),
            ("SAV-CIN", "Cinkassé"),
            ("SAV-KPD", "Kpendjal"),
            ("SAV-KPO", "Kpendjal-Ouest"),
            ("SAV-OTI", "Oti"),
            ("SAV-OTS", "Oti-Sud"),
            ("SAV-TAN", "Tandjouaré"),
        ],
    },
}


@click.command("seed-togo-admin")
@with_appcontext
def seed_togo_admin():
    """Idempotent: insère les régions/préfectures manquantes, met à jour les noms."""
    region_count = 0
    prefecture_count = 0

    for region_code, region_data in TOGO_DIVISIONS.items():
        region = Region.query.filter_by(code=region_code).first()
        if region:
            if region.name != region_data["name"]:
                region.name = region_data["name"]
        else:
            region = Region(code=region_code, name=region_data["name"])
            db.session.add(region)
            db.session.flush()
            region_count += 1

        for pref_code, pref_name in region_data["prefectures"]:
            prefecture = Prefecture.query.filter_by(code=pref_code).first()
            if prefecture:
                if prefecture.name != pref_name or prefecture.region_id != region.id:
                    prefecture.name = pref_name
                    prefecture.region_id = region.id
            else:
                db.session.add(Prefecture(code=pref_code, name=pref_name, region_id=region.id))
                prefecture_count += 1

    db.session.commit()

    total_regions = Region.query.count()
    total_prefectures = Prefecture.query.count()

    click.echo(f"Régions     : +{region_count} créées (total {total_regions})")
    click.echo(f"Préfectures : +{prefecture_count} créées (total {total_prefectures})")
    click.echo("OK")
