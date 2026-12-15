"""L'accès au mir:ror par hidraw."""

import os
import select
import time
from collections import deque
from collections.abc import Iterable, Iterator
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path

from . import protocole as p
from .choregraphie import ANNEAU, Choregraphie, Couleur
from .erreurs import CommandeRefusee, ErreurMiroir, MiroirDebranche, MiroirIntrouvable, PasDeReponse
from .evenements import Evenement, interpreter
from .protocole import Trame

HID_ID = "HID_ID=0003:00001DA8:00001301"
EMPLACEMENT_HOTE = 12  # celui que mirware réservait à l'ordinateur


def trouver(racine: str = "/sys/class/hidraw") -> str:
    """Renvoie le chemin du premier mir:ror branché."""
    for noeud in sorted(Path(racine).glob("hidraw*")):
        with suppress(OSError):
            if HID_ID in (noeud / "device" / "uevent").read_text():
                return f"/dev/{noeud.name}"
    raise MiroirIntrouvable("aucun mir:ror branché")


@dataclass(frozen=True)
class Etat:
    """Réponse à 03 07. Le sens de `valeur` est inconnu, celui de `memoire` supposé."""

    mode: int
    valeur: int
    memoire: int

    @property
    def normal(self) -> bool:
        return self.mode == 4


class Miroir:
    """Un mir:ror branché. S'utilise avec `with`.

    Une commande reçue pendant une de ses réactions semble le geler : envoyer
    peu de commandes, et ne pas lire son état en continu.
    """

    def __init__(self, chemin: str | None = None, delai: float = 2.0):
        self.chemin = chemin or trouver()
        self.delai = delai
        self._message = int(time.time()) & 0x7FFF
        self._attente: deque[Evenement] = deque()
        try:
            self._fd = os.open(self.chemin, os.O_RDWR | os.O_CLOEXEC)
        except PermissionError:
            raise MiroirIntrouvable(
                f"accès refusé à {self.chemin} : installe la règle udev 70-mirror.rules"
            ) from None
        except OSError as e:
            raise MiroirIntrouvable(f"{self.chemin} : {e.strerror}") from None

    def fermer(self) -> None:
        if self._fd >= 0:
            os.close(self._fd)
            self._fd = -1

    def __enter__(self) -> "Miroir":
        return self

    def __exit__(self, *_) -> None:
        self.fermer()

    # --- échanges bruts

    def _envoyer(self, commande: int, donnees: bytes) -> int:
        p.verifier_permise(commande)
        self._message = self._message % 0xFFFF + 1  # 0 est réservé aux événements
        report = b"\0" + Trame(commande, self._message, donnees).encoder()
        try:
            os.write(self._fd, report)
        except OSError as e:
            raise MiroirDebranche(f"mir:ror débranché ? ({e.strerror})") from None
        return self._message

    def _lire(self, fin: float | None) -> Trame | None:
        """Attend une trame jusqu'à l'instant `fin` (None : sans limite)."""
        while True:
            reste = None if fin is None else fin - time.monotonic()
            if reste is not None and reste <= 0:
                return None
            if not select.select([self._fd], [], [], reste)[0]:
                return None
            try:
                octets = os.read(self._fd, p.TAILLE)
            except OSError as e:
                raise MiroirDebranche(f"mir:ror débranché ? ({e.strerror})") from None
            if not octets:
                raise MiroirDebranche("mir:ror débranché ?")
            if trame := Trame.decoder(octets):
                return trame

    def requete(self, commande: int, donnees: bytes = b"") -> Trame:
        """Envoie une commande et renvoie sa réponse, quelle qu'elle soit.

        Les événements reçus entre-temps sont gardés pour `evenements()`.
        """
        message = self._envoyer(commande, donnees)
        fin = time.monotonic() + self.delai
        while trame := self._lire(fin):
            if trame.message == message:
                return trame
            if trame.message == 0 and (evenement := interpreter(trame)):
                self._attente.append(evenement)
        raise PasDeReponse(f"pas de réponse à {commande:04x} : le mir:ror est peut-être gelé")

    def _demander(self, commande: int, donnees: bytes = b"") -> Trame:
        """Comme `requete`, mais lève une erreur si l'appareil refuse."""
        trame = self.requete(commande, donnees)
        if trame.commande >> 8 == 0xFF and trame.commande != p.OK:
            raise CommandeRefusee(f"{commande:04x} refusée : {trame}")
        return trame

    # --- lecture

    def evenements(self, duree: float | None = None) -> Iterator[Evenement]:
        """Donne les puces et les retournements à mesure, sans fin par défaut."""
        fin = None if duree is None else time.monotonic() + duree
        while True:
            while self._attente:
                yield self._attente.popleft()
            trame = self._lire(fin)
            if trame is None:
                return
            if trame.message == 0 and (evenement := interpreter(trame)):
                yield evenement

    def numero_serie(self) -> str:
        return self._demander(p.LIRE_IDENTIFIANT).donnees.hex()[::-1].upper()

    def a_l_endroit(self) -> bool:
        return self._demander(p.LIRE_ORIENTATION).commande == p.A_L_ENDROIT

    def version_application(self) -> str:
        return self._version(p.LIRE_VERSION_APPLICATION)

    def version_bootloader(self) -> str:
        return self._version(p.LIRE_VERSION_BOOTLOADER)

    def _version(self, commande: int) -> str:
        # Trois entiers de 16 bits. L'outil d'usine de Violet affiche un « 0. » devant.
        d = self._demander(commande).donnees
        nombres = [int.from_bytes(d[i : i + 2], "big") for i in range(0, len(d), 2)]
        return ".".join(map(str, [0, *nombres]))

    def etat(self) -> Etat:
        d = self._demander(p.LIRE_ETAT).donnees
        if len(d) != 4:
            raise ErreurMiroir(f"état inattendu : {d.hex(' ')}")
        return Etat(d[0], d[1], int.from_bytes(d[2:], "big"))

    # --- lumières

    def jouer(
        self, choregraphie: Choregraphie | bytes, duree: float | None = None, garder: bool = False
    ) -> None:
        """Envoie et joue une chorégraphie, puis rend au mir:ror ses réactions.

        `duree` est nécessaire pour des octets bruts. Avec `garder`, la fonction
        rend la main tout de suite : il faudra appeler `normal()`.
        """
        if isinstance(choregraphie, Choregraphie) and duree is None:
            duree = choregraphie.duree + 0.5
        if duree is None and not garder:
            raise ValueError("duree est nécessaire pour une chorégraphie en octets")
        try:
            self._charger(bytes(choregraphie))
            self._demander(p.JOUER_CHOREGRAPHIE, EMPLACEMENT_HOTE.to_bytes(2, "big") + bytes(4))
            if garder:
                return
            time.sleep(duree)
        except BaseException:  # y compris Ctrl-C : ne pas le laisser sans réactions
            with suppress(ErreurMiroir):
                self.normal()
            raise
        self.normal()

    def _charger(self, octets: bytes) -> None:
        tete = EMPLACEMENT_HOTE.to_bytes(2, "big") + bytes(2) + len(octets).to_bytes(2, "big")
        debut = p.DONNEES_MAX - len(tete)
        self._demander(p.ENVOYER_CHOREGRAPHIE, tete + octets[:debut])
        for i in range(debut, len(octets), p.DONNEES_MAX):
            self._demander(p.SUITE_CHOREGRAPHIE, octets[i : i + p.DONNEES_MAX])

    def couleur(
        self, couleur: Couleur, led: int | Iterable[int] = ANNEAU, duree: float = 2.0
    ) -> None:
        """Allume l'anneau, ou certains tiers, puis revient à la normale."""
        leds = led if isinstance(led, int) else list(led)
        pas_ms = 100 if duree <= 25 else 1000
        self.jouer(Choregraphie(pas_ms).couleur(couleur, leds).attendre(duree).eteindre(leds))

    def normal(self) -> None:
        """Rend au mir:ror ses réactions d'origine (03 03)."""
        self._demander(p.RETOUR_A_LA_NORMALE)
