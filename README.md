<p align="center">
  <img src="images/io.github.mguaylam.Tain.svg" width="128" alt="Logo de tain : un miroir entouré de trois arcs de lumière">
</p>

<h1 align="center">tain</h1>

<p align="center">
  Redonner vie au lecteur RFID <strong>Violet mir:ror</strong> sous Linux,<br>
  sans le logiciel officiel ni les serveurs disparus.
</p>

<p align="center">
  <a href="docs/librairie.md">Librairie</a> ·
  <a href="docs/protocole.md">Protocole</a> ·
  <a href="docs/essais.md">Essais</a> ·
  <a href="docs/pistes.md">Pistes</a> ·
  <a href="docs/analyse-mirware.md">Analyse de mirware</a>
</p>

> Le **tain** est la fine couche de métal derrière une vitre : c'est elle qui en
> fait un miroir.

## Ce qu'il sait faire

| | |
|---|---|
| ✅ | Lire les puces posées et retirées |
| ✅ | Détecter les retournements |
| ✅ | Choisir la couleur de l'anneau, en entier ou par tiers |
| ✅ | Jouer des chorégraphies de lumière au format `.chor` du Nabaztag |
| 🧪 | Remplacer ses réactions d'origine : [à essayer](docs/pistes.md) |
| ❌ | Jouer un son, régler le volume : commande inconnue |
| ❌ | Firmware : jamais publié, à notre connaissance |

C'est une première version, en Python (3.11 ou plus récent) et sans dépendance.

## Installation

**1. Donner accès à l'appareil**, puis rebrancher le mir:ror :

```sh
sudo cp 70-mirror.rules /etc/udev/rules.d/
sudo udevadm control --reload && sudo udevadm trigger
```

**2. Installer la commande**, depuis le dossier du projet :

```sh
uv tool install .
```

## La commande

```sh
tain info                                # numéro de série, versions, orientation
tain ecoute                              # puces et retournements, Ctrl-C pour quitter
tain couleur vert                        # tout l'anneau pendant 2 s
tain couleur ff8000 --led 1,3 --duree 5  # deux tiers en orange pendant 5 s
tain chore danse.chor --duree 10         # une chorégraphie du Nabaztag
tain normal                              # lui rendre ses réactions d'origine
```

Pour réagir aux puces dans un script, `tain ecoute --json` écrit un objet par
ligne :

```json
{"heure": "2026-12-14T17:09:00-05:00", "type": "puce_posee", "puce": "d0021a053b4546d1"}
```

## La librairie

```python
from tain import Choregraphie, Miroir, PucePosee

with Miroir() as miroir:
    miroir.jouer(
        Choregraphie()
        .couleur("rouge", led=1).attendre(0.5)
        .couleur("vert", led=2).attendre(0.5)
        .couleur("bleu", led=3).attendre(1)
        .eteindre()
    )
    for evenement in miroir.evenements():
        if isinstance(evenement, PucePosee):
            print("Bonjour", evenement.puce)
```

Le guide complet est dans [docs/librairie.md](docs/librairie.md).

## L'anneau

<p align="center">
  <img src="images/leds.svg" width="720" alt="Vu du dessus, câble vers l'arrière : la LED 1 est près du câble, la LED 2 à droite, la LED 3 à gauche. La LED 0 commande tout l'anneau.">
</p>

Les couleurs du schéma sont celles de cet essai :

```python
Choregraphie().couleur("rouge", led=1).couleur("vert", led=2).couleur("bleu", led=3)
```

## À savoir

- **Il gèle parfois**, surtout si on lui parle pendant une de ses réactions. Le
  rebrancher règle toujours le problème.
- **tain ne touche jamais au firmware.** De toutes les commandes de
  l'interface `04`, il n'envoie que la lecture des versions : un autre mir:ror a
  été rendu inutilisable en essayant les autres.

## Développement

```sh
PYTHONPATH=src python3 -m unittest discover -s tests
```

Les tests utilisent un faux mir:ror : pas besoin de l'appareil.

<sub>Projet indépendant, sans lien avec Violet ni ses successeurs. « mir:ror » et
« Nabaztag » appartiennent à leurs propriétaires.</sub>
