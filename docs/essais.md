# Journal des essais

Essais du 14 décembre 2026, sur un mir:ror en version 0.15.79.818, branché à un
ordinateur sous Fedora. Les conclusions sont dans [protocole.md](protocole.md) ;
ce journal garde ce qui a été fait et observé, y compris les échecs.

## Réactions et lecture

| Essai | Observation |
|---|---|
| Retourner l'appareil | `01 05` face contre la table, `01 04` à l'endroit |
| Poser et retirer des puces | `02 01` et `02 02` avec l'identifiant. Ztamps (8 octets) et cartes à 4 octets lues. |
| Le laisser au repos | halo mauve en temps normal |
| Interroger l'état chaque seconde | des retraits de puce signalés en retard, ou jamais |

## Chorégraphies

| Essai | Observation |
|---|---|
| `03 04` sur les emplacements 0 à 20, à la suite | l'appareil semblait débordé ; boucle arrêtée avant la fin |
| `03 04` sur l'emplacement 0 | rien de visible, ne réagit plus aux puces jusqu'au rebranchement |
| `03 04` sur l'emplacement 1 | une chorégraphie vue, puis plus de lecture de puces ; il se retourne mais ne se rallume pas |
| Rouge, vert, bleu sur l'emplacement 12 | couleurs vues, puis plus de réactions |
| Même essai sans l'octet de fin, puis sans l'en-tête | couleurs vues, l'appareil reste bloqué quand même |
| `03 03` après la chorégraphie | retour à la normale, mode `04` |

## LED

Rouge, vert, bleu puis blanc, 2 s chacun, une LED à la fois.

| LED | Observation |
|---|---|
| 0 | tout l'anneau |
| 1 | le tiers près du câble |
| 2 | le deuxième tiers |
| 3 | le troisième tiers |
| 4 | rien |

Le blanc de la fin, sur tout l'anneau, vient du retour à la normale.

## Son et volume

| Essai | Observation |
|---|---|
| Code `10` (note MIDI aléatoire du Nabaztag) | aucun son |
| Codes `02` à `06`, `0b` à `0d`, `0f`, `11` à `20` | aucun son ; `06` fait tomber la mémoire libre à 0 |
| `03 05` avec `00 96` | commande inconnue |
| `03 06` avec `00 96`, puis `32` | acceptée, aucune différence de volume |
| Couleurs à pleine intensité | bruit au début, réduit à un léger bip à 25 % |

## Alimentation

Branché directement sur l'ordinateur au lieu de trois niveaux de
concentrateurs : il a encore gelé, puis s'est réveillé tout seul. Non concluant.

## La librairie tain (15 décembre 2026)

| Essai | Observation |
|---|---|
| `tain info` | série, versions et orientation justes, mode normal |
| Rouge sur la LED 1, vert sur la 2, bleu sur la 3, en même temps | les trois couleurs, chacune sur son tiers. Câble vers l'arrière : rouge au câble, vert à droite. |
| Retour à la normale, deux fois | mode `04` |
