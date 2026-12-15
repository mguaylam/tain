# mir:ror

Faire revivre un lecteur RFID Violet mir:ror (2008) sous Linux.

## État

| Fonction | État |
|---|---|
| Lire les puces et les retournements | ✅ |
| Choisir la couleur de l'anneau, en entier ou par tiers | ✅ |
| Jouer une chorégraphie `.chor` du Nabaztag (tempo et LED) | ✅ |
| Remplacer ses réactions d'origine | à essayer |
| Faire jouer un son, régler le volume | ❌ commande inconnue |
| Firmware et mise à jour | ❌ introuvable |

## Contenu

Ce dépôt sert à faire revivre un lecteur RFID Violet mir:ror sous Linux, sans
le logiciel officiel ni les serveurs de Violet, disparus depuis longtemps.

- `mirror.py` : un outil en Python, sans dépendance, pour écouter les puces,
  interroger l'appareil et lui faire jouer des chorégraphies de lumières.
- `docs/protocole.md` : tout ce que l'on sait du protocole USB.
- `docs/essais.md` : le journal des essais, y compris les échecs.
- `docs/pistes.md` : ce qu'il reste à explorer, et les règles de prudence.
- `docs/analyse-mirware.md` : où trouver le logiciel officiel et comment l'analyser.
- `outils/` : deux scripts pour lire le désassemblage de mirware.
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

## Pourquoi Python

Le protocole se résume à des trames de 64 octets, et on explore encore : un
script sans dépendance ni compilation se modifie entre deux essais. Rust
deviendra intéressant pour un service permanent, une fois le protocole stable.
