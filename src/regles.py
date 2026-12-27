def decider(score, externe=False, executable=False,
            lien_trompeur=False, age_domaine=None):
    """Renvoie (action, bandeau)."""
    if type(score) is not int or score < 0 or score > 100:
        raise ValueError("Le score doit être un entier de 0 à 100")

    # EF-05 : passe avant le score
    if externe and executable:
        return "bloque", False

    # EF-02 : seuils
    if score >= 70:
        return "bloque", False
    if score >= 40:
        return "quarantaine", False

    # EF-06 : livré, avec ou sans bandeau
    domaine_recent = age_domaine is not None and age_domaine < 30
    bandeau = score >= 20 or lien_trompeur or domaine_recent
    return "livre", bandeau