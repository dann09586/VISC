# =============================================================================
# VICS - MOTEUR DE GÉNÉRATION PDF (SmartBrief de Compte)
# =============================================================================
# Ce module génère les "SmartBriefs de Compte" : des rapports PDF enrichis
# destinés aux équipes commerciales avant leurs visites terrain.
#
# CONTENU DU PDF (4 sections) :
#   1. En-tête    → Identification de l'établissement et date d'édition
#   2. Dataviz    → Camembert des parts de marché (généré via Matplotlib)
#   3. Prédictif  → Calendrier de chasse : équipements à renouveler
#   4. Historique → Tableau complet des marchés passés
#
# DÉPENDANCES :
#   - reportlab : Mise en page et génération du PDF
#   - matplotlib : Génération du graphique (camembert) en mémoire (buffer PNG)
# =============================================================================

import datetime
import matplotlib
import matplotlib.pyplot as plt

from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer,
    Table, TableStyle, Image as RLImage
)

from . import predictive_engine

# Utilise le backend non-interactif de Matplotlib (pas d'interface graphique)
matplotlib.use('Agg')

# --- PALETTE DE COULEURS DU GRAPHIQUE ---
# Couleurs cohérentes avec la charte graphique VICS (tons bleu-violet médicaux)
CHART_COLORS = ['#0ea5e9', '#6366f1', '#a855f7', '#ec4899', '#94a3b8']

# --- NOMBRE MAX DE SEGMENTS dans le camembert (les autres → "Autres") ---
MAX_PIE_SEGMENTS = 4


def _build_styles(styles):
    """
    Construit et retourne les styles de mise en page personnalisés pour le SmartBrief.
    Utilise la palette de couleurs VICS (dark navy, bleu ciel, slate).
    """
    return {
        "titre": ParagraphStyle(
            'Titre', parent=styles['Heading1'],
            fontSize=22, spaceAfter=20,
            textColor=colors.hexColor("#0f172a")
        ),
        "sous_titre": ParagraphStyle(
            'SousTitre', parent=styles['Heading2'],
            fontSize=14, spaceAfter=10,
            textColor=colors.hexColor("#334155")
        ),
        "section": ParagraphStyle(
            'Section', parent=styles['Heading3'],
            fontSize=12, spaceBefore=20, spaceAfter=10,
            textColor=colors.hexColor("#0ea5e9"), fontWeight='BOLD'
        ),
        "corps": styles['BodyText'],
        "pied_page": ParagraphStyle(
            'PiedPage', parent=styles['BodyText'],
            fontSize=8, textColor=colors.grey, alignment=1
        ),
    }


def _generer_graphique_parts_de_marche(historique) -> BytesIO | None:
    """
    Génère un graphique en camembert représentant les parts de marché
    sur cet établissement (calculées à partir des soumissions ATTRIBUÉES).

    Retourne un buffer BytesIO contenant l'image PNG, ou None si les données
    sont insuffisantes pour générer un graphique.

    Args:
        historique: Liste des soumissions liées à l'institution.
    """
    # On ne retient que les lignes effectivement attribuées à un distributeur
    soumissions_gagnees = [
        s for s in historique
        if s.attribution and "Attribué" in s.attribution
    ]

    if not soumissions_gagnees:
        return None

    # Agrégation des montants par distributeur
    montants_par_dist = {}
    total = 0.0
    for s in soumissions_gagnees:
        nom_dist = s.distributeur.nom if s.distributeur else "Autre"
        montant  = s.montant or 0.0
        montants_par_dist[nom_dist] = montants_par_dist.get(nom_dist, 0.0) + montant
        total += montant

    if total == 0:
        return None

    # Tri décroissant et regroupement des petits acteurs dans "Autres"
    distributeurs_tries = sorted(montants_par_dist.items(), key=lambda x: x[1], reverse=True)
    labels, valeurs, autres = [], [], 0.0

    for i, (nom, valeur) in enumerate(distributeurs_tries):
        if i < MAX_PIE_SEGMENTS:
            labels.append(nom)
            valeurs.append(valeur)
        else:
            autres += valeur

    if autres > 0:
        labels.append("Autres")
        valeurs.append(autres)

    # Génération du graphique Matplotlib
    plt.figure(figsize=(5, 3.5))
    plt.pie(
        valeurs, labels=labels, autopct='%1.1f%%',
        startangle=140, colors=CHART_COLORS,
        textprops={'fontsize': 8, 'weight': 'bold'}
    )
    plt.axis('equal')
    plt.title(
        "Parts de Marché (Sur base de l'historique remporté)",
        fontsize=10, pad=10, loc='center', color='#334155', weight='bold'
    )

    # Export en mémoire vers un buffer PNG (pas de fichier temporaire)
    buffer = BytesIO()
    plt.savefig(buffer, format='png', bbox_inches='tight', dpi=150)
    plt.close()
    buffer.seek(0)
    return buffer


def generate_brief_compte_pdf(institution, historique: list, soumissions_all: list) -> BytesIO:
    """
    Génère le SmartBrief de Compte complet au format PDF pour une institution donnée.

    Args:
        institution:    Instance du modèle InstitutionPublique.
        historique:     Liste des soumissions liées à cet établissement.
        soumissions_all: Toutes les soumissions (pour les calculs prédictifs globaux).

    Returns:
        BytesIO contenant le PDF finalisé, prêt à être envoyé en réponse HTTP.
    """
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )

    styles_base = getSampleStyleSheet()
    st = _build_styles(styles_base)  # Styles personnalisés VICS
    elements = []

    # =========================================================================
    # SECTION 1 - EN-TÊTE
    # =========================================================================
    nom_institution = institution.nom if institution else "Établissement Inconnu"
    elements.append(Paragraph("SMART BRIEF DE COMPTE STRATÉGIQUE", st["titre"]))
    elements.append(Paragraph(f"Établissement : {nom_institution}", st["sous_titre"]))
    elements.append(Paragraph(
        f"Date d'édition : {datetime.date.today().strftime('%d/%m/%Y')} | VSIC Intelligence",
        st["corps"]
    ))
    elements.append(Spacer(1, 1 * cm))

    # =========================================================================
    # SECTION 2 - PANORAMA FINANCIER & GRAPHIQUE DES PARTS DE MARCHÉ
    # =========================================================================
    total_ca = sum(s.montant for s in historique if s.montant)
    elements.append(Paragraph("PANORAMA FINANCIER & POSITIONNEMENT", st["section"]))
    elements.append(Paragraph(
        f"Volume d'affaires historique recensé (toutes sources) : <b>{total_ca:,.0f} FCFA</b>",
        st["corps"]
    ))
    elements.append(Spacer(1, 0.5 * cm))

    # Insertion du camembert ou message de remplacement si données insuffisantes
    buffer_graphique = _generer_graphique_parts_de_marche(historique)
    if buffer_graphique:
        elements.append(RLImage(buffer_graphique, width=12 * cm, height=8.4 * cm))
    else:
        elements.append(Paragraph(
            "<i>Données insuffisantes pour générer le graphique des parts de marché.</i>",
            st["corps"]
        ))

    elements.append(Spacer(1, 1 * cm))

    # =========================================================================
    # SECTION 3 - CALENDRIER DE CHASSE (Prédictif)
    # =========================================================================
    toutes_opportunites = predictive_engine.get_hunting_opportunities(soumissions_all)

    # Filtrage des opportunités pour cette institution uniquement
    opportunites_inst = [
        o for o in toutes_opportunites
        if institution and o['institution_id'] == institution.id
    ]

    if opportunites_inst:
        elements.append(Paragraph("CALENDRIER DE CHASSE (Anticipation 2025–2027)", st["section"]))

        donnees_tableau = [["Échéance", "Équipement", "Détenteur Actuel", "Posture"]]
        for opp in opportunites_inst:
            donnees_tableau.append([
                opp.get('annee_renouvellement', '—'),
                opp.get('produit_nom', 'Matériel non précisé'),
                opp.get('distributeur_actuel', 'Inconnu'),
                opp.get('posture', '—'),
            ])

        tableau_opp = Table(donnees_tableau, colWidths=[2.5*cm, 7*cm, 4*cm, 3.5*cm])
        tableau_opp.setStyle(TableStyle([
            ('BACKGROUND',    (0, 0), (-1, 0), colors.hexColor("#f8fafc")),
            ('TEXTCOLOR',     (0, 0), (-1, 0), colors.hexColor("#64748b")),
            ('FONTNAME',      (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE',      (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('ALIGN',         (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN',        (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID',          (0, 0), (-1, -1), 0.5, colors.hexColor("#e2e8f0")),
        ]))
        elements.append(tableau_opp)
        elements.append(Spacer(1, 1 * cm))

    # =========================================================================
    # SECTION 4 - HISTORIQUE DES MARCHÉS PUBLICS
    # =========================================================================
    elements.append(Paragraph("HISTORIQUE DES MARCHÉS PUBLICS", st["section"]))

    # Tri par année décroissante (plus récent en premier)
    historique_trie = sorted(
        historique,
        key=lambda s: (s.appel_offre.annee if s.appel_offre else 0),
        reverse=True
    )

    donnees_hist = [["Année", "Référence AO", "Distributeur", "Montant (FCFA)", "Statut"]]
    for s in historique_trie:
        annee   = s.appel_offre.annee if s.appel_offre else "—"
        ref     = s.appel_offre.ref_ao if s.appel_offre else "N/A"
        dist    = s.distributeur.nom if s.distributeur else "Inconnu"
        montant = f"{s.montant:,.0f}" if s.montant else "—"
        statut  = (
            (s.attribution[:15] + "..") if s.attribution and len(s.attribution) > 15
            else (s.attribution or "Inconnu")
        )
        donnees_hist.append([annee, ref, dist, montant, statut])

    if len(donnees_hist) > 1:
        tableau_hist = Table(donnees_hist, colWidths=[2*cm, 4*cm, 5*cm, 3.5*cm, 2.5*cm])
        tableau_hist.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.hexColor("#0f172a")),
            ('TEXTCOLOR',  (0, 0), (-1, 0), colors.white),
            ('FONTNAME',   (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE',   (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('ALIGN',      (0, 0), (-1, -1), 'LEFT'),
            ('GRID',       (0, 0), (-1, -1), 0.5, colors.grey),
        ]))
        elements.append(tableau_hist)
    else:
        elements.append(Paragraph(
            "Aucun historique de marché disponible pour cet établissement.",
            st["corps"]
        ))

    # =========================================================================
    # PIED DE PAGE
    # =========================================================================
    elements.append(Spacer(1, 2 * cm))
    elements.append(Paragraph(
        "Document Confidentiel — VSIC GPS Business Intelligence — Génération Automatique",
        st["pied_page"]
    ))

    # Construction et retour du PDF
    doc.build(elements)
    buffer.seek(0)
    return buffer
