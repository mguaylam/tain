"""Les erreurs de tain. Toutes héritent de ErreurMiroir."""


class ErreurMiroir(Exception):
    """Erreur de communication avec le mir:ror."""


class MiroirIntrouvable(ErreurMiroir):
    """Aucun mir:ror branché, ou accès refusé."""


class MiroirDebranche(ErreurMiroir):
    """Le mir:ror a disparu pendant l'échange."""


class PasDeReponse(ErreurMiroir):
    """Le mir:ror n'a pas répondu à temps : il est peut-être gelé."""


class CommandeRefusee(ErreurMiroir):
    """Commande refusée, par tain (firmware) ou par l'appareil (statut ff xx)."""
