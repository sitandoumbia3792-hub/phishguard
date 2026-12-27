import time
import pytest
from modele import anonymiser, calculer_score, charger, entrainer, evaluer


@pytest.fixture(scope="module")
def contexte():
    train, test_public, test_locaux = charger()
    modele = entrainer(train)
    return modele, test_public, test_locaux


def test_anonymiser_c01():
    texte = "Contactez test.user@univ.ml au +223 70 12 34 56"
    resultat = anonymiser(texte)
    assert "test.user@univ.ml" not in resultat
    assert "70 12 34 56" not in resultat
    assert "<email>" in resultat
    assert "<numero>" in resultat


def test_ct01_score_entier_0_100(contexte):
    modele, _, _ = contexte
    score = calculer_score(modele, "Bonjour, le cours de lundi est maintenu en salle B2.")
    assert type(score) is int
    assert 0 <= score <= 100


def test_ct28_message_vide_et_5mo(contexte):
    modele, _, _ = contexte
    s_vide = calculer_score(modele, "")
    s_gros = calculer_score(modele, "bonjour universite " * 260000)  # ~5 Mo
    assert 0 <= s_vide <= 100
    assert 0 <= s_gros <= 100


def test_ct29_message_mal_encode(contexte):
    modele, _, _ = contexte
    octets_invalides = b"URGENT votre compte \xff\xfe\xfd"
    score = calculer_score(modele, octets_invalides)
    assert 0 <= score <= 100


def test_ct31_homoglyphes_detectes(contexte):
    modele, _, _ = contexte
    msg = "URGENT : verifiez paypa1 et orange-rnoney sur bit.ly/verif pour eviter le blocage."
    score = calculer_score(modele, msg)
    assert score >= 40, f"Score trop bas ({score}) pour CT-31"


def test_ct32_legitime_avec_urgent(contexte):
    modele, _, _ = contexte
    msg = "Rappel urgent : la reunion pedagogique de la scolarite aura lieu en salle A2."
    score = calculer_score(modele, msg)
    assert score < 40, f"Faux positif ({score}) pour CT-32"


def test_ct33_metriques_jeu_fige(contexte):
    modele, test_public, test_locaux = contexte
    rappel_pub, fp_pub = evaluer(modele, test_public)
    rappel_loc, fp_loc = evaluer(modele, test_locaux)
    assert rappel_pub >= 0.90
    assert fp_pub <= 0.05
    assert rappel_loc >= 0.90
    assert fp_loc <= 0.05


def test_ct34_performance(contexte):
    modele, _, _ = contexte
    message = "Information universitaire : le planning est disponible. " * 20  # <= 100 Ko
    rapides = 0
    for _ in range(100):
        t0 = time.perf_counter()
        calculer_score(modele, message)
        if time.perf_counter() - t0 < 1.0:
            rapides += 1
    assert rapides >= 95