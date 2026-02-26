"""TNS Référentiel — SQLAlchemy models (tns_* prefixed tables)."""

from extensions import db


# ---------------------------------------------------------------------------
# Category
# ---------------------------------------------------------------------------
class TnsCategory(db.Model):
    __tablename__ = "tns_categories"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False, index=True)
    nom = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    parent_id = db.Column(db.Integer, db.ForeignKey("tns_categories.id"))
    type = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    updated_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now(), onupdate=db.func.now())

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)

    parent = db.relationship("TnsCategory", remote_side=[id], backref="children")
    actes = db.relationship("TnsActe", back_populates="category")


# ---------------------------------------------------------------------------
# Acte
# ---------------------------------------------------------------------------
class TnsActe(db.Model):
    __tablename__ = "tns_actes"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(100), index=True)
    libelle = db.Column(db.String(500), nullable=False)
    description = db.Column(db.Text)
    category_id = db.Column(db.Integer, db.ForeignKey("tns_categories.id"))
    unite = db.Column(db.String(50))
    conditions = db.Column(db.Text)
    is_section_header = db.Column(db.Boolean, default=False)
    ordre = db.Column(db.Integer)
    actif = db.Column(db.Boolean, default=True)
    source_file = db.Column(db.String(255))
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    updated_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now(), onupdate=db.func.now())

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)

    category = db.relationship("TnsCategory", back_populates="actes")
    tarifs_prestataire = db.relationship("TnsActeTarifPrestataire", back_populates="acte", cascade="all, delete-orphan")
    hospitalisation_details = db.relationship("TnsActeHospitalisation", back_populates="acte", uselist=False)
    groupe_associations = db.relationship("TnsActeGroupe", back_populates="acte", cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# ActeTarifPrestataire
# ---------------------------------------------------------------------------
class TnsActeTarifPrestataire(db.Model):
    __tablename__ = "tns_acte_tarifs_prestataire"

    id = db.Column(db.Integer, primary_key=True)
    acte_id = db.Column(db.Integer, db.ForeignKey("tns_actes.id", ondelete="CASCADE"), nullable=False)
    type_prestataire = db.Column(db.String(100), nullable=False)
    base_remboursement = db.Column(db.Numeric(12, 2))
    taux_prise_en_charge = db.Column(db.Numeric(5, 2))
    statut_remboursement = db.Column(db.String(10))
    actif = db.Column(db.Boolean, default=True)
    source_file = db.Column(db.String(255))
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    updated_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now(), onupdate=db.func.now())

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)

    __table_args__ = (
        db.UniqueConstraint("acte_id", "type_prestataire", name="uq_tns_acte_type_prestataire"),
    )

    acte = db.relationship("TnsActe", back_populates="tarifs_prestataire")
    historique_prix = db.relationship(
        "TnsHistoriquePrixActe",
        back_populates="tarif_prestataire",
        order_by="desc(TnsHistoriquePrixActe.date_debut)",
    )


# ---------------------------------------------------------------------------
# ActeHospitalisation
# ---------------------------------------------------------------------------
class TnsActeHospitalisation(db.Model):
    __tablename__ = "tns_actes_hospitalisation"

    id = db.Column(db.Integer, primary_key=True)
    acte_id = db.Column(db.Integer, db.ForeignKey("tns_actes.id", ondelete="CASCADE"))
    salle_hospitalisation = db.Column(db.String(255))
    type_commodite = db.Column(db.String(50))
    bed_min = db.Column(db.Integer)
    bed_max = db.Column(db.Integer)
    duree_sejour = db.Column(db.String(100))
    jour_debut = db.Column(db.Integer)
    jour_fin = db.Column(db.Integer)

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)

    acte = db.relationship("TnsActe", back_populates="hospitalisation_details")
    historique_tarifs = db.relationship(
        "TnsHistoriqueTarifHospitalisation",
        back_populates="acte_hospitalisation",
        order_by="desc(TnsHistoriqueTarifHospitalisation.date_debut)",
    )


# ---------------------------------------------------------------------------
# ProduitSante
# ---------------------------------------------------------------------------
class TnsProduitSante(db.Model):
    __tablename__ = "tns_produits_sante"

    id = db.Column(db.Integer, primary_key=True)
    code_produit = db.Column(db.String(50), index=True)
    nom_medicament = db.Column(db.String(500), nullable=False)
    dci = db.Column(db.String(255))
    classe_pharmacotherapeutique = db.Column(db.String(255))
    forme = db.Column(db.String(100))
    dosage = db.Column(db.String(100))
    quantite = db.Column(db.Integer)
    unite = db.Column(db.String(50))
    emballage = db.Column(db.String(100))
    type_produit = db.Column(db.String(50))
    prix_public = db.Column(db.Numeric(12, 2))
    base_remboursement = db.Column(db.Numeric(12, 2))
    taux_remboursement = db.Column(db.Numeric(5, 2))
    statut_remboursement = db.Column(db.String(10))
    actif = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    updated_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now(), onupdate=db.func.now())

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)

    historique_prix = db.relationship(
        "TnsHistoriquePrixProduit",
        back_populates="produit",
        order_by="desc(TnsHistoriquePrixProduit.date_debut)",
    )


# ---------------------------------------------------------------------------
# Groupe
# ---------------------------------------------------------------------------
class TnsGroupe(db.Model):
    __tablename__ = "tns_groupes"

    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(500), nullable=False)
    description = db.Column(db.Text)
    parent_id = db.Column(db.Integer, db.ForeignKey("tns_groupes.id"))
    source_type = db.Column(db.String(50), nullable=False)
    level = db.Column(db.Integer, nullable=False, default=0)
    ordre = db.Column(db.Integer)
    visible = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    updated_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now(), onupdate=db.func.now())

    # Publish workflow + audit
    publish_status = db.Column(db.String(20), nullable=False, default="published", index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    published_at = db.Column(db.DateTime, nullable=True)

    parent = db.relationship("TnsGroupe", remote_side=[id], backref="children")
    acte_associations = db.relationship("TnsActeGroupe", back_populates="groupe", cascade="all, delete-orphan")


# ---------------------------------------------------------------------------
# ActeGroupe (association)
# ---------------------------------------------------------------------------
class TnsActeGroupe(db.Model):
    __tablename__ = "tns_acte_groupes"

    id = db.Column(db.Integer, primary_key=True)
    acte_id = db.Column(db.Integer, db.ForeignKey("tns_actes.id", ondelete="CASCADE"), nullable=False)
    groupe_id = db.Column(db.Integer, db.ForeignKey("tns_groupes.id", ondelete="CASCADE"), nullable=False)
    ordre = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())

    __table_args__ = (
        db.UniqueConstraint("acte_id", "groupe_id", name="uq_tns_acte_groupe"),
    )

    acte = db.relationship("TnsActe", back_populates="groupe_associations")
    groupe = db.relationship("TnsGroupe", back_populates="acte_associations")


# ---------------------------------------------------------------------------
# Historique Prix Acte
# ---------------------------------------------------------------------------
class TnsHistoriquePrixActe(db.Model):
    __tablename__ = "tns_historique_prix_actes"

    id = db.Column(db.Integer, primary_key=True)
    tarif_prestataire_id = db.Column(
        db.Integer,
        db.ForeignKey("tns_acte_tarifs_prestataire.id", ondelete="CASCADE"),
        nullable=False,
    )
    base_remboursement = db.Column(db.Numeric(12, 2), nullable=False)
    taux_prise_en_charge = db.Column(db.Numeric(5, 2))
    date_debut = db.Column(db.Date, nullable=False)
    date_fin = db.Column(db.Date)
    motif_changement = db.Column(db.String(255))
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    created_by = db.Column(db.String(100))

    tarif_prestataire = db.relationship("TnsActeTarifPrestataire", back_populates="historique_prix")


# ---------------------------------------------------------------------------
# Historique Prix Produit
# ---------------------------------------------------------------------------
class TnsHistoriquePrixProduit(db.Model):
    __tablename__ = "tns_historique_prix_produits"

    id = db.Column(db.Integer, primary_key=True)
    produit_id = db.Column(
        db.Integer,
        db.ForeignKey("tns_produits_sante.id", ondelete="CASCADE"),
        nullable=False,
    )
    prix_public = db.Column(db.Numeric(12, 2))
    base_remboursement = db.Column(db.Numeric(12, 2), nullable=False)
    taux_remboursement = db.Column(db.Numeric(5, 2))
    date_debut = db.Column(db.Date, nullable=False)
    date_fin = db.Column(db.Date)
    motif_changement = db.Column(db.String(255))
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    created_by = db.Column(db.String(100))

    produit = db.relationship("TnsProduitSante", back_populates="historique_prix")


# ---------------------------------------------------------------------------
# Historique Tarif Hospitalisation
# ---------------------------------------------------------------------------
class TnsHistoriqueTarifHospitalisation(db.Model):
    __tablename__ = "tns_historique_tarifs_hospitalisation"

    id = db.Column(db.Integer, primary_key=True)
    acte_hospitalisation_id = db.Column(
        db.Integer,
        db.ForeignKey("tns_actes_hospitalisation.id", ondelete="CASCADE"),
        nullable=False,
    )
    base_remboursement = db.Column(db.Numeric(12, 2), nullable=False)
    taux_prise_en_charge = db.Column(db.Numeric(5, 2))
    date_debut = db.Column(db.Date, nullable=False)
    date_fin = db.Column(db.Date)
    motif_changement = db.Column(db.String(255))
    created_at = db.Column(db.DateTime(timezone=True), server_default=db.func.now())
    created_by = db.Column(db.String(100))

    acte_hospitalisation = db.relationship("TnsActeHospitalisation", back_populates="historique_tarifs")
