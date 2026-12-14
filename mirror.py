#!/usr/bin/env python3
"""Outil pour le lecteur RFID Violet mir:ror (USB 1da8:1301), sans dépendance.

Voir docs/protocole.md pour le détail du protocole.

    mirror.py ecoute [--duree S]          afficher puces et retournements
    mirror.py info                        identifiant, versions, orientation, état
    mirror.py etat [--duree S]            sonder l'état des chorégraphies chaque seconde
    mirror.py brut CMD [DATA] [--duree S] envoyer une commande brute (hex), afficher les réponses
    mirror.py couleur RRGGBB [--led 0-4] [--duree S] [--pas MS] [--sans-retour]
                                          jouer une couleur sur des LED puis revenir à la normale
    mirror.py chore FICHIER [--sans-retour]
                                          envoyer et jouer une chorégraphie (emplacement 12)
    mirror.py normal                      remettre les chorégraphies d'origine (03 03)
"""
import argparse
import os
import select
import sys
import time

VID, PID = "00001DA8", "00001301"
SLOT_HOTE = 12  # emplacement utilisé par mirware pour les chorégraphies envoyées par l'ordinateur

NOMS = {
    0x0102: "identifiant", 0x0104: "à l'endroit", 0x0105: "retourné",
    0x0201: "puce posée", 0x0202: "puce retirée",
    0x0308: "état chorégraphie", 0x0405: "version application", 0x0407: "version bootloader",
    0xFF01: "OK", 0xFF02: "commande inconnue",
    0xFF32: "plus de place pour la chorégraphie", 0xFF33: "chorégraphie non définie",
}
# Commandes de mise à jour du firmware : effacer l'application, envoyer, etc. Jamais envoyées.
INTERDITES = {0x0401, 0x0408, 0x0409, 0x040A, 0x040B}


def trouver():
    for n in sorted(os.listdir("/sys/class/hidraw")):
        try:
            with open(f"/sys/class/hidraw/{n}/device/uevent") as f:
                if f"HID_ID=0003:{VID}:{PID}" in f.read():
                    return f"/dev/{n}"
        except OSError:
            pass
    sys.exit("mir:ror introuvable (branché ? règle udev installée ?)")


class Mirror:
    def __init__(self, dev=None):
        self.dev = dev or trouver()
        self.fd = os.open(self.dev, os.O_RDWR)
        self.mid = int(time.time()) & 0x7FFF

    def envoyer(self, cmd, data=b""):
        if cmd in INTERDITES:
            raise ValueError(f"commande {cmd:04x} refusée : mise à jour du firmware")
        self.mid = (self.mid + 1) & 0xFFFF
        pkt = bytes([0, cmd >> 8, cmd & 0xFF, self.mid >> 8, self.mid & 0xFF, len(data)]) + data
        os.write(self.fd, pkt + bytes(65 - len(pkt)))
        return self.mid

    def lire(self, timeout):
        """Renvoie (commande, id, données) ou None à l'expiration."""
        fin = time.time() + timeout
        while (reste := fin - time.time()) > 0:
            if not select.select([self.fd], [], [], reste)[0]:
                return None
            rep = os.read(self.fd, 64)
            if any(rep):
                n = rep[4]
                return rep[0] << 8 | rep[1], rep[2] << 8 | rep[3], rep[5:5 + n]
        return None

    def requete(self, cmd, data=b"", timeout=2.0, afficher=None):
        """Envoie et attend la réponse portant le même identifiant de message."""
        mid = self.envoyer(cmd, data)
        fin = time.time() + timeout
        while (reste := fin - time.time()) > 0:
            r = self.lire(reste)
            if r is None:
                break
            if r[1] == mid:
                return r
            if afficher:
                afficher(r)
        return None

    def envoyer_chore(self, donnees, slot=SLOT_HOTE):
        tete = slot.to_bytes(2, "big") + bytes(2) + len(donnees).to_bytes(2, "big")
        r = self.requete(0x0301, tete + donnees[:53])
        reste = donnees[53:]
        while r and r[0] == 0xFF01 and reste:
            r = self.requete(0x0302, reste[:59])
            reste = reste[59:]
        if not r or r[0] != 0xFF01:
            raise RuntimeError(f"envoi refusé : {decrire(r) if r else 'pas de réponse'}")

    def jouer(self, slot=SLOT_HOTE):
        return self.requete(0x0304, slot.to_bytes(2, "big") + bytes(4))

    def normal(self):
        return self.requete(0x0303)


def decrire(r):
    cmd, mid, data = r
    return f"{cmd:04x} {NOMS.get(cmd, '?'):<20} [{len(data)}] {data.hex(' ')}"


def version(d):
    """Décodage incertain (repris de mirlite) : on affiche aussi les octets bruts."""
    if len(d) < 6:
        return d.hex(" ")
    return f"{d.hex(' ')}  (≈ {d[0] << 8 | d[1]}.{d[2] << 8 | d[3]}.{d[4] << 8 | d[5]})"


def chore_couleur(rgb, leds, duree_s, pas_ms):
    """Chorégraphie au format Nabaztag : tempo, LED allumées, attente, LED éteintes."""
    tempo = max(1, min(255, pas_ms // 10))
    attente = max(1, min(255, round(duree_s * 1000 / (tempo * 10))))
    corps = bytearray([0x00, 0x01, tempo])
    for delta, couleur in ((0, rgb), (attente, (0, 0, 0))):
        for i, led in enumerate(leds):
            corps += bytes([delta if i == 0 else 0, 0x07, led, *couleur, 0, 0])
    return bytes(corps)


def plage(txt):
    leds = []
    for part in txt.split(","):
        a, _, b = part.partition("-")
        leds += range(int(a), int(b or a) + 1)
    return leds


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dev", help="nœud hidraw (détecté automatiquement)")
    sp = p.add_subparsers(dest="action", required=True)
    s = sp.add_parser("ecoute"); s.add_argument("--duree", type=float, default=0)
    sp.add_parser("info")
    s = sp.add_parser("etat"); s.add_argument("--duree", type=float, default=10)
    s = sp.add_parser("brut"); s.add_argument("cmd"); s.add_argument("data", nargs="?", default="")
    s.add_argument("--duree", type=float, default=2)
    s = sp.add_parser("couleur"); s.add_argument("rgb"); s.add_argument("--led", default="0-4")
    s.add_argument("--duree", type=float, default=2); s.add_argument("--pas", type=int, default=100)
    s.add_argument("--sans-retour", action="store_true")
    s = sp.add_parser("chore"); s.add_argument("fichier"); s.add_argument("--sans-retour", action="store_true")
    sp.add_parser("normal")
    a = p.parse_args()

    m = Mirror(a.dev)
    print(f"# {m.dev}", file=sys.stderr)

    if a.action == "ecoute":
        fin = time.time() + a.duree if a.duree else None
        while fin is None or time.time() < fin:
            r = m.lire(1 if fin is None else max(0.01, fin - time.time()))
            if r:
                print(time.strftime("%H:%M:%S"), decrire(r), flush=True)

    elif a.action == "info":
        for cmd, nom in ((0x0101, "identifiant"), (0x0404, "application"),
                         (0x0406, "bootloader"), (0x0103, "orientation"), (0x0307, "état")):
            r = m.requete(cmd)
            if not r:
                print(f"{nom:12} pas de réponse")
            elif cmd in (0x0404, 0x0406):
                print(f"{nom:12} {version(r[2])}")
            else:
                print(f"{nom:12} {decrire(r)}")

    elif a.action == "etat":
        t0, dernier = time.time(), None
        while time.time() - t0 < a.duree:
            mid = m.envoyer(0x0307)
            fin = time.time() + 1
            while (reste := fin - time.time()) > 0:
                r = m.lire(reste)
                if r is None:
                    break
                t = f"{time.time() - t0:5.1f}s"
                if r[0] == 0x0308 and r[1] == mid:
                    if r[2] != dernier:
                        print(t, "état", r[2].hex(" "), flush=True)
                        dernier = r[2]
                elif r[0] != 0x0308:
                    print(t, decrire(r), flush=True)

    elif a.action == "brut":
        cmd = int(a.cmd, 16)
        mid = m.envoyer(cmd, bytes.fromhex(a.data))
        fin = time.time() + a.duree
        while (reste := fin - time.time()) > 0 and (r := m.lire(reste)):
            print(("  réponse " if r[1] == mid else "  ") + decrire(r), flush=True)

    elif a.action in ("couleur", "chore"):
        if a.action == "couleur":
            rgb = bytes.fromhex(a.rgb)
            donnees = chore_couleur(tuple(rgb), plage(a.led), a.duree, a.pas)
            attente = a.duree + 0.5
        else:
            donnees = open(a.fichier, "rb").read()
            attente = 5
        print(f"chorégraphie {len(donnees)} octets : {donnees.hex(' ')}")
        m.envoyer_chore(donnees)
        r = m.jouer()
        print("jouer :", decrire(r) if r else "pas de réponse")
        if not a.sans_retour:
            time.sleep(attente)
            r = m.normal()
            print("retour à la normale :", decrire(r) if r else "pas de réponse")

    elif a.action == "normal":
        r = m.normal()
        print(decrire(r) if r else "pas de réponse")


if __name__ == "__main__":
    main()
