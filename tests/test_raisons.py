from raisons import expliquer


# CT-17 : au moins deux raisons
def test_message_sur():
    assert len(expliquer("Bonjour, voici le programme.")) >= 2


# CT-30 : lien raccourci
def test_lien_raccourci():
    assert "Lien raccourci" in expliquer("Cliquez : bit.ly/abc")


def test_lien_trompeur():
    raisons = expliquer("Bonjour", lien_trompeur=True)
    assert "Le texte et la cible d'un lien diffèrent" in raisons