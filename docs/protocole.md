# Protocole USB du Violet mir:ror

Ce document rassemble ce qui est connu du protocole du mir:ror (USB `1da8:1301`).
Les sources sont :

- le désassemblage de `libMirrorCoreLib.so`, la bibliothèque du logiciel officiel
  « mirware » pour Linux (version 2008, récupérée sur la Wayback Machine) ;
- le code de [mirlite](https://github.com/suan/mirlite) et de
  [ruby-mirror](https://github.com/leh/ruby-mirror) ;
- nos essais du 14 décembre 2026 sur un mir:ror, numéro de série `384FFFFF`.

Chaque point porte une étiquette : **vérifié** (testé sur l'appareil),
**code** (lu dans mirware sans être testé) ou **hypothèse**.

## Matériel

- USB full-speed, classe HID générique. Le descripteur ne déclare aucun usage
  standard : page `0xFF00` (vendeur), 64 octets en entrée et 64 octets en sortie,
  sur des endpoints interrupt (16 ms).
- Sous Linux, le noyau le prend avec `hid-generic` et crée un nœud
  `/dev/hidrawN`. La règle udev de ce dépôt (`70-mirror.rules`) en donne
  l'accès à l'utilisateur connecté.
- Puces internes, d'après un fil du forum Arduino de 2011 basé sur une photo
  floue (**hypothèse**) : NXP LPC2141 (ARM7) et NXP MFRC523 (lecteur
  13,56 MHz, ISO 14443 A et B).
- **Vérifié** : il lit les Ztamps (identifiant de 8 octets, `d002…`) et
  différentes cartes sans contact à identifiant de 4 octets. Il peut lire
  plusieurs puces à la fois.

## Format des trames

Les trames font 64 octets. Le périphérique n'utilise pas d'identifiant de
report : en écriture sur hidraw, on préfixe donc la trame d'un octet `0x00`.

| Octet | Contenu |
|---|---|
| 0 | type : `01` appareil, `02` puce, `03` chorégraphie, `04` firmware, `ff` statut |
| 1 | commande |
| 2–3 | identifiant de message. mirware l'écrit en gros-boutiste, et l'appareil le renvoie tel quel dans sa réponse. |
| 4 | longueur des données |
| 5… | données |

## Événements spontanés (vérifié)

| Trame | Sens |
|---|---|
| `01 04` | posé à l'endroit |
| `01 05` | retourné face contre la table |
| `02 01` + identifiant | puce posée |
| `02 02` + identifiant | puce retirée |

mirlite et notre premier script inversaient le sens de `01 04` et `01 05`. Le
sens donné ici a été vérifié.

## Réponses de statut (vérifié et code)

| Trame | Sens |
|---|---|
| `ff 01` | **OK**, accusé de réception. mirlite l'appelait à tort « paramètres invalides ». |
| `ff 02` | commande inconnue (mirlite, nomzit) |
| `ff 03` | interface inconnue, ou erreur de firmware : nomzit l'obtient pour `04 00` à `04 03` |
| `ff 32` | plus de place pour la chorégraphie (code) |
| `ff 33` | chorégraphie non définie (vérifié et code) |
| `ff c8` | traité par mirware dans le chemin des accusés de réception, sens inconnu |

## Commandes

| Commande | Données | Réponse | Sens | Statut |
|---|---|---|---|---|
| `01 01` | – | `01 02` + 4 octets | Identifiant. Notre appareil renvoie `ff ff f4 83`, soit le numéro de série USB `384FFFFF` avec les quartets inversés. | vérifié |
| `01 03` | – | `01 04` ou `01 05` | orientation | vérifié |
| `01 ff` | quelconques | `01 ff` + les mêmes données | écho (nomzit) | source |
| `03 01` | emplacement(2) `00 00` taille(2) + ≤ 53 octets | `ff 01` | début d'envoi d'une chorégraphie | vérifié |
| `03 02` | ≤ 59 octets | `ff 01` | suite des données de la chorégraphie | vérifié |
| `03 03` | – | `ff 01` | remet les chorégraphies d'origine et **rend le mode normal** | vérifié |
| `03 04` | emplacement(2) `00 00` `00 00` | `ff 01` ou `ff 33` | jouer un emplacement | vérifié |
| `03 05` | `00 96` | `ff 02` | commande inconnue pour ce firmware | vérifié |
| `03 06` | `00 96` ou `32` | `ff 01` | acceptée, effet inconnu. Ce n'est pas le volume : aucun changement audible ni dans `03 08`. | vérifié |
| `03 07` | – | `03 08` + 4 octets | état des chorégraphies (voir plus bas) | vérifié |
| `04 01` | – | | « UsbUpdate » dans ref-lect et libmirror. Chez nomzit, l'appareil bloqué répondait `04 01` à tout. | source, ⛔ |
| `04 04` | – | `04 05` + 6 octets | version de l'application. Notre appareil renvoie `00 0f 00 4f 03 32`. | vérifié |
| `04 06` | – | `04 07` + 6 octets | version du bootloader. Notre appareil renvoie `00 0a 00 4b 02 ee`. | vérifié |
| `04 08` | – | | **effacer l'application** (mise à jour du firmware) | code, ⛔ |
| `04 09` | 2 octets | | début d'envoi du firmware | code, ⛔ |
| `04 0a` | ≤ 59 octets | | données du firmware | code, ⛔ |
| `04 0b` | – | | fin de l'envoi du firmware | code, ⛔ |

Les commandes `04 01` et `04 08` à `04 0b` peuvent laisser l'appareil sans programme. Le
firmware n'a jamais été publié : mirware le téléchargeait depuis les serveurs
de Violet, qui n'existent plus. tain refuse de les envoyer.

Les versions tiennent sur trois entiers de 16 bits, en gros-boutiste, que
l'outil d'usine affiche avec un `0.` devant : sa capture montre `000E004E0331`
comme version 0.14.78.817. `00 0f 00 4f 03 32` se lit donc 0.15.79.818.
Notre appareil a l'application 0.15.79.818 et le bootloader 0.10.75.750.

## L'outil de test d'usine

Une capture de « Mirror Factory Test Tool 0.12 », l'outil de test de Violet,
a survécu sur Blogger
(`2.bp.blogspot.com/_NcFT1bJ_drE/SPRnEuvht3I/AAAAAAAABek/GIx05u3bGz8/s1600/MirrorFactoryTestTool.jpg`).
Elle montre ses fonctions de chorégraphie :

- **Download Choreo** (`id`, `bank`) : c'est `03 01`. Les deux premiers mots
  sont donc l'**identifiant** et la **banque** (mirware utilisait id 12,
  banque 0).
- **Play Choreo** (`id`, `bank`) : c'est `03 04`.
- **Reset all Choreos** : c'est `03 03`.
- **Set Volume** (`vol`, 150 dans l'exemple) : nous n'avons pas trouvé la
  commande. `03 05` est inconnue, et `03 06` ne change pas le volume. Dans
  mirware, `ChoreographyHandlerC::NotifySuccess` prévoit encore le résultat
  d'un réglage de volume (opération 4, `setVolumeResult`), mais aucune
  fonction n'envoie la commande : seules `03 01` à `03 04` et `03 07` partent
  (code).
- **Get Choreo Info** (`vol`, `heap`) : c'est `03 07`.
- « Magic Playback » et « Start Test » : sens et commandes inconnus.

Son journal de paquets note les trames sous la forme `type.cmd.msgid.len`, par
exemple `getmirrorid [1.1.1.0]` ou `applversion [4.5.2.6] 000E004E0331`.

## État des chorégraphies (`03 08`)

Quatre octets de données : `MM xx HH HH`.

- `MM` est le **mode**. Il vaut `04` en fonctionnement normal, et `02` ou `03`
  après qu'on a joué une chorégraphie depuis l'ordinateur (vérifié).
- `xx` vaut `64` en mode normal. Après une chorégraphie, il prend une autre
  valeur qui reste fixe (`63`, `bd`, `c1`…). Sens inconnu.
- `HH HH` est probablement la mémoire libre du lecteur de chorégraphies. Elle
  vaut `00 fc` au repos et baisse pendant les réactions de l'appareil (`e8`,
  `ac`, `64`, `04`…), puis remonte (**hypothèse**).

⚠️ **Interroger l'état en continu perturbe la lecture des puces** (vérifié) :
pendant qu'on lui envoie `03 07` chaque seconde, il signale certains retraits
en retard ou plus du tout. Ne sonder que pour un diagnostic court.

## Emplacements de chorégraphie

- Au démarrage, les emplacements 0 à 6 et 9 existent. Les emplacements 7, 8 et
  10 à 15 répondent « non définie » (vérifié). Les emplacements 16 et plus
  n'ont pas été testés.
- Ses réactions habituelles (puce posée, retournement…) sont elles-mêmes des
  chorégraphies (hypothèse, d'après la mémoire qui baisse pendant chaque
  réaction).
- **L'emplacement 12** est celui que mirware utilisait pour les chorégraphies
  envoyées par l'ordinateur (code). Il ne jouait jamais les autres
  emplacements directement.
- Jouer un emplacement d'origine avec `03 04` (0 : rien de visible, 1 : une
  chorégraphie) bloque ses réactions jusqu'au rebranchement. `03 03` ne l'en a pas sorti
  lors de notre essai (vérifié).

## Envoyer et jouer une chorégraphie (vérifié)

C'est la séquence de mirware :

1. `03 01` : emplacement `00 0c`, `00 00`, taille totale sur 2 octets, puis les
   53 premiers octets. Attendre `ff 01`.
2. `03 02` : la suite, par paquets de 59 octets, en attendant `ff 01` après
   chacun.
3. `03 04 00 0c 00 00 00 00` : jouer. L'appareil répond `ff 01` et joue la
   chorégraphie.
4. Ensuite, l'appareil reste en mode `02` ou `03` : ses réactions habituelles
   sont suspendues, et rejouer l'emplacement 12 ne fait plus rien. **`03 03` le
   ramène au mode `04`**, avec ses réactions d'origine.

Le rebranchement remet aussi tout à la normale.

Toutes nos commandes ont utilisé la **banque 0**. Les autres banques n'ont
jamais été essayées.

## Format d'une chorégraphie (partiellement vérifié)

Le mir:ror accepte le format de chorégraphie du Nabaztag, tel que l'écrit
[OpenJabNab](https://github.com/OpenJabNab/OpenJabNab/blob/master/server/lib/choregraphy.cpp).
Une chorégraphie est une suite d'instructions de la forme
`[délai] [code] [arguments]`. Le délai se compte en pas de tempo depuis
l'instruction précédente.

| Code | Arguments | Sens | Statut |
|---|---|---|---|
| `01` | t | tempo : un pas dure t × 10 ms | vérifié (accepté) |
| `07` | led r g b `00 00` | couleur d'une LED | vérifié |
| `08` | … | moteur des oreilles sur le Nabaztag, sans objet ici | – |
| `10` | – | note MIDI aléatoire sur le Nabaztag. Sur le mir:ror : aucun son. | vérifié |
| `06` | ? | réservé sur le Nabaztag. Sur le mir:ror : la mémoire libre tombe à 0 et y reste jusqu'au rebranchement. Aucun son entendu. | vérifié |

Le firmware du Nabaztag (publié par Mindscape, voir
[ServerlessNabaztag](https://github.com/andreax79/ServerlessNabaztag/blob/master/firmware/chor/choreographic.mtl))
définit aussi `09` (toutes les LED), `0a` (éteindre une LED), `0e` (palette),
`11` à `14` (oreilles, saut conditionnel, attente de fin du son). Sur le
Nabaztag, un code inconnu termine la chorégraphie.

Un balayage des codes `02` à `06`, `0b` à `0d`, `0f` et `11` à `20` (chacun
suivi de 6 octets nuls) n'a révélé aucun son. Seul `06` a eu un effet mesurable,
et les mesures après lui sont faussées par la mémoire restée à 0.

- L'en-tête Nabaztag de 4 octets (longueur, gros-boutiste) et les 4 octets
  nuls de fin sont acceptés, mais **pas nécessaires** : la chorégraphie joue
  aussi sans.
- Un bruit sort du haut-parleur au début de chaque chorégraphie de couleurs.
  Il dure plus longtemps sans l'en-tête. À intensité réduite (25 %), ce n'est
  plus qu'un léger bip. Piste : un parasite électrique des LED dans l'ampli.

### LED (vérifié)

L'anneau est fait de trois segments RGB. Le rouge, le vert et le bleu
fonctionnent séparément sur chacun.

![Les LED de l'anneau, vues du dessus, câble vers l'arrière](../images/leds.svg)

| LED | Effet | Position, câble vers l'arrière |
|---|---|---|
| 0 | tout l'anneau à la fois | – |
| 1 | le tiers près du câble | à l'arrière |
| 2 | le deuxième tiers | à droite |
| 3 | le troisième tiers | à gauche |
| 4 | rien de visible | – |

Vu du dessus, les tiers se suivent donc dans le sens horaire à partir du câble.
Les trois peuvent avoir chacun leur couleur en même temps.

Au retour en mode normal (`03 03`), l'anneau s'allume en blanc : c'est sa
réaction d'origine.

## Ce que faisait la plateforme Violet

Le code source du serveur de Violet a été publié par Mindscape en 2011
(`code.google.com/p/nabaztag-source-code`, archivé sur
`storage.googleapis.com/google-code-archive-source/v2/code.google.com/nabaztag-source-code/source-archive.zip`).
On y apprend :

- `WEB-INF/conf/mirror.properties` déclare ce que le mir:ror sait faire :
  `net.violet.choregraphy.mirror = 1`, `net.violet.sound = 1`,
  `net.violet.palette = 0` et `net.violet.tts = 0`.
- Les sons venaient de **MP3 que mirware jouait sur les haut-parleurs de
  l'ordinateur**, pas sur le haut-parleur du mir:ror.
- Les chorégraphies étaient les **mêmes fichiers `.chor` que pour le
  Nabaztag**, produits par `net.violet.platform.chor.DanceGenerator` : tempo
  `01`, LED `07`, palette `0e`, moteur `08`. La plateforme n'avait donc aucun
  moyen documenté de faire jouer un son au haut-parleur du mir:ror :
  celui-ci ne semble servir qu'à ses réactions d'origine.

## Autres sources

- [Phil, « Decoding the mir:ror comms protocol »](https://web.archive.org/web/20120304064850/http://blog.nomzit.com/2010/01/30/decoding-the-mirror-comms-protocol/)
  (2010). Il a envoyé toutes les commandes sans paramètre. Interface `03` :
  `03 01`, `03 03` et `03 06` → `ff 01`, `03 04` → `ff 33`, `03 07` →
  `04 64 00 f8`. Il a entendu des « chirps » pendant qu'il explorait
  l'interface `03`. Il a **rendu son mir:ror inutilisable** en balayant
  l'interface `04` (en cause : `04 09`, qui fait entrer l'appareil dans le
  mode de mise à jour USB). Dans les commentaires, il dit que l'anneau est
  éclairé par trois LED, et que débrancher le haut-parleur a aussi coupé le
  capteur d'orientation.
- [guyou/ref-lect](https://github.com/guyou/ref-lect) (2015) : pilote en Vala,
  module PAM pour s'authentifier avec une puce, `erawrim`. Il ne connaît pas
  plus de commandes.
- Le forum [nabaztag.forumactif.fr, section mir:ror](https://nabaztag.forumactif.fr/f70-mirror-mon-beau-mirror) :
  en 2015, personne ne savait changer les couleurs ni les sons.

## Historique

- Lancé par Violet (le fabricant du Nabaztag) et commercialisé en septembre
  2008. Il fonctionnait avec le logiciel « mirware », qui dépendait des
  serveurs de Violet.
- Violet a fait faillite en 2009, Mindscape l'a repris, puis Aldebaran en
  2011. Les serveurs sont fermés.
- Les installeurs de mirware pour Linux et Windows sont archivés sur la
  Wayback Machine (`my.violet.net/mirror/download_mirware?application=linux`
  et `?application=windows`, captures du 19 décembre 2008). Ils ne contiennent
  ni firmware ni chorégraphie.

## Problèmes ouverts

- **Gels pendant les réactions.** Les gels semblent arriver quand
  l'ordinateur envoie une commande, même une simple lecture d'état, pendant
  que l'appareil joue une de ses réactions (puce posée, retournement).
  Hypothèse : son lecteur de chorégraphies se coince. Le retournement ou
  `03 03` le débloquent parfois, le rebranchement toujours. Règle prudente :
  ne rien envoyer pendant qu'il réagit.
- **Gels spontanés.** Par moments, l'appareil cesse de réagir aux puces, puis
  se « dégèle » tout seul, même quand l'ordinateur ne lui envoie rien. Pendant
  ce temps, il reste en mode `04`. Une fois, il a aussi semblé redémarrer, sans
  déconnexion USB. Piste : une alimentation insuffisante. Il demande 500 mA et
  il était branché derrière trois niveaux de concentrateurs USB. Le bruit du
  haut-parleur quand les LED s'allument à fond va dans le même sens. Branché
  directement sur l'ordinateur, il a encore gelé : le test n'est pas
  concluant.
- **Ce n'est pas un accusé de réception manquant.** mirware n'en envoie jamais
  pour les puces ni pour les retournements (code).
