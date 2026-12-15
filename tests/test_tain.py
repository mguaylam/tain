"""Tests sans appareil : un faux mir:ror répond au bout d'une socket."""

import contextlib
import io
import json
import os
import socket
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import tain
from tain import cli
from tain.protocole import Trame


class FauxMiroir:
    """Répond comme l'appareil, et note les trames reçues."""

    REPONSES = {
        0x0101: (0x0102, "fffff483"),
        0x0103: (0x0104, ""),
        0x0307: (0x0308, "046400fc"),
        0x0404: (0x0405, "000f004f0332"),
        0x0406: (0x0407, "000a004b02ee"),
    }

    def __init__(self):
        self.hote, self.appareil = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        self.recues: list[Trame] = []
        self.avant_reponse: list[Trame] = []
        self.refus: dict[int, int] = {}
        self.muet = False
        threading.Thread(target=self._tourner, daemon=True).start()

    def _tourner(self):
        while octets := self.appareil.recv(100):
            assert len(octets) == 65 and octets[0] == 0
            trame = Trame.decoder(octets[1:])
            self.recues.append(trame)
            for spontanee in self.avant_reponse:
                self.signaler(spontanee)
            if self.muet:
                continue
            commande, donnees = self.REPONSES.get(trame.commande, (0xFF01, ""))
            if trame.commande in self.refus:
                commande, donnees = self.refus[trame.commande], ""
            self.signaler(Trame(commande, trame.message, bytes.fromhex(donnees)))

    def signaler(self, trame):
        self.appareil.send(trame.encoder())

    @property
    def commandes(self):
        return [t.commande for t in self.recues]


class AvecFauxMiroir(unittest.TestCase):
    def setUp(self):
        self.faux = FauxMiroir()
        fd = os.dup(self.faux.hote.fileno())
        with mock.patch("tain.appareil.os.open", return_value=fd):
            self.miroir = tain.Miroir("/dev/faux", delai=0.2)
        self.addCleanup(self.faux.appareil.close)
        self.addCleanup(self.faux.hote.close)
        self.addCleanup(self.miroir.fermer)
        patch = mock.patch("tain.appareil.time.sleep")
        self.sleep = patch.start()
        self.addCleanup(patch.stop)


class TestMiroir(AvecFauxMiroir):
    def test_informations(self):
        self.assertEqual(self.miroir.numero_serie(), "384FFFFF")
        self.assertEqual(self.miroir.version_application(), "0.15.79.818")
        self.assertEqual(self.miroir.version_bootloader(), "0.10.75.750")
        self.assertTrue(self.miroir.a_l_endroit())
        self.assertEqual(self.miroir.etat(), tain.Etat(4, 0x64, 0xFC))

    def test_evenements(self):
        self.faux.signaler(Trame(0x0201, 0, bytes.fromhex("d0021a053b4546d1")))
        self.faux.signaler(Trame(0x0202, 0, bytes.fromhex("01020304")))
        self.faux.signaler(Trame(0x0105))
        self.assertEqual(
            list(self.miroir.evenements(0.1)),
            [
                tain.PucePosee("d0021a053b4546d1"),
                tain.PuceRetiree("01020304"),
                tain.Retournement(False),
            ],
        )

    def test_evenement_recu_pendant_une_requete_est_garde(self):
        self.faux.avant_reponse = [Trame(0x0201, 0, b"\x01\x02")]
        self.miroir.numero_serie()
        self.assertEqual(next(self.miroir.evenements(0.1)), tain.PucePosee("0102"))

    def test_firmware_jamais_envoye(self):
        for commande in set(range(0x0400, 0x0500)) - {0x0404, 0x0406}:
            with self.assertRaises(tain.CommandeRefusee):
                self.miroir.requete(commande)
        self.assertEqual(self.faux.recues, [])

    def test_numero_de_message_jamais_nul(self):
        self.miroir._message = 0xFFFF
        self.miroir.etat()
        self.assertEqual(self.faux.recues[0].message, 1)

    def test_couleur_rend_les_reactions(self):
        self.miroir.couleur("rouge")
        self.assertEqual(self.faux.commandes, [0x0301, 0x0304, 0x0303])
        self.assertEqual(self.faux.recues[1].donnees.hex(), "000c00000000")
        self.sleep.assert_called_once_with(2.5)

    def test_longue_choregraphie_decoupee(self):
        octets = bytes(range(200))
        self.miroir.jouer(octets, duree=1)
        envois = self.faux.recues[:-2]
        self.assertEqual([t.commande for t in envois], [0x0301, 0x0302, 0x0302, 0x0302])
        self.assertEqual(envois[0].donnees[:6].hex(), "000c000000c8")
        recu = envois[0].donnees[6:] + b"".join(t.donnees for t in envois[1:])
        self.assertEqual(recu, octets)

    def test_ctrl_c_rend_les_reactions(self):
        self.sleep.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.miroir.couleur("bleu")
        self.assertEqual(self.faux.commandes[-1], 0x0303)

    def test_refus_de_l_appareil(self):
        self.faux.refus = {0x0301: 0xFF32}
        with self.assertRaisesRegex(tain.CommandeRefusee, "plus de place"):
            self.miroir.couleur("bleu")
        self.assertEqual(self.faux.commandes, [0x0301, 0x0303])

    def test_gel(self):
        self.faux.muet = True
        with self.assertRaises(tain.PasDeReponse):
            self.miroir.etat()

    def test_debranche(self):
        self.faux.appareil.shutdown(socket.SHUT_RDWR)
        with self.assertRaises(tain.MiroirDebranche):
            list(self.miroir.evenements(0.1))


class TestChoregraphie(unittest.TestCase):
    def test_octets_verifies_sur_l_appareil(self):
        # Le format joué sur le vrai mir:ror le 14 décembre 2026.
        c = tain.Choregraphie().couleur("rouge").attendre(2).eteindre()
        self.assertEqual(bytes(c).hex(), "00010a" + "000700ff00000000" + "1407000000000000")
        self.assertEqual(c.duree, 2)

    def test_plusieurs_leds_en_meme_temps(self):
        c = tain.Choregraphie().attendre(1).couleur("vert", led=(1, 3))
        self.assertEqual(bytes(c).hex(), "00010a" + "0a070100ff000000" + "00070300ff000000")

    def test_limites(self):
        with self.assertRaises(ValueError):
            tain.Choregraphie().attendre(26)
        with self.assertRaises(ValueError):
            tain.Choregraphie().couleur("vert", led=4)
        with self.assertRaises(ValueError):
            tain.Choregraphie(pas_ms=5)

    def test_couleurs(self):
        for couleur in ("vert", "VERT", "#00ff00", "00FF00", (0, 255, 0)):
            self.assertEqual(tain.lire_couleur(couleur), (0, 255, 0))
        for couleur in ("vret", "00ff", (0, 0, 256)):
            with self.assertRaises(ValueError):
                tain.lire_couleur(couleur)


class TestTrouver(unittest.TestCase):
    def test_trouver(self):
        with tempfile.TemporaryDirectory() as racine:
            for nom, hid in (("hidraw0", "046D:0000C52B"), ("hidraw3", "00001DA8:00001301")):
                (Path(racine) / nom / "device").mkdir(parents=True)
                (Path(racine) / nom / "device" / "uevent").write_text(f"HID_ID=0003:{hid}\n")
            self.assertEqual(tain.trouver(racine), "/dev/hidraw3")

    def test_introuvable(self):
        with tempfile.TemporaryDirectory() as racine, self.assertRaises(tain.MiroirIntrouvable):
            tain.trouver(racine)


class TestCommande(AvecFauxMiroir):
    def lancer(self, *args):
        sortie, erreur = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(cli, "Miroir", return_value=self.miroir),
            contextlib.redirect_stdout(sortie),
            contextlib.redirect_stderr(erreur),
        ):
            code = cli.main(list(args))
        return code, sortie.getvalue(), erreur.getvalue()

    def test_info(self):
        self.miroir.chemin = "/dev/faux"
        code, sortie, _ = self.lancer("info")
        self.assertEqual(code, 0)
        self.assertIn("0.15.79.818", sortie)

    def test_ecoute_json(self):
        self.faux.signaler(Trame(0x0201, 0, b"\xd0\x02"))
        _, sortie, _ = self.lancer("ecoute", "--json", "--duree", "0.1")
        objet = json.loads(sortie)
        self.assertEqual((objet["type"], objet["puce"]), ("puce_posee", "d002"))

    def test_couleur(self):
        self.assertEqual(self.lancer("couleur", "vert", "--led", "1,2", "--duree", "60")[0], 0)
        self.assertEqual(self.faux.commandes, [0x0301, 0x0304, 0x0303])

    def test_brut_refuse_le_firmware(self):
        code, _, erreur = self.lancer("brut", "0409")
        self.assertEqual(code, 1)
        self.assertIn("firmware", erreur)


if __name__ == "__main__":
    unittest.main()
