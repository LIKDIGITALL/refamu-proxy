# Modèles de Données

## Overview

REFAMU Server utilise SQLAlchemy avec PostgreSQL. Voici les principaux modèles.

## Modèles Principaux

### Patient

```python
class Patient(db.Model):
    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)
    amu_number = db.Column(db.String(20), unique=True)  # Numéro unique patient
    first_name = db.Column(db.String(200))
    last_name = db.Column(db.String(200))
    full_name = db.Column(db.String(500))
    birth_date = db.Column(db.Date)
    birth_place = db.Column(db.String(200))
    sex = db.Column(db.String(1))  # M/F
    phone = db.Column(db.String(50))
    email = db.Column(db.String(200))
    address = db.Column(db.Text)
    citizenship = db.Column(db.String(100))

    # Classification / Regime
    regime = db.Column(db.String(20))  # cnss, tns, inam
    is_tns = db.Column(db.Boolean)
    branch = db.Column(db.String(100))
    branch_code = db.Column(db.String(50))
    profile = db.Column(db.String(100))
    profile_code = db.Column(db.String(50))
    amu_profile = db.Column(db.String(100))
    member_type = db.Column(db.String(50))

    # Carte / Assurance
    card_number = db.Column(db.String(50))
    card_type = db.Column(db.String(5))
    insurance_number = db.Column(db.String(50))
    employer_number = db.Column(db.String(50))
    employer_name = db.Column(db.String(200))

    # Statut
    active = db.Column(db.Boolean, default=True)
    is_compliant = db.Column(db.Boolean, default=True)
    is_deceased = db.Column(db.Boolean, default=False)

    # Metadata
    sync_status = db.Column(db.String(20))  # pending, synced, failed
    last_sync_date = db.Column(db.DateTime)
    source_instance = db.Column(db.String(100))  # cardamu-tns, cardamu-cnss, etc.

    # Audit
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime)
```

### ActeMedical

```python
class ActeMedical(db.Model):
    __tablename__ = "acte_medicals"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    libelle = db.Column(db.String(500))
    libelle_long = db.Column(db.Text)
    chapitre = db.Column(db.String(20))  # Chapitre CIM
    titre = db.Column(db.String(100))  # Titre/Groupe
    article = db.Column(db.String(50))  # Article
    statut = db.Column(db.String(20), default="active")

    # Regime
    regime = db.Column(db.String(20), default="cnss")

    # Metadata
    extra_info = db.Column(db.JSON)
    first_seen_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Publish workflow
    publish_status = db.Column(db.String(20), default="pending")  # pending, published, failed
    published_at = db.Column(db.DateTime)
```

### ProduitPharmaceutique

```python
class ProduitPharmaceutique(db.Model):
    __tablename__ = "produit_pharmaceutiques"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    libelle = db.Column(db.String(500))
    libelle_long = db.Column(db.Text)
    forme = db.Column(db.String(100))  # Comprimé, Sirop, etc.
    dosage = db.Column(db.String(100))
    unite = db.Column(db.String(50))  # mg, ml, etc.
    classe = db.Column(db.String(100))  # Classe thérapeutique
    chapitre = db.Column(db.String(20))

    # Regime
    regime = db.Column(db.String(20), default="cnss")

    # Metadata
    extra_info = db.Column(db.JSON)
    first_seen_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Publish workflow
    publish_status = db.Column(db.String(20), default="pending")
```

### Prestataire

```python
class Prestataire(db.Model):
    __tablename__ = "prestataires"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    type_prestataire = db.Column(db.String(50))

    # Contact
    phone = db.Column(db.String(50))
    email = db.Column(db.String(200))
    address = db.Column(db.Text)

    # Géographie
    region = db.Column(db.String(100))
    prefecture = db.Column(db.String(100))

    # Statut
    active = db.Column(db.Boolean, default=True)

    # Metadata
    sync_status = db.Column(db.String(20))
    last_sync_date = db.Column(db.DateTime)
```

### Prescripteur

```python
class Prescripteur(db.Model):
    __tablename__ = "prescripteurs"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    first_name = db.Column(db.String(100))
    specialty = db.Column(db.String(100))  # Spécialité

    # Contact
    phone = db.Column(db.String(50))
    email = db.Column(db.String(200))

    # Statut
    active = db.Column(db.Boolean, default=True)
```

### Disease (ICD-10/ICD-11)

```python
class Disease(db.Model):
    __tablename__ = "diseases"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(500), nullable=False)
    description = db.Column(db.Text)

    # ICD Version
    icd_version = db.Column(db.String(10))  # icd10, icd11
    icd_year = db.Column(db.Integer)

    # Statut
    active = db.Column(db.Boolean, default=True)
    is_longterm = db.Column(db.Boolean, default=False)  # Maladie chronique

    # Metadata
    first_seen_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow)
```

### AldRef

```python
class AldRef(db.Model):
    __tablename__ = "ald_refs"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(500), nullable=False)
    active = db.Column(db.Boolean, default=True)
    is_longterm = db.Column(db.Boolean, default=True)

    # Lien vers disease
    disease_code = db.Column(db.String(20), db.ForeignKey("diseases.code"))
    disease = db.relationship("Disease")

    # Metadata
    extra_info = db.Column(db.JSON)
    first_seen_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow)
```

## Modèles de Configuration

### RegimeConfig

Configuration des régimes (CNSS, TNS, INAM).

### InstanceFilter

Filtrage des instances pour la distribution des patients.

### CardamuDBConfig

Configuration des connexions DB directes vers CARDAMU.
