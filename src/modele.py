import re
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

DATA = Path(__file__).resolve().parent.parent / "data"


def anonymiser(texte):
    """C-01 : masque les e-mails et les numéros de téléphone."""
    if texte is None:
        return ""
    if isinstance(texte, bytes):
        texte = texte.decode("utf-8", errors="replace")
    texte = str(texte)
    texte = re.sub(r"\S+@\S+", "<email>", texte)
    return re.sub(r"\+?\d[\d ]{6,}\d", "<numero>", texte)


def _charger_public():
    """Charge le corpus public français (data.jsonl)."""
    df = pd.read_json(DATA / "data.jsonl", lines=True)
    df = df[["text", "label"]].dropna().drop_duplicates()
    return pd.DataFrame({
        "texte": df["text"].astype(str),
        "label": df["label"].str.strip().str.lower().map({"ham": 0, "spam": 1}),
    }).dropna().astype({"label": int})


def _charger_locaux():
    """Charge les exemples locaux rédigés par l'équipe (exemples.csv)."""
    df = pd.read_csv(DATA / "exemples.csv", comment="#")
    df = df[["texte", "label"]].dropna().drop_duplicates()
    return pd.DataFrame({
        "texte": df["texte"].astype(str),
        "label": df["label"].astype(int),
    })


def charger():
    """Renvoie (train, test_public, test_locaux) avec 20 % en test figé."""
    public = _charger_public()
    pub_train, pub_test = train_test_split(
        public, test_size=0.2, random_state=42, stratify=public["label"]
    )

    locaux = _charger_locaux()
    if len(locaux) >= 10 and locaux["label"].value_counts().min() >= 2:
        loc_train, loc_test = train_test_split(
            locaux, test_size=0.2, random_state=42, stratify=locaux["label"]
        )
        train = pd.concat([pub_train, loc_train], ignore_index=True)
    else:
        train = pub_train
        loc_test = locaux

    return train, pub_test, loc_test


def entrainer(train):
    """C-02 : régression logistique simple et explicable."""
    modele = make_pipeline(
        TfidfVectorizer(preprocessor=lambda t: anonymiser(t).lower()),
        LogisticRegression(max_iter=1000),
    )
    modele.fit(train["texte"], train["label"])
    return modele


def calculer_score(modele, texte):
    """EF-01 / ENF-03 : score entier de 0 à 100 sans plantage."""
    propre = anonymiser(texte)
    return int(round(modele.predict_proba([propre])[0][1] * 100))


def evaluer(modele, jeu):
    """ENF-01 : détecté = quarantaine ou blocage (score >= 40)."""
    if len(jeu) == 0:
        return 0.0, 0.0
    alerte = pd.Series(
        [calculer_score(modele, t) >= 40 for t in jeu["texte"]],
        index=jeu.index,
    )
    rappel = alerte[jeu["label"] == 1].mean()
    faux_positifs = alerte[jeu["label"] == 0].mean()
    return rappel, faux_positifs


if __name__ == "__main__":
    train, test_public, test_locaux = charger()
    modele = entrainer(train)
    print(f"Entraînement : {len(train)} messages")
    for nom, jeu in (("Public FR (test)", test_public), ("Locaux (test)", test_locaux)):
        if len(jeu) > 0:
            rappel, fp = evaluer(modele, jeu)
            print(f"{nom} : {len(jeu)} messages, rappel {rappel:.1%}, faux positifs {fp:.1%}")