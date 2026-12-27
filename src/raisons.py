def expliquer(texte, externe=False, executable=False,
              lien_trompeur=False, age_domaine=None):
    raisons = []
    texte = texte.lower()

    # Signaux suspects
    if externe and executable:
        raisons.append("Fichier exécutable venant de l'extérieur")
    if lien_trompeur:
        raisons.append("Le texte et la cible d'un lien diffèrent")
    if age_domaine is not None and age_domaine < 30:
        raisons.append("Domaine de moins de 30 jours")
    if "bit.ly/" in texte or "tinyurl.com/" in texte:
        raisons.append("Lien raccourci")
    if "urgent" in texte:
        raisons.append("Le message insiste sur l'urgence")

    # Compléments
    complements = []
    if not lien_trompeur:
        complements.append("Aucun lien trompeur détecté")
    if age_domaine is None:
        complements.append("Âge du domaine inconnu")
    elif age_domaine >= 30:
        complements.append("Domaine de 30 jours ou plus")
    if not executable:
        complements.append("Aucune pièce jointe exécutable")

    for phrase in complements:
        if len(raisons) < 2:
            raisons.append(phrase)

    return raisons