# Pistes à explorer

## Règles de prudence

- Une commande à la fois, en observant l'appareil, et jamais pendant une de ses
  réactions.
- Ne pas interroger son état en continu.
- Ne jamais envoyer `04 01` ni `04 08` à `04 0b`. Un autre mir:ror a été rendu
  inutilisable en balayant l'interface `04`.
- Remettre à la normale avec `03 03`, sinon en rebranchant.

## Sans toucher au firmware

1. **Remplacer ses réactions d'origine.** Les emplacements 0 à 6 et 9 existent
   au démarrage et sont peut-être ses réactions. Essai : écrire une couleur dans
   l'emplacement 2 avec `03 01`, sans la jouer, puis poser une puce. Si ça
   marche, on peut choisir ses couleurs, voire le rendre silencieux.
2. **Les autres banques.** Seule la banque 0 a été utilisée.
3. **`03 06` sans paramètre.** Phil (nomzit) a entendu des « chirps » en
   explorant l'interface `03`.
4. **La palette (`0e`) et les dégradés**, pour des animations plus riches.
5. **La cause des gels.**
6. **Allumer une couleur quand on pose une puce.** C'est l'usage le plus
   naturel, mais la commande arriverait pendant sa réaction d'origine, au moment
   où il semble geler. À essayer avec un délai. La piste 1 l'éviterait.
7. **Le côté des tiers 2 et 3** de l'anneau.

## Le firmware

Il n'a jamais été publié, à notre connaissance. On cherche une copie, ses
sources, la façon de le compiler et le format des mises à jour. Des demandes ont
été envoyées à des personnes proches de Violet et de la communauté Nabaztag.

- D'après le projet reflek:tor, l'auteur serait Vinzenz Weber. Son blog,
  `zubzone.com`, a disparu.
- Sans réponse, il resterait à ouvrir l'appareil et à lire la puce par JTAG, si
  elle n'est pas verrouillée. Le modèle de la puce (LPC2141) reste à confirmer.
- [Naboot](https://github.com/ClaraVnk/nabaztag), le firmware libre du
  Nabaztag:tag, montre ce qui devient possible quand les sources existent.
