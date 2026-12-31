# Migrer sans perdre ses chaînes ni sa télécommande

**Français** · [English](MIGRATION.en.md) · [Deutsch](MIGRATION.de.md) · [Español](MIGRATION.es.md) · [Italiano](MIGRATION.it.md) · [Nederlands](MIGRATION.nl.md) · [Português](MIGRATION.pt.md)

[Installation](INSTALLATION.md) · [Guide illustré](GUIDE.md) · [Maintenance](MAINTENANCE.md)

**Ne lancez pas l’installation neuve sur un lecteur existant.** Elle refuse les chemins et comptes déjà présents. Le mode `--stage` ne déploie rien. En cas de doute, préparer une autre carte SD, un disque de test ou une VM et garder l’ancien système prêt à redémarrer est la méthode la plus simple.

## Transfert entre deux lecteurs Studio

1. Sur le lecteur d’origine, en **Administration**, enregistrez vos changements. Dans **Système → Sauvegardes → Configuration portable**, cliquez sur **Exporter la configuration**. Gardez le fichier JSON privé : il contient les noms de vos chaînes et dossiers.
2. Sur le nouveau lecteur, rendez accessibles les mêmes dossiers, épisodes et jingles sous la nouvelle racine, puis terminez l’analyse. Configurez le récepteur dédié si vous transférez des touches personnalisées. La sortie audio reste celle de la destination.
3. Mettez le lecteur en veille. Choisissez **Importer et prévisualiser** (3,5 Mio maximum). Contrôlez les chaînes, sélections, horaires, logos, règles de diffusion, réglages audio/vidéo, options TV et touches Studio. Confirmez dans les deux minutes. L’aperçu seul ne modifie rien.
4. Vérifiez le résultat. Pour annuler le dernier transfert, repassez en veille et utilisez **Aperçu avant le dernier import** puis confirmez. Ce retour est distinct de la restauration de la dernière édition locale.

Ce fichier ne clone pas la machine. Les vidéos, jingles, fiches du catalogue, positions et historique, réglages système et YAML, programmation interne du FLIRC, clés et accès associés restent séparés. Les services externes utilisent la configuration locale. Pour préserver également les données privées, prévoyez la sauvegarde séparée décrite ci-dessous.

## 1. Inventaire avant arrêt

- Notez le mode de lecture, la chaîne, l’épisode, le volume, la veille, le profil vidéo et le périphérique audio. Relevez les chemins réels des médias, les points de montage, les versions et la branche Git éventuelle. Distinguez les fichiers locaux des partages et les montages automatiques des manuels.
- Sur Linux, consultez `systemctl status nostalgiabox nbxweb nbx-maint`, `systemctl cat nostalgiabox`, `findmnt` et `lsblk -f` localement. Un service absent est normal sur certaines versions. Ne publiez pas les sorties ni les fichiers d’environnement.
- Vérifiez qu’aucune mise à jour ni écriture de support n’est en cours. Un arrêt interrompt la lecture. Décidez d’une fenêtre d’arrêt et de la manière de revoir la TV si la nouvelle installation échoue.

## 2. Sauvegarde privée

Pour une sauvegarde cohérente, laissez finir les travaux, empêchez les commandes distantes pendant l’intervention et arrêtez proprement le lecteur pendant la copie de son état. Un arrêt propre enregistre la reprise. Ne débranchez pas un volume actif. Respectez les noms et emplacements de votre installation, pas seulement ceux de l’exemple.

| Élément | À conserver |
| --- | --- |
| Ancien lecteur | `config.yaml`, éventuels `state_file`, `key_overrides`, polices, visuels, clips personnalisés, scripts et unités locales, référence Git et travail non commité. |
| Configuration Studio | `/etc/nostalgiabox/config.yaml`, `studio.env`, éventuel `voice.env`, certificats et deux clés d’accès. Les secrets ne vont ni dans Git ni dans une archive publique. |
| Données Studio | `/var/lib/nostalgiabox/settings.json`, `settings.previous.json`, `resume.json`, éventuel `playback.json`, `remote.json`, `features.json` et dossier `backups`. Le marqueur temporaire `standby.once` n’est pas une configuration permanente. |
| Diffusion et suivi | Dans `/var/lib/nostalgiabox/`, conservez également les fichiers présents : `station.json` (options), `airing.json` (repères), `durations.json` (cache), `viewing.json` (historique privé et temps consommé) et le dossier `logos/`. Copiez-les séparément des réglages des chaînes. Ne publiez pas ces données personnelles. |
| Maintenance | `/etc/nbx-maint/` incluant politique et identifiants, `/var/lib/nbx-maint/reconnect.json`, compléments d’unités systemd et règles de montage qui vous appartiennent. |
| Médias | Sauvegarde distincte des vidéos originales, `tile.jpg`, `tile.png` et `_breaks`. Ne pas traverser récursivement les NAS ou volumes montés par inadvertance. |

Exemple **sur une installation Studio** : depuis un shell root, pour un nouveau fichier dans un emplacement de sauvegarde déjà privé et protégé. Adaptez la liste aux chemins présents. Les commandes suivantes ne sauvegardent ni les vidéos ni la maintenance.

```sh
umask 077
archive=/root/nostalgiabox-avant-migration.tar.gz
test ! -e "$archive" && tar --one-file-system -C / -czf "$archive" etc/nostalgiabox var/lib/nostalgiabox
tar -tzf "$archive" >/dev/null
sha256sum "$archive"
```

Conservez une copie chiffrée hors de la box et vérifiez que les fichiers peuvent être relus dans un dossier privé. Ne restaurez jamais une archive par-dessus `/` sans examen. Les instantanés automatiques du YAML (jusqu’à cinq copies modifiées, contrôle environ chaque minute) ne remplacent pas cette sauvegarde.

## 3. Repartir sur la nouvelle cible

1. Installez Studio sur la cible vierge. Laissez la voix et la maintenance hors service. Testez d’abord avec une vidéo locale non sensible, le panneau en boucle locale et des clés neuves.
2. Reproduisez les **chemins relatifs** des dossiers sous la racine média. En cas de changement de racine, accordez `NBX_MEDIA_ROOT`, `media_root`, les `path` du YAML et la politique de maintenance. N’utilisez pas de lien symbolique pour sortir de la racine. Un renommage de dossier ou de fichier modifie l’identifiant d’épisode.
3. Reprenez uniquement les réglages YAML utiles : numéros, noms, chemins, ordre, filtres, périphériques, touches. Gardez une chaîne explicite pour démarrer même avec un disque absent. Laissez `power_off_command: []` à moins d’avoir revu spécifiquement cette ancienne commande. Ne réutilisez pas les comptes, UID ou pilotes d’une autre machine à l’aveugle.
4. Pour une migration **Studio vers Studio**, arrêtez le lecteur de destination avant de restaurer des fichiers d’état. Remettez les JSON nécessaires sous `/var/lib/nostalgiabox` avec propriétaire `nostalgiabox`, droits `0600`, dossier `0700`. Ne copiez ni `.venv` ni les sockets, caches ou extensions binaires d’une autre architecture. Les réglages web valides priment sur les valeurs de départ du YAML.
5. Pour une ancienne configuration sans Studio, relevez les chaînes et touches dans le YAML puis recréez les choix spécifiques dans **Programmes → Chaînes** et **Lecteur → Télécommande**. La lecture d’anciens réglages simples tente de rapprocher les numéros existants ; les formats étrangers, titres renommés et positions d’une autre bibliothèque ne sont pas garantis. Le fichier `remote.json` n’est pas le microprogramme FLIRC.
6. Vérifiez les droits du compte lecteur, redémarrez sur la cible et contrôlez **Système → Informations**. Vérifiez aussi l’état de veille : l’arrêt et la remise sous tension ne garantissent pas que le lecteur restera éteint. Sélectionnez **Automatique** si l’ancienne sortie son n’existe plus.
7. Réactivez un stockage à la fois, puis les options. Désactivez tout ancien automonteur concurrent avant de confier un même volume à l’agent. Transférez les clés d’intégration de manière sélective et mettez à jour le certificat côté Jeedom. Un seul appareil doit utiliser le même identifiant TV Sinric Pro.

## 4. Recette et retour arrière

Contrôlez une reprise sur deux chaînes après redémarrage, la pression d’une vraie touche, la navigation dans un dossier non utilisé, un horaire proche, un refus de capture en veille et la lecture d’une vidéo du NAS. Sur disque de recette, testez la reconnexion après démontage sûr et rebranchement. Ne provoquez pas une déconnexion brutale pendant la lecture. Comparez résolutions, son et charge du processeur sur la cible.

**Annuler une édition** : dans **Système → Sauvegardes**, restaurez la version précédente. Cela ne remet pas l’ancien logiciel, les options TV, la télécommande ou les clés.

**Annuler une migration** : arrêtez la nouvelle instance après les travaux, désactivez sa reconnexion USB et démontez ses supports. Replacez la carte, le disque ou l’instantané d’origine, contrôlez les montages et ne réactivez qu’une instance. En cas de changement de version logicielle, restaurez aussi les données de la même sauvegarde. N’utilisez pas de `reset` Git forcé ni de suppression récursive du dossier média. Une mise à jour APT s’annule avec les outils ou la sauvegarde du système, pas dans Studio.
