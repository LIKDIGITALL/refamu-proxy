from datetime import datetime, date
from extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    roles = db.Column(db.String(200), nullable=False, default="user")
    permissions = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    search_logs = db.relationship("SearchLog", backref="user", lazy="dynamic")
    api_keys = db.relationship("ApiKey", backref="user", lazy="dynamic")

    def get_roles(self):
        return [r.strip() for r in (self.roles or "").split(",") if r.strip()]

    def has_role(self, role):
        return role in self.get_roles()

    def has_any_role(self, *roles):
        return bool(set(self.get_roles()).intersection(roles))

    def get_permissions(self):
        return [p.strip() for p in (self.permissions or "").split(",") if p.strip()]

    def has_permission(self, perm):
        if self.has_role("admin"):
            return True
        return perm in self.get_permissions()

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "is_active": self.is_active,
            "roles": self.get_roles(),
            "permissions": self.get_permissions(),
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
    type_commodite = db.Column(db.String(50), nullable=True, index=True)
    room_min = db.Column(db.Integer, nullable=True)
    room_max = db.Column(db.Integer, nullable=True)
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
    amu_number = db.Column(db.String(100), unique=True, nullable=False, index=True)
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

    # Géolocalisation (découpage administratif togolais)
    region = db.Column(db.String(100), index=True)
    prefecture = db.Column(db.String(100), index=True)
    commune = db.Column(db.String(100), index=True)
    ville = db.Column(db.String(100))
    quartier = db.Column(db.String(150))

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
    main_insured_address = db.Column(db.Text)
    main_insured_region = db.Column(db.String(100), index=True)
    main_insured_prefecture = db.Column(db.String(100), index=True)
    main_insured_commune = db.Column(db.String(100), index=True)
    main_insured_city = db.Column(db.String(100))
    main_insured_quartier = db.Column(db.String(150))
    main_insured_country = db.Column(db.String(100), default="TOGO")
    main_insured_phone = db.Column(db.String(50))
    main_insured_latitude = db.Column(db.String(50))
    main_insured_longitude = db.Column(db.String(50))
    main_insured_location_source = db.Column(db.String(100))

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

    # Eligibilite TNS
    eligibility_state = db.Column(db.String(50), nullable=True)
    eligibility_block_reason = db.Column(db.Text, nullable=True)
    eligibility_reason = db.Column(db.Text, nullable=True)
    eligibility_checked_at = db.Column(db.DateTime, nullable=True)
    deactivation_reason = db.Column(db.Text, nullable=True)
    subscription_status = db.Column(db.String(50), nullable=True)
    subscription_end_date = db.Column(db.Date, nullable=True)
    supplementary_status = db.Column(db.String(50), nullable=True)
    main_insured_subscription_status = db.Column(db.String(50), nullable=True)
    main_insured_subscription_end_date = db.Column(db.Date, nullable=True)
    main_insured_supplementary_status = db.Column(db.String(50), nullable=True)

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


class Disease(db.Model):
    __tablename__ = "diseases"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(500))
    description = db.Column(db.Text)
    icd_version = db.Column(db.String(10), default="icd10")
    icd_year = db.Column(db.Integer, nullable=True)
    symptoms = db.Column(db.Text)
    treatment = db.Column(db.Text)
    prevention = db.Column(db.Text)
    complications = db.Column(db.Text)
    active = db.Column(db.Boolean, default=True, nullable=False)
    is_longterm = db.Column(db.Boolean, default=False, nullable=False)
    extra_info = db.Column(db.JSON)
    first_seen_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)


class AldRef(db.Model):
    __tablename__ = "ald_refs"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(500), nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)
    is_longterm = db.Column(db.Boolean, default=True, nullable=False)
    disease_code = db.Column(db.String(20), db.ForeignKey("diseases.code"), nullable=True, index=True)
    extra_info = db.Column(db.JSON)
    first_seen_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)

    disease = db.relationship("Disease", foreign_keys=[disease_code], primaryjoin="AldRef.disease_code == Disease.code", lazy="joined")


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


class Config(db.Model):
    """System configuration key-value store."""
    __tablename__ = "config"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False, index=True)
    value = db.Column(db.Text, nullable=True)
    value_type = db.Column(db.String(20), default="string")  # string, int, bool, json
    description = db.Column(db.String(500))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @staticmethod
    def get(key, default=None):
        """Get a config value."""
        cfg = Config.query.filter_by(key=key).first()
        if not cfg:
            return default

        if cfg.value_type == "int":
            return int(cfg.value) if cfg.value else default
        elif cfg.value_type == "bool":
            return cfg.value.lower() in ("true", "1", "yes") if cfg.value else default
        elif cfg.value_type == "json":
            import json
            return json.loads(cfg.value) if cfg.value else default
        return cfg.value

    @staticmethod
    def set(key, value, value_type="string", description=""):
        """Set a config value."""
        cfg = Config.query.filter_by(key=key).first()
        if not cfg:
            cfg = Config(key=key)
            db.session.add(cfg)

        if value_type == "json":
            import json
            cfg.value = json.dumps(value)
        else:
            cfg.value = str(value) if value is not None else None
        cfg.value_type = value_type
        if description:
            cfg.description = description
        cfg.updated_at = datetime.utcnow()
        db.session.commit()
        return cfg


# Default ICD version setting
DEFAULT_ICD_VERSION_KEY = "default_icd_version"


class RegimeConfig(db.Model):
    """Configuration for patient regimes (CNSS, TNS, INAM, etc.)."""
    __tablename__ = "regime_config"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(500))
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    cardamu_source = db.Column(db.String(50), nullable=True)  # Source CARDAMU (e.g., CARDAMU-TNS)
    priority = db.Column(db.Integer, default=0)  # Display priority
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "description": self.description,
            "is_active": self.is_active,
            "cardamu_source": self.cardamu_source,
            "priority": self.priority,
        }

    @staticmethod
    def get_active_codes():
        """Get list of active regime codes."""
        regimes = RegimeConfig.query.filter_by(is_active=True).order_by(RegimeConfig.priority).all()
        return [r.code for r in regimes]

    @staticmethod
    def get_by_source(source):
        """Get regime by CARDAMU source."""
        return RegimeConfig.query.filter_by(cardamu_source=source, is_active=True).first()


class InstanceFilter(db.Model):
    """Configuration for filtering patients by source CARDAMU instance.

    Note: L'instance SIAMU reçoit tous les régimes. Le régime est inclus
    dans les données patient pour que Odoo traite correctement.
    """
    __tablename__ = "instance_filter"

    id = db.Column(db.Integer, primary_key=True)
    instance_code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    instance_name = db.Column(db.String(100), nullable=False)
    # Filtrage par source CARDAMU (ex: CARDAMU-TNS, CARDAMU-CNSS)
    # Si vide/null = reçoit toutes les sources
    allowed_sources = db.Column(db.JSON, nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "instance_code": self.instance_code,
            "instance_name": self.instance_name,
            "allowed_sources": self.allowed_sources,
            "is_active": self.is_active,
        }

    @staticmethod
    def get_for_instance(instance_code):
        """Get filter configuration for an instance."""
        return InstanceFilter.query.filter_by(instance_code=instance_code, is_active=True).first()

    def can_receive_patient(self, patient_data):
        """Check if patient should be received by this instance.

        Le régime n'est PAS un critère de filtrage - une instance peut recevoir
        tous les régimes. Le régime est envoyé dans les données patient.
        """
        source = patient_data.get("source_instance", "")

        # Si pas de filtre configuré, recevoir tout
        if not self.allowed_sources:
            return True

        # Vérifier la source CARDAMU
        if source and source not in self.allowed_sources:
            return False

        return True


class ConsumerState(db.Model):
    __tablename__ = "consumer_state"

    id = db.Column(db.Integer, primary_key=True)
    module = db.Column(db.String(50), unique=True, nullable=False)
    current_prefix = db.Column(db.String(5), nullable=False, default="A")
    current_offset = db.Column(db.Integer, nullable=False, default=0)
    last_run_at = db.Column(db.DateTime, nullable=True)
    total_processed = db.Column(db.Integer, nullable=False, default=0)
    cycle_count = db.Column(db.Integer, nullable=False, default=0)


class MessageLog(db.Model):
    """Tracks every MQ message sent or received by RefAMU."""
    __tablename__ = "message_logs"

    id = db.Column(db.Integer, primary_key=True)
    direction = db.Column(db.String(10), nullable=False, index=True)       # "sent" | "received"
    exchange = db.Column(db.String(255), nullable=False, index=True)       # exchange name
    routing_key = db.Column(db.String(255), nullable=True)                 # routing key used
    entity_type = db.Column(db.String(100), nullable=True, index=True)     # patients, actes, etc.
    action = db.Column(db.String(50), nullable=True)                       # create, update, delete, pull, etc.
    record_id = db.Column(db.String(100), nullable=True)                   # entity ID (amu_number, etc.)
    source_instance = db.Column(db.String(100), nullable=True)             # origin (cardamu-tns, etc.)
    destination = db.Column(db.String(255), nullable=True)                 # target exchange / client
    status = db.Column(db.String(20), nullable=False, default="success")   # success | error
    error_message = db.Column(db.Text, nullable=True)
    payload_summary = db.Column(db.String(500), nullable=True)             # brief summary, not full payload
    message_id = db.Column(db.String(100), nullable=True, index=True)      # correlation ID
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    __table_args__ = (
        db.Index('ix_msglog_dir_entity_created', 'direction', 'entity_type', 'created_at'),
    )


class CardamuDBConfig(db.Model):
    """Configuration for direct PostgreSQL connections to CARDAMU databases.

    Allows REFAMU Server to sync patients directly from CARDAMU databases
    by regime type (TNS, CNSS, INAM, etc.).
    """
    __tablename__ = "cardamu_db_config"

    id = db.Column(db.Integer, primary_key=True)
    regime = db.Column(db.String(20), unique=True, nullable=False, index=True)  # tns, cnss, inam
    regime_name = db.Column(db.String(100), nullable=False)  # "TNS", "CNSS", "INAM"
    db_host = db.Column(db.String(255), nullable=False)
    db_port = db.Column(db.Integer, nullable=False, default=5432)
    db_name = db.Column(db.String(100), nullable=False)
    db_user = db.Column(db.String(100), nullable=False)
    db_password = db.Column(db.String(255), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    last_sync = db.Column(db.DateTime, nullable=True)
    sync_status = db.Column(db.String(20), default="idle")  # idle, syncing, success, failed
    last_error = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def connection_string(self):
        """Build PostgreSQL connection string."""
        return f"postgresql://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    def get_connection(self):
        """Get a direct PostgreSQL connection to CARDAMU."""
        import psycopg2
        return psycopg2.connect(
            host=self.db_host,
            port=self.db_port,
            dbname=self.db_name,
            user=self.db_user,
            password=self.db_password
        )


# ---------------------------------------------------------------------------
# Découpage administratif togolais (référentiel pour autocomplétion)
# ---------------------------------------------------------------------------

class Region(db.Model):
    __tablename__ = "regions"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), unique=True, nullable=False)

    prefectures = db.relationship("Prefecture", back_populates="region", cascade="all, delete-orphan")


class Prefecture(db.Model):
    __tablename__ = "prefectures"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    region_id = db.Column(db.Integer, db.ForeignKey("regions.id"), nullable=False, index=True)

    region = db.relationship("Region", back_populates="prefectures")
    communes = db.relationship("Commune", back_populates="prefecture", cascade="all, delete-orphan")

    __table_args__ = (db.UniqueConstraint("name", "region_id", name="uq_prefecture_name_region"),)


class Commune(db.Model):
    __tablename__ = "communes"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(10), unique=True, nullable=False, index=True)
    name = db.Column(db.String(150), nullable=False)
    prefecture_id = db.Column(db.Integer, db.ForeignKey("prefectures.id"), nullable=False, index=True)

    prefecture = db.relationship("Prefecture", back_populates="communes")

    __table_args__ = (db.UniqueConstraint("name", "prefecture_id", name="uq_commune_name_prefecture"),)
