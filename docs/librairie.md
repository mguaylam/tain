# La librairie tain

```python
from tain import Miroir

with Miroir() as miroir:
    miroir.couleur("mauve")
```

`Miroir()` trouve l'appareil tout seul. Pour en choisir un :
`Miroir("/dev/hidraw13")`.

## Lire

| Méthode | Renvoie |
|---|---|
| `evenements(duree=None)` | les événements à mesure, sans fin par défaut |
| `a_l_endroit()` | `True` ou `False` |
| `numero_serie()` | par exemple `"384FFFFF"` |
| `version_application()`, `version_bootloader()` | par exemple `"0.15.79.818"` |
| `etat()` | `Etat(mode, valeur, memoire)`. `etat().normal` dit si ses réactions sont actives. |

Il y a trois événements :

```python
from tain import PucePosee, PuceRetiree, Retournement

for evenement in miroir.evenements():
    match evenement:
        case PucePosee(puce):
            print("posée", puce)
        case PuceRetiree(puce):
            print("retirée", puce)
        case Retournement(a_l_endroit):
            print("à l'endroit" if a_l_endroit else "à l'envers")
```

Un événement qui arrive pendant une autre commande n'est pas perdu : il sort au
prochain appel à `evenements()`.

> ⚠️ Ne pas appeler `etat()` en boucle : ça perturbe la lecture des puces.

## Allumer

```python
miroir.couleur("vert")                         # l'anneau, 2 s
miroir.couleur("#ff8000", led=1, duree=5)      # un tiers, 5 s
miroir.couleur((0, 0, 255), led=(2, 3))        # deux tiers
```

Une couleur est un nom (`tain.COULEURS`), un code hexadécimal ou un triplet.
Les LED sont décrites dans [le README](../README.md#lanneau).

## Composer une chorégraphie

```python
from tain import Choregraphie

danse = Choregraphie(pas_ms=50)
for _ in range(3):
    danse.couleur("rouge").attendre(0.2).couleur("bleu").attendre(0.2)
danse.eteindre()

miroir.jouer(danse)
```

- `pas_ms` est la précision des attentes. Une attente compte 255 pas au maximum.
- Les couleurs s'ajoutent sans attendre : `attendre()` fait avancer le temps.
- Un fichier `.chor` se joue avec ses octets et une durée :
  `miroir.jouer(open("danse.chor", "rb").read(), duree=10)`.

### Ce qui se passe quand on joue

```mermaid
sequenceDiagram
    participant O as tain
    participant M as mir:ror
    O->>M: 03 01, début de la chorégraphie
    M-->>O: ff 01, OK
    O->>M: 03 02, suite (si elle est longue)
    M-->>O: ff 01, OK
    O->>M: 03 04, jouer l'emplacement 12
    M-->>O: ff 01, OK
    Note over M: ses réactions sont suspendues
    O->>M: 03 03, retour à la normale
    M-->>O: ff 01, OK
    Note over M: l'anneau s'allume en blanc
```

Le retour à la normale est automatique, même après une erreur ou un Ctrl-C.
Avec `jouer(..., garder=True)`, la fonction rend la main tout de suite : c'est à
toi d'appeler `normal()`.

## Erreurs

Toutes héritent de `ErreurMiroir`.

| Erreur | Cause |
|---|---|
| `MiroirIntrouvable` | pas branché, ou règle udev absente |
| `MiroirDebranche` | disparu pendant l'échange |
| `PasDeReponse` | pas de réponse en 2 s : peut-être gelé, le rebrancher |
| `CommandeRefusee` | refusée par l'appareil, ou par tain parce qu'elle touche au firmware |

## Commandes brutes

`requete(commande, donnees)` envoie n'importe quelle commande du
[protocole](protocole.md) et renvoie la `Trame` reçue :

```python
print(miroir.requete(0x01FF, b"bonjour"))   # écho
```

En ligne de commande : `tain brut 0307`.
