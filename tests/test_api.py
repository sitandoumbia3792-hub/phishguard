import pytest
from api import PhishGuardAPI
from modele import charger, entrainer


@pytest.fixture(scope="module")
def modele():
    train, _, _ = charger()
    return entrainer(train)


@pytest.fixture
def api(modele):
    return PhishGuardAPI(modele)


def _forcer_etat(api, msg_id, etat):
    api.messages[msg_id]["etat"] = etat


def test_ct18_signaler_message_livre(api):
    msg = api.analyser("Le cours de UML de lundi commencera à 8h en salle B2.")
    msg["etat"] = "Livré"
    retour = api.signaler(msg["id"])
    assert retour == "Merci, signalement transmis"
    assert api.messages[msg["id"]]["etat"] == "Signalé"


def test_ct19_doublon_signalement(api):
    msg = api.analyser("La bibliothèque ferme à 16h vendredi.")
    msg["etat"] = "Livré"
    api.signaler(msg["id"])
    retour = api.signaler(msg["id"])
    assert retour == "Message déjà signalé"
    assert len(api.signalements) == 1


def test_ct20_liberer_quarantaine(api):
    msg = api.analyser("Message test")
    _forcer_etat(api, msg["id"], "En quarantaine")
    api.liberer(msg["id"], role="analyste")
    assert api.messages[msg["id"]]["etat"] == "Libéré"


def test_ct21_supprimer_quarantaine(api):
    msg = api.analyser("Message test")
    _forcer_etat(api, msg["id"], "En quarantaine")
    api.supprimer(msg["id"], role="analyste")
    assert api.messages[msg["id"]]["etat"] == "Supprimé"


def test_ct22_transition_interdite_bloque_vers_libere(api):
    msg = api.analyser("Message dangereux", externe=True, executable=True)
    assert msg["etat"] == "Bloqué"
    with pytest.raises(ValueError):
        api.liberer(msg["id"], role="analyste")
    assert api.messages[msg["id"]]["etat"] == "Bloqué"


def test_ct23_lister_quarantaine(api):
    m1 = api.analyser("Message 1")
    m2 = api.analyser("Message 2")
    _forcer_etat(api, m1["id"], "En quarantaine")
    _forcer_etat(api, m2["id"], "En quarantaine")
    liste = api.lister_quarantaine(role="analyste")
    assert len(liste) == 2
    for m in liste:
        assert "score" in m and "raisons" in m and len(m["raisons"]) >= 2


def test_ct24_securite_non_analyste(api):
    msg = api.analyser("Message livré")
    _forcer_etat(api, msg["id"], "Livré")
    api.signaler(msg["id"])
    _forcer_etat(api, msg["id"], "En quarantaine")

    with pytest.raises(PermissionError):
        api.lister_quarantaine(role="etudiant")
    with pytest.raises(PermissionError):
        api.liberer(msg["id"], role="etudiant")
    with pytest.raises(PermissionError):
        api.supprimer(msg["id"], role="etudiant")
    with pytest.raises(PermissionError):
        api.traiter_signalement(msg["id"], "confirmer", role="etudiant")

    assert api.messages[msg["id"]]["etat"] == "En quarantaine"
    assert api.signalements[msg["id"]]["statut"] == "En attente"


def test_ct25_traiter_signalements(api):
    m1 = api.analyser("Message 1")
    m2 = api.analyser("Message 2")
    _forcer_etat(api, m1["id"], "Livré")
    _forcer_etat(api, m2["id"], "Livré")
    api.signaler(m1["id"])
    api.signaler(m2["id"])

    s1 = api.traiter_signalement(m1["id"], "confirmer", role="analyste")
    s2 = api.traiter_signalement(m2["id"], "rejeter", role="analyste")
    assert s1["statut"] == "Confirmé"
    assert s2["statut"] == "Rejeté"


def test_ct26_journal_decision(api):
    api.analyser("Bonjour, rappel de la réunion pédagogique.")
    assert len(api.journal) == 1
    entree = api.journal[0]
    for cle in ("date", "score", "raisons", "action"):
        assert cle in entree


def test_ct27_panne_reputation(api):
    def service_en_panne(domaine):
        raise RuntimeError("Service indisponible")

    api.service_reputation = service_en_panne
    msg = api.analyser("Bonjour, message test.", domaine="inconnu.example")
    assert 0 <= msg["score"] <= 100
    assert api.journal[-1]["reputation"] == "réputation indisponible"