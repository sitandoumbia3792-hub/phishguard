import pytest
from regles import decider


# CT-02 et CT-03 : scores hors limites
@pytest.mark.parametrize("score", [-1, 101])
def test_score_invalide(score):
    with pytest.raises(ValueError):
        decider(score)


# CT-04 à CT-16
@pytest.mark.parametrize("score, signaux, attendu", [
    (0, {}, ("livre", False)),
    (19, {}, ("livre", False)),
    (20, {}, ("livre", True)),
    (39, {}, ("livre", True)),
    (40, {}, ("quarantaine", False)),
    (69, {}, ("quarantaine", False)),
    (70, {}, ("bloque", False)),
    (100, {}, ("bloque", False)),
    (10, {"externe": True, "executable": True}, ("bloque", False)),
    (10, {"executable": True}, ("livre", False)),
    (10, {"lien_trompeur": True}, ("livre", True)),
    (10, {"age_domaine": 29}, ("livre", True)),
    (10, {"age_domaine": 30}, ("livre", False)),
])
def test_decision(score, signaux, attendu):
    assert decider(score, **signaux) == attendu