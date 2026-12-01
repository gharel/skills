"""Captures d'écran simulées : maquettes d'interface dessinées avec Pillow.

Quand le formateur n'a pas de vraie capture, le support décrit l'écran en quelques blocs (titre, liste,
conversation, formulaire, menu…) et ce module le dessine en PNG, aux proportions de l'emplacement d'image
de la mise en page. Le format est décrit dans references/format-support.md (« Captures simulées »).

Chaque maquette porte la mention « Capture simulée » : elle illustre, elle ne remplace pas une vraie
capture, que le formateur peut substituer à tout moment. Les couleurs neutres viennent de la charte
(charte.json) ; seule la couleur d'accent de l'interface simulée peut être donnée par le support.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import charte as ch

# Emplacement d'image de chaque mise en page, en pixels de la slide de 1920 × 1080 (modèle de design-skazy).
TAILLES = {
    "contenu": (704, 584),
    "capture": (1100, 680),
    "pas-a-pas": (372, 236),
    "avant-apres": (776, 548),
    "image": (1920, 1080),
}
TAILLE_DEFAUT = (1100, 680)
SURECHANTILLON = 2  # le PNG est dessiné au double de l'emplacement, pour rester net à la projection
ZOOM_MINI = 0.6  # en dessous, le texte deviendrait illisible : le contenu en trop est coupé
ZOOM_MAXI = 1.6  # agrandissement d'une maquette peu chargée, tant que rien ne déborde ni n'est coupé
PETITE = 500  # largeur d'emplacement (px) en dessous de laquelle la maquette est un gros plan, sans barre de titre
MENTION = "Capture simulée"

BLOCS = ("titre", "texte", "question", "reponse", "outil", "liste", "choix", "champs", "boutons", "cartes",
         "code", "saisie", "onglets", "tableau")
OPTIONS = {
    "titre": {"texte"},
    "reponse": {"points"},
    "outil": {"detail", "etat"},
    "liste": {"choisi"},
    "choix": {"choisi"},
    "cartes": {"colonnes"},
    "saisie": {"puces", "modele"},
}
COMMUNES = {"cible", "repere"}
CLES_MAQUETTE = {"titre", "fenetre", "adresse", "theme", "couleur", "laterale", "blocs", "panneau", "mention"}

# Polices d'interface du poste (Windows, macOS, Linux), puis la police intégrée à Pillow.
POLICES = {
    "normal": ["segoeui.ttf", "arial.ttf", "helvetica.ttc", "dejavusans.ttf", "liberationsans-regular.ttf",
               "notosans-regular.ttf"],
    "gras": ["segoeuib.ttf", "seguisb.ttf", "arialbd.ttf", "arial bold.ttf", "dejavusans-bold.ttf",
             "liberationsans-bold.ttf", "notosans-bold.ttf"],
    "mono": ["consola.ttf", "cascadiamono.ttf", "menlo.ttc", "dejavusansmono.ttf", "liberationmono-regular.ttf",
             "cour.ttf"],
}


@lru_cache(maxsize=1)
def _fichiers_polices() -> dict[str, Path]:
    dossiers = [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts", Path("/System/Library/Fonts"),
                Path("/Library/Fonts"), Path.home() / "Library" / "Fonts", Path("/usr/share/fonts"),
                Path("/usr/local/share/fonts"), Path.home() / ".fonts", Path.home() / ".local" / "share" / "fonts"]
    trouves: dict[str, Path] = {}
    for dossier in dossiers:
        if not dossier.is_dir():
            continue
        for racine, _, fichiers in os.walk(dossier):
            for nom in fichiers:
                trouves.setdefault(nom.lower(), Path(racine) / nom)
    return trouves


@lru_cache(maxsize=None)
def _police(style: str, taille: int):
    """(police Pillow, faux gras) : le faux gras épaissit le trait quand aucune police grasse n'est trouvée."""
    from PIL import ImageFont

    fichiers = _fichiers_polices()
    for nom in POLICES[style]:
        if nom in fichiers:
            try:
                return ImageFont.truetype(str(fichiers[nom]), taille), False
            except OSError:
                continue
    if style == "gras":
        return _police("normal", taille)[0], True
    return ImageFont.load_default(taille), False


def _luminance(couleur: str) -> float:
    r, g, b = (x / 255 for x in ch.rgb(couleur))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def couleurs(theme: str, accent: str) -> dict[str, str]:
    """Couleurs neutres de l'interface simulée, tirées de la charte, et dérivées de l'accent."""
    c, j = ch.COULEURS, ch.CHARTE["jetons"]
    if theme == "sombre":
        base = {"fond": j["dark-3"], "laterale": j["dark-2"], "chrome": j["dark-2"], "bordure": j["dark"],
                "texte": j["white"], "secondaire": j["gray-500"], "bulle": j["dark-2"], "champ": j["dark-3"]}
    else:
        base = {"fond": j["white"], "laterale": c["fondCarte"], "chrome": c["fondGris"], "bordure": c["bordure"],
                "texte": c["texte"], "secondaire": c["gris"], "bulle": c["fondGris"], "champ": j["white"]}
    base.update(accent=accent, surAccent=j["white"] if _luminance(accent) < 0.6 else c["texte"],
                teinte=ch.melange(accent, base["fond"], 0.12), codeFond=c["codeFond"], codeTexte=c["codeTexte"],
                blanc=j["white"])
    return base


def _etoile(texte: str) -> tuple[str, bool]:
    """« *Libellé » : élément actif, choisi ou principal."""
    texte = str(texte or "")
    return (texte[1:], True) if texte.startswith("*") else (texte, False)


class Toile:
    """Dessin en unités logiques (pixels de l'emplacement, divisés par le zoom) ; mode mesure sans dessin."""

    def __init__(self, largeur: int, hauteur: int, zoom: float, coul: dict, dessin: bool):
        from PIL import Image, ImageDraw

        self.k = zoom
        self.z = SURECHANTILLON * zoom
        self.W, self.H = largeur / zoom, hauteur / zoom
        self.c = coul
        self.dessin = dessin
        taille = (largeur * SURECHANTILLON, hauteur * SURECHANTILLON) if dessin else (1, 1)
        # Coins transparents de la couleur du fond : le PPTX, qui passe les captures en JPEG, n'y met pas de noir.
        self.im = Image.new("RGBA", taille, ch.rgb(coul["fond"]) + (0,))
        self.d = ImageDraw.Draw(self.im)
        self.reperes: dict[int, tuple[float, float]] = {}
        self.chrome = 0.0
        self.coupures = 0  # textes raccourcis par « … » : un agrandissement ne doit pas en ajouter

    def p(self, v: float) -> int:
        return round(v * self.z)

    def police(self, taille: float, style: str = "normal"):
        return _police(style, max(6, round(taille * self.z)))

    def largeur(self, texte: str, taille: float, style: str = "normal") -> float:
        return self.police(taille, style)[0].getlength(texte) / self.z

    # -- formes

    def rect(self, x, y, w, h, r=0, fond=None, bord=None, epaisseur=1.0):
        if not self.dessin or w <= 0 or h <= 0:
            return
        boite = [self.p(x), self.p(y), self.p(x + w) - 1, self.p(y + h) - 1]
        self.d.rounded_rectangle(boite, radius=self.p(r), fill=fond, outline=bord,
                                 width=max(1, self.p(epaisseur)) if bord else 0)

    def ligne(self, points, couleur, epaisseur=1.0):
        if self.dessin:
            self.d.line([(self.p(a), self.p(b)) for a, b in points], fill=couleur, width=max(1, self.p(epaisseur)),
                        joint="curve")

    def rond(self, cx, cy, r, fond=None, bord=None, epaisseur=1.0):
        if self.dessin:
            self.d.ellipse([self.p(cx - r), self.p(cy - r), self.p(cx + r), self.p(cy + r)], fill=fond, outline=bord,
                           width=max(1, self.p(epaisseur)) if bord else 0)

    def chevron(self, cx, cy, s, couleur, haut=False):
        dy = -s / 2 if haut else s / 2
        self.ligne([(cx - s, cy - dy), (cx, cy + dy), (cx + s, cy - dy)], couleur, 1.6)

    def coche(self, cx, cy, s, couleur):
        self.ligne([(cx - s, cy), (cx - s / 3, cy + s * 0.7), (cx + s, cy - s * 0.7)], couleur, 1.8)

    def ombre(self, x, y, w, h, r):
        if not self.dessin:
            return
        from PIL import Image, ImageDraw, ImageFilter

        calque = Image.new("RGBA", self.im.size, (0, 0, 0, 0))
        ImageDraw.Draw(calque).rounded_rectangle([self.p(x), self.p(y + 4), self.p(x + w), self.p(y + h + 4)],
                                                 radius=self.p(r), fill=(0, 0, 0, 60))
        self.im.alpha_composite(calque.filter(ImageFilter.GaussianBlur(self.p(9))))

    # -- textes

    def texte(self, x, y, texte, taille, couleur, style="normal", ancre="la", brut=False):
        """Une ligne de texte ; renvoie sa largeur. brut : sans typographie (code)."""
        texte = str(texte or "") if brut else ch.typographie(texte)
        police, faux = self.police(taille, style)
        if self.dessin and texte:
            self.d.text((self.p(x), self.p(y)), texte, font=police, fill=couleur, anchor=ancre,
                        stroke_width=max(1, round(taille * self.z / 28)) if faux else 0, stroke_fill=couleur)
        return police.getlength(texte) / self.z

    def coupe(self, texte, taille, w, style="normal", brut=False, compter=True) -> str:
        """Texte raccourci par « … » pour tenir dans la largeur w."""
        texte = str(texte or "") if brut else ch.typographie(ch.sans_gras(str(texte or "")))
        if self.largeur(texte, taille, style) <= w:
            return texte
        self.coupures += compter
        while texte and self.largeur(texte + "…", taille, style) > w:
            texte = texte[:-1]
        return texte.rstrip() + "…"

    def lignes(self, texte, taille, w, style=None) -> list[list[tuple[str, bool, bool]]]:
        """Découpe en lignes de mots (mot, gras, collé au précédent), gras **…** compris ; « \\n » force un retour.

        Un mot est collé quand rien ne le sépare du précédent : ponctuation après un passage en gras, ou
        « : » précédé de l'espace insécable de la typographie.
        """
        resultat = []
        for paragraphe in str(texte or "").split("\n"):
            mots: list[tuple[str, bool, bool]] = []
            espace_avant = True
            for seg, gras in ch.segments_gras(paragraphe):
                for k, mot in enumerate(seg.split(" ")):
                    if mot:
                        colle = (k == 0 and not espace_avant) or mot.startswith(ch.NBSP)
                        mots.append((mot, gras, bool(mots) and colle))
                espace_avant = seg.endswith(" ")
            ligne, occupe = [], 0.0
            for mot, gras, colle in mots:
                lm = self.largeur(mot, taille, style or ("gras" if gras else "normal"))
                espace = self.largeur(" ", taille) if ligne and not colle else 0
                if ligne and not colle and occupe + espace + lm > w:
                    resultat.append(ligne)
                    ligne, occupe, espace = [], 0.0, 0
                ligne.append((mot, gras, colle and bool(ligne)))
                occupe += espace + lm
            resultat.append(ligne)
        return resultat

    def largeur_ligne(self, ligne, taille, style=None) -> float:
        return sum(self.largeur(m, taille, style or ("gras" if g else "normal")) + (0 if c or not k else self.largeur(" ", taille))
                   for k, (m, g, c) in enumerate(ligne))

    def paragraphe(self, x, y, w, texte, taille, couleur, interligne=1.42, max_lignes=None, style=None) -> float:
        """Texte sur plusieurs lignes, avec gras ; renvoie la hauteur occupée."""
        lignes = self.lignes(texte, taille, w, style)
        if max_lignes and len(lignes) > max_lignes:
            self.coupures += 1
            lignes = lignes[:max_lignes]
            mot, gras, colle = lignes[-1][-1] if lignes[-1] else ("", False, False)
            lignes[-1] = lignes[-1][:-1] + [(mot + "…", gras, colle)]
        pas = taille * interligne
        for n, ligne in enumerate(lignes):
            cx = x
            for k, (mot, gras, colle) in enumerate(ligne):
                if k and not colle:
                    cx += self.largeur(" ", taille)
                cx += self.texte(cx, y + n * pas + taille, mot, taille, couleur, style or ("gras" if gras else "normal"),
                                 ancre="ls")
        return len(lignes) * pas

    def tuile(self, x, y, s, nom, icone=None):
        """Logo d'application simulé : icône Lucide de la charte, sinon initiale sur une couleur de catégorie."""
        if not self.dessin:
            return
        fichier = ch.DOSSIER_CHARTE / "icones" / "{}.png".format(icone or "")
        if icone and fichier.exists():
            self.rect(x, y, s, s, s * 0.28, fond=self.c["teinte"])
            taille = self.p(s * 0.58)
            dessin = ch.icone_image(icone, self.c["accent"], taille)
            self.im.alpha_composite(dessin, (self.p(x + s / 2) - taille // 2, self.p(y + s / 2) - taille // 2))
            return
        cats = ch.CHARTE["categories"]
        cat = cats[sum(map(ord, nom or "?")) % len(cats)]
        self.rect(x, y, s, s, s * 0.28, fond=cat["couleur"])
        self.texte(x + s / 2, y + s / 2, (ch.sans_gras(nom or "?").strip() or "?")[0].upper(), s * 0.5,
                   cat["surCouleur"], "gras", ancre="mm")

    def bouton(self, x_droite, y, libelle, principal=False, hauteur=30, taille=12.5) -> float:
        """Bouton aligné à droite sur x_droite ; renvoie sa largeur."""
        libelle = str(libelle)
        menu = libelle.endswith("▾")
        libelle = libelle.rstrip("▾ ").strip()
        w = self.largeur(libelle, taille, "gras") + 28 + (14 if menu else 0)
        x = x_droite - w
        c = self.c
        self.rect(x, y, w, hauteur, hauteur / 2 if hauteur < 32 else 8, fond=c["accent"] if principal else c["champ"],
                  bord=None if principal else c["bordure"])
        couleur = c["surAccent"] if principal else c["texte"]
        self.texte(x + 14, y + hauteur / 2, libelle, taille, couleur, "gras", ancre="lm")
        if menu:
            self.chevron(x + w - 15, y + hauteur / 2, 3.2, couleur)
        return w

    def repere(self, bloc, x, y):
        numero = bloc.get("repere") if isinstance(bloc, dict) else None
        if isinstance(numero, int) and numero not in self.reperes:
            self.reperes[numero] = (round(100 * x / self.W, 1), round(100 * y / self.H, 1))


# ---------------------------------------------------------------- blocs


def _bloc(t: Toile, b: dict, x: float, y: float, w: float) -> float:
    """Dessine (ou mesure) un bloc ; renvoie sa hauteur."""
    c = t.c
    if "titre" in b:
        h = t.paragraphe(x, y, w, b["titre"], 20, c["texte"], 1.25, style="gras")
        if b.get("texte"):
            h += 4 + t.paragraphe(x, y + h + 4, w, b["texte"], 13, c["secondaire"])
        return h
    if "texte" in b:
        return t.paragraphe(x, y, w, b["texte"], 14, c["texte"])
    if "question" in b:
        largeur_max = w * 0.78
        lignes = t.lignes(b["question"], 14, largeur_max - 28)
        large = max([t.largeur_ligne(li, 14) for li in lignes] + [40])
        bw = min(largeur_max, large + 28)
        hauteur = len(t.lignes(b["question"], 14, bw - 28)) * 14 * 1.42
        t.rect(x + w - bw, y, bw, hauteur + 20, 14, fond=c["bulle"])
        t.paragraphe(x + w - bw + 14, y + 10, bw - 28, b["question"], 14, c["texte"])
        return hauteur + 20
    if "reponse" in b:
        h = t.paragraphe(x, y, w, b["reponse"], 14, c["texte"]) if b["reponse"] else 0
        for point in b.get("points") or []:
            h += 6
            t.rond(x + 6, y + h + 9.5, 2.4, fond=c["texte"])
            h += t.paragraphe(x + 18, y + h, w - 18, point, 14, c["texte"])
        return h
    if "outil" in b:
        detail = b.get("detail")
        ht = min(2, len(t.lignes(b["outil"], 13, w - 50, "gras"))) * 13 * 1.35
        hd = min(2, len(t.lignes(detail, 12, w - 50))) * 12 * 1.35 if detail else 0
        h = 20 + ht + (2 + hd if detail else 0)
        t.rect(x, y, w, h, 9, fond=c["fond"], bord=c["bordure"])
        cx, cy = x + 20, y + 10 + 13 * 0.68
        if b.get("etat") == "encours":
            t.rond(cx, cy, 7, bord=c["accent"], epaisseur=1.8)
        else:
            t.rond(cx, cy, 8, fond=c["accent"])
            t.coche(cx, cy, 3.6, c["surAccent"])
        t.paragraphe(x + 36, y + 10, w - 50, b["outil"], 13, c["texte"], 1.35, max_lignes=2, style="gras")
        if detail:
            t.paragraphe(x + 36, y + 12 + ht, w - 50, detail, 12, c["secondaire"], 1.35, max_lignes=2)
        return h
    if "liste" in b:
        return _liste(t, b, x, y, w)
    if "choix" in b:
        return _choix(t, b, x, y, w)
    if "champs" in b:
        h = 0.0
        for champ in b["champs"]:
            champ = champ if isinstance(champ, dict) else {"valeur": champ}
            if champ.get("label"):
                t.texte(x, y + h, champ["label"], 12, c["secondaire"], "gras")
                h += 19
            valeur = str(champ.get("valeur", ""))
            menu = bool(champ.get("liste")) or valeur.endswith("▾")
            valeur = valeur.rstrip("▾ ")
            nb = max(1, len(t.lignes(valeur, 13.5, w - 44)))
            hc = 18 + nb * 19
            t.rect(x, y + h, w, hc, 8, fond=c["champ"], bord=c["bordure"])
            t.paragraphe(x + 12, y + h + 9, w - 44, valeur, 13.5, c["texte"], 1.4)
            if menu:
                t.chevron(x + w - 18, y + h + hc / 2, 3.6, c["secondaire"])
            t.repere(champ, x - 2, y + h + hc / 2)
            h += hc + 10
        return h - 10
    if "boutons" in b:
        droite = x + w
        for libelle in reversed(b["boutons"]):
            libelle, principal = _etoile(libelle)
            droite -= t.bouton(droite, y, libelle, principal, 32, 13) + 8
        return 32
    if "cartes" in b:
        return _cartes(t, b, x, y, w)
    if "code" in b:
        lignes = str(b["code"]).split("\n")
        h = 24 + len(lignes) * 12.5 * 1.55
        t.rect(x, y, w, h, 10, fond=c["codeFond"])
        for n, ligne in enumerate(lignes):
            t.texte(x + 14, y + 12 + n * 12.5 * 1.55, t.coupe(ligne, 12.5, w - 28, "mono", brut=True), 12.5,
                    c["codeTexte"], "mono", brut=True)
        return h
    if "saisie" in b:
        h = 88
        t.rect(x, y, w, h, 16, fond=c["champ"], bord=c["bordure"])
        t.texte(x + 16, y + 14, t.coupe(b["saisie"], 14, w - 32), 14, c["secondaire"])
        bx = x + 14
        for puce in b.get("puces") or []:
            puce = str(puce)
            pw = max(28, t.largeur(puce, 12.5) + 20)
            t.rect(bx, y + 50, pw, 26, 13, bord=c["bordure"])
            t.texte(bx + pw / 2, y + 63, puce, 12.5, c["texte"], ancre="mm")
            bx += pw + 6
        t.rond(x + w - 27, y + 63, 14, fond=c["accent"])
        t.ligne([(x + w - 27, y + 69), (x + w - 27, y + 57)], c["surAccent"], 1.8)
        t.chevron(x + w - 27, y + 59.5, 4.2, c["surAccent"], haut=True)
        if b.get("modele"):
            modele = str(b["modele"]).rstrip("▾ ")
            mw = t.largeur(modele, 12.5)
            t.texte(x + w - 58 - mw - 10, y + 63, modele, 12.5, c["secondaire"], ancre="lm")
            t.chevron(x + w - 58, y + 63, 3, c["secondaire"])
        return h
    if "onglets" in b:
        t.ligne([(x, y + 34), (x + w, y + 34)], c["bordure"])
        ox = x
        for onglet in b["onglets"]:
            libelle, actif = _etoile(onglet)
            lw = t.largeur(libelle, 13.5, "gras" if actif else "normal")
            t.texte(ox, y + 17, libelle, 13.5, c["texte"] if actif else c["secondaire"], "gras" if actif else "normal",
                    ancre="lm")
            if actif:
                t.rect(ox, y + 32, lw, 3, 1.5, fond=c["accent"])
            ox += lw + 24
        return 35
    if "tableau" in b:
        return _tableau(t, b, x, y, w)
    return 0


def _liste(t: Toile, b: dict, x, y, w) -> float:
    c = t.c
    lignes = [e if isinstance(e, dict) else {"titre": e} for e in b["liste"]]
    hauteurs = [54 if e.get("texte") else 44 for e in lignes]
    total = sum(hauteurs)
    t.rect(x, y, w, total, 10, fond=c["fond"], bord=c["bordure"])
    cy = y
    for n, (e, h) in enumerate(zip(lignes, hauteurs)):
        if n == b.get("choisi"):
            t.rect(x + 1, cy + 1, w - 2, h - 2, 9, fond=c["teinte"])
        if n:
            t.ligne([(x + 12, cy), (x + w - 12, cy)], c["bordure"])
        gauche = x + 14
        if e.get("icone") is not False:
            t.tuile(gauche, cy + h / 2 - 14, 28, e.get("titre"), e.get("icone"))
            gauche += 40
        droite = x + w - 14
        if "bascule" in e:
            actif = bool(e["bascule"])
            t.rect(droite - 34, cy + h / 2 - 10, 34, 20, 10, fond=c["accent"] if actif else c["bordure"])
            t.rond(droite - (10 if actif else 24), cy + h / 2, 7.5, fond=c["blanc"])
            droite -= 46
        if e.get("bouton"):
            libelle, principal = _etoile(e["bouton"])
            droite -= t.bouton(droite, cy + h / 2 - 14, libelle, principal, 28, 12) + 10
        if e.get("etat"):
            ew = t.largeur(e["etat"], 12, "gras")
            t.texte(droite - ew, cy + h / 2, e["etat"], 12, c["accent"], "gras", ancre="lm")
            t.coche(droite - ew - 12, cy + h / 2, 4, c["accent"])
            droite -= ew + 28
        largeur_texte = droite - gauche - 6
        if e.get("texte"):
            t.texte(gauche, cy + h / 2 - 9, t.coupe(e.get("titre"), 13.5, largeur_texte, "gras"), 13.5, c["texte"], "gras",
                    ancre="lm")
            t.texte(gauche, cy + h / 2 + 10, t.coupe(e["texte"], 12, largeur_texte), 12, c["secondaire"], ancre="lm")
        else:
            t.texte(gauche, cy + h / 2, t.coupe(e.get("titre"), 13.5, largeur_texte, "gras"), 13.5, c["texte"], "gras",
                    ancre="lm")
        t.repere(e, x + 2, cy + h / 2)
        cy += h
    return total


def _choix(t: Toile, b: dict, x, y, w) -> float:
    c = t.c
    lw = min(w, 380)
    elements = [e if isinstance(e, dict) else {"titre": e} for e in b["choix"]]
    hauteurs = []
    for e in elements:
        h = 22
        if e.get("texte"):
            h += min(2, len(t.lignes(e["texte"], 12, lw - 60))) * 12 * 1.4
        hauteurs.append(max(38, h + 12))
    total = sum(hauteurs) + 12
    t.ombre(x, y, lw, total, 12)
    t.rect(x, y, lw, total, 12, fond=c["fond"], bord=c["bordure"])
    cy = y + 6
    for n, (e, h) in enumerate(zip(elements, hauteurs)):
        if n == b.get("choisi"):
            t.rect(x + 6, cy, lw - 12, h, 8, fond=c["teinte"])
            t.coche(x + lw - 26, cy + h / 2, 4.5, c["accent"])
        t.texte(x + 18, cy + 9, t.coupe(e.get("titre"), 13.5, lw - 60, "gras"), 13.5, c["texte"], "gras")
        if e.get("texte"):
            t.paragraphe(x + 18, cy + 29, lw - 60, e["texte"], 12, c["secondaire"], 1.4, max_lignes=2)
        t.repere(e, x + 4, cy + h / 2)
        cy += h
    return total


def _cartes(t: Toile, b: dict, x, y, w) -> float:
    c = t.c
    cartes = [e if isinstance(e, dict) else {"titre": e} for e in b["cartes"]]
    colonnes = int(b.get("colonnes") or (3 if w > 560 else 2))
    ecart = 12
    cw = (w - ecart * (colonnes - 1)) / colonnes
    h_total = 0.0
    for debut in range(0, len(cartes), colonnes):
        rangee = cartes[debut:debut + colonnes]
        hauteurs = []
        for e in rangee:
            h = 14 + 32 + 10 + min(2, len(t.lignes(e.get("titre"), 13.5, cw - 28, "gras"))) * 13.5 * 1.3
            if e.get("texte"):
                h += 4 + min(3, len(t.lignes(e["texte"], 12, cw - 28))) * 12 * 1.4
            hauteurs.append(h + 14)
        hr = max(hauteurs)
        for k, e in enumerate(rangee):
            cx = x + k * (cw + ecart)
            cy = y + h_total
            t.rect(cx, cy, cw, hr, 10, fond=c["fond"], bord=c["accent"] if e.get("cible") else c["bordure"],
                   epaisseur=2 if e.get("cible") else 1)
            t.tuile(cx + 14, cy + 14, 32, e.get("titre"), e.get("icone"))
            if e.get("etiquette"):
                ew = t.largeur(e["etiquette"], 10.5, "gras") + 16
                t.rect(cx + cw - 14 - ew, cy + 18, ew, 20, 10, fond=c["teinte"])
                t.texte(cx + cw - 14 - ew / 2, cy + 28, e["etiquette"], 10.5, c["accent"], "gras", ancre="mm")
            hh = t.paragraphe(cx + 14, cy + 56, cw - 28, e.get("titre"), 13.5, c["texte"], 1.3, max_lignes=2, style="gras")
            if e.get("texte"):
                t.paragraphe(cx + 14, cy + 60 + hh, cw - 28, e["texte"], 12, c["secondaire"], 1.4, max_lignes=3)
            t.repere(e, cx + 4, cy + 30)
        h_total += hr + ecart
    return h_total - ecart


def _tableau(t: Toile, b: dict, x, y, w) -> float:
    c = t.c
    rangees = [[str(v) for v in r] for r in b["tableau"] if isinstance(r, list)]
    if not rangees:
        return 0
    n = max(len(r) for r in rangees)
    poids = [max(4, min(30, max(len(r[k]) if k < len(r) else 0 for r in rangees))) for k in range(n)]
    largeurs = [w * p / sum(poids) for p in poids]
    h = 34 * len(rangees)
    t.rect(x, y, w, h, 8, fond=c["fond"], bord=c["bordure"])
    t.rect(x + 1, y + 1, w - 2, 33, 7, fond=c["chrome"])
    for i, rangee in enumerate(rangees):
        cy = y + 34 * i
        if i:
            t.ligne([(x, cy), (x + w, cy)], c["bordure"])
        cx = x
        for k in range(n):
            valeur = rangee[k] if k < len(rangee) else ""
            style = "gras" if i == 0 else "normal"
            t.texte(cx + 10, cy + 17, t.coupe(valeur, 12.5, largeurs[k] - 20, style), 12.5,
                    c["secondaire"] if i == 0 else c["texte"], style, ancre="lm")
            cx += largeurs[k]
    return h


def _hauteur_blocs(t: Toile, blocs: list, x, y, w, ecart=14) -> tuple[float, float]:
    """Dessine une pile de blocs (saisie finale ancrée en bas) ; renvoie (hauteur de la pile, hauteur de la saisie)."""
    if not blocs:
        return 0.0, 0.0
    bas = blocs[-1] if "saisie" in blocs[-1] else None
    pile = blocs[:-1] if bas else blocs
    h = 0.0
    for b in pile:
        hb = _bloc(t, b, x, y + h, w)
        _cible(t, b, x, y + h, w, hb)
        h += hb + ecart
    hs = 0.0
    if bas:
        hs = _bloc(Toile(1, 1, t.k, t.c, False), bas, x, 0, w)
    return max(0.0, h - ecart), hs


def _cible(t: Toile, b: dict, x, y, w, h):
    if b.get("cible"):
        t.rect(x - 5, y - 5, w + 10, h + 10, 12, bord=t.c["accent"], epaisseur=2.2)
    t.repere(b, x + w + 11, y + min(h, 40) / 2)


# ---------------------------------------------------------------- maquette complète


def controler(maquette: dict) -> list[str]:
    """Clés inconnues d'une maquette : chaque bloc doit avoir l'une des clés de BLOCS."""
    if not isinstance(maquette, dict):
        return ["la maquette doit être un objet JSON."]
    avertissements = ["clé de maquette inconnue « {} »".format(k) for k in maquette if k not in CLES_MAQUETTE]
    piles = [maquette.get("blocs") or []]
    if isinstance(maquette.get("panneau"), dict):
        piles.append(maquette["panneau"].get("blocs") or [])
    for pile in piles:
        for b in pile:
            types = [k for k in BLOCS if isinstance(b, dict) and k in b]
            if not types:
                avertissements.append("bloc sans type reconnu : {} (types : {})".format(
                    sorted(b) if isinstance(b, dict) else b, ", ".join(BLOCS)))
                continue
            permises = {types[0]} | OPTIONS.get(types[0], set()) | COMMUNES
            avertissements += ["option « {} » ignorée dans un bloc « {} »".format(k, types[0]) for k in b if k not in permises]
    return avertissements


def _dessiner(m: dict, largeur: int, hauteur: int, zoom: float, coul: dict, dessin: bool) -> tuple[Toile, float]:
    """Dessine la maquette ; renvoie la toile et le débordement vertical (négatif : place restante)."""
    t = Toile(largeur, hauteur, zoom, coul, dessin)
    c = t.c
    W, H = t.W, t.H
    t.rect(0, 0, W, H, 12, fond=c["fond"])
    fenetre = m.get("fenetre") or ("aucune" if largeur < PETITE else "application")
    haut = 0.0
    if fenetre in ("application", "navigateur"):
        haut = 38.0
        t.rect(0, 0, W, haut, 0, fond=c["chrome"])
        t.ligne([(0, haut), (W, haut)], c["bordure"])
        for k in range(3):
            t.rond(18 + k * 17, haut / 2, 5.2, fond=c["bordure"])
        if fenetre == "navigateur":
            aw = min(W * 0.6, 520)
            t.rect(W / 2 - aw / 2, 7, aw, haut - 14, (haut - 14) / 2, fond=c["fond"], bord=c["bordure"])
            t.texte(W / 2 - aw / 2 + 14, haut / 2, t.coupe(m.get("adresse") or "", 12, aw - 28, compter=False), 12, c["secondaire"],
                    ancre="lm")
        elif m.get("titre"):
            t.texte(W / 2, haut / 2, t.coupe(m["titre"], 12.5, W * 0.5, "gras", compter=False), 12.5, c["secondaire"], "gras",
                    ancre="mm")
    gauche = 0.0
    laterale = m.get("laterale") or []
    if laterale:
        gauche = max(120.0, min(210.0, W * 0.24))
        t.rect(0, haut, gauche, H - haut, 0, fond=c["laterale"])
        t.ligne([(gauche, haut), (gauche, H)], c["bordure"])
        cy = haut + 14
        for e in laterale:
            e = e if isinstance(e, dict) else {"titre": e}
            libelle, actif = _etoile(e.get("titre"))
            actif = actif or bool(e.get("actif"))
            if actif:
                t.rect(8, cy, gauche - 16, 30, 8, fond=c["teinte"])
            couleur = c["accent"] if libelle.startswith("+") else c["texte"]
            style = "gras" if actif or libelle.startswith("+") else "normal"
            t.texte(18, cy + 15, t.coupe(libelle, 13, gauche - 36, style, compter=False), 13, couleur, style, ancre="lm")
            t.repere(e, gauche - 14, cy + 15)
            cy += 34
    panneau = m.get("panneau") if isinstance(m.get("panneau"), dict) else None
    zone = W - gauche
    pw = zone * float(panneau.get("largeur", 0.42)) if panneau else 0.0
    marge = 22.0 if zone - pw > 360 else 16.0
    x, w = gauche + marge, zone - pw - 2 * marge
    # Sans barre de titre, la mention « Capture simulée » se place en bas à droite : on lui garde sa place.
    reserve = 0.0 if haut or m.get("mention") is False else 24.0
    disponible = H - haut - 2 * marge - reserve
    blocs = m.get("blocs") or []
    y0 = haut + marge
    if fenetre == "aucune" and not laterale and not panneau and blocs and "saisie" not in blocs[-1]:
        # Gros plan : la pile se centre verticalement.
        y0 += max(0.0, (disponible - _hauteur_blocs(Toile(largeur, hauteur, zoom, coul, False), blocs, x, 0, w)[0]) / 2)
    h_pile, h_saisie = _hauteur_blocs(t, blocs, x, y0, w)
    deborde = h_pile + (h_saisie + 14 if h_saisie else 0) - disponible
    if h_saisie:
        bas = m["blocs"][-1]
        _bloc(t, bas, x, H - marge - reserve - h_saisie, w)
        _cible(t, bas, x, H - marge - reserve - h_saisie, w, h_saisie)
    if panneau:
        px = W - pw
        t.rect(px, haut, pw, H - haut, 0, fond=c["fond"])
        t.ligne([(px, haut), (px, H)], c["bordure"])
        ph = 0.0
        if panneau.get("titre"):
            ph = 36.0
            t.texte(px + 16, haut + ph / 2, t.coupe(panneau["titre"], 13, pw - 32, "gras"), 13, c["texte"], "gras", ancre="lm")
            t.ligne([(px, haut + ph), (W, haut + ph)], c["bordure"])
        t.repere(panneau, W - 22, haut + 18)
        h_panneau, _ = _hauteur_blocs(t, panneau.get("blocs") or [], px + 16, haut + ph + 16, pw - 32)
        deborde = max(deborde, h_panneau - (H - haut - ph - 32))
    t.chrome = haut
    return t, deborde


def dessiner_maquette(maquette: dict, taille: tuple[int, int] = TAILLE_DEFAUT, accent: str | None = None,
                      defauts: dict | None = None) -> tuple[bytes, dict[int, tuple[float, float]], list[str]]:
    """PNG de la maquette aux proportions de l'emplacement (taille en pixels de slide), positions des repères
    en % de l'image ({numéro: (x, y)}) et avertissements."""
    from PIL import Image, ImageChops, ImageDraw

    m = dict(defauts or {}, **(maquette or {}))
    avertissements = controler(maquette)
    largeur, hauteur = taille
    coul = couleurs("sombre" if m.get("theme") == "sombre" else "clair",
                    m.get("couleur") or accent or ch.COULEURS["primaire"])
    # Zoom : réduit si le contenu déborde ; agrandi si la maquette est peu chargée, tant que rien ne déborde
    # et qu'aucun texte de plus n'est raccourci.
    zoom, valide = 1.0, None
    for _ in range(10):
        mesure, deborde = _dessiner(m, largeur, hauteur, zoom, coul, False)
        hauteur_logique = hauteur / zoom
        if valide is not None and (deborde > 0.5 or mesure.coupures > valide[1]):
            zoom = valide[0]  # l'agrandissement est allé trop loin : on garde le dernier zoom qui tenait
            break
        if deborde > 0.5:
            if zoom <= ZOOM_MINI:
                break
            zoom = max(ZOOM_MINI, zoom * (hauteur_logique / (hauteur_logique + deborde)) ** 0.75)
        elif deborde < -0.08 * hauteur_logique and zoom < ZOOM_MAXI:
            valide = (zoom, mesure.coupures)
            zoom = min(ZOOM_MAXI, zoom * min(1.15, (hauteur_logique / (hauteur_logique + deborde)) ** 0.5))
        else:
            break
    t, deborde = _dessiner(m, largeur, hauteur, zoom, coul, True)
    if deborde > 0.5:
        avertissements.append("maquette trop chargée : le bas est coupé, retirez un bloc.")
    mention = m.get("mention", MENTION)
    if mention:
        mw = t.largeur(mention, 10.5, "gras") + 18
        y = t.chrome / 2 - 10 if t.chrome else t.H - 30
        t.rect(t.W - mw - 10, y, mw, 20, 10, fond=coul["fond"], bord=coul["bordure"])
        t.texte(t.W - 10 - mw / 2, y + 10, mention, 10.5, coul["secondaire"], "gras", ancre="mm")
    # Coins arrondis de la fenêtre, puis son contour.
    masque = Image.new("L", t.im.size, 0)
    ImageDraw.Draw(masque).rounded_rectangle([0, 0, t.im.width - 1, t.im.height - 1], radius=t.p(12), fill=255)
    t.im.putalpha(ImageChops.multiply(t.im.getchannel("A"), masque))
    t.rect(0, 0, t.W, t.H, 12, bord=coul["bordure"])
    return ch.png(t.im), t.reperes, avertissements
