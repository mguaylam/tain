# Analyser mirware

mirware est le logiciel officiel de Violet. Ses fichiers ne sont **pas** dans ce
dépôt, car ils appartiennent à leurs auteurs. Voici où les trouver et comment
refaire l'analyse.

## Les installeurs (captures du 19 décembre 2008)

| Système | Adresse | SHA-256 |
|---|---|---|
| Linux (tar.gz) | `https://web.archive.org/web/20081219174243id_/http://my.violet.net:80/mirror/download_mirware?application=linux` | `ec580f1c6b16a74b1de63f2134e5f34b6e71fbbb8aad2122a898e26f694019b3` |
| Windows (Inno Setup) | `https://web.archive.org/web/20081219183236id_/http://my.violet.net:80/mirror/download_mirware?application=windows` | `4fa4bd30089d3bc38dace9623a3466c834e0b811b532329b1eca74c4847304ef` |

La Wayback Machine répond parfois « Temporarily Offline » : il faut réessayer.
La version Windows s'ouvre avec `innoextract`, pas avec 7z. Aucune des deux ne
contient de firmware ni de chorégraphie.

## Le désassemblage

Tout le protocole est dans `libMirrorCoreLib.so.1.0.0` (i386, Qt), qui a gardé
ses symboles :

```sh
objdump -d -C --no-show-raw-insn libMirrorCoreLib.so.1.0.0 > core.asm
outils/fonction.sh core.asm 'ChoreographyHandlerC::SendPlayChoreoReport'
outils/annote.py libMirrorCoreLib.so.1.0.0 core.asm 'MirrorDeviceC::ProcessErrorMessage'
```

| Classe | Rôle |
|---|---|
| `MirrorDeviceC` | connexion, trames entrantes et sortantes, puces, orientation |
| `ChoreographyHandlerC` | envoi, lecture et remise à zéro des chorégraphies |
| `FirmwareUploaderC` | mise à jour du firmware (`04 08` à `04 0b`) |

Pour retrouver une commande, chercher les appels à
`MirrorDeviceC::SetOutputReportHeader(type, commande, msgid, longueur)`.

## Ce qu'on n'a pas trouvé

- **mirware 0.9.9**, plus récent : les liens de `broad.violet.net`,
  `karotz.com` et `websvn.ow2.org` sont morts ou archivés sans le fichier.
- **libmirror 2.0.0** (SourceForge) se télécharge encore, mais ne connaît pas
  plus de commandes que mirlite.
