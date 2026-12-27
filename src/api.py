from datetime import datetime, timezone

from modele import calculer_score
from raisons import expliquer
from regles import decider


class PhishGuardAPI:
    """Service principal : analyse, journal, quarantaine et signalements."""

    def __init__(self, modele, service_reputation=None):
        self.modele = modele
        self.service_reputation = service_reputation
        self.messages = {}
        self.journal = []
        self.signalements = {}
        self._prochain_id = 1

    def _verifier_analyste(self, role):
        if role != "analyste":
            raise PermissionError("Accès réservé à l'analyste sécurité")

    def analyser(self, texte, externe=False, executable=False,
                 lien_trompeur=False, domaine=None, reputation_disponible=True):
        """CU-01 / EF-01, EF-02, EF-04, EF-05, EF-06, EF-07, ENF-05."""
        msg_id = self._prochain_id
        self._prochain_id += 1

        age_domaine = None
        note_reputation = "ok"
        if not reputation_disponible:
            note_reputation = "réputation indisponible"
        elif self.service_reputation is not None and domaine is not None:
            try:
                age_domaine = self.service_reputation(domaine)
            except Exception:
                note_reputation = "réputation indisponible"

        score = calculer_score(self.modele, texte)
        action, bandeau = decider(
            score,
            externe=externe,
            executable=executable,
            lien_trompeur=lien_trompeur,
            age_domaine=age_domaine,
        )
        raisons = expliquer(
            texte,
            externe=externe,
            executable=executable,
            lien_trompeur=lien_trompeur,
            age_domaine=age_domaine,
        )

        etats = {"livre": "Livré", "quarantaine": "En quarantaine", "bloque": "Bloqué"}
        message = {
            "id": msg_id,
            "texte": texte,
            "score": score,
            "action": action,
            "etat": etats[action],
            "bandeau": bandeau,
            "raisons": raisons,
            "reputation": note_reputation,
        }
        self.messages[msg_id] = message

        self.journal.append({
            "date": datetime.now(timezone.utc).isoformat(),
            "message_id": msg_id,
            "score": score,
            "raisons": raisons,
            "action": action,
            "reputation": note_reputation,
        })
        return message

    def signaler(self, msg_id):
        """CU-03 / EF-03a : un seul signalement par message livré."""
        if msg_id not in self.messages:
            raise KeyError("Message introuvable")
        msg = self.messages[msg_id]
        if msg["etat"] == "Signalé":
            return "Message déjà signalé"
        if msg["etat"] != "Livré":
            raise ValueError("Seul un message livré peut être signalé")
        msg["etat"] = "Signalé"
        self.signalements[msg_id] = {"message_id": msg_id, "statut": "En attente"}
        return "Merci, signalement transmis"

    def lister_quarantaine(self, role):
        """CU-04 / EF-08, ENF-04."""
        self._verifier_analyste(role)
        return [m for m in self.messages.values() if m["etat"] == "En quarantaine"]

    def liberer(self, msg_id, role):
        """CU-04 / EF-03b, ENF-04 : refuse Bloqué -> Libéré."""
        self._verifier_analyste(role)
        if msg_id not in self.messages:
            raise KeyError("Message introuvable")
        msg = self.messages[msg_id]
        if msg["etat"] != "En quarantaine":
            raise ValueError("Transition interdite : le message n'est pas en quarantaine")
        msg["etat"] = "Libéré"
        return msg

    def supprimer(self, msg_id, role):
        """CU-04 / EF-03b, ENF-04."""
        self._verifier_analyste(role)
        if msg_id not in self.messages:
            raise KeyError("Message introuvable")
        msg = self.messages[msg_id]
        if msg["etat"] != "En quarantaine":
            raise ValueError("Transition interdite : le message n'est pas en quarantaine")
        msg["etat"] = "Supprimé"
        return msg

    def traiter_signalement(self, msg_id, decision, role):
        """CU-05 / EF-09, ENF-04 : decision in ('confirmer', 'rejeter')."""
        self._verifier_analyste(role)
        if msg_id not in self.signalements:
            raise KeyError("Signalement introuvable")
        sig = self.signalements[msg_id]
        if sig["statut"] != "En attente":
            raise ValueError("Signalement déjà traité")
        if decision == "confirmer":
            sig["statut"] = "Confirmé"
        elif decision == "rejeter":
            sig["statut"] = "Rejeté"
        else:
            raise ValueError("Décision invalide")
        return sig