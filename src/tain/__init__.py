"""tain : piloter le lecteur RFID Violet mir:ror sous Linux.

from tain import Miroir

with Miroir() as miroir:
    miroir.couleur("vert")
    for evenement in miroir.evenements():
        print(evenement)
"""

from .appareil import EMPLACEMENT_HOTE, Etat, Miroir, trouver
from .choregraphie import COULEURS, Choregraphie, lire_couleur
from .erreurs import CommandeRefusee, ErreurMiroir, MiroirDebranche, MiroirIntrouvable, PasDeReponse
from .evenements import PucePosee, PuceRetiree, Retournement
from .protocole import Trame

__all__ = [
    "COULEURS",
    "EMPLACEMENT_HOTE",
    "Choregraphie",
    "CommandeRefusee",
    "ErreurMiroir",
    "Etat",
    "Miroir",
    "MiroirDebranche",
    "MiroirIntrouvable",
    "PasDeReponse",
    "PucePosee",
    "PuceRetiree",
    "Retournement",
    "Trame",
    "lire_couleur",
    "trouver",
]
