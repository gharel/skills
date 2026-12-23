#!/usr/bin/env python3
"""Quiz de formation : quiz.json (format Skazy Quiz v1) → JSON Skazy Quiz, lien de partage,
fichier Kahoot (.xlsx), script Google Forms (.gs), corrigé lisible (.md) et fichier de la
bibliothèque du projet Quiz (src/data/quizzes/<id>.ts).

Usage :
    python scripts/rendre_quiz.py quiz.json [--sortie DOSSIER] [--formats skazy,kahoot,forms,corrige,projet]
                                            [--projet DEPOT_QUIZ] [--verifier]

Le format est celui du projet Quiz de Skazy Formation (https://gharel.github.io/quiz/), décrit dans
references/format-quiz.md. Les règles de validation reprennent celles de son éditeur. La sortie
« projet » suit en plus les règles du dépôt gharel/quiz (references/projet-quiz.md) ; avec
--projet, le fichier est écrit dans le dépôt et inscrit dans src/data/quizzes/index.ts.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import random
import re
import secrets
import sys
import time
import unicodedata
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import charte as ch  # noqa: E402

URL_QUIZ = "https://gharel.github.io/quiz/"
TYPES = ("single", "multiple", "truefalse", "text", "slider", "order")
LIBELLES = {"single": "QCM", "multiple": "Choix multiples", "truefalse": "Vrai ou faux", "text": "Réponse libre", "slider": "Curseur", "order": "Remise en ordre"}
TEMPS = [5, 10, 15, 20, 30, 40, 45, 50, 60, 90, 120]
TEMPS_DEFAUT = {"single": 20, "multiple": 30, "truefalse": 15, "text": 45, "slider": 30, "order": 40}  # réponse libre : 45 s pour la saisie au clavier
TEMPS_KAHOOT = [5, 10, 20, 30, 60, 90, 120, 240]
CATEGORIES_QUIZ = {"bureautique", "dev", "web", "gestion", "graphisme", "ia", "nocode", "webmarketing", "data", "general"}
NIVEAUX = {"initiation": 1, "debutant": 1, "intermediaire": 2, "avance": 3, "perfectionnement": 3, "expert": 3}
LIBELLES_NIVEAU = {1: "Initiation", 2: "Intermédiaire", 3: "Avancé"}
MAX = {"titre": 120, "description": 300, "question": 240, "reponse": 90, "explication": 300, "unite": 12}
KAHOOT_QUESTION, KAHOOT_REPONSE = 120, 75


def uid(n: int = 8) -> str:
    return secrets.token_hex(n // 2 + 1)[:n]


def plus_proche(valeur: float, options: list[int]) -> int:
    """Valeur autorisée la plus proche ; à égalité, la plus longue (laisse le temps de lire)."""
    return min(options, key=lambda o: (abs(o - valeur), -o))


def categorie_quiz(nom: str, r: ch.Rapport) -> str:
    if (nom or "") in CATEGORIES_QUIZ:
        return nom
    if ch.normaliser(nom or "") in ("general", "culture generale"):
        return "general"
    try:
        return ch.categorie(nom)["quiz"]
    except ValueError:
        r.avertir("catégorie « {} » inconnue du Quiz : « general » (Culture générale) utilisée.".format(nom))
        return "general"


def niveau_quiz(valeur, r: ch.Rapport) -> int | None:
    """Niveau du Quiz : 1 Initiation, 2 Intermédiaire, 3 Avancé (nombre ou libellé de la charte)."""
    if valeur in (None, ""):
        return None
    if str(valeur).strip() in ("1", "2", "3"):
        return int(str(valeur).strip())
    niveau = NIVEAUX.get(ch.normaliser(str(valeur)))
    if niveau is None:
        r.avertir("niveau « {} » inconnu : 1 (Initiation), 2 (Intermédiaire) ou 3 (Avancé). Niveau ignoré.".format(valeur))
    return niveau


# ---------------------------------------------------------------- contrôle


def normaliser_quiz(brut: dict) -> tuple[dict, ch.Rapport]:
    """Contrôle un quiz au format Skazy Quiz v1 (enveloppe ou objet nu) et complète les valeurs par défaut."""
    r = ch.Rapport()
    q = dict(brut.get("quiz", brut))
    if not isinstance(q.get("title"), str) or not q["title"].strip():
        r.erreur("« title » (titre du quiz) est obligatoire.")
    if not isinstance(q.get("questions"), list) or not q["questions"]:
        r.erreur("« questions » est vide ou absent.")
    if not r.ok:
        return q, r
    if len(q["title"]) > MAX["titre"]:
        r.erreur("titre trop long ({} caractères, {} au plus).".format(len(q["title"]), MAX["titre"]))
    q["description"] = (q.get("description") or "").strip()
    if len(q["description"]) > MAX["description"]:
        r.erreur("description trop longue ({} caractères, {} au plus).".format(len(q["description"]), MAX["description"]))
    q["category"] = categorie_quiz(q.get("category", "general"), r)
    niveau = niveau_quiz(q.get("level"), r)
    if niveau:
        q["level"] = niveau
    else:
        q.pop("level", None)

    questions = []
    for i, brute in enumerate(q["questions"], 1):
        x = dict(brute)
        t = x.get("type")
        ou = "question {}".format(i)
        if t not in TYPES:
            r.erreur("{} : type « {} » inconnu ({}).".format(ou, t, ", ".join(TYPES)))
            continue
        texte = (x.get("text") or "").strip()
        if not texte:
            r.erreur("{} : intitulé manquant.".format(ou))
        elif len(texte) > MAX["question"]:
            r.erreur("{} : intitulé trop long ({} caractères, {} au plus).".format(ou, len(texte), MAX["question"]))
        x["text"] = texte
        if t in ("single", "multiple"):
            reponses = [str(a).strip() for a in x.get("answers") or []]
            correct = [int(k) for k in x.get("correct") or [] if str(k).lstrip("-").isdigit()]
            if len([a for a in reponses if a]) < 2:
                r.erreur("{} : proposez au moins deux réponses.".format(ou))
            if len(reponses) > 4:
                r.erreur("{} : 4 réponses au plus ({} reçues).".format(ou, len(reponses)))
            for a in reponses:
                if len(a) > MAX["reponse"]:
                    r.erreur("{} : réponse trop longue ({} caractères, {} au plus) : « {} ».".format(ou, len(a), MAX["reponse"], a))
            correct = sorted({k for k in correct if 0 <= k < len(reponses) and reponses[k]})
            if not correct:
                r.erreur("{} : indiquez la bonne réponse (« correct » : indices à partir de 0).".format(ou))
            if t == "single" and len(correct) > 1:
                r.erreur("{} : un QCM n'a qu'une bonne réponse ; utilisez le type « multiple ».".format(ou))
            if t == "multiple" and len(correct) < 2:
                r.erreur("{} : cochez au moins deux bonnes réponses (sinon, type « single »).".format(ou))
            x["answers"], x["correct"] = reponses, correct
        elif t == "truefalse":
            if not isinstance(x.get("truth"), bool):
                r.erreur("{} : « truth » doit valoir true ou false.".format(ou))
        elif t == "text":
            acceptees = [str(a).strip() for a in x.get("accepted") or [] if str(a).strip()]
            if not acceptees:
                r.erreur("{} : indiquez au moins une réponse acceptée.".format(ou))
            if len(acceptees) > 5:
                r.erreur("{} : 5 réponses acceptées au plus.".format(ou))
            x["accepted"] = acceptees
        elif t == "slider":
            s = dict(x.get("slider") or {})
            try:
                mini, maxi, pas, rep = (float(s[k]) for k in ("min", "max", "step", "answer"))
                tol = float(s.get("tolerance", 0))
            except (KeyError, TypeError, ValueError):
                r.erreur("{} : « slider » doit contenir min, max, step, answer (et tolerance).".format(ou))
                continue
            if not maxi > mini:
                r.erreur("{} : la valeur maximale doit dépasser la minimale.".format(ou))
            if not pas > 0:
                r.erreur("{} : le pas doit être supérieur à zéro.".format(ou))
            if not mini <= rep <= maxi:
                r.erreur("{} : la bonne réponse doit être entre le minimum et le maximum.".format(ou))
            if tol < 0:
                r.erreur("{} : la marge d'erreur ne peut pas être négative.".format(ou))
            if len(s.get("unit") or "") > MAX["unite"]:
                r.erreur("{} : unité trop longue ({} caractères au plus).".format(ou, MAX["unite"]))
            x["slider"] = {k: (int(v) if float(v).is_integer() else v) for k, v in (("min", mini), ("max", maxi), ("step", pas), ("answer", rep), ("tolerance", tol))}
            if s.get("unit"):
                x["slider"]["unit"] = s["unit"]
        elif t == "order":
            items = [str(a).strip() for a in x.get("items") or [] if str(a).strip()]
            if not 3 <= len(items) <= 4:
                r.erreur("{} : 3 ou 4 éléments à remettre en ordre ({} reçus).".format(ou, len(items)))
            for a in items:
                if len(a) > MAX["reponse"]:
                    r.erreur("{} : élément trop long ({} caractères au plus) : « {} ».".format(ou, MAX["reponse"], a))
            x["items"] = items
        temps = x.get("time") or TEMPS_DEFAUT[t]
        if temps not in TEMPS:
            nouveau = plus_proche(float(temps), TEMPS)
            r.avertir("{} : temps {} s ramené à {} s (valeurs possibles : {}).".format(ou, temps, nouveau, TEMPS))
            temps = nouveau
        x["time"] = temps
        x["points"] = x.get("points", 1) if x.get("points", 1) in (0, 1, 2) else 1
        if x.get("explanation") and len(x["explanation"]) > MAX["explication"]:
            r.erreur("{} : explication trop longue ({} caractères au plus).".format(ou, MAX["explication"]))
        if not x.get("explanation"):
            x.pop("explanation", None)
        x["id"] = x.get("id") or uid()
        questions.append(x)
    q["questions"] = questions
    controles_pedagogiques(questions, r)
    return q, r


def controles_pedagogiques(questions: list[dict], r: ch.Rapport) -> None:
    """Contrôles de qualité issus du skill qcm-creator (avertissements seulement)."""
    qcm = [q for q in questions if q["type"] == "single" and len(q.get("answers") or []) == 4]
    if len(qcm) >= 4:
        positions = [q["correct"][0] for q in qcm if q.get("correct")]
        plus_frequente = max(set(positions), key=positions.count)
        if positions.count(plus_frequente) > len(positions) / 2:
            r.avertir("la bonne réponse est en position {} dans {} QCM sur {} : variez sa place.".format("ABCD"[plus_frequente], positions.count(plus_frequente), len(positions)))
        plus_longue = sum(1 for q in qcm if q.get("correct") and len(q["answers"][q["correct"][0]]) == max(len(a) for a in q["answers"]) and len(set(map(len, q["answers"]))) > 1)
        if plus_longue > len(qcm) * 0.6:
            r.avertir("la bonne réponse est la plus longue dans {} QCM sur {} : équilibrez la longueur des propositions.".format(plus_longue, len(qcm)))
    vf = [q for q in questions if q["type"] == "truefalse" and isinstance(q.get("truth"), bool)]
    if len(vf) >= 4:
        vrais = sum(1 for q in vf if q["truth"])
        if abs(vrais - (len(vf) - vrais)) > max(1, len(vf) // 3):
            r.avertir("vrai ou faux déséquilibrés : {} vrais pour {} faux.".format(vrais, len(vf) - vrais))
    sans = sum(1 for q in questions if not q.get("explanation"))
    if sans:
        r.avertir("{} question(s) sans explication : ajoutez une justification courte (« explanation »).".format(sans))


# ---------------------------------------------------------------- Skazy Quiz


def export_skazy(q: dict) -> dict:
    maintenant = int(time.time() * 1000)
    quiz = {
        "id": q.get("id") or uid(10),
        "title": q["title"].strip(),
        "description": q["description"],
        "category": q["category"],
        **({"level": q["level"]} if q.get("level") else {}),
        "questions": q["questions"],
        "createdAt": q.get("createdAt") or maintenant,
        "updatedAt": maintenant,
    }
    return {"format": "skazy-quiz", "version": 1, "quiz": quiz}


NOTE_LIEN = (
    "Lien réservé au formateur : il contient les bonnes réponses, ne le donnez pas aux participants. "
    "Ouvrez-le, puis quittez la partie : le quiz est dans votre bibliothèque (mot de passe formateur demandé). Cliquez sur « Lancer en direct » : "
    "les participants vont sur {} et tapent le code affiché."
).format(URL_QUIZ)


def lien_partage(q: dict) -> str:
    """Lien du formateur : il ouvre le quiz dans l'application Quiz (mêmes données que encodeShare()).

    Il contient les bonnes réponses et les explications, que l'application attend pour corriger : il ne se
    donne pas aux participants, qui rejoignent la partie en direct avec le code affiché.
    """
    questions = [{k: v for k, v in x.items() if not (k == "image" and str(v).startswith("data:"))} for x in q["questions"]]
    quiz = {"title": q["title"], "description": q["description"], "category": q["category"]}
    if q.get("level"):
        quiz["level"] = q["level"]
    quiz["questions"] = questions
    donnees = json.dumps(quiz, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    compresseur = zlib.compressobj(9, zlib.DEFLATED, -15)
    brut = compresseur.compress(donnees) + compresseur.flush()
    code = base64.urlsafe_b64encode(brut).decode().rstrip("=")
    return "{}#/partage?q={}".format(URL_QUIZ, code)


def lire_lien(lien: str) -> dict:
    """Décode un lien de partage (contrôle et tests)."""
    code = lien.split("q=", 1)[1]
    brut = base64.urlsafe_b64decode(code + "=" * (-len(code) % 4))
    return json.loads(zlib.decompress(brut, -15).decode("utf-8"))


# ---------------------------------------------------------------- conversion en choix (Kahoot, Forms)


def en_choix(q: dict, graine: int) -> dict | None:
    """Ramène une question à des propositions + bonnes réponses ; None si impossible (réponse libre)."""
    t = q["type"]
    if t in ("single", "multiple"):
        reponses = [a for a in q["answers"] if a]
        bonnes = [reponses.index(q["answers"][k]) for k in q["correct"]]
        return {"texte": q["text"], "choix": reponses, "bonnes": bonnes, "multiple": t == "multiple", "converti": False}
    if t == "truefalse":
        return {"texte": q["text"], "choix": ["Vrai", "Faux"], "bonnes": [0 if q["truth"] else 1], "multiple": False, "converti": False}
    alea = random.Random(graine)
    if t == "slider":
        s = q["slider"]
        unite = (" " + s["unit"]) if s.get("unit") else ""
        pas = max(float(s["step"]), float(s.get("tolerance", 0)) * 2 + float(s["step"]))
        candidats = []
        for k in (-3, -2, -1, 1, 2, 3):
            v = float(s["answer"]) + k * pas
            if float(s["min"]) <= v <= float(s["max"]):
                candidats.append(v)
        alea.shuffle(candidats)
        valeurs = sorted([float(s["answer"])] + candidats[:3])
        fmt = lambda v: ("{:g}".format(v)).replace(".", ",") + unite  # noqa: E731
        return {"texte": q["text"], "choix": [fmt(v) for v in valeurs], "bonnes": [valeurs.index(float(s["answer"]))], "multiple": False, "converti": True}
    if t == "order":
        items = q["items"]
        bonne = list(items)
        permutations, essais = [bonne], 0
        while len(permutations) < 4 and essais < 50:
            p = list(items)
            alea.shuffle(p)
            if p not in permutations:
                permutations.append(p)
            essais += 1
        alea.shuffle(permutations)
        return {"texte": q["text"] + " (bon ordre ?)", "choix": [" → ".join(p) for p in permutations],
                "bonnes": [permutations.index(bonne)], "multiple": False, "converti": True}
    return None


def raccourcir(texte: str, maxi: int) -> str:
    return texte if len(texte) <= maxi else texte[: maxi - 1].rstrip() + "…"


# ---------------------------------------------------------------- Kahoot


def export_kahoot(q: dict, r: ch.Rapport) -> bytes:
    """Classeur au gabarit d'import Kahoot (en-têtes ligne 8, questions à partir de la ligne 9)."""
    ch.exiger("openpyxl")
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"
    ws["B2"] = "Quiz template"
    ws["B2"].font = Font(bold=True, size=16)
    ws["B3"] = "Add questions, at least two answer alternatives, time limit and choose correct answers (at least one). Have fun creating your awesome quiz!"
    ws["B4"] = "Remember: questions have a limit of 120 characters and answers can have 75 characters max. Text will turn red in Excel or Google Docs if you exceed this limit. If several answers are correct, separate them with a comma."
    ws["B5"] = "Généré par le skill skazy-quiz à partir de « {} ».".format(q["title"])
    ws["B6"] = "And remember,  if you're not using Excel you need to export to .xlsx format before you upload to Kahoot!"
    for cellule in ("B3", "B4", "B6"):
        ws.merge_cells("{}:H{}".format(cellule, cellule[1:]))
    entetes = [
        "Question - max 120 characters",
        "Answer 1 - max 75 characters",
        "Answer 2 - max 75 characters",
        "Answer 3 - max 75 characters",
        "Answer 4 - max 75 characters",
        "Time limit (sec) – 5, 10, 20, 30, 60, 90, 120, or 240 secs",
        "Correct answer(s) - choose at least one",
    ]
    for k, texte in enumerate(entetes):
        c = ws.cell(row=8, column=2 + k, value=texte)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="46178F")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for col, largeur in zip("ABCDEFGH", (12.5, 49.3, 31.8, 31.8, 31.8, 31.8, 26.3, 33.2)):
        ws.column_dimensions[col].width = largeur
    validation = DataValidation(type="list", formula1='"5,10,20,30,60,90,120,240"', allow_blank=True)
    ws.add_data_validation(validation)

    ligne = 9
    for i, x in enumerate(q["questions"], 1):
        c = en_choix(x, i)
        if c is None:
            r.avertir("Kahoot : question {} (réponse libre) écartée, Kahoot n'importe que des questions à choix.".format(i))
            continue
        if any(len(a) > KAHOOT_REPONSE for a in c["choix"]) and x["type"] == "order":
            r.avertir("Kahoot : question {} (remise en ordre) écartée, ses propositions dépassent {} caractères une fois converties en QCM.".format(i, KAHOOT_REPONSE))
            continue
        if c["converti"]:
            r.avertir("Kahoot : question {} ({}) convertie en QCM à {} propositions.".format(i, LIBELLES[x["type"]], len(c["choix"])))
        if len(c["texte"]) > KAHOOT_QUESTION:
            r.avertir("Kahoot : question {} raccourcie à {} caractères.".format(i, KAHOOT_QUESTION))
        ws.cell(row=ligne, column=1, value=ligne - 8)
        ws.cell(row=ligne, column=2, value=raccourcir(c["texte"], KAHOOT_QUESTION))
        for k, a in enumerate(c["choix"][:4]):
            if len(a) > KAHOOT_REPONSE:
                r.avertir("Kahoot : question {}, réponse {} raccourcie à {} caractères.".format(i, k + 1, KAHOOT_REPONSE))
            ws.cell(row=ligne, column=3 + k, value=raccourcir(a, KAHOOT_REPONSE))
        ws.cell(row=ligne, column=7, value=plus_proche(x["time"], TEMPS_KAHOOT))
        ws.cell(row=ligne, column=8, value=",".join(str(k + 1) for k in c["bonnes"]))
        validation.add("G{}".format(ligne))
        ligne += 1
    if ligne == 9:
        r.avertir("Kahoot : aucune question exportable.")
    tampon = io.BytesIO()
    wb.save(tampon)
    return tampon.getvalue()


# ---------------------------------------------------------------- Google Forms


def export_forms(q: dict, r: ch.Rapport) -> str:
    """Script Google Apps Script qui crée le quiz dans Google Forms (à coller dans script.google.com)."""
    questions = []
    for i, x in enumerate(q["questions"], 1):
        item = {"texte": x["text"], "points": x["points"], "explication": x.get("explanation", "")}
        if x.get("image", "").startswith("https://"):
            item["image"] = x["image"]
        if x["type"] == "text":
            item.update(type="texte", acceptees=x["accepted"])
            r.avertir("Google Forms : question {} (réponse libre) ajoutée sans correction automatique (réponses acceptées dans le commentaire).".format(i))
        else:
            c = en_choix(x, i)
            if c["converti"]:
                r.avertir("Google Forms : question {} ({}) convertie en QCM.".format(i, LIBELLES[x["type"]]))
            item.update(type="cases" if c["multiple"] else "choix", texte=c["texte"], choix=c["choix"], bonnes=c["bonnes"])
        questions.append(item)
    donnees = json.dumps({"titre": q["title"], "description": q["description"], "questions": questions}, ensure_ascii=False, indent=2)
    # Une seule substitution : un texte du quiz qui contiendrait « __DONNEES__ » n'est pas remplacé à son tour.
    # « */ » fermerait le commentaire d'en-tête et ferait exécuter la suite avec les droits Google de l'utilisateur.
    morceaux = {"TITRE": q["title"].replace("*/", "* /"), "DONNEES": donnees.replace("*/", "*\\/")}
    return re.sub(r"__(TITRE|DONNEES)__", lambda m: morceaux[m.group(1)], GABARIT_FORMS)


GABARIT_FORMS = """/**
 * Quiz « __TITRE__ » pour Google Forms, généré par le skill skazy-quiz.
 *
 * 1. Ouvrez https://script.google.com et créez un projet (Nouveau projet).
 * 2. Remplacez le code par tout ce fichier, puis enregistrez.
 * 3. Choisissez la fonction creerQuiz et cliquez sur Exécuter ; autorisez l'accès à Google Forms.
 * 4. Les liens du formulaire (à partager et à modifier) s'affichent dans le journal d'exécution.
 *
 * Le formulaire est en mode quiz : points, bonnes réponses et commentaires sont déjà réglés.
 * Les réponses libres n'ont pas de correction automatique : les réponses acceptées sont dans le commentaire.
 */
const QUIZ = __DONNEES__;

function creerQuiz() {
  const form = FormApp.create(QUIZ.titre);
  form.setIsQuiz(true);
  form.setDescription(QUIZ.description || '');
  form.setProgressBar(true);
  QUIZ.questions.forEach((q, i) => {
    if (q.image) {
      try {
        form.addImageItem().setImage(UrlFetchApp.fetch(q.image)).setTitle('Question ' + (i + 1));
      } catch (e) {
        Logger.log('Image de la question ' + (i + 1) + ' ignorée : ' + e);
      }
    }
    let item;
    if (q.type === 'texte') {
      item = form.addTextItem();
      const reponses = 'Réponses acceptées : ' + q.acceptees.join(' / ');
      item.setGeneralFeedback(FormApp.createFeedback().setText(q.explication ? q.explication + ' ' + reponses : reponses).build());
    } else {
      item = q.type === 'cases' ? form.addCheckboxItem() : form.addMultipleChoiceItem();
      item.setChoices(q.choix.map((c, k) => item.createChoice(c, q.bonnes.indexOf(k) !== -1)));
      if (q.explication) {
        const retour = FormApp.createFeedback().setText(q.explication).build();
        item.setFeedbackForCorrect(retour);
        item.setFeedbackForIncorrect(retour);
      }
    }
    item.setTitle(q.texte).setRequired(true).setPoints(q.points);
  });
  Logger.log('Formulaire à partager : ' + form.getPublishedUrl());
  Logger.log('Formulaire à modifier : ' + form.getEditUrl());
}
"""


# ---------------------------------------------------------------- corrigé


def export_corrige(q: dict) -> str:
    lignes = ["# {}".format(q["title"]), ""]
    if q["description"]:
        lignes += [q["description"], ""]
    niveau = " · niveau {}".format(LIBELLES_NIVEAU[q["level"]]) if q.get("level") else ""
    lignes += ["{} questions · catégorie {}{}".format(len(q["questions"]), q["category"], niveau), ""]
    for i, x in enumerate(q["questions"], 1):
        lignes.append("## Question {} · {}".format(i, LIBELLES[x["type"]]))
        lignes.append("")
        lignes.append("**{}**".format(x["text"]))
        lignes.append("")
        t = x["type"]
        if t in ("single", "multiple"):
            for k, a in enumerate(x["answers"]):
                lignes.append("- {}. {}{}".format("ABCD"[k], a, " ✔" if k in x["correct"] else ""))
        elif t == "truefalse":
            lignes.append("- Réponse : **{}**".format("Vrai" if x["truth"] else "Faux"))
        elif t == "text":
            lignes.append("- Réponses acceptées : {}".format(" / ".join(x["accepted"])))
        elif t == "slider":
            s = x["slider"]
            lignes.append("- Réponse : **{}{}** (marge ± {}, curseur de {} à {})".format(s["answer"], " " + s["unit"] if s.get("unit") else "", s["tolerance"], s["min"], s["max"]))
        elif t == "order":
            lignes.append("- Bon ordre : {}".format(" → ".join(x["items"])))
        if x.get("explanation"):
            lignes += ["", "> {}".format(x["explanation"])]
        lignes.append("")
    return "\n".join(lignes)


# ---------------------------------------------------------------- projet Quiz (dépôt gharel/quiz)

# Durées de la bibliothèque du projet (AGENTS.md du dépôt quiz, importes.test.ts) : la première est celle par défaut.
TEMPS_PROJET = {"truefalse": [20], "single": [40, 50], "multiple": [50], "text": [45], "slider": [30], "order": [40, 45]}
# Durées des constructeurs de src/data/build.ts : le fichier ne les répète pas.
TEMPS_CONSTRUCTEUR = {"truefalse": 20, "single": 40, "multiple": 50, "text": 45, "slider": 30, "order": 40}
CONSTRUCTEURS = {"single": "qcm", "multiple": "qcm", "truefalse": "vf", "text": "saisie", "slider": "curseur", "order": "ordre"}
QUESTION_LONGUE = 180  # caractères (intitulé et propositions) au-delà desquels un QCM passe à 50 s et une remise en ordre à 45 s
CHAINE_TS = r"'((?:[^'\\]|\\.)*)'"
CHAINE_JSON = r'"((?:[^"\\]|\\.)*)"'


def normaliser_app(texte: str) -> str:
    """Même normalisation que normalize() du Quiz (src/lib/scoring.ts) : casse, accents et ponctuation ignorés."""
    texte = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", str(texte))).lower()
    return re.sub(r"[^a-z0-9]+", " ", texte).strip()


def ident_projet(q: dict) -> str:
    """Identifiant du quiz dans la bibliothèque, tiré du titre ; il nomme aussi le fichier (« Excel : les bases » → excel-les-bases)."""
    return ch.slug(q["title"])


def variable_projet(ident: str) -> str:
    morceaux = ident.split("-")
    nom = morceaux[0] + "".join(m.capitalize() for m in morceaux[1:])
    return nom if nom[:1].isalpha() else "quiz" + nom[:1].upper() + nom[1:]


def preparer_projet(q: dict, r: ch.Rapport) -> dict:
    """Copie du quiz aux conventions du projet Quiz : durées par type, apostrophe typographique, trait d'union."""
    p = json.loads(json.dumps(q, ensure_ascii=False))
    retouches = 0

    def typo(texte: str) -> str:
        nonlocal retouches
        nouveau = re.sub(r"(?<=[^\W\d_])'(?=\w)", "’", texte).replace("—", "-").replace("–", "-")
        retouches += nouveau != texte
        return nouveau

    p["title"], p["description"] = typo(p["title"]), typo(p["description"])
    durees = []
    for i, x in enumerate(p["questions"], 1):
        x["text"] = typo(x["text"])
        for cle in ("answers", "accepted", "items"):
            if cle in x:
                x[cle] = [typo(a) for a in x[cle]]
        if x.get("explanation"):
            x["explanation"] = typo(x["explanation"])
        if (x.get("slider") or {}).get("unit"):
            x["slider"]["unit"] = typo(x["slider"]["unit"])
        permis = TEMPS_PROJET[x["type"]]
        if x["time"] not in permis:
            longueur = len(x["text"]) + sum(len(a) for a in x.get("answers") or x.get("items") or [])
            nouveau = permis[-1] if len(permis) > 1 and longueur > QUESTION_LONGUE else permis[0]
            durees.append("{} ({} s au lieu de {} s)".format(i, nouveau, x["time"]))
            x["time"] = nouveau
    if retouches:
        r.avertir("projet : apostrophes droites ou tirets cadratins remplacés par ’ et - dans {} texte(s).".format(retouches))
    if durees:
        r.avertir("projet : durées ramenées à celles du projet (vrai ou faux 20 s, QCM 40 ou 50 s, choix multiples 50 s, "
                  "réponse libre 45 s, curseur 30 s, remise en ordre 40 ou 45 s) pour les questions {}.".format(", ".join(durees)))
    return p


def controles_projet(p: dict, r: ch.Rapport, depot: Path | None = None) -> None:
    """Règles du dépôt gharel/quiz (AGENTS.md et importes.test.ts) : erreurs bloquantes et avertissements."""
    if p.get("level") not in (1, 2, 3):
        r.erreur("projet : « level » est obligatoire (1 Initiation, 2 Intermédiaire, 3 Avancé).")
    titre = p["title"]
    if re.search(r"\d+\s?h\b", titre) or re.search(r"\b(Initiation|Intermédiaire|Perfectionnement|Avancé)\b", titre) or " - " in titre:
        r.erreur("projet : titre « {} » : « Sujet » ou « Sujet : angle », sans durée, client ni niveau (le niveau va dans « level »).".format(titre))
    if len(p["description"]) < 40:
        r.erreur("projet : description d'une phrase, 40 caractères au moins ({} reçus).".format(len(p["description"])))
    if len(p["questions"]) not in (10, 12):
        r.avertir("projet : {} questions ; le projet en compte 10 par quiz (12 pour Microsoft 365).".format(len(p["questions"])))
    manquants = [LIBELLES[t] for t in TYPES if t not in {x["type"] for x in p["questions"]}]
    if manquants:
        r.avertir("projet : mélangez les six types de questions ; absents : {}.".format(", ".join(manquants)))

    simples = plus_longue = 0
    for i, x in enumerate(p["questions"], 1):
        ou = "projet, question {}".format(i)
        t = x["type"]
        textes = [x["text"], x.get("explanation") or ""] + list(x.get("answers") or x.get("items") or [])
        if any('"' in a for a in textes):
            r.avertir("{} : guillemets droits, à remplacer par « » (sauf dans du code).".format(ou))
        if t in ("single", "multiple"):
            reponses, bonnes = x["answers"], x["correct"]
            if any(a.startswith("*") for a in reponses):
                r.erreur("{} : une proposition ne peut pas commencer par « * » (marque de la bonne réponse dans le projet).".format(ou))
            if len({a.strip().lower() for a in reponses}) != len(reponses):
                r.erreur("{} : deux propositions identiques.".format(ou))
            longueurs = [len(a) for a in reponses]
            bonnes_l = [longueurs[k] for k in bonnes]
            mauvaises = [n for k, n in enumerate(longueurs) if k not in bonnes]
            if not mauvaises:
                continue
            if t == "single":
                simples += 1
                plus_longue += all(n < bonnes_l[0] for k, n in enumerate(longueurs) if k != bonnes[0])
                if bonnes_l[0] > max(mauvaises) * 1.25 and bonnes_l[0] - max(mauvaises) > 10:
                    r.erreur("{} : la bonne réponse ({} caractères) se repère à sa longueur (la plus longue des autres en a {}). "
                             "Raccourcissez-la ou mettez la précision dans l'explication.".format(ou, bonnes_l[0], max(mauvaises)))
            elif min(bonnes_l) > max(mauvaises) or sum(bonnes_l) / len(bonnes_l) > sum(mauvaises) / len(mauvaises) * 1.5 + 5:
                r.erreur("{} : les bonnes réponses se repèrent à leur longueur : équilibrez les propositions.".format(ou))
        elif t == "truefalse" and x["text"].endswith("?"):
            r.erreur("{} : un vrai ou faux est une affirmation, sans point d'interrogation.".format(ou))
        elif t == "text" and not all(normaliser_app(a) for a in x["accepted"]):
            r.erreur("{} : une réponse acceptée ne contient ni lettre ni chiffre.".format(ou))
        elif t == "slider":
            s = x["slider"]
            pas = (float(s["answer"]) - float(s["min"])) / float(s["step"])
            if abs(pas - round(pas)) > 1e-9:
                r.erreur("{} : la bonne réponse du curseur doit tomber sur un pas (min + k × step).".format(ou))
        elif t == "order" and len(set(x["items"])) != len(x["items"]):
            r.erreur("{} : deux éléments identiques à remettre en ordre.".format(ou))
    if simples >= 4 and plus_longue / simples > 0.3:
        r.avertir("projet : la bonne réponse est la plus longue dans {} QCM sur {} ; le projet en tolère 30 % au plus.".format(plus_longue, simples))

    if depot is not None:
        if not est_depot_quiz(depot):
            r.erreur("projet : « {} » n'est pas le dépôt quiz (src/data/build.ts ou src/data/quizzes/index.ts introuvable).".format(depot))
            return
        biblio = lire_bibliotheque(depot)
        ident = ident_projet(p)
        if ident in biblio["ids"] or (depot / "src/data/quizzes" / (ident + ".ts")).exists():
            r.erreur("projet : l'identifiant « {} » existe déjà dans la bibliothèque : changez le titre, ou modifiez le quiz existant à la main.".format(ident))
        if normaliser_app(p["title"]) in biblio["titres"]:
            r.erreur("projet : un quiz de la bibliothèque porte déjà le titre « {} ».".format(p["title"]))
        if p["description"] in biblio["descriptions"]:
            r.erreur("projet : la description est déjà celle d'un autre quiz.")
        for i, x in enumerate(p["questions"], 1):
            autre = biblio["questions"].get(normaliser_app(x["text"]))
            if autre:
                r.erreur("projet, question {} : « {} » figure déjà dans {} (aucune question répétée d'un quiz à l'autre).".format(i, x["text"], autre))


def est_depot_quiz(depot: Path) -> bool:
    return (depot / "src/data/build.ts").is_file() and (depot / "src/data/quizzes/index.ts").is_file()


def lire_bibliotheque(depot: Path) -> dict:
    """Identifiants, titres, descriptions et intitulés des quiz déjà présents dans src/data/quizzes."""
    biblio = {"ids": set(), "titres": set(), "descriptions": set(), "questions": {}}

    def ts(s: str) -> str:
        return re.sub(r"\\(.)", r"\1", s)

    def js(s: str) -> str:
        return json.loads('"' + s + '"')

    for f in sorted((depot / "src/data/quizzes").glob("*.ts")):
        if f.name.endswith(".test.ts") or f.name == "index.ts":
            continue
        texte = f.read_text(encoding="utf-8")
        for m in re.finditer(r"\bquiz\(\s*" + r",\s*".join([CHAINE_TS] * 4), texte):
            ident, _, titre, description = (ts(g) for g in m.groups())
            biblio["ids"].add(ident)
            biblio["titres"].add(normaliser_app(titre))
            biblio["descriptions"].add(description)
        for m in re.finditer(r"\b(?:qcm|vf|saisie|curseur|ordre)\(\s*" + CHAINE_TS, texte):
            biblio["questions"].setdefault(normaliser_app(ts(m.group(1))), f.stem)
        for m in re.finditer(r'"(id|title|description|text)":\s*' + CHAINE_JSON, texte):
            cle, valeur = m.group(1), js(m.group(2))
            if cle == "id":
                biblio["ids"].add(valeur)
            elif cle == "title":
                biblio["titres"].add(normaliser_app(valeur))
            elif cle == "description":
                biblio["descriptions"].add(valeur)
            else:
                biblio["questions"].setdefault(normaliser_app(valeur), f.stem)
    return biblio


def chaine_ts(texte) -> str:
    return "'" + str(texte).replace("\\", "\\\\").replace("'", "\\'").replace("\r", "").replace("\n", "\\n") + "'"


def nombre_ts(v) -> str:
    return str(int(v)) if float(v).is_integer() else repr(float(v))


def export_projet(p: dict) -> str:
    """Fichier src/data/quizzes/<id>.ts écrit avec les constructeurs de src/data/build.ts (fins de ligne \\n)."""
    lignes = []
    for x in p["questions"]:
        t = x["type"]
        options = []
        if x["time"] != TEMPS_CONSTRUCTEUR[t]:
            options.append("time: {}".format(x["time"]))
        if x.get("points", 1) != 1:
            options.append("points: {}".format(x["points"]))
        if x.get("image"):
            options.append("image: " + chaine_ts(x["image"]))
        if x.get("explanation"):
            options.append("explanation: " + chaine_ts(x["explanation"]))
        fin = (", { " + ", ".join(options) + " }") if options else ""
        debut = "  {}({}".format(CONSTRUCTEURS[t], chaine_ts(x["text"]))
        if t in ("single", "multiple"):
            lignes.append(debut + ", [")
            lignes += ["    {},".format(chaine_ts(("*" if k in x["correct"] else "") + a)) for k, a in enumerate(x["answers"])]
            lignes.append("  ]{}),".format(fin))
        elif t == "order":
            lignes.append(debut + ", [")
            lignes += ["    {},".format(chaine_ts(a)) for a in x["items"]]
            lignes.append("  ]{}),".format(fin))
        elif t == "truefalse":
            lignes.append("{}, {}{}),".format(debut, "true" if x["truth"] else "false", fin))
        elif t == "text":
            lignes.append("{}, [{}]{}),".format(debut, ", ".join(chaine_ts(a) for a in x["accepted"]), fin))
        elif t == "slider":
            s = x["slider"]
            valeurs = ", ".join("{}: {}".format(k, nombre_ts(s[k])) for k in ("min", "max", "step", "answer", "tolerance"))
            if s.get("unit"):
                valeurs += ", unit: " + chaine_ts(s["unit"])
            lignes += [debut + ", {", "    {},".format(valeurs), "  }}{}),".format(fin)]
    utilises = sorted({CONSTRUCTEURS[x["type"]] for x in p["questions"]} | {"quiz"})
    niveau = ", {}".format(p["level"]) if p.get("level", 1) != 1 else ""
    entete = [
        "import {{ {} }} from '../build';".format(", ".join(utilises)),
        "",
        "export default quiz({}, {}, {},".format(chaine_ts(ident_projet(p)), chaine_ts(p["category"]), chaine_ts(p["title"])),
        "  {}, [".format(chaine_ts(p["description"])),
    ]
    return "\n".join(entete + lignes + ["]{});".format(niveau), ""])


def inscrire_index(contenu: str, ident: str, variable: str) -> str | None:
    """Ajoute l'import (ordre alphabétique) et le quiz dans BUILTIN_QUIZZES, avant les quiz importés ; None si index.ts est inattendu."""
    nl = "\r\n" if "\r\n" in contenu else "\n"
    if re.search(r"\b{}\b".format(re.escape(variable)), contenu):
        return None
    lignes = contenu.split(nl)
    imports = [k for k, ligne in enumerate(lignes) if re.fullmatch(r"import \w+ from '\./[^']+';", ligne)]
    if not imports or not re.search(r"BUILTIN_QUIZZES\b[^=]*=\s*\[[^\]]*\]", contenu):
        return None
    position = next((k for k in imports if re.search(r"'\./([^']+)'", lignes[k]).group(1) > ident), imports[-1] + 1)
    lignes.insert(position, "import {} from './{}';".format(variable, ident))
    contenu = nl.join(lignes)
    tableau = re.search(r"(BUILTIN_QUIZZES\b[^=]*=\s*\[)([^\]]*)(\])", contenu)
    elements = [e.strip() for e in tableau.group(2).split(",") if e.strip()]
    rang = next((k for k, e in enumerate(elements) if e.startswith("...")), len(elements))
    elements.insert(rang, variable)
    return contenu[: tableau.start(2)] + ", ".join(elements) + contenu[tableau.end(2):]


def ajouter_au_projet(depot: Path, p: dict, contenu: str, r: ch.Rapport) -> list[Path]:
    """Écrit src/data/quizzes/<id>.ts (fins de ligne CRLF, comme le dépôt) et l'inscrit dans index.ts."""
    ident = ident_projet(p)
    variable = variable_projet(ident)
    fichier = depot / "src/data/quizzes" / (ident + ".ts")
    index = depot / "src/data/quizzes/index.ts"
    if fichier.exists():
        r.erreur("projet : {} existe déjà ; rien n'est écrasé.".format(fichier))
        return []
    nouvel_index = inscrire_index(index.read_bytes().decode("utf-8"), ident, variable)
    if nouvel_index is None:
        r.erreur("projet : index.ts n'a pas la forme attendue (ou « {} » y figure déjà). Ajoutez à la main "
                 "« import {} from './{}'; » et « {} » dans BUILTIN_QUIZZES.".format(variable, variable, ident, variable))
        return []
    fichier.write_bytes(contenu.replace("\n", "\r\n").encode("utf-8"))
    index.write_bytes(nouvel_index.encode("utf-8"))
    return [fichier, index]


# ---------------------------------------------------------------- programme principal


def verifier(q: dict, rapport: ch.Rapport, formats, projet: str | None = None) -> dict | None:
    """Contrôles propres à la sortie « projet » ; renvoie la copie du quiz aux conventions du projet, ou None."""
    if "projet" not in formats and not projet:
        return None
    p = preparer_projet(q, rapport)
    controles_projet(p, rapport, Path(projet) if projet else None)
    return p


def rendre(chemin_json: str, sortie: str | None = None, formats=("skazy", "kahoot", "forms", "corrige"),
           projet: str | None = None) -> tuple[list[Path], str]:
    q, rapport = normaliser_quiz(ch.lire_json(chemin_json))
    p = verifier(q, rapport, formats, projet) if rapport.ok else None
    if not rapport.ok:
        rapport.afficher()
        raise SystemExit(1)
    dossier = Path(sortie) if sortie else Path(chemin_json).resolve().parent
    dossier.mkdir(parents=True, exist_ok=True)
    base = "quiz-" + ch.slug(q["title"])
    fichiers = []
    lien = lien_partage(q)
    if "skazy" in formats:
        f = dossier / (base + ".skazy-quiz.json")
        f.write_text(json.dumps(export_skazy(q), ensure_ascii=False, indent=2), encoding="utf-8")
        fichiers.append(f)
        f = dossier / (base + ".lien-formateur.txt")
        f.write_text(NOTE_LIEN + "\n\n" + lien + "\n", encoding="utf-8")
        fichiers.append(f)
    if "kahoot" in formats:
        f = dossier / (base + ".kahoot.xlsx")
        f.write_bytes(export_kahoot(q, rapport))
        fichiers.append(f)
    if "forms" in formats:
        f = dossier / (base + ".google-forms.gs")
        f.write_text(export_forms(q, rapport), encoding="utf-8")
        fichiers.append(f)
    if "corrige" in formats:
        f = dossier / (base + ".corrige.md")
        f.write_text(export_corrige(q), encoding="utf-8")
        fichiers.append(f)
    if p is not None:
        contenu = export_projet(p)
        f = dossier / (ident_projet(p) + ".ts")
        f.write_bytes(contenu.replace("\n", "\r\n").encode("utf-8"))
        fichiers.append(f)
        if projet:
            fichiers += ajouter_au_projet(Path(projet), p, contenu, rapport)
            if not rapport.ok:
                rapport.afficher()
                raise SystemExit(1)
    rapport.afficher()
    return fichiers, lien


def main() -> None:
    parser = argparse.ArgumentParser(description="Quiz Skazy Formation : JSON → Skazy Quiz, Kahoot, Google Forms, corrigé, projet Quiz.")
    parser.add_argument("json", help="fichier quiz.json au format Skazy Quiz v1 (voir references/format-quiz.md)")
    parser.add_argument("--sortie", help="dossier de sortie (par défaut : celui du JSON)")
    parser.add_argument("--formats", default="skazy,kahoot,forms,corrige",
                        help="skazy, kahoot, forms, corrige, projet (séparés par des virgules)")
    parser.add_argument("--projet", metavar="DEPOT_QUIZ",
                        help="dépôt gharel/quiz du poste : y écrit src/data/quizzes/<id>.ts et l'inscrit dans index.ts (active le format projet)")
    parser.add_argument("--verifier", action="store_true", help="contrôle le JSON sans rien produire")
    args = parser.parse_args()
    formats = [x.strip() for x in args.formats.split(",") if x.strip()]
    if args.verifier:
        q, rapport = normaliser_quiz(ch.lire_json(args.json))
        if rapport.ok:
            verifier(q, rapport, formats, args.projet)
        rapport.afficher()
        if rapport.ok:
            print("Quiz valide : {} questions.".format(len(q["questions"])))
        raise SystemExit(0 if rapport.ok else 1)
    fichiers, lien = rendre(args.json, args.sortie, formats, args.projet)
    for f in fichiers:
        print(f)
    print(NOTE_LIEN)
    print("Lien du formateur : " + lien)


if __name__ == "__main__":
    main()
