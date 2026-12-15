"""Composer une chorégraphie au format .chor du Nabaztag."""

from collections.abc import Iterable

ANNEAU = 0  # les LED 1 à 3 sont les tiers ; 1 est près du câble

COULEURS = {
    "rouge": (255, 0, 0),
    "orange": (255, 80, 0),
    "jaune": (255, 255, 0),
    "vert": (0, 255, 0),
    "cyan": (0, 255, 255),
    "bleu": (0, 0, 255),
    "mauve": (128, 0, 255),
    "rose": (255, 0, 128),
    "blanc": (255, 255, 255),
    "noir": (0, 0, 0),
}

Couleur = str | tuple[int, int, int]


def lire_couleur(couleur: Couleur) -> tuple[int, int, int]:
    """Accepte un nom (« vert »), un code hexadécimal (« #00ff00 ») ou un triplet."""
    if isinstance(couleur, str):
        if couleur.lower() in COULEURS:
            return COULEURS[couleur.lower()]
        try:
            rvb = tuple(bytes.fromhex(couleur.removeprefix("#")))
        except ValueError:
            rvb = ()
    else:
        rvb = tuple(couleur)
    if len(rvb) != 3 or not all(0 <= c <= 255 for c in rvb):
        raise ValueError(f"couleur inconnue : {couleur!r} (un nom, ou RRVVBB en hexadécimal)")
    return rvb


class Choregraphie:
    """Une suite de couleurs et d'attentes.

    Choregraphie().couleur("rouge").attendre(1).couleur("bleu", led=2).attendre(1).eteindre()

    `pas_ms` est la durée d'un pas. Une attente est arrondie au pas, et une
    attente compte 255 pas au maximum.
    """

    def __init__(self, pas_ms: int = 100):
        tempo = pas_ms // 10
        if not 1 <= tempo <= 255:
            raise ValueError("pas_ms doit être entre 10 et 2550")
        self._pas_s = tempo / 100
        self._octets = bytearray([0, 0x01, tempo])
        self._delai = 0
        self._pas = 0

    @property
    def duree(self) -> float:
        """Durée totale, en secondes."""
        return self._pas * self._pas_s

    def attendre(self, secondes: float) -> "Choregraphie":
        pas = max(1, round(secondes / self._pas_s))
        if self._delai + pas > 255:
            raise ValueError(
                f"attente trop longue : {255 * self._pas_s:g} s au maximum avec ce pas, "
                "augmente pas_ms"
            )
        self._delai += pas
        self._pas += pas
        return self

    def couleur(self, couleur: Couleur, led: int | Iterable[int] = ANNEAU) -> "Choregraphie":
        rvb = lire_couleur(couleur)
        for une in [led] if isinstance(led, int) else led:
            if not 0 <= une <= 3:
                raise ValueError(f"LED {une} : l'anneau est 0, ses tiers 1 à 3")
            self._octets += bytes([self._delai, 0x07, une, *rvb, 0, 0])
            self._delai = 0
        return self

    def eteindre(self, led: int | Iterable[int] = ANNEAU) -> "Choregraphie":
        return self.couleur("noir", led)

    def __bytes__(self) -> bytes:
        return bytes(self._octets)
