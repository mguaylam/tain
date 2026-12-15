"""La commande tain."""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from .appareil import Miroir
from .choregraphie import COULEURS, lire_couleur
from .erreurs import ErreurMiroir
from .evenements import PucePosee, PuceRetiree, Retournement

TYPES = {PucePosee: "puce_posee", PuceRetiree: "puce_retiree", Retournement: "retournement"}


def _leds(texte: str) -> list[int]:
    try:
        leds = [int(x) for x in texte.split(",")]
    except ValueError:
        leds = []
    if not leds or not all(0 <= x <= 3 for x in leds):
        raise argparse.ArgumentTypeError("0 pour l'anneau, ou des tiers : 1, 2, 3 ou 1,3")
    return leds


def _couleur(texte: str) -> tuple[int, int, int]:
    try:
        return lire_couleur(texte)
    except ValueError as e:
        raise argparse.ArgumentTypeError(str(e)) from None


def _duree(texte: str) -> float:
    try:
        duree = float(texte)
    except ValueError:
        duree = 0
    if not 0 < duree <= 255:
        raise argparse.ArgumentTypeError("une durée en secondes, entre 0 et 255")
    return duree


def _commande(texte: str) -> int:
    if len(texte) != 4:
        raise argparse.ArgumentTypeError("quatre chiffres hexadécimaux, par exemple 0307")
    return int(texte, 16)


def ecoute(miroir: Miroir, args: argparse.Namespace) -> None:
    for evenement in miroir.evenements(args.duree):
        heure = datetime.now().astimezone()
        if args.json:
            objet = {"heure": heure.isoformat(timespec="seconds"), "type": TYPES[type(evenement)]}
            print(json.dumps(objet | vars(evenement), ensure_ascii=False), flush=True)
        else:
            print(f"{heure:%H:%M:%S}  {evenement}", flush=True)


def info(miroir: Miroir, args: argparse.Namespace) -> None:
    print("appareil     ", miroir.chemin)
    print("série        ", miroir.numero_serie())
    print("application  ", miroir.version_application())
    print("bootloader   ", miroir.version_bootloader())
    print("orientation  ", "à l'endroit" if miroir.a_l_endroit() else "à l'envers")
    etat = miroir.etat()
    print("mode         ", "normal" if etat.normal else f"{etat.mode} (essaie « tain normal »)")


def couleur(miroir: Miroir, args: argparse.Namespace) -> None:
    miroir.couleur(args.couleur, args.led, args.duree)


def chore(miroir: Miroir, args: argparse.Namespace) -> None:
    miroir.jouer(args.fichier.read_bytes(), duree=args.duree)


def normal(miroir: Miroir, args: argparse.Namespace) -> None:
    miroir.normal()


def brut(miroir: Miroir, args: argparse.Namespace) -> None:
    print(miroir.requete(args.commande, args.donnees))


def analyseur() -> argparse.ArgumentParser:
    a = argparse.ArgumentParser(prog="tain", description="Piloter un Violet mir:ror sous Linux.")
    a.add_argument("--appareil", metavar="CHEMIN", help="nœud hidraw (détecté par défaut)")
    sous = a.add_subparsers(required=True, metavar="ACTION")

    s = sous.add_parser("ecoute", help="afficher les puces et les retournements")
    s.add_argument("--json", action="store_true", help="un objet JSON par ligne, pour les scripts")
    s.add_argument("--duree", type=_duree, metavar="S", help="s'arrêter après S secondes")
    s.set_defaults(action=ecoute)

    s = sous.add_parser("info", help="numéro de série, versions, orientation, mode")
    s.set_defaults(action=info)

    s = sous.add_parser("couleur", help="allumer l'anneau, puis revenir à la normale")
    s.add_argument("couleur", type=_couleur, help=f"RRVVBB, ou {', '.join(COULEURS)}")
    s.add_argument("--led", type=_leds, default=[0], help="0 : anneau ; 1, 2, 3 : ses tiers")
    s.add_argument("--duree", type=_duree, default=2.0, metavar="S", help="2 s par défaut")
    s.set_defaults(action=couleur)

    s = sous.add_parser("chore", help="jouer un fichier .chor du Nabaztag")
    s.add_argument("fichier", type=Path)
    s.add_argument("--duree", type=_duree, default=5.0, metavar="S", help="5 s par défaut")
    s.set_defaults(action=chore)

    s = sous.add_parser("normal", help="lui rendre ses réactions d'origine")
    s.set_defaults(action=normal)

    s = sous.add_parser("brut", help="envoyer une commande brute et afficher la réponse")
    s.add_argument("commande", type=_commande, help="par exemple 0307")
    s.add_argument("donnees", type=bytes.fromhex, nargs="?", default=b"", help="en hexadécimal")
    s.set_defaults(action=brut)
    return a


def main(argv: list[str] | None = None) -> int:
    args = analyseur().parse_args(argv)
    try:
        with Miroir(args.appareil) as miroir:
            args.action(miroir, args)
    except KeyboardInterrupt:
        return 130
    except (ErreurMiroir, OSError, ValueError) as e:
        print(f"tain : {e}", file=sys.stderr)
        return 1
    return 0
