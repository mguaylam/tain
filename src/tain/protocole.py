"""Les trames du mir:ror. Aucun accès à l'appareil ici. Voir docs/protocole.md."""

from dataclasses import dataclass

from .erreurs import CommandeRefusee

TAILLE = 64
DONNEES_MAX = TAILLE - 5

LIRE_IDENTIFIANT = 0x0101
LIRE_ORIENTATION = 0x0103
A_L_ENDROIT = 0x0104
A_L_ENVERS = 0x0105
PUCE_POSEE = 0x0201
PUCE_RETIREE = 0x0202
ENVOYER_CHOREGRAPHIE = 0x0301
SUITE_CHOREGRAPHIE = 0x0302
RETOUR_A_LA_NORMALE = 0x0303
JOUER_CHOREGRAPHIE = 0x0304
LIRE_ETAT = 0x0307
ETAT = 0x0308
LIRE_VERSION_APPLICATION = 0x0404
LIRE_VERSION_BOOTLOADER = 0x0406
OK = 0xFF01

NOMS = {
    0x0102: "identifiant",
    A_L_ENDROIT: "à l'endroit",
    A_L_ENVERS: "à l'envers",
    0x01FF: "écho",
    PUCE_POSEE: "puce posée",
    PUCE_RETIREE: "puce retirée",
    ETAT: "état des chorégraphies",
    0x0405: "version de l'application",
    0x0407: "version du bootloader",
    OK: "OK",
    0xFF02: "commande inconnue",
    0xFF03: "interface inconnue",
    0xFF32: "plus de place pour la chorégraphie",
    0xFF33: "chorégraphie non définie",
}

# L'interface 04 met à jour le firmware, et la balayer a déjà rendu un mir:ror
# inutilisable. On n'y autorise donc que les deux lectures de version.
FIRMWARE_PERMIS = {LIRE_VERSION_APPLICATION, LIRE_VERSION_BOOTLOADER}


def verifier_permise(commande: int) -> None:
    if commande >> 8 == 0x04 and commande not in FIRMWARE_PERMIS:
        raise CommandeRefusee(f"{commande:04x} touche au firmware : tain ne l'envoie jamais")


@dataclass(frozen=True)
class Trame:
    """`[commande 2][message 2][longueur 1][données]`, complétée par des zéros."""

    commande: int
    message: int = 0
    donnees: bytes = b""

    def encoder(self) -> bytes:
        if len(self.donnees) > DONNEES_MAX:
            raise ValueError(f"{len(self.donnees)} octets de données, {DONNEES_MAX} au maximum")
        tete = self.commande.to_bytes(2, "big") + self.message.to_bytes(2, "big")
        return (tete + bytes([len(self.donnees)]) + self.donnees).ljust(TAILLE, b"\0")

    @classmethod
    def decoder(cls, octets: bytes) -> "Trame | None":
        """Renvoie None pour un report vide ou trop court."""
        if len(octets) < 5 or not any(octets):
            return None
        return cls(
            int.from_bytes(octets[:2], "big"),
            int.from_bytes(octets[2:4], "big"),
            bytes(octets[5 : 5 + octets[4]]),
        )

    def __str__(self) -> str:
        nom = NOMS.get(self.commande, "?")
        return f"{self.commande:04x} {nom} {self.donnees.hex(' ')}".rstrip()
