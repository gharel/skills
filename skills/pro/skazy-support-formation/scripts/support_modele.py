"""Support de formation Skazy Formation : lecture, valeurs par défaut et contrôle du support.json.

Le format et les 30 mises en page sont décrits dans references/format-support.md.
"""

from __future__ import annotations

import base64
import copy
import re

from pathlib import Path

import charte as ch

FORMAT = "skazy-support"

# Slide « Votre avis compte » : l'enquête de satisfaction est la même pour toutes les formations, son lien et
# son QR code sont fixes (le champ `qrCode` du JSON n'existe plus).
ENQUETE_LIEN = "https://forms.gle/eKdcnxqCfGGBEx8A6"
ENQUETE_LIEN_COURT = "forms.gle/eKdcnxqCfGGBEx8A6"
ENQUETE_INVITATION = "Vos retours font évoluer la formation. Scannez le QR code ou ouvrez le lien\u00a0:"
ENQUETE_SVG = Path(__file__).resolve().parent.parent / "assets" / "qr-enquete-satisfaction.svg"
ENQUETE_PNG = ENQUETE_SVG.with_suffix(".png")

# Type de slide → numéro de la mise en page du modèle « 4. Support de formation par catégorie ».
TYPES = {
    "couverture": 1,
    "faisons-connaissance": 2,
    "objectifs": 3,
    "programme": 4,
    "chapitre": 5,
    "contenu": 6,
    "chiffre-cle": 7,
    "frise": 8,
    "graphique": 9,
    "image": 10,
    "texte": 11,
    "citation": 12,
    "avant-apres": 13,
    "notion-cle": 14,
    "code": 15,
    "capture": 16,
    "pas-a-pas": 17,
    "comparatif": 18,
    "raccourcis": 19,
    "bon-a-savoir": 20,
    "exercice": 21,
    "exercice-etapes": 22,
    "quiz": 23,
    "a-retenir": 24,
    "ressources": 25,
    "evaluation": 26,
    "questions": 27,
    "battle": 28,
    "accompagnement-360": 29,
    "autres-formations": 30,
}

ALIAS = {
    "chiffre": "chiffre-cle",
    "chiffre-clef": "chiffre-cle",
    "frise-chronologique": "frise",
    "image-pleine-page": "image",
    "formule": "code",
    "formule-ou-code": "code",
    "capture-annotee": "capture",
    "pas-a-pas": "pas-a-pas",
    "tableau-comparatif": "comparatif",
    "memo-raccourcis": "raccourcis",
    "encadres": "bon-a-savoir",
    "exercice-variante": "exercice-etapes",
    "atelier": "exercice",
    "evaluation-finale": "evaluation",
    "battle-de-questions": "battle",
    "accompagnement": "accompagnement-360",
    "intercalaire": "chapitre",
    "contenu-et-visuel": "contenu",
}

# Champs obligatoires par type (les autres ont une valeur par défaut ou sont facultatifs).
OBLIGATOIRES = {
    "objectifs": ["objectifs"],
    "programme": ["parties"],
    "chapitre": ["titre"],
    "contenu": ["titre"],
    "chiffre-cle": ["chiffre", "phrase"],
    "frise": ["titre", "etapes"],
    "graphique": ["titre", "barres"],
    "image": ["titre"],
    "texte": ["titre", "paragraphes"],
    "citation": ["citation"],
    "avant-apres": ["titre", "avant", "apres"],
    "notion-cle": ["titre", "definition"],
    "code": ["titre", "syntaxe"],
    "capture": ["titre", "reperes"],
    "pas-a-pas": ["titre", "etapes"],
    "comparatif": ["titre", "colonnes", "lignes"],
    "raccourcis": ["raccourcis"],
    "bon-a-savoir": ["encadres"],
    "exercice": ["titre", "consignes"],
    "exercice-etapes": ["titre", "etapes"],
    "quiz": ["question", "propositions", "bonne"],
    "a-retenir": ["messages"],
    "ressources": ["ressources"],
}

# Bornes conseillées : (champ, minimum, maximum) pour les listes.
BORNES = {
    "objectifs": [("objectifs", 3, 5)],
    "programme": [("parties", 2, 8)],
    "chapitre": [("points", 0, 5)],
    "contenu": [("points", 0, 4)],
    "chiffre-cle": [("reperes", 0, 2)],
    "frise": [("etapes", 3, 6)],
    "graphique": [("barres", 3, 8)],
    "texte": [("paragraphes", 1, 5)],
    "notion-cle": [("termes", 0, 3)],
    "code": [("elements", 0, 4)],
    "capture": [("reperes", 1, 6)],
    "pas-a-pas": [("etapes", 3, 4)],
    "comparatif": [("lignes", 2, 5), ("colonnes", 2, 2)],
    "raccourcis": [("raccourcis", 2, 12)],
    "bon-a-savoir": [("encadres", 1, 3)],
    "exercice": [("consignes", 2, 5)],
    "exercice-etapes": [("etapes", 3, 3)],
    "quiz": [("propositions", 2, 4)],
    "a-retenir": [("messages", 1, 3)],
    "ressources": [("ressources", 1, 4)],
}

# Longueurs conseillées (caractères) au-delà desquelles le texte risque de déborder.
LONGUEURS = {
    "titre": 60,
    "texte": 260,
    "phrase": 70,
    "explication": 200,
    "definition": 170,
    "citation": 140,
    "contexte": 180,
    "question": 110,
    "message": 160,
}
LONGUEUR_ETAPE = 90  # texte d'une étape d'exercice-etapes

TOUR_DE_TABLE = [
    "Votre prénom et votre poste",
    "Votre usage ou votre expérience sur l'outil",
    "Ce que vous attendez de la formation",
    # Une question personnelle et légère détend le groupe : on la garde aussi dans un tour de table sur mesure.
    "Une info : film ou dessert préféré, dernier livre lu, loisir",
]

REGLES_BATTLE = [
    "Chaque équipe prépare 5 questions sur la formation (5 min)",
    "Tour à tour, une équipe pose une question à l'autre",
    "1 point par bonne réponse, 30 secondes pour répondre",
    "2 points bonus si la question piège le formateur",
]

TOUCHES_MAC = {"ctrl": "Cmd", "alt": "Option"}


def type_slide(nom: str) -> str | None:
    cle = ch.normaliser(nom or "").replace(" ", "-")
    cle = ALIAS.get(cle, cle)
    return cle if cle in TYPES else None


def normaliser_support(brut: dict, dossier=None) -> tuple[dict, ch.Rapport]:
    """Valeurs par défaut, numérotation, photos et contrôle du contenu.

    `dossier` : dossier du JSON, auquel se rapportent les chemins d'images relatifs.
    """
    r = ch.Rapport()

    def image(valeur: str, ou: str) -> str:
        """URL d'une image ; un fichier local est intégré (data URI), un fichier introuvable est signalé."""
        if ch.IMAGE_LOCALE.search(valeur) and not valeur.startswith(("http://", "https://", "data:")) and not ch.fichier_local(valeur, dossier):
            r.avertir("{} : image introuvable « {} » (chemin relatif au dossier du JSON).".format(ou, valeur))
        return ch.url_photo(valeur, dossier=dossier)

    s = copy.deepcopy(brut.get("support", brut))
    if s.get("format") not in (None, FORMAT):
        r.erreur("format attendu « {} », reçu « {} ».".format(FORMAT, s.get("format")))
    f = s.get("formation") or {}
    for champ in ("intitule", "categorie"):
        if not f.get(champ):
            r.erreur("formation.{} est obligatoire.".format(champ))
    if not isinstance(s.get("slides"), list) or not s["slides"]:
        r.erreur("la liste « slides » est vide ou absente.")
    if not r.ok:
        return s, r
    try:
        cat = ch.categorie(f["categorie"])
        f["niveau"] = ch.niveau(f.get("niveau"))
    except ValueError as e:
        r.erreur(str(e))
        return s, r
    f["categorie"] = cat["nom"]
    f["_cat"] = cat
    f.setdefault("duree", "")
    f["formateur"] = f.get("formateur") or ch.CONTACT["formateur"]
    f["email"] = f.get("email") or ch.CONTACT["email"]
    f["role"] = f.get("role") or ch.CONTACT["role"]
    f["stickers"] = f.get("stickers", True) is not False
    f["animations"] = f.get("animations", True) is not False
    f["_couverture"] = image(f.get("photoCouverture") or cat["photos"][0], "formation")
    if f.get("maquette") is not None and not isinstance(f["maquette"], dict):
        r.avertir("formation.maquette doit être un objet (réglages communs des captures simulées) : ignoré.")
        f["maquette"] = None
    s["formation"] = f
    s["_maquettes"] = 0

    def maquette(valeur: dict, ou: str, t: str) -> tuple[str, dict]:
        """Capture simulée {"maquette": {…}} → PNG intégré (data URI) et positions des repères numérotés."""
        if not isinstance(valeur.get("maquette"), dict):
            r.avertir("{} : une image donnée par un objet attend « maquette » (capture simulée) ; ignorée.".format(ou))
            return "", {}
        ch.exiger("PIL")
        import maquette as mq

        png, reperes, avertissements = mq.dessiner_maquette(valeur["maquette"], mq.TAILLES.get(t, mq.TAILLE_DEFAUT),
                                                            cat["encre"], f.get("maquette"))
        for a in avertissements:
            r.avertir("{} : maquette : {}".format(ou, a))
        s["_maquettes"] += 1
        return "data:image/png;base64," + base64.b64encode(png).decode(), reperes

    slides = []
    num_chapitre = num_exercice = num_photo = 0
    chapitre_courant = None
    for i, slide in enumerate(s["slides"], 1):
        if isinstance(slide, str):
            slide = {"type": slide}
        t = type_slide(slide.get("type", ""))
        if not t:
            r.erreur("slide {} : type inconnu « {} ». Types possibles : {}.".format(i, slide.get("type"), ", ".join(TYPES)))
            continue
        slide = dict(slide, type=t, _n=i)
        for champ in OBLIGATOIRES.get(t, []):
            if slide.get(champ) in (None, "", []):
                r.erreur("slide {} ({}) : champ « {} » manquant.".format(i, t, champ))
        for champ, mini, maxi in BORNES.get(t, []):
            valeur = slide.get(champ) or []
            if valeur and not mini <= len(valeur) <= maxi:
                r.avertir("slide {} ({}) : {} éléments dans « {} » ({} à {} conseillés).".format(i, t, len(valeur), champ, mini, maxi))
        for champ, maxi in LONGUEURS.items():
            valeur = slide.get(champ)
            if isinstance(valeur, str) and len(ch.sans_gras(valeur)) > maxi:
                r.avertir("slide {} ({}) : « {} » long ({} caractères, {} conseillés).".format(i, t, champ, len(valeur), maxi))
        if t == "exercice-etapes":
            # Les cartes d'étapes ont la hauteur que leur laisse l'en-tête : au-delà, le texte rapetisse dans le PPTX.
            for k, e in enumerate(slide.get("etapes") or [], 1):
                texte = ch.sans_gras(e.get("texte", "") if isinstance(e, dict) else str(e))
                if len(texte) > LONGUEUR_ETAPE:
                    r.avertir("slide {} (exercice-etapes) : étape {} longue ({} caractères, {} conseillés).".format(
                        i, k, len(texte), LONGUEUR_ETAPE))
        if t == "chapitre":
            num_chapitre += 1
            slide.setdefault("numero", num_chapitre)
            chapitre_courant = slide
            if not slide.get("photo"):
                num_photo += 1
                slide["photo"] = cat["photos"][num_photo % len(cat["photos"])]
        if t == "a-retenir" and "sousTitre" not in slide and chapitre_courant:
            # Comme le modèle : « Chapitre 1 », puis le titre du chapitre, sur deux lignes.
            slide["sousTitre"] = "Chapitre {}\n{}".format(chapitre_courant["numero"], chapitre_courant.get("titre", ""))
        if t in ("exercice", "exercice-etapes"):
            num_exercice += 1
            slide.setdefault("numero", num_exercice)
        if t == "objectifs":
            slide.setdefault("photo", cat["photos"][1])
        if t == "programme":
            slide.setdefault("photo", cat["photos"][2])
        if t == "image":
            slide.setdefault("image", cat["photos"][1])
        if t == "faisons-connaissance":
            slide.setdefault("tourDeTable", TOUR_DE_TABLE)
            slide.setdefault("photo", f.get("photoFormateur", ""))
            # Lignes du modèle : téléphone et e-mail, en liens discrets.
            slide.setdefault("infos", [
                {"label": "Téléphone", "texte": ch.CONTACT["telephone"], "lien": "tel:" + "".join(x for x in ch.CONTACT["telephone"] if x.isdigit() or x == "+")},
                {"label": "E-mail", "texte": f["email"], "lien": "mailto:" + f["email"].strip()},
            ])
        if t == "battle":
            slide.setdefault("regles", REGLES_BATTLE)
        if t == "quiz":
            props = slide.get("propositions") or []
            bonne = slide.get("bonne")
            if isinstance(bonne, str) and bonne.strip().upper() in "ABCD" and len(bonne.strip()) == 1:
                bonne = "ABCD".index(bonne.strip().upper())
            if not isinstance(bonne, int) or not 0 <= bonne < len(props):
                r.erreur("slide {} (quiz) : « bonne » doit être l'indice (0 à {}) de la bonne proposition.".format(i, len(props) - 1))
            slide["bonne"] = bonne
        ou = "slide {} ({})".format(i, t)
        for champ in ("photo", "image"):
            if isinstance(slide.get(champ), str):
                slide[champ] = image(slide[champ], ou)
            elif isinstance(slide.get(champ), dict):
                slide[champ], positions = maquette(slide[champ], ou, t)
                # Capture annotée : les repères sans x ni y se placent sur les blocs « repere » de la maquette.
                if t == "capture" and isinstance(slide.get("reperes"), list):
                    slide["reperes"] = [dict(rep, x=positions[k][0], y=positions[k][1])
                                        if isinstance(rep, dict) and k in positions and ("x" not in rep or "y" not in rep) else rep
                                        for k, rep in enumerate(slide["reperes"], 1)]
        # Images imbriquées : avant et après, étapes du pas-à-pas.
        def image_imbriquee(e):
            if isinstance(e, dict) and isinstance(e.get("image"), str):
                return dict(e, image=image(e["image"], ou))
            if isinstance(e, dict) and isinstance(e.get("image"), dict):
                return dict(e, image=maquette(e["image"], ou, t)[0])
            return e

        for champ in ("avant", "apres"):
            if champ in slide:
                slide[champ] = image_imbriquee(slide[champ])
        if isinstance(slide.get("etapes"), list):
            slide["etapes"] = [image_imbriquee(e) for e in slide["etapes"]]
        slides.append(slide)

    # Numérotation des quiz : « Question 2 sur 5 » dans chaque suite de slides quiz.
    groupe: list[dict] = []
    for slide in slides + [{"type": "_fin"}]:
        if slide["type"] == "quiz":
            groupe.append(slide)
            continue
        for k, q in enumerate(groupe, 1):
            q.setdefault("numero", k)
            q.setdefault("total", len(groupe))
        groupe = []

    # Le quiz se projette en deux temps : question, puis réponse (slide dupliquée).
    deroule = []
    for slide in slides:
        if slide["type"] == "quiz":
            deroule.append(dict(slide, _reponse=False))
            deroule.append(dict(slide, _reponse=True, notes=slide.get("explication") or slide.get("notes", "")))
        else:
            deroule.append(slide)
    s["_slides"] = deroule

    types = [x["type"] for x in slides]
    if types and types[0] != "couverture":
        r.avertir("le support ne commence pas par une couverture.")
    chapitres = types.count("chapitre")
    exercices = types.count("exercice") + types.count("exercice-etapes")
    if chapitres and exercices < chapitres:
        r.avertir("{} chapitres pour {} exercices : prévoyez au moins un exercice par chapitre.".format(chapitres, exercices))
    sans_notes = [x["_n"] for x in slides if not x.get("notes") and x["type"] not in ("couverture", "questions", "accompagnement-360", "autres-formations")]
    if sans_notes:
        r.avertir("{} slide(s) sans notes formateur ({}) : ajoutez « notes » à chaque slide de contenu.".format(
            len(sans_notes), ", ".join(map(str, sans_notes[:12])) + (" …" if len(sans_notes) > 12 else "")))
    for message in repetitions(slides):
        r.avertir(message)
    return s, r


# ---------------------------------------------------------------- répétitions

# Mots vides (sans accents, comme ch.normaliser) : seuls les mots pleins comptent pour repérer une redite.
MOTS_VIDES = set(
    "a ai au aux avec c ca car ce cela ces cet cette chaque comme d dans de des deux donc dont du elle elles en est "
    "et etre fait faire faut il ils j je l la le les leur leurs lui m ma mais me meme mes moi mon n ne nos notre nous "
    "on ou par pas peut plus pour puis qu quand que qui s sa sans se ses si son sont sur t ta te tes toi ton tout "
    "toute toutes tous tres tu un une vos votre vous y".split()
)
# Mises en page qui reprennent le plan par construction : elles ne comptent pas comme des redites.
SANS_CONTROLE = {"couverture", "faisons-connaissance", "objectifs", "programme", "chapitre", "raccourcis", "questions",
                 "evaluation", "ressources", "accompagnement-360", "autres-formations"}
CHAMPS_IGNORES = {"type", "notes", "image", "photo", "qrCode", "lien", "x", "y", "bonne", "numero", "total", "_n",
                  "maquette", "genre", "libelle", "explication"}
TAILLE_REDITE = 3  # mots pleins consécutifs
SEUIL_REDITE = 2  # slides
PONCTUATION = " ,.;:!?«»()"


def _morceaux(texte: str) -> tuple[list[str], list[tuple[tuple[str, ...], int, int]]]:
    """Mots d'un texte et ses suites de TAILLE_REDITE mots pleins consécutifs (clé, premier mot, dernier mot)."""
    mots = ch.sans_gras(str(texte or "")).split()
    # « l'outil », « sous-agents » : chaque partie compte, mais le passage affiché garde le mot d'origine.
    pleins = [(k, n) for k, m in enumerate(mots) for n in ch.normaliser(m).split()
              if n not in MOTS_VIDES and len(n) > 1 and not n.isdigit()]
    return mots, [(tuple(n for _, n in pleins[i:i + TAILLE_REDITE]), pleins[i][0], pleins[i + TAILLE_REDITE - 1][0])
                  for i in range(len(pleins) - TAILLE_REDITE + 1)]


def _textes(valeur, champ: str = "") -> list[str]:
    if champ in CHAMPS_IGNORES:
        return []
    if isinstance(valeur, str):
        return [valeur]
    if isinstance(valeur, list):
        return [t for v in valeur for t in _textes(v)]
    if isinstance(valeur, dict):
        return [t for k, v in valeur.items() for t in _textes(v, k)]
    return []


def _passages(textes: dict, plages: list[tuple[int, int, int]]) -> str:
    """Passage le plus long formé par des plages de mots qui se chevauchent dans un même texte."""
    fusions: list[list[int]] = []
    for t, d, f in sorted(plages):
        if fusions and fusions[-1][0] == t and d <= fusions[-1][2] + 1:
            fusions[-1][2] = max(fusions[-1][2], f)
        else:
            fusions.append([t, d, f])
    t, d, f = max(fusions, key=lambda x: x[2] - x[1])
    return " ".join(textes[t][d:f + 1]).strip(PONCTUATION)


def repetitions(slides: list[dict]) -> list[str]:
    """Redites du support : même passage sur plusieurs slides, quiz qui reprend les slides qui le précèdent,
    phrase de notes recopiée. Renvoie les avertissements, les plus répétés d'abord."""
    messages: list[str] = []
    # 1. Même suite de mots pleins sur SEUIL_REDITE slides ou plus (hors mises en page qui reprennent le plan).
    textes: dict[int, list[str]] = {}
    occurrences: dict[tuple, list[tuple[int, int, int, int]]] = {}
    for slide in slides:
        if slide["type"] in SANS_CONTROLE:
            continue
        for texte in _textes({k: v for k, v in slide.items() if k != "_n"}):
            t = len(textes)
            textes[t], suites = _morceaux(texte)
            for cle, d, f in suites:
                occurrences.setdefault(cle, []).append((slide["_n"], t, d, f))
    groupes: dict[tuple, list[tuple[int, int, int]]] = {}
    for cle, liste in occurrences.items():
        numeros = tuple(sorted({n for n, _, _, _ in liste}))
        if len(numeros) >= SEUIL_REDITE:
            groupes.setdefault(numeros, []).extend((t, d, f) for n, t, d, f in liste if n == numeros[0])
    redites = sorted(((numeros, _passages(textes, plages)) for numeros, plages in groupes.items()),
                     key=lambda x: (-len(x[0]), -len(x[1])))
    for numeros, passage in redites[:10]:
        messages.append("redite mot pour mot : « {} » sur les slides {} ; gardez une slide de référence et reformulez "
                        "le rappel.".format(passage, ", ".join(map(str, numeros))))
    if len(redites) > 10:
        reste = len(redites) - 10
        messages.append("redite mot pour mot : {} autre{} passage{} repris d'une slide à l'autre.".format(
            reste, "s" if reste > 1 else "", "s" if reste > 1 else ""))
    # 2. Quiz qui reprend un passage des trois slides qui le précèdent.
    for k, slide in enumerate(slides):
        if slide["type"] != "quiz":
            continue
        props = slide.get("propositions") or []
        bonne = props[slide["bonne"]] if isinstance(slide.get("bonne"), int) and slide["bonne"] < len(props) else ""
        cles = {c for t in (slide.get("question"), bonne) for c, _, _ in _morceaux(t)[1]}
        for avant in [x for x in slides[max(0, k - 3):k] if x["type"] != "quiz"]:
            textes_avant = _textes({c: v for c, v in avant.items() if c != "_n"}) + [str(avant.get("notes") or "")]
            communs = []
            for texte in textes_avant:
                mots, suites = _morceaux(texte)
                communs += [" ".join(mots[d:f + 1]).strip(PONCTUATION) for c, d, f in suites if c in cles]
            if communs:
                messages.append("slide {} (quiz) : reprend « {} » de la slide {} ; posez plutôt une situation nouvelle."
                                .format(slide["_n"], communs[0], avant["_n"]))
                break
    # 3. Phrase de notes formateur recopiée d'une slide à l'autre.
    phrases: dict[str, list[int]] = {}
    for slide in slides:
        notes = slide.get("notes")
        notes = " ".join(notes) if isinstance(notes, list) else str(notes or "")
        for phrase in re.split(r"(?<=[.!?])\s+", notes):
            cle = ch.normaliser(phrase)
            if len(cle.split()) >= 5:
                phrases.setdefault(cle, []).append(slide["_n"])
    for cle, numeros in phrases.items():
        if len(numeros) > 1:
            messages.append("notes : même phrase sur les slides {} ; variez ou supprimez.".format(", ".join(map(str, numeros))))
    return messages


def touches(raccourci: dict, mac: bool = False) -> list[str]:
    """Liste des touches d'un raccourci : ["Ctrl", "C"] ou « Ctrl+C »."""
    t = raccourci.get("touches") or raccourci.get("raccourci") or []
    if isinstance(t, str):
        t = [x.strip() for x in t.split("+") if x.strip()]
    if mac:
        t = [TOUCHES_MAC.get(x.lower(), x) for x in t]
    return t
