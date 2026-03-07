from datetime import datetime, date
from extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    roles = db.Column(db.String(200), nullable=False, default="user")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    search_logs = db.relationship("SearchLog", backref="user", lazy="dynamic")
    api_keys = db.relationship("ApiKey", backref="user", lazy="dynamic")

    def get_roles(self):
        return [r.strip() for r in (self.roles or "").split(",") if r.strip()]

    def has_role(self, role):
        return role in self.get_roles()

    def has_any_role(self, *roles):
        return bool(set(self.get_roles()).intersection(roles))

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "is_active": self.is_active,
            "roles": self.get_roles(),
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ApiKey(db.Model):
    __tablename__ = "api_keys"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    key_hash = db.Column(db.String(256), nullable=False)
    prefix = db.Column(db.String(16), nullable=False, index=True)
    label = db.Column(db.String(200), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_used_at = db.Column(db.DateTime, nullable=True)
    expires_at = db.Column(db.DateTime, nullable=True)


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    action = db.Column(db.String(50), nullable=False)
    entity_type = db.Column(db.String(100), nullable=False)
    entity_id = db.Column(db.Integer, nullable=False)
    changes = db.Column(db.JSON, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class SearchLog(db.Model):
    __tablename__ = "search_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    module = db.Column(db.String(50), nullable=False)
    search_params = db.Column(db.JSON, nullable=False)
    result_count = db.Column(db.Integer, nullable=False)
    cached = db.Column(db.Boolean, nullable=False)
    ip_address = db.Column(db.String(45), nullable=True)
    searched_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class ActeMedical(db.Model):
    __tablename__ = "actes_medicaux"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    libelle = db.Column(db.String(500))
    statut = db.Column(db.String(50))
    article = db.Column(db.String(100))
    chapitre = db.Column(db.String(200))
    titre = db.Column(db.String(500))
    extra_info = db.Column(db.JSON)
    first_seen_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)


class ProduitPharmaceutique(db.Model):
    __tablename__ = "produits_pharmaceutiques"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    nom_commercial = db.Column(db.String(300))
    dci = db.Column(db.String(300))
    forme = db.Column(db.String(200))
    type_medicament = db.Column(db.String(100))
    dosage = db.Column(db.String(100))
    groupe_therapeutique = db.Column(db.String(200))
    type_emballage = db.Column(db.String(100))
    quantite = db.Column(db.String(50))
    statut = db.Column(db.String(50))
    extra_info = db.Column(db.JSON)
    first_seen_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)


class Tarif(db.Model):
    __tablename__ = "tarifs"

    id = db.Column(db.Integer, primary_key=True)
    entity_type = db.Column(db.String(20), nullable=False)
    entity_code = db.Column(db.String(20), nullable=False, index=True)
    type_prestataire = db.Column(db.String(100), nullable=True)
    base_remboursement = db.Column(db.Numeric)
    taux_remboursement = db.Column(db.String(10))
    part_inam = db.Column(db.Numeric)
    part_assure = db.Column(db.Numeric)
    date_debut = db.Column(db.Date, nullable=False)
    date_fin = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)

    __table_args__ = (
        db.UniqueConstraint(
            "entity_type", "entity_code", "type_prestataire", "date_debut",
            name="uq_tarif_entity_prestataire_date"
        ),
        db.Index("ix_tarif_active", "entity_type", "entity_code", "date_fin"),
    )


class SejourHospitalier(db.Model):
    __tablename__ = "sejours_hospitaliers"

    id = db.Column(db.Integer, primary_key=True)
    type_prestataire = db.Column(db.String(100), nullable=False, index=True)
    salle_hospitalisation = db.Column(db.String(200), nullable=False)
    libelle_duree_sejour = db.Column(db.String(100), nullable=False)
    jour_debut = db.Column(db.Integer, nullable=False)
    jour_fin = db.Column(db.Integer, nullable=True)  # -1 = unlimited
    base_remboursement = db.Column(db.Numeric, nullable=False)
    taux_prise_en_charge = db.Column(db.Numeric, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)

    __table_args__ = (
        db.UniqueConstraint(
            "type_prestataire", "salle_hospitalisation", "libelle_duree_sejour",
            name="uq_sejour_prestataire_salle_duree"
        ),
    )


class Prestataire(db.Model):
    __tablename__ = "prestataires"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    reference = db.Column(db.String(50), nullable=True)
    nom = db.Column(db.String(500), nullable=False)
    type_prestataire = db.Column(db.String(200), nullable=True)
    secteur = db.Column(db.String(100), nullable=True)
    niveau_soins = db.Column(db.String(200), nullable=True)
    region = db.Column(db.String(200), nullable=True)
    district_sanitaire = db.Column(db.String(200), nullable=True)
    statut = db.Column(db.String(100), nullable=True)
    actif = db.Column(db.Boolean, default=True, nullable=False)
    can_do_polyvalent_rea = db.Column(db.Boolean, default=False, nullable=False)
    telephone = db.Column(db.String(100), nullable=True)
    email = db.Column(db.String(200), nullable=True)
    adresse = db.Column(db.Text, nullable=True)
    numero_employeur = db.Column(db.String(100), nullable=True)
    banque = db.Column(db.String(200), nullable=True)
    numero_compte = db.Column(db.String(100), nullable=True)
    agence_code = db.Column(db.String(50), nullable=True)
    agence_nom = db.Column(db.String(200), nullable=True)
    extra_info = db.Column(db.JSON)
    first_seen_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)


class Prescripteur(db.Model):
    __tablename__ = "prescripteurs"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    nom = db.Column(db.Text, nullable=False)
    prenom = db.Column(db.Text, nullable=True)
    specialite = db.Column(db.Text, nullable=True, index=True)
    corps = db.Column(db.Text, nullable=True, index=True)
    telephone = db.Column(db.Text, nullable=True)
    telephone2 = db.Column(db.Text, nullable=True)
    email = db.Column(db.Text, nullable=True)
    adresse = db.Column(db.Text, nullable=True)
    fax = db.Column(db.Text, nullable=True)
    num_carte_identite = db.Column(db.Text, nullable=True)
    statut = db.Column(db.Integer, nullable=True, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)


class TypePrestataire(db.Model):
    __tablename__ = "types_prestataire"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(200), unique=True, nullable=False, index=True)
    niveau_soins = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class Patient(db.Model):
    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)
    amu_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(200))
    last_name = db.Column(db.String(200))
    full_name = db.Column(db.String(500))
    birth_date = db.Column(db.Date, nullable=True)
    birth_place = db.Column(db.String(200))
    sex = db.Column(db.String(1))
    phone = db.Column(db.String(50))
    email = db.Column(db.String(200))
    address = db.Column(db.Text)
    citizenship = db.Column(db.String(100), default="TOGO")

    # Classification / Regime
    regime = db.Column(db.String(20), nullable=False, default="cnss", index=True)
    is_tns = db.Column(db.Boolean, default=False)
    branch = db.Column(db.String(100))
    branch_code = db.Column(db.String(50))
    profile = db.Column(db.String(100))
    profile_code = db.Column(db.String(50))
    amu_profile = db.Column(db.String(100))
    member_type = db.Column(db.String(50))

    # Carte / Assurance
    card_number = db.Column(db.String(50))
    card_type = db.Column(db.String(5))
    insurance_number = db.Column(db.String(50), index=True)
    employer_number = db.Column(db.String(50))
    employer_name = db.Column(db.String(300))

    # Assure principal (pour les ayants droit)
    main_insured_name = db.Column(db.String(300))
    main_insured_card_number = db.Column(db.String(50))

    # Famille
    family_id = db.Column(db.Integer, nullable=True)
    relation = db.Column(db.String(50))
    relation_code = db.Column(db.String(20))

    # Statut
    active = db.Column(db.Boolean, default=True)
    is_deceased = db.Column(db.Boolean, default=False)
    is_compliant = db.Column(db.Boolean, default=False)
    state = db.Column(db.String(50))
    state_code = db.Column(db.String(20))

    # Medical
    blood_type = db.Column(db.String(5))
    medical_history = db.Column(db.Text)

    # Sync
    sync_status = db.Column(db.String(20), default="pending")
    last_sync_date = db.Column(db.DateTime, nullable=True)
    source_instance = db.Column(db.String(100), nullable=True, index=True)

    # Extra
    extra_info = db.Column(db.JSON)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)


class Subscriber(db.Model):
    __tablename__ = "subscribers"

    id = db.Column(db.Integer, primary_key=True)
    reply_exchange = db.Column(db.String(255), nullable=False, index=True)
    entity_type = db.Column(db.String(100), nullable=False)
    registered_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_notified_at = db.Column(db.DateTime, nullable=True)
    active = db.Column(db.Boolean, default=True, nullable=False)

    __table_args__ = (
        db.UniqueConstraint("reply_exchange", "entity_type", name="uq_subscriber_exchange_entity"),
    )


class ConsumerState(db.Model):
    __tablename__ = "consumer_state"

    id = db.Column(db.Integer, primary_key=True)
    module = db.Column(db.String(50), unique=True, nullable=False)
    current_prefix = db.Column(db.String(5), nullable=False, default="A")
    current_offset = db.Column(db.Integer, nullable=False, default=0)
    last_run_at = db.Column(db.DateTime, nullable=True)
    total_processed = db.Column(db.Integer, nullable=False, default=0)
    cycle_count = db.Column(db.Integer, nullable=False, default=0)
