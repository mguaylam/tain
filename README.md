# mir:ror

Ce dépôt sert à faire revivre un lecteur RFID Violet mir:ror sous Linux, sans
le logiciel officiel ni les serveurs de Violet, disparus depuis longtemps.

- `mirror.py` : un outil en Python, sans dépendance, pour écouter les puces,
  interroger l'appareil et lui faire jouer des chorégraphies de lumières.
- `docs/protocole.md` : tout ce que l'on sait du protocole USB.
- `70-mirror.rules` : la règle udev qui donne l'accès à l'appareil sans root.

## Installation

```sh
sudo cp 70-mirror.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger
```

Rebranche ensuite le mir:ror.

## Utilisation

```sh
./mirror.py ecoute                 # puces posées/retirées, retournements (Ctrl-C pour quitter)
./mirror.py info                   # identifiant, versions, orientation, état
./mirror.py couleur ff0000         # tout l'anneau en rouge pendant 2 s, puis retour à la normale
./mirror.py couleur 00ff00 --led 1 --duree 3   # le tiers près du câble en vert
./mirror.py normal                 # remettre ses réactions d'origine
./mirror.py brut 0307              # envoyer une commande brute
```

`mirror.py` refuse d'envoyer les commandes de mise à jour du firmware.
