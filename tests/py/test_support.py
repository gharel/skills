import base64
import io
import json
import re

import pytest
from conftest import SKILLS

import charte as ch
import support_modele as m

EXEMPLE = SKILLS / "skazy-support-formation" / "exemples" / "support-exemple.json"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
PX = 6350


def support(**modifs):
    donnees = json.loads(EXEMPLE.read_text(encoding="utf-8"))
    donnees.update(modifs)
    return m.normaliser_support(donnees)


def presentation(s):
    from pptx import Presentation
    from support_pptx import rendre_pptx

    return Presentation(io.BytesIO(rendre_pptx(s)))


@pytest.fixture(scope="module")
def anime():
    """Le support d'exemple rendu une seule fois : couples (slide du JSON, slide du PPTX)."""
    s, _ = support()
    return list(zip(s["_slides"], presentation(s).slides))


def clics(slide) -> list[list[int]]:
    """Identifiants des formes de chaque clic, lus dans le XML p:timing."""
    timing = slide._element.find(P + "timing")
    if timing is None:
        return []
    seq = timing.find(".//{}cTn[@nodeType='mainSeq']".format(P))
    return [list(dict.fromkeys(int(t.get("spid")) for t in clic.iter(P + "spTgt"))) for clic in seq.find(P + "childTnLst")]


def a_du_contenu(sh) -> bool:
    return sh.shape_type == 13 or (sh.has_text_frame and sh.text_frame.text.strip() != "")  # 13 : image


def dedans(a, b, marge=2 * PX) -> bool:
    """La forme a tient-elle dans le cadre de b ?"""
    return (
        a.left >= b.left - marge
        and a.top >= b.top - marge
        and a.left + a.width <= b.left + b.width + marge
        and a.top + a.height <= b.top + b.height + marge
    )


def test_exemple_couvre_les_30_mises_en_page():
    s, rapport = support()
    assert rapport.erreurs == []
    assert {x["type"] for x in s["_slides"]} == set(m.TYPES)


def test_quiz_en_deux_slides_et_numerotation():
    s, _ = support()
    quiz = [x for x in s["_slides"] if x["type"] == "quiz"]
    assert len(quiz) == 4
    assert [q["_reponse"] for q in quiz] == [False, True, False, True]
    assert (quiz[0]["numero"], quiz[0]["total"]) == (1, 2)
    assert [x["numero"] for x in s["_slides"] if x["type"] == "chapitre"] == [1, 2, 3]


def test_erreurs():
    slides = [{"type": "inconnu"}, {"type": "quiz", "question": "?", "propositions": ["a", "b"], "bonne": 5}]
    _, rapport = support(slides=slides)
    textes = " ".join(rapport.erreurs)
    assert "type inconnu" in textes
    assert "bonne" in textes


def test_alias_et_lettre_de_reponse():
    slides = [
        {"type": "couverture"},
        {"type": "Chiffre clé", "chiffre": "3", "phrase": "x"},
        {"type": "quiz", "question": "?", "propositions": ["a", "b"], "bonne": "B"},
    ]
    s, rapport = support(slides=slides)
    assert rapport.erreurs == []
    assert s["_slides"][1]["type"] == "chiffre-cle"
    assert s["_slides"][2]["bonne"] == 1


def test_images_locales_integrees(tmp_path):
    """Un fichier local, relatif au JSON ou absolu, est intégré (data URI) : jamais pris pour une photo Unsplash."""
    from PIL import Image

    Image.new("RGB", (40, 30), "#FF6E3D").save(tmp_path / "capture.png")
    absolu = (tmp_path / "capture.png").as_posix()
    slides = [
        {"type": "couverture"},
        {"type": "contenu", "titre": "Notion", "image": "capture.png"},
        {"type": "capture", "titre": "Interface", "image": absolu, "reperes": [{"titre": "Bouton", "texte": "Ici", "x": 50, "y": 50}]},
        {"type": "avant-apres", "titre": "Comparer", "avant": {"texte": "A", "image": "capture.png"}, "apres": {"texte": "B", "image": "absent.png"}},
        {"type": "pas-a-pas", "titre": "Étapes", "etapes": [{"texte": "Un", "image": "capture.png"}, {"texte": "Deux"}, {"texte": "Trois"}]},
        {"type": "evaluation"},
    ]
    donnees = json.loads(EXEMPLE.read_text(encoding="utf-8"))
    donnees["formation"]["photoFormateur"] = "capture.png"
    s, rapport = m.normaliser_support(dict(donnees, slides=slides), tmp_path)
    contenu, capture, comparer, etapes = s["_slides"][1:5]
    for url in (contenu["image"], capture["image"], comparer["avant"]["image"], etapes["etapes"][0]["image"]):
        assert url.startswith("data:image/png;base64,")
    assert comparer["apres"]["image"].startswith("https://images.unsplash.com/")  # introuvable : signalé
    assert any("absent.png" in a for a in rapport.avertissements)
    assert not any("capture.png" in a for a in rapport.avertissements)

    from support_html import rendre_html

    assert "unsplash.com/capture" not in rendre_html(s)
    images = [sh for sh in presentation(s).slides[1].shapes if sh.shape_type == 13 and abs(sh.width - 704 * PX) <= 2 * PX]
    assert images, "la capture du contenu doit être posée dans le PPTX"


def degrade(largeur=1200, hauteur=800) -> str:
    """Photo de test en data URI : le rouge croît de gauche à droite, le vert de haut en bas."""
    from PIL import Image

    image = Image.new("RGB", (largeur, hauteur))
    image.putdata([(x * 255 // (largeur - 1), y * 255 // (hauteur - 1), 128) for y in range(hauteur) for x in range(largeur)])
    tampon = io.BytesIO()
    image.save(tampon, format="PNG")
    return "data:image/png;base64," + base64.b64encode(tampon.getvalue()).decode()


def centre_de(octets: bytes) -> tuple[float, float]:
    """Centre du cadrage, de 0 à 1 sur chaque axe, lu dans le dégradé (moyennes du rouge et du vert)."""
    from PIL import Image, ImageStat

    image = Image.open(io.BytesIO(octets))
    masque = image.getchannel("A") if image.mode == "RGBA" else None
    rouge, vert, _ = ImageStat.Stat(image.convert("RGB"), masque).mean
    return rouge / 255, vert / 255


def test_recadrer_garde_le_centre():
    """Rognée en « cover », une image garde son centre, en largeur comme en hauteur."""
    from support_pptx import jpeg, recadrer

    photo = ch.telecharger(degrade())
    for largeur, hauteur in ((760, 1000), (1920, 1080), (960, 1080), (1920, 300)):
        x, y = centre_de(jpeg(recadrer(photo, largeur, hauteur), 2000))
        assert abs(x - 0.5) < 0.01 and abs(y - 0.5) < 0.01, (largeur, hauteur, x, y)
    x, _ = centre_de(jpeg(recadrer(photo, 960, 1080, "right"), 2000))
    assert x > 0.65  # seule la photo du modèle, sur « Questions », reste calée à droite


def test_photos_ajoutees_rognees_au_centre():
    """Chaque photo ajoutée est rognée au centre dans le PPTX, comme dans le HTML (background-position:center)."""
    from support_html import rendre_html

    photo = degrade()
    donnees = json.loads(EXEMPLE.read_text(encoding="utf-8"))
    donnees["formation"]["photoFormateur"] = photo
    slides = [
        {"type": "couverture", "photo": photo},
        {"type": "faisons-connaissance"},
        {"type": "objectifs", "objectifs": ["**Un**", "**Deux**", "**Trois**"], "photo": photo},
        {"type": "chapitre", "titre": "Partie", "photo": photo},
        {"type": "image", "titre": "Pause", "image": photo},
        {"type": "questions", "photo": photo},
    ]
    s, _ = m.normaliser_support(dict(donnees, slides=slides))
    pptx = presentation(s)
    for numero, (slide, cadre) in enumerate(zip(pptx.slides, (960, 200, 760, 760, 1920, 960))):
        photos = [sh for sh in slide.shapes if sh.shape_type == 13 and abs(sh.width - cadre * PX) <= 2 * PX]
        assert photos, "slide {} : photo absente".format(numero + 1)
        x, y = centre_de(photos[0].image.blob)
        assert abs(x - 0.5) < 0.02 and abs(y - 0.5) < 0.02, (numero + 1, x, y)

    html = rendre_html(s)
    assert re.search(r'<div class="sf-97d93b" style="background-image:url\([^)]+\);background-position:center">', html)
    defaut = rendre_html(m.normaliser_support(dict(donnees, slides=[{"type": "questions"}]))[0])
    assert re.search(r'<div class="sf-97d93b" style="background-image:url\([^)]+\)">', defaut)  # photo du modèle : à droite


def test_html():
    from support_html import rendre_html

    s, _ = support()
    html = rendre_html(s)
    assert html.count('<section class="slide ') == len(s["_slides"])
    assert 'template class="notes-slide"' in html
    assert "--c:#A977DA" in html


# Propriétés permises dans un attribut style du HTML, avec la forme de leur valeur.
EN_LIGNE = {
    "--cover": r'url\("[^"]+"\)',
    "background-image": r'url\(("[^"]+"|data:image/svg\+xml;base64,[\w+/=]+)\)',
    "background-position": r"center",
    "--i": r"url\(data:image/svg\+xml;base64,[\w+/=]+\)",
    "left": r"calc\(-?[\d.]+% - 32px\)",
    "top": r"calc\(-?[\d.]+% - 32px\)",
    "height": r"calc\(\(100% - 56px\) \* [\d.]+\)",
    "grid-template-columns": r"repeat\(\d+,1fr\)",
    "grid-template-rows": r"repeat\(\d+,1fr\)",
    "font-size": r"\d+px",
    "padding-block": r"\d+px",
    "column-count": r"1",
}
# Classes du skill qui ne viennent pas du modèle : structure du deck, emplacement d'image vide, lien discret
# (défini par styles.css du design system), modèle des notes.
CLASSES_SKILL = {"scene", "deck", "slide", "vide", "lk", "notes-slide", "notes", "barre"}
POLICE = {"color", "font", "font-family", "font-size", "font-weight", "line-height", "letter-spacing", "border-radius"}


def declarations(style: str) -> list[tuple[str, str]]:
    """Déclarations d'un style, sans couper aux « ; » d'une URL data: ni d'un calc()."""
    sortie, profondeur, debut = [], 0, 0
    for i, c in enumerate(style + ";"):
        profondeur += {"(": 1, ")": -1}.get(c, 0)
        if c == ";" and profondeur == 0:
            if style[debut:i].strip():
                nom, _, valeur = style[debut:i].partition(":")
                sortie.append((nom.strip(), valeur.strip()))
            debut = i + 1
    return sortie


def test_html_employe_les_classes_du_modele():
    """Le design du HTML vient du modèle de design-skazy, sans valeur recopiée.

    (a) La feuille exportée par design-skazy (support-formation.css) est incluse telle quelle, avant le CSS du
    skill, et chaque classe sf-… du balisage y existe ; les autres classes sont celles du deck (CLASSES_SKILL).

    (b) Un attribut style ne porte que ce qui dépend du contenu, d'où la liste blanche EN_LIGNE :
    --cover et background-image : URL de la photo ou de la capture du JSON, ou de l'icône d'un sticker
    (données embarquées, le modèle les charge en ligne) ; --i : icône de l'emplacement vide ;
    left et top : repère x et y (en %) d'une pastille de capture, centrée sur le repère ;
    height : hauteur d'une barre de graphique, proportionnelle à sa valeur ;
    grid-template-columns et grid-template-rows : une piste par élément du JSON (étapes, barres, encadrés,
    règles, propositions du quiz) ; font-size : taille réduite pour un texte long ou pour un mot qui ne tient
    pas dans sa colonne ; padding-block : lignes du programme resserrées au-delà de 8 parties ;
    column-count : une seule colonne pour un texte d'un seul paragraphe.

    (c) Le CSS propre au skill n'a ni couleur de texte, ni police, ni rayon, sauf pour la barre de navigation,
    les notes et le composant image-slot du modèle (runtime Claude Design, sans classe exportée : image posée
    et emplacement vide .vide). :root n'y définit que les variables de la catégorie.
    """
    from html.parser import HTMLParser

    import support_html as h

    s, _ = support()
    html = h.rendre_html(s)
    feuille = h.feuille()
    assert "<style>" + feuille + "</style>\n<style>:root{" in html
    classes_modele = set(re.findall(r"^\.(sf-[0-9a-f]{6})\{", feuille, re.M))

    elements = []

    class Lecteur(HTMLParser):
        def handle_starttag(self, tag, attrs):
            elements.append((tag, dict(attrs)))

    Lecteur().feed(html.split("<body>")[1])
    for tag, attrs in elements:
        for c in (attrs.get("class") or "").split():
            assert c in classes_modele or c in CLASSES_SKILL, (tag, c)
        for nom, valeur in declarations(attrs.get("style") or ""):
            assert nom in EN_LIGNE, (tag, attrs.get("class"), nom)
            assert re.fullmatch(EN_LIGNE[nom], valeur), (tag, nom, valeur[:80])
    assert sum("sf-" in (a.get("class") or "") for _, a in elements) > 500

    css = html.split("<style>:root{")[1].split("</style>")[0]
    racine, _, regles = css.partition("}")
    assert all(nom.startswith("--") for nom, _ in declarations(racine))
    assert ".sf-" not in regles
    for selecteur, corps in re.findall(r"([^{}]+)\{([^{}]*)\}", regles):
        selecteur = selecteur.strip()
        if selecteur.startswith((".barre", ".notes", ".vide", "image-slot")):
            continue
        for nom, valeur in declarations(corps):
            assert nom not in POLICE, (selecteur, nom, valeur)


def test_html_mot_trop_long_et_duree():
    """Un mot plus large que sa colonne réduit la taille du modèle juste assez (sans être coupé) ; le contenu du
    modèle garde ses tailles. La durée d'un exercice se découpe sur toute espace, insécable comprise."""
    import support_html as h

    def rendu(intitule, slides):
        formation = json.loads(EXEMPLE.read_text(encoding="utf-8"))["formation"]
        s, rapport = support(formation={**formation, "intitule": intitule}, slides=slides)
        assert rapport.ok, rapport.erreurs
        return h.rendre_html(s)

    etapes = [{"date": str(2000 + k), "texte": "Étape"} for k in range(5)] + [{"date": "Aujourd'hui", "texte": "Fin"}]
    html = rendu("Stratégie de communication", [
        {"type": "couverture"},
        {"type": "frise", "titre": "Dates", "etapes": etapes},
        {"type": "exercice-etapes", "titre": "Exercice", "duree": "40 minutes", "etapes": ["Un", "Deux"]},
    ])
    couverture = re.search(r'<h1 class="sf-3ff854" style="font-size:(\d+)px">', html)
    assert couverture and 90 <= int(couverture.group(1)) < 104
    date = re.search(r'<span class="sf-cbb07a" style="font-size:(\d+)px">Aujourd', html)
    assert date and 40 <= int(date.group(1)) < 52
    assert '<span class="sf-dce7d8">40</span><span class="sf-6f7ed2">minutes</span>' in html
    # Titre court et dates courtes : tailles du modèle, aucun style en ligne.
    html = rendu("Excel : les bases", [{"type": "couverture"}, {"type": "frise", "titre": "Dates", "etapes": etapes[:5]}])
    assert '<h1 class="sf-3ff854">' in html and 'class="sf-2e8d89">2000<' in html


def test_pptx_slides_notes_et_pied():
    from pptx import Presentation
    from support_pptx import rendre_pptx

    s, _ = support()
    prs = Presentation(io.BytesIO(rendre_pptx(s)))
    assert len(prs.slides) == len(s["_slides"])
    assert prs.slide_width == 12192000
    notes = [sl.notes_slide.notes_text_frame.text for sl in prs.slides if sl.has_notes_slide]
    assert any("Accueil des participants" in n for n in notes)
    textes = " ".join(sh.text_frame.text for sh in prs.slides[1].shapes if sh.has_text_frame)
    assert "Excel : les bases" in textes.replace(" ", " ")
    assert "02" in textes


def test_animations_seulement_sur_les_slides_de_contenu(anime):
    from support_pptx import animee

    for donnees, slide in anime:
        if animee(donnees):
            assert clics(slide), donnees["type"]
        else:
            assert slide._element.find(P + "timing") is None, donnees["type"]
    types = {d["type"] for d, _ in anime if not animee(d)}
    assert types == {"couverture", "chapitre", "image", "questions", "quiz"}


def test_fondu_au_clic(anime):
    for _, slide in anime:
        for effet in slide._element.iter(P + "cTn"):
            if effet.get("presetClass") is None:
                continue
            assert (effet.get("presetClass"), effet.get("presetID")) == ("entr", "10")
            fondu = effet.find(".//{}animEffect".format(P))
            assert fondu.get("filter") == "fade" and fondu.get("transition") == "in"
            assert fondu.find(".//{}cTn".format(P)).get("dur") == "400"
        timing = slide._element.find(P + "timing")
        if timing is None:
            continue
        seq = timing.find(".//{}cTn[@nodeType='mainSeq']".format(P))
        for clic in seq.find(P + "childTnLst"):
            noeuds = [c.get("nodeType") for c in clic.iter(P + "cTn") if c.get("presetClass")]
            assert noeuds[0] == "clickEffect" and set(noeuds[1:]) <= {"withEffect"}


def test_titre_et_pied_restent_fixes(anime):
    for donnees, slide in anime:
        animes = {i for clic in clics(slide) for i in clic}
        for sh in slide.shapes:
            if sh.shape_id in animes:
                assert sh.top < 1000 * PX, donnees["type"]
        titre = ch.sans_gras(donnees.get("titre") or "").replace(" ", " ").replace(" ", " ")
        if titre:
            for sh in slide.shapes:
                if sh.has_text_frame and sh.text_frame.text.replace(" ", " ").replace(" ", " ") == titre:
                    assert sh.shape_id not in animes, donnees["type"]


def test_chaque_clic_montre_du_contenu(anime):
    for donnees, slide in anime:
        formes = {sh.shape_id: sh for sh in slide.shapes}
        for clic in clics(slide):
            assert any(a_du_contenu(formes[i]) for i in clic), donnees["type"]


def test_aucun_conteneur_avant_son_contenu(anime):
    for donnees, slide in anime:
        numero = {i: k for k, clic in enumerate(clics(slide), 1) for i in clic}
        formes = list(slide.shapes)
        for r in formes:
            vide = r.shape_type == 1 and not r.text_frame.text.strip()  # 1 : forme automatique
            if not vide or min(r.width, r.height) < 40 * PX:
                continue
            contenu = [f for f in formes if f is not r and dedans(f, r)]
            if contenu:
                attendu = min(numero.get(f.shape_id, 0) for f in contenu)
                assert numero.get(r.shape_id, 0) == attendu, "{} : conteneur au clic {}, contenu au clic {}".format(
                    donnees["type"], numero.get(r.shape_id, 0), attendu
                )


def test_sans_animations():
    donnees = json.loads(EXEMPLE.read_text(encoding="utf-8"))
    comparatif = next(x for x in donnees["slides"] if x["type"] == "comparatif")

    def cadres(animations):
        s, _ = m.normaliser_support(dict(donnees, formation=dict(donnees["formation"], animations=animations), slides=[comparatif]))
        slide = presentation(s).slides[0]
        # Cadre de 1 680 px, trait de 2 px posé à l'intérieur (forme rentrée d'un demi-trait de chaque côté).
        return slide, [sh for sh in slide.shapes if abs(sh.width - 1680 * PX) <= 2 * PX and sh.height > 100 * PX]

    slide, cadre = cadres(False)
    assert slide._element.find(P + "timing") is None
    assert len(cadre) == 1
    # Animé, le tableau garde son cadre (comme le modèle), fixe : seules les lignes apparaissent au clic.
    slide, cadre = cadres(True)
    animes = {i for clic in clics(slide) for i in clic}
    assert clics(slide) and len(cadre) == 1 and cadre[0].shape_id not in animes


def test_pptx_allege():
    """Paquet allégé : une seule disposition, ni vignette ni propriétés ; seul le logo passe en palette."""
    import zipfile

    from PIL import Image
    from support_pptx import rendre_pptx

    s, _ = support()
    donnees = rendre_pptx(s)
    z = zipfile.ZipFile(io.BytesIO(donnees))
    noms = z.namelist()
    assert [n for n in noms if n.startswith("ppt/slideLayouts/slideLayout")] == ["ppt/slideLayouts/slideLayout7.xml"]
    assert not any(n.startswith(("docProps/", "ppt/printerSettings/")) for n in noms)
    maitre = z.read("ppt/slideMasters/slideMaster1.xml").decode("utf-8")
    assert maitre.count("<p:sldLayoutId ") == 1
    images = [Image.open(io.BytesIO(z.read(n))) for n in noms if n.startswith("ppt/media/") and n.endswith(".png")]
    # Palette pour le logo et les icônes seulement : les stickers (carrés, 300 px et plus) gardent leurs
    # couleurs vraies, au double de leur taille d'affichage. Le QR code de l'enquête (noir et blanc, mode « 1 »)
    # n'est pas un sticker.
    stickers = [im for im in images if im.width >= 300 and abs(im.width - im.height) <= 4 and im.mode != "1"]
    assert stickers and all(im.mode == "RGBA" for im in stickers)
    assert len(presentation(s).slides) == len(s["_slides"])


# ---------------------------------------------------------------- captures simulées


def test_maquette_aux_proportions_de_l_emplacement():
    import maquette as mq
    from PIL import Image

    png, reperes, avertissements = mq.dessiner_maquette(
        {"titre": "Outil", "laterale": ["*Réglages", "Aide"], "blocs": [{"titre": "Réglages"}, {"liste": [{"titre": "Option", "bascule": True, "repere": 1}]}]},
        mq.TAILLES["contenu"],
    )
    image = Image.open(io.BytesIO(png))
    assert image.size == (704 * mq.SURECHANTILLON, 584 * mq.SURECHANTILLON) and image.mode == "RGBA"
    assert avertissements == []
    assert 0 < reperes[1][0] < 100 and 0 < reperes[1][1] < 100
    # Coins arrondis : le coin de la fenêtre est transparent.
    assert image.getpixel((0, 0))[3] == 0


def test_maquette_signale_blocs_inconnus_et_debordement():
    import maquette as mq

    _, _, avertissements = mq.dessiner_maquette({"blocs": [{"diagramme": "x"}, {"texte": "a", "couleur": "#000000"}]}, mq.TAILLES["pas-a-pas"])
    assert any("bloc sans type" in a for a in avertissements)
    assert any("option « couleur »" in a for a in avertissements)
    _, _, avertissements = mq.dessiner_maquette({"blocs": [{"texte": "ligne " * 600}]}, mq.TAILLES["pas-a-pas"])
    assert any("trop chargée" in a for a in avertissements)


def test_support_integre_les_captures_simulees():
    donnees = json.loads(EXEMPLE.read_text(encoding="utf-8"))
    contenu = next(x for x in donnees["slides"] if x["type"] == "contenu")
    contenu["image"] = {"maquette": {"blocs": [{"question": "Bonjour"}, {"reponse": "Bonjour, **que puis-je faire** ?"}]}}
    pas = next(x for x in donnees["slides"] if x["type"] == "pas-a-pas")
    pas["etapes"][0]["image"] = {"maquette": {"blocs": [{"boutons": ["Annuler", "*Valider"], "cible": True}]}}
    avant_apres = next(x for x in donnees["slides"] if x["type"] == "avant-apres")
    avant_apres["apres"]["image"] = {"maquette": {"blocs": [{"tableau": [["Mois", "Total"], ["Janvier", "32"]]}]}}
    s, r = m.normaliser_support(donnees)
    assert r.ok and not [a for a in r.avertissements if "maquette" in a]
    # Les trois maquettes ajoutées, plus celle de la slide capture de l'exemple.
    assert s["_maquettes"] == 4
    par_type = {x["type"]: x for x in s["_slides"]}
    assert par_type["contenu"]["image"].startswith("data:image/png;base64,")
    assert par_type["pas-a-pas"]["etapes"][0]["image"].startswith("data:image/png;base64,")
    assert par_type["avant-apres"]["apres"]["image"].startswith("data:image/png;base64,")
    # Repères de la capture placés sur les blocs « repere » de la maquette.
    reperes = par_type["capture"]["reperes"]
    assert all(0 <= rep["x"] <= 100 and 0 <= rep["y"] <= 100 for rep in reperes)
    assert [rep["y"] for rep in reperes] == sorted(rep["y"] for rep in reperes)
    # Le PPTX pose la capture simulée comme une image.
    diapos = presentation(s).slides
    k = s["_slides"].index(par_type["contenu"])
    assert any(sh.shape_type == 13 for sh in diapos[k].shapes)


def test_image_objet_sans_maquette_avertit():
    donnees = json.loads(EXEMPLE.read_text(encoding="utf-8"))
    contenu = next(x for x in donnees["slides"] if x["type"] == "contenu")
    contenu["image"] = {"fichier": "capture.png"}
    s, r = m.normaliser_support(donnees)
    assert r.ok and any("attend « maquette »" in a for a in r.avertissements)
    assert next(x for x in s["_slides"] if x["type"] == "contenu")["image"] == ""


# ---------------------------------------------------------------- redites


def test_redites_signalees():
    slides = [
        {"type": "contenu", "_n": 1, "titre": "Les compétences", "texte": "La description décide du déclenchement de la compétence."},
        {"type": "bon-a-savoir", "_n": 2, "encadres": [{"titre": "Rappel", "texte": "Soignez-la : elle décide du déclenchement de la compétence."}]},
        {"type": "quiz", "_n": 3, "question": "Qu'est-ce qui décide du déclenchement d'une compétence ?", "propositions": ["Le nom", "La description"], "bonne": 1},
        {"type": "texte", "_n": 4, "titre": "A", "paragraphes": ["x"], "notes": "Passez dans les rangs pour aider les participants."},
        {"type": "texte", "_n": 5, "titre": "B", "paragraphes": ["y"], "notes": "Passez dans les rangs pour aider les participants."},
    ]
    messages = m.repetitions(slides)
    assert any(x.startswith("redite mot pour mot") and "slides 1, 2" in x for x in messages)
    assert any(x.startswith("slide 3 (quiz) : reprend") for x in messages)
    assert any(x.startswith("notes : même phrase sur les slides 4, 5") for x in messages)


def test_redites_hors_structure_et_exemple_sans_redite():
    # Programme et chapitres reprennent le plan par construction : ce ne sont pas des redites.
    slides = [
        {"type": "programme", "_n": 1, "parties": [{"titre": "Calculer avec des formules simples"}]},
        {"type": "chapitre", "_n": 2, "titre": "Calculer avec des formules simples"},
    ]
    assert m.repetitions(slides) == []
    _, r = support()
    assert not [a for a in r.avertissements if a.startswith(("redite", "notes : même")) or "(quiz) : reprend" in a]


def test_exercice_etapes_le_texte_tient_dans_les_cartes():
    """Titre et contexte sur deux lignes, étapes longues : le texte rapetisse au lieu de déborder des cartes."""
    donnees = json.loads(EXEMPLE.read_text(encoding="utf-8"))
    ex = next(x for x in donnees["slides"] if x["type"] == "exercice-etapes")
    texte = "Choisissez la tâche, les sources, la fréquence et le format du résultat, puis listez ce qu'il ne faut pas faire."
    serre = dict(
        ex,
        titre="Construire une veille ou un tri d'e-mails planifié pour toute l'équipe",
        contexte="Vous automatisez de bout en bout une tâche récurrente : une veille sur votre secteur ou le tri de vos e-mails.",
        etapes=[{"titre": t, "texte": texte} for t in ("Préparer", "Réaliser", "Vérifier")],
    )
    for slide_json, reduit in ((ex, False), (serre, True)):
        s, _ = m.normaliser_support(dict(donnees, slides=[slide_json]))
        slide = presentation(s).slides[0]
        cartes = [sh for sh in slide.shapes if not (sh.has_text_frame and sh.text_frame.text.strip()) and 500 * PX < sh.width < 580 * PX]
        textes = [sh for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip() in {e["texte"] for e in slide_json["etapes"]}]
        assert len(cartes) == 3 and len(textes) == 3
        for t in textes:
            carte = next(c for c in cartes if c.left <= t.left <= c.left + c.width)
            assert t.top + t.height <= carte.top + carte.height
            taille = max(r.font.size.pt for p in t.text_frame.paragraphs for r in p.runs if r.font.size)
            assert (taille < 14) == reduit  # 28 px = 14 pt : la taille du modèle


LIEN_ENQUETE = "https://forms.gle/eKdcnxqCfGGBEx8A6"


def test_evaluation_enquete_de_satisfaction_fixe():
    """Slide « Votre avis compte » : lien cliquable et QR code fixes, quel que soit le JSON (même un `qrCode`)."""
    from support_html import rendre_html

    donnees = json.loads(EXEMPLE.read_text(encoding="utf-8"))
    s, _ = m.normaliser_support(dict(donnees, slides=[{"type": "couverture"}, {"type": "evaluation", "qrCode": "ancien.png"}]))
    html = rendre_html(s)
    assert html.count('href="{}"'.format(LIEN_ENQUETE)) == 2  # texte et image
    assert "ouvrez le lien&nbsp;:" in html or "ouvrez le lien\u00a0:" in html
    assert "forms.gle/eKdcnxqCfGGBEx8A6</a>" in html
    assert "data:image/svg+xml;base64," in html and "QR code de l'enquête de satisfaction" in html
    assert "ancien.png" not in html and "image-slot" not in html.split("Votre avis compte")[1].split("</section>")[0]

    from pptx.util import Emu

    diapo = presentation(s).slides[1]
    liens = [sh for sh in diapo.shapes if sh.click_action.hyperlink.address == LIEN_ENQUETE]
    images = [sh for sh in liens if sh.shape_type == 13]
    assert len(images) == 1 and abs(Emu(images[0].width).pt * 2 - 224) < 1  # QR code cliquable, 224 px
    assert any(sh.has_text_frame and "forms.gle/eKdcnxqCfGGBEx8A6" in sh.text_frame.text for sh in liens)
    assert any(sh.has_text_frame and "ouvrez le lien" in sh.text_frame.text for sh in diapo.shapes)


def test_qr_enquete_png_et_svg_identiques():
    """Le PNG (PPTX) reprend module pour module le SVG (HTML)."""
    from PIL import Image

    modules = set()
    svg = m.ENQUETE_SVG.read_text(encoding="utf-8")
    for x, y, w, h in re.findall(r"M(\d+) (\d+)h(\d+)v(\d+)h-\d+z", svg.split("<path")[1]):
        modules |= {(int(x) + i, int(y) + j) for i in range(int(w)) for j in range(int(h))}
    png = Image.open(m.ENQUETE_PNG).convert("L")
    n = int(re.search(r'viewBox="0 0 (\d+)', svg).group(1))
    k = png.width // n
    noirs = {(x, y) for x in range(n) for y in range(n) if png.getpixel((x * k + k // 2, y * k + k // 2)) < 128}
    assert noirs == modules
    assert LIEN_ENQUETE in svg
