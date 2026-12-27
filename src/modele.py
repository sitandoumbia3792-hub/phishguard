import re
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold, train_test_split
from sklearn.pipeline import make_pipeline

DATA = Path(__file__).resolve().parent.parent / "data"


def anonymiser(texte):
    """C-01 : masque les e-mails et les numéros de téléphone."""
    texte = re.sub(r"\S+@\S+", "<email>", str(texte))
    return re.sub(r"\+?\d[\d ]{6,}\d", "<numero>", texte)


def charger():
    """Renvoie l'entraînement, le test français et le test anglais."""
    fr = pd.read_csv(DATA / "phishing_français.csv")
    decoupe = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    i_train, i_test = next(decoupe.split(fr, fr["label"], fr["groupe"]))

    en = pd.read_csv(DATA / "Phishing_validation_emails.csv")
    en = en.dropna().drop_duplicates()
    en = pd.DataFrame({
        "texte": en["Email Text"],
        "label": en["Email Type"].str.contains("phishing", case=False).astype(int),
    })
    en_train, en_test = train_test_split(
        en, test_size=0.2, random_state=42, stratify=en["label"])

    comp = pd.read_csv(DATA / "complements.csv")
    v2 = pd.read_csv(DATA / "entrainement_v2.csv")
    train = pd.concat([fr.iloc[i_train][["texte", "label"]], en_train, comp, v2])
    return train, fr.iloc[i_test], en_test


def entrainer(train):
    modele = make_pipeline(
        TfidfVectorizer(preprocessor=lambda t: anonymiser(t).lower()),
        LogisticRegression(max_iter=1000),
    )
    modele.fit(train["texte"], train["label"])
    return modele


def calculer_score(modele, texte):
    """EF-01 : score entier de 0 à 100."""
    return int(round(modele.predict_proba([texte])[0][1] * 100))


def evaluer(modele, jeu):
    """Détecté = quarantaine ou blocage, donc score >= 40."""
    alerte = pd.Series([calculer_score(modele, t) >= 40 for t in jeu["texte"]],
                       index=jeu.index)
    rappel = alerte[jeu["label"] == 1].mean()
    faux_positifs = alerte[jeu["label"] == 0].mean()
    return rappel, faux_positifs


if __name__ == "__main__":
    train, test_fr, test_en = charger()
    modele = entrainer(train)
    for nom, jeu in (("Français", test_fr), ("Anglais", test_en)):
        rappel, fp = evaluer(modele, jeu)
        print(f"{nom} : {len(jeu)} messages, rappel {rappel:.1%}, "
              f"faux positifs {fp:.1%}")