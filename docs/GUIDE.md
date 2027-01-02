# NostalgiaBox Studio · Guide d’utilisation

**Français** · [English](GUIDE.en.md) · [Deutsch](GUIDE.de.md) · [Español](GUIDE.es.md) · [Italiano](GUIDE.it.md) · [Nederlands](GUIDE.nl.md) · [Português](GUIDE.pt.md)

Avec Studio, une chaîne peut lire un dossier entier, une sélection d’épisodes ou un mélange de plusieurs collections. Vous pouvez choisir une émission avec la télécommande, préparer la semaine depuis votre téléphone et contrôler l’image sans être devant le téléviseur.

[Installer Studio](INSTALLATION.md) · [Migrer et sauvegarder](MIGRATION.md) · [Configurer le stockage et les mises à jour](MAINTENANCE.md) · [Commande vocale et pilotage externe](INTEGRATIONS.md)

Les images de ce guide ont été produites avec le panneau HTTPS et le moteur de rendu des menus TV, sur des médias de démonstration. La réception IR et les supports de stockage sont simulés. Les intitulés de chaînes et les profils de l’exemple ne sont pas imposés à votre installation.

## 01 · Première chaîne

**Pour démarrer**, après l’installation, placez une vidéo dans `/srv/nostalgiabox/media/Videos/`. Le nom `Videos` commence par une majuscule et ne prend pas d’accent. La chaîne initiale porte le numéro **2**. Elle fonctionne même si vous n’avez ni NAS ni récepteur IR.

1. Ouvrez l’adresse HTTPS de la box. Par défaut : `https://127.0.0.1:8443/` sur la machine ou par le tunnel décrit dans l’installation. Depuis le téléphone, utilisez l’IP autorisée de la box et vérifiez le certificat.
2. Dans le bandeau **Langue de l’interface**, choisissez **Français**, **English**, **Deutsch**, **Español**, **Italiano**, **Nederlands** ou **Português** (Portugal). La première fois, Studio utilise la langue du navigateur, y compris ses variantes régionales, ou le français si elle n’est pas proposée. Votre choix est mémorisé sur ce navigateur si le stockage local est autorisé. Les traductions sont intégrées à Studio, y compris celles de la maintenance. Ce choix ne modifie ni les menus sur le téléviseur, ni les pistes audio, ni les sous-titres. Saisissez la clé **admin** dans **Clé d’accès**, puis choisissez **Se connecter**. La clé reste dans cet onglet : une actualisation complète de la page ou une déconnexion l’efface.
3. Dans **Médiathèque → Analyse**, choisissez **Actualiser les dossiers** et attendez la fin de la recherche. Vérifiez le fichier dans **Programmes → Chaînes → Toutes les vidéos**, puis choisissez **Enregistrer le brouillon**. Si vos médias sont ailleurs, remplacez le dossier de cette première chaîne plutôt que de conserver une chaîne vide.
4. Dans **Direct**, choisissez la chaîne 2. Vérifiez le son, puis **Capturer l’image**. Un premier JPEG confirme que le lecteur décode la vidéo, pas que le câble HDMI ou les haut-parleurs fonctionnent.

**Direct** s’ouvre dès la connexion. Avec l’accès Administration, choisissez une catégorie dans le bandeau : **Direct**, **Programmes**, **Médiathèque**, **Lecteur** ou **Système**. La première page de la catégorie s’ouvre et ses autres pages apparaissent juste en dessous. La clé de pilotage donne uniquement accès à la télécommande.

**Pour retrouver un réglage**, saisissez par exemple `luminosite` dans la barre de recherche à droite des catégories. Elle permet de retrouver une page ou un réglage depuis n’importe quelle rubrique. Sélectionnez le résultat pour accéder directement au curseur ; Entrée choisit le premier résultat et Échap ferme la liste. Dans **Médiathèque → Catalogue**, une recherche distincte porte sur les vidéos, même celles qui ne sont affectées à aucune chaîne.

| Rubrique | Pages |
| --- | --- |
| Direct | Zapper |
| Programmes | Chaînes, Horaires, Grille TV, Diffusion |
| Médiathèque | Catalogue, Historique, Analyse, Stockage |
| Lecteur | Lecture, Son et sous-titres, Image, Affichage TV, Télécommande, Veille |
| Système | Accès, Intégrations, Mises à jour, Informations, Sauvegardes |

**Où enregistrer ?** Les chaînes, horaires et réglages partagent un brouillon. La liste des pages modifiées reste visible en naviguant. **Enregistrer le brouillon** applique l’ensemble, **Recharger le brouillon** abandonne les changements de toutes ces pages après confirmation. Les options TV ont leurs propres boutons, les touches sont enregistrées une par une et les commandes de zapping sont immédiates. Aucune opération de maintenance ne part lors de l’enregistrement du brouillon.

Le sélecteur de langue reste visible dans le bandeau avant la connexion et dans tous les onglets. Pour changer de clé, déconnectez-vous.

### Langue des menus TV

La langue du téléviseur se règle séparément. Sur le lecteur, ouvrez `sudo systemctl edit nostalgiabox.service` et ajoutez ces lignes dans la zone modifiable :

```ini
[Service]
Environment=NBX_UI_LOCALE=de
```

Remplacez `de` par le code voulu : `fr`, `en`, `de`, `es`, `it`, `nl` ou `pt`. Le français est utilisé par défaut. Enregistrez puis, une fois la lecture terminée, lancez `sudo systemctl restart nostalgiabox.service`. Cette commande interrompt la lecture. Les noms de vos chaînes et les fichiers ne sont pas traduits.

**Sur mobile**, ouvrez le sélecteur à gauche de la recherche pour changer de catégorie. Terminez par **Déconnexion** sur un appareil partagé.

![Options TV sur un écran de téléphone](images/mobile.png)

### Associer un navigateur sans saisir de clé

**Sans télécommande.** Laissez le téléviseur allumé, sur l’entrée du lecteur, en lecture ou en veille. Fermez les menus de la TV. Sur la page de connexion HTTPS, choisissez **Administration** (tous les réglages) ou **Télécommande** (pilotage seul), puis **Afficher le code sur la TV**. Les six chiffres sont visibles **5 secondes**, uniquement sur le téléviseur. Saisissez-les sur le même appareil avec un nom de navigateur puis cliquez sur **Associer**. Vous avez **2 minutes** et au plus cinq essais. Une nouvelle demande remplace le code précédent ; trois affichages par minute au maximum. Ne partagez jamais ce code. Si vous n’avez pas fait la demande, ne saisissez rien.

**Autre méthode, sans touche OK** : laissez la TV allumée et mettez le **lecteur** en veille. Maintenez **Muet** trois secondes, puis relâchez. Choisissez le rôle avec **P+ / P−** et recommencez l’appui long pour afficher le code. Si vous avez choisi **Info** comme raccourci, utilisez cette touche à la place de Muet. Si le raccourci est désactivé, utilisez OK.

Pendant la lecture, fermez les menus de la TV et attendez la fin de la saisie de chaîne. Sur la télécommande physique, appuyez sur **OK**. Choisissez **Télécommande** ou **Administration** avec les flèches ou **P+ / P−**. Sur la même télécommande, validez avec **OK** ou maintenez la touche indiquée trois secondes puis relâchez. Un appui bref sur cette dernière annule le choix. Dans Studio, en HTTPS, donnez un nom au navigateur (par exemple « Tablette du salon ») et saisissez le code à six chiffres affiché sur la TV. Ce nom sert uniquement à reconnaître et révoquer un accès, pas à se connecter. Choisissez **Associer**. Le code est utilisable une seule fois pendant deux minutes. Seule la télécommande physique permet d’ouvrir le menu de révocation sur le téléviseur.

Le navigateur conserve son accès pendant 90 jours au maximum. Sur un appareil partagé, fermez la session après usage. Pour retirer un accès, ouvrez **Système → Accès → Navigateurs associés**. En cas de perte d’accès, vous pouvez révoquer tous les navigateurs depuis le même menu physique, puis en associer un nouveau. Les clés existantes et l’administration SSH sont indépendantes de cette association.

## 02 · Zapper et capturer l’image

Cliquez sur une chaîne ou utilisez **P − / P +**. Le bouton **Retour** situé entre les deux rappelle la dernière chaîne. **Infos TV** affiche les informations sur le téléviseur, contrairement à l’onglet **Système → Informations** qui les présente dans le navigateur. Réglez le volume avec le curseur ou utilisez **Muet**. **Veille** et le réveil concernent le lecteur, pas toute la machine.

**Navigation TV** pilote les menus affichés sur le téléviseur. Activez d’abord leurs options. Les flèches déplacent la sélection, **OK** valide, **Retour** dans ce pavé ferme le menu ou revient au niveau précédent.

**Image de la TV** est disponible à deux endroits : **Direct** et **Système → Mises à jour**. Cliquez sur **Capturer l’image**, puis **Télécharger le JPEG**. La légende précise l’heure et le mode : fenêtre du lecteur si la sortie le permet, sinon vidéo seule, sans les menus. Le cliché tient dans 1 280 × 720 pixels. Il est conservé dans la session du navigateur, pas archivé sur la box. Le fichier téléchargé reste sur votre appareil.

Il ne s’agit ni d’une diffusion en direct ni d’une copie du bureau Linux. En veille ou sans programme, la capture est refusée. Attendez environ une seconde entre deux demandes. La clé de pilotage n’autorise pas la capture.

![Zapper, pavé de navigation et image prise dans mpv](images/zapper.png)

## 03 · Choisir plusieurs dossiers

**Exemple : ajouter une collection qui n’est encore affectée à aucune chaîne.** Copiez les vidéos dans `Archives/Voyages` sous la racine de la médiathèque ou montez le support depuis **Médiathèque → Stockage**. Terminez le brouillon, puis choisissez **Médiathèque → Analyse → Actualiser les dossiers**. Une fois la recherche terminée, ouvrez **Programmes → Chaînes**.

1. Choisissez la chaîne dans **À modifier**, ou créez-en une avec **+ Chaîne**. Le numéro doit être unique, entre 0 et 999. Le nom est limité à 36 caractères.
2. Sous **Dossiers de la chaîne**, ouvrez **› Archives** puis **› Voyages**. Le chemin, les sous-dossiers, le nombre de vidéos et jusqu’à huit titres apparaissent. **↑ Remonter** revient au parent.
3. **Remplacer** utilise le dossier ouvert comme seule source. Pour garder aussi les autres, remontez d’un niveau et cliquez sur **+ Ajouter** à côté de `Voyages`. La croix d’un dossier enlève cette source sans supprimer aucun fichier.
4. Vérifiez les épisodes et horaires concernés avant de confirmer un retrait. **Enregistrer le brouillon** applique la nouvelle grille. Une nouvelle lecture de la configuration confirme l’enregistrement.

Jusqu’à **16 dossiers par chaîne** et **32 chaînes**. Un même chemin présent sous deux sélections imbriquées n’est compté qu’une fois dans la chaîne. Le navigateur parcourt la racine média déclarée, pas le disque du téléphone ni tout le système Linux. Les liens symboliques, éléments cachés et `_breaks` ne sont pas des sources de chaînes. Seuls les dossiers que le lecteur peut parcourir apparaissent : un répertoire privé du NAS ou le dossier système `lost+found` d’un disque ne doivent pas empêcher de voir le reste de la médiathèque.

**Et si le disque est ailleurs ?** Pour un volume ou un NAS, déclarez un nouveau profil de [stockage](MAINTENANCE.md) puis montez-le. Pour déplacer toute la médiathèque locale, suivez « Autre racine média » dans [Installation](INSTALLATION.md). Le sélecteur de dossiers ne déplace ni ne copie les fichiers.

![Deux sources sur la chaîne Horizons : le dossier Horizons et le sous-dossier Archives/Voyages](images/programmes.png)

## 04 · Épisodes, listes et chaînes mixtes

**Tous les épisodes ou liste fixe ?** Tant que la sélection est vide, la chaîne utilise l’ensemble des vidéos admissibles de ses dossiers. Le premier clic sur **Ajouter** dans la liste d’épisodes passe en sélection manuelle. C’est différent de **+ Ajouter** dans l’explorateur de dossiers.

- Recherchez un titre, ajoutez-le, puis utilisez **↑** et **↓** pour le déplacer. Choisissez **Dans l’ordre** pour suivre cette liste ; **Aléatoire** mélange les épisodes. La sélection manuelle accepte jusqu’à 1 000 épisodes par chaîne.
- **Retirer** supprime le titre de la liste, jamais le fichier. Retirer le dernier titre ou choisir **Utiliser tous les dossiers** revient à la sélection automatique. **Retirer la chaîne** enlève aussi ses horaires après confirmation, sans effacer les vidéos.
- Ouvrez **Filtres d’exclusion** pour ignorer des saisons (`1, 3`) ou des motifs (`*bonus* ; *bande-annonce*`). Gardez au moins une vidéo utilisable par chaîne. Vérifiez que les formats et la récursion dans **Médiathèque → Analyse** n’excluent pas un titre choisi.
- Pour lancer **Lire**, terminez l’édition, réveillez le lecteur si nécessaire et choisissez un épisode appartenant à la grille enregistrée. Confirmez : le titre redémarre du début sur le téléviseur.

**Créer un mélange en deux minutes**

1. Dans **Programmes → Chaînes**, cochez **Création de chaînes mixtes**, puis **Appliquer les options TV**. Réunissez les dossiers voulus sur la chaîne source.
2. Dans **Chaînes mixtes**, saisissez le préfixe, par exemple `Mix`, puis le nombre de nouvelles chaînes. Choisissez **Générer le brouillon**. L’assistant répartit les vidéos des dossiers, pas seulement la sélection manuelle de la chaîne source.
3. Contrôlez les chaînes proposées, les numéros et les titres, puis **Enregistrer le brouillon**. L’assistant n’écrase pas la chaîne d’origine. Un brouillon non enregistré peut être abandonné avec **Recharger le brouillon**.

Le générateur accepte de 1 à 16 nouvelles chaînes dans la limite des places disponibles, au moins une vidéo par chaîne et 4 000 titres au total par génération. Les listes produites sont fixes. Une nouvelle vidéo n’y entre pas sans nouvelle sélection. Désactiver l’assistant ne supprime pas les chaînes créées.

### Médiathèque intelligente · 1.6.0

Dans **Médiathèque → Catalogue**, choisissez **Activer et analyser** pour lancer l’analyse locale. Elle reste active pour les prochains index et reprend au redémarrage. Désactivez-la pour interrompre les lectures sans effacer les résultats. Les originaux ne sont jamais modifiés. Les doublons sont confirmés par SHA-256 sur le contenu entier de fichiers de même taille ; lancez la première analyse hors des heures de forte utilisation. Les anomalies relevées par `ffprobe` ne remplacent pas un décodage intégral. Les épisodes manquants sont déduits de la numérotation jusqu’au dernier épisode connu, sans prédire la fin de saison.

Ouvrez une fiche pour consulter les pistes et ajouter des étiquettes, collections, une affiche, une bannière ou un arrière-plan (JPEG de 64 Kio maximum chacun). Ces images partagent le cache local. Nommez vos filtres combinés pour les retrouver sur le lecteur. Les chapitres d’ouverture identifiés proposent **Passer le générique** sur la télécommande web si les commandes de lecture sont actives. Les temps saisis en secondes dans la fiche priment sur les chapitres. Le saut n’est jamais automatique.

Dans **Programmes → Chaînes → Chaîne dynamique**, combinez par exemple Animation et les années 1990 à 1999. Prévisualisez avant exclusions, appliquez la règle puis enregistrez le brouillon. Une règle remplace la sélection fixe. Activez la recherche automatique des nouvelles vidéos pour intégrer les ajouts sans relance manuelle. La date d’ajout correspond à la première indexation depuis la 1.6.0. La langue utilise le code de la piste analysée ; « Jamais vu » dépend de l’historique.

## 05 · Programmer la semaine

**Exemple : le premier épisode le samedi et le dimanche à 10 h 30.** Dans **Programmes → Horaires**, cliquez sur **+ Horaire**, réglez **À partir de** sur `10:30`, choisissez **Week-end**, la chaîne et le titre dans **Programme**. Terminez par **Enregistrer le brouillon**. Vous pouvez aussi cocher chaque jour ou appliquer **Semaine** ou **Tous les jours**.

**Selon la chaîne** suit son mode de lecture. Un épisode choisi repart du début. La programmation utilise l’heure locale du lecteur et ne le réveille pas. Sans heure de fin, seul le départ est imposé. Avec une fin, même après minuit, choisissez entre couper à l’heure prévue et laisser finir la vidéo. Une bande-annonce de la même chaîne peut précéder le départ si sa durée est connue. Les interludes locaux peuvent combler un intervalle de cinq minutes ou moins s’ils tiennent dans le temps restant.

La grille accepte 96 horaires. Glissez une émission sur une heure, ou sélectionnez-la au clavier ou au toucher pour régler la minute. Déplacer un jour récurrent le déplace chaque semaine. Une date précise remplace les répétitions qui la chevauchent, sauf si elles sont verrouillées. Deux dates ou deux répétitions en conflit sont refusées, même entre chaînes. Pour modifier ou retirer un créneau verrouillé, déverrouillez-le et enregistrez avant de le modifier. Si un fichier disparaît, choisissez un autre épisode ou revenez à **Selon la chaîne**.

Dans **Générer le brouillon**, copiez un jour ou une semaine, ou préparez une semaine automatique, une soirée, un marathon, des vacances ou une sélection saisonnière. Vérifiez les titres et les dates dans l’aperçu, ajoutez au brouillon, puis enregistrez. Pour un marathon, les titres suivent l’ordre de la chaîne ; pour une soirée, celui de votre sélection.

![Un rendez-vous du week-end dans la semaine type](images/horaires.png)

### Consulter la grille et retrouver un épisode

Dans **Programmes → Grille TV**, choisissez un jour parmi les 14 prochains, puis avancez par tranches de trois heures. **Maintenant** revient à l’heure actuelle. La grille affiche huit chaînes par page. Sur téléphone, faites-la défiler horizontalement. Pour exporter une chaîne, choisissez 7 ou 14 jours, puis **Exporter en XMLTV**. Le fichier part de maintenant, pas du jour affiché. Si la prévision est incomplète, essayez 7 jours.

Sélectionnez un programme pour afficher sa fiche sous la grille, avec l’image et le résumé disponibles. Les créneaux trop courts pour un bouton se trouvent dans le menu **Programmes** sous le nom de la chaîne. Le nom de la chaîne et **Regarder la chaîne** permettent de zapper immédiatement, sans programmer de rendez-vous.

**≈** signale une estimation et **◆** une coupure dont la durée connue est incluse. Une pause, un changement de chaîne ou une nouvelle mesure peut décaler la prévision. Avec l’historique actif, **Revoir une émission** relance depuis le début un titre effectivement diffusé et encore disponible. **Retour au direct** tient compte du temps écoulé. Effacer l’historique efface aussi cette liste, sans supprimer les vidéos.

![Grille TV de démonstration dans Chrome avec des vidéos de test locales](images/epg.png)

La recherche du bandeau accepte plusieurs mots sans accents, par exemple `depart planetes`. Elle regroupe les pages et réglages, les chaînes par numéro ou nom, les programmes en cours et les vidéos. Un résultat vidéo ouvre sa fiche ; un résultat de chaîne permet de zapper.

### Configurer la diffusion

Avec un accès d’administration, ouvrez **Programmes → Diffusion**. Choisissez le numéro de chaîne pour la rotation, les coupures et le logo. Les commandes de lecture, l’historique et le temps d’écran concernent tout le lecteur. Utilisez **Enregistrer la diffusion** : ces réglages ne font pas partie du brouillon des chaînes. L’envoi et la suppression du logo sont immédiats.

**Ordre chronologique** termine chaque série avant de passer à la suivante. Exemple : A S01E02 → A S01E10 → A S02E01 → B S01E01. Pour les films, le classement utilise les noms des dossiers et des fichiers (2 avant 10), et non la date de sortie TMDB. Ce mode ignore la priorité aux non-vus, sans effacer l’historique. Il ne remet pas la lecture en cours à zéro.

**Ordre existant** conserve le comportement antérieur. **Aléatoire renouvelé** change le mélange à chaque cycle. **Rotation équilibrée** alterne les séries, **Par blocs** enchaîne plusieurs épisodes d’une même série, **Chronologie entrelacée** entrelace les séries en suivant les numéros de saison et d’épisode. **Anti-répétition** espace les rediffusions dans la limite des fichiers disponibles. Sauf en ordre existant ou chronologique strict, avec l’historique actif, **Privilégier les non vus** donne la priorité aux épisodes encore à découvrir.

Le cadre sous **Rotation** montre jusqu’à huit titres de la chaîne avec leur numéro dans la liste d’origine. Ce n’est pas la position du direct : consultez **Grille TV** pour les horaires. Le réglage **Habillage** montre le nom ou le PNG de la chaîne avec la position et l’opacité choisies. Dans **Lecture et suivi**, essayez les sauts, le décalage audio et la reprise sur un exemple à 12 min 30. Les aperçus ne modifient pas la lecture. Le téléversement et la suppression du PNG sont immédiats.

![Aperçus de la rotation, de l’habillage et de la reprise dans Chrome](images/policies.png)

Les options suivantes sont désactivées au départ. Activez uniquement celles qui vous intéressent :

- **Coupures personnalisées** : déposez les clips dans `_breaks` ou ses sous-dossiers, puis actualisez la bibliothèque. Choisissez le dossier, la fréquence en épisodes, les jingles, le nombre maximal de clips et les durées. Le minimum est une cible selon les clips disponibles et leur durée connue ; le maximum interrompt la coupure. Sans personnalisation, le réglage général reste applicable, sauf si vous cochez **Ignorer les interludes généraux sur cette chaîne**.
- **Afficher le logo ou le nom** : choisissez le coin et l’opacité. Sans logo PNG (640 × 360 maximum, environ 67 ko), le nom de la chaîne sert d’habillage.
- **Commandes de lecture** : depuis **Direct**, mettez en pause, reprenez, avancez ou reculez du nombre de secondes choisi, recommencez ou changez d’épisode. Le décalage audio est mémorisé en millisecondes. Associez les touches de votre choix dans **Lecteur → Télécommande** ; les associations existantes ne changent pas automatiquement. En diffusion continue, revenir sur une chaîne rejoint le direct.
- **Historique local et reprise** : retrouvez les épisodes commencés dans **Direct → Continuer à regarder**. **Médiathèque → Historique** présente la progression, les dates et les statistiques par série et chaîne. Marquez un épisode vu ou non vu, ou effacez l’historique. Désactiver le suivi n’efface pas les données déjà enregistrées.
- **Limiter le temps de visionnage** : réglez séparément les minutes et les plages autorisées de semaine et de week-end, à l’heure locale du lecteur. Exemple : `08:00-11:00,16:30-20:00`. Fixez la remise à zéro et l’avertissement. Les pauses, les sauts et les interludes ne consomment pas le budget. À expiration, le lecteur passe en veille, éventuellement à la fin de l’épisode commencé. Le temps restant est visible dans **Direct**. Les dérogations de 15 ou 60 minutes sont temporaires et annulables dans **Diffusion**.

**Habillage par chaîne.** Choisissez Vintage 70, VHS 80, TV 90, Satellite 2000, Moderne ou Personnalisé. L’aperçu ne modifie pas la diffusion. Réglez la police et la couleur, ou laissez la saison choisir la couleur. Activez le logo pour faire pulser le PNG ou le nom. Le bandeau apparaît au changement de chaîne et avec Info. L’annonce du programme suivant utilise les 30 dernières secondes si la durée est connue.

Le jingle d’ouverture provient de `_breaks` et dure au maximum 15 secondes à l’ouverture de la chaîne. Le balayage et la recherche de fréquence sont des effets visuels. En l’absence de programme, choisissez la mire ou l’écran de fin et saisissez un message de 48 caractères au maximum. Désactivez le thème pour retrouver l’affichage habituel.

Après analyse, vous pouvez choisir une vidéo ou un fichier audio (WAV, MP3, FLAC, M4A, OGG) dans `_breaks` pour le jingle. Les fichiers audio ne passent pas pendant les interludes automatiques.

## 06 · Activer les douze options TV

Toutes sont **désactivées au départ**. Cochez une fonction pour voir son effet sur la mire. **Exemple affiché** permet de comparer les vues du guide, même décochées, ou de revenir à **Bandeau et volume**. Les programmes sont fictifs : l’aperçu ne commande pas la TV et ne connecte pas le service vocal.

**Appliquer les options TV** active sans redémarrage tous les choix en attente, y compris ceux des autres pages indiquées dans la confirmation. Ils sont conservés en changeant de page et restent indépendants du brouillon. **Recharger les options TV** permet de les abandonner après confirmation. Ce bouton relit aussi le statut de la voix.

| Option | Page de réglage | Utilisation |
| --- | --- | --- |
| Guide illustré | Lecteur → Affichage TV | 4 ou 6 chaînes par page. Affichez ou masquez le résumé de l’émission sélectionnée. |
| Mosaïque | Lecteur → Affichage TV | 4 ou 6 vignettes locales par page, avec le nom de la chaîne ou le titre de l’émission. Ce ne sont pas des flux vidéo simultanés. |
| Télétexte | Lecteur → Affichage TV | Palette classique ou ambre, texte normal ou agrandi. ↑ ↓ changent de chaîne dans le guide ; ← → feuillettent les résumés du programme en cours et du suivant. |
| En ce moment | Lecteur → Affichage TV | **En cours** ou `KEY_EPG` : programme de chaque chaîne. |
| À suivre au zapping | Lecteur → Affichage TV | Bandeau automatique avec le titre actuel et le suivant. |
| Choix d’épisode sur la TV | Lecteur → Affichage TV | **Épisodes** ou `KEY_F2` : choix dans la chaîne pointée. |
| Publicités et jingles | Programmes → Chaînes | Un clip local entre deux épisodes. |
| Profils CRT à distance | Lecteur → Image | **CRT** ou `KEY_F3` : changer temporairement le rendu. |
| Mode coucher | Lecteur → Veille | **Coucher** ou `KEY_F6` : programmer ou annuler la veille. |
| Création de chaînes mixtes | Programmes → Chaînes | Générer des listes à vérifier. |
| Détection des nouvelles vidéos | Médiathèque → Analyse | Double vérification automatique des changements. |
| Commande vocale à distance | Système → Intégrations | Pilotage vocal facultatif après configuration du compte. |

![Affichage TV : bandeau, volume et réglages](images/options.png)

## 07 · Afficher un guide illustré

Dans **Direct**, appuyez sur **Guide**, ou utilisez la touche attribuée sur la télécommande. Le menu apparaît sur le téléviseur. Si le guide illustré est activé et que les images sont prêtes, les vignettes apparaissent directement. Si le premier rendu dépasse 350 ms ou si le chargement échoue, le guide reste en mode texte jusqu’à sa fermeture pour éviter d’alterner entre les deux présentations. Fermez puis rouvrez le guide pour réessayer le rendu illustré. Le bouton **En cours** ouvre une autre vue : la liste des programmes par chaîne. Les flèches parcourent la mosaïque, **OK** ouvre la chaîne. Pour consulter ses épisodes sans zapper, placez-vous sur sa tuile puis appuyez sur **Épisodes**. Le menu se ferme après environ une minute sans interaction.

Essayez chaque vue sur la mire, même si elle est désactivée. Les réglages de chaque vue sont indépendants. Après application, **Guide** (`KEY_HOME`) parcourt uniquement les vues activées dans l’ordre du tableau, puis ferme le menu.

Le guide et la mosaïque adaptent la taille des vignettes au nombre de chaînes par page : 2 × 2 pour quatre, 3 × 2 pour six. Le compteur indique la page. Les détails sous la sélection et la barre de progression utilisent les informations disponibles sur le lecteur.

![Exemple Studio calculé avec le moteur de rendu de la TV et des vignettes de démonstration](images/guide-preview.png)

![Mosaïque TV avec les illustrations des six chaînes de démonstration](images/mosaique.png)

**Mettre ses propres illustrations.** Placez `tile.jpg` ou `tile.png` près de la vidéo, dans le dossier de saison ou de série. Le lecteur cherche d’abord près de l’épisode, remonte dans la bibliothèque puis essaie le dossier de la chaîne. Cela permet d’avoir des illustrations différentes sur une chaîne mixte. Sans fichier admissible, une vignette numérotée est produite localement.

```text
/srv/nostalgiabox/media/
├── Videos/
│   └── Premier.mp4
├── Horizons/
│   ├── tile.jpg
│   └── Saison 1/
│       ├── 01 - Le grand départ.mp4
│       └── 02 - Tous à bord.mp4
├── Archives/
│   └── Voyages/
│       └── Carnet de route.mp4
└── _breaks/
    └── Jingle.mp4
```

Utilisez par exemple une image paysage 1 280 × 720, avec le sujet au centre. Les images trop volumineuses (plus de 8 Mio, plus de 8 388 608 pixels ou un côté supérieur à 8 192 pixels) et les liens symboliques sont écartés. Aucun téléchargement d’affiche n’est requis.

## 08 · Voir ce qui passe maintenant

**En cours** affiche la liste des chaînes avec le programme actuel ou celui que vous retrouveriez en les sélectionnant. La ligne active indique la chaîne regardée. Avec les flèches, choisissez une autre ligne puis **OK** pour zapper. Utilisez **Retour** pour fermer sans changer de chaîne.

![Guide TV des programmes en cours](images/direct.png)

Le guide est construit à partir de vos vidéos. Ce n’est pas un guide des chaînes hertziennes ni un fichier EPG fourni par Internet. **Reprise par chaîne** retrouve le point mémorisé. **Diffusion continue simulée** calcule l’émission à partir de l’horloge ; tant que la durée d’un fichier n’a pas été mesurée, c’est une estimation.

**Au zapping**, activez **À suivre au zapping** pour lire le titre actuel et le suivant. L’aperçu ne consomme pas un épisode de la liste aléatoire. Un changement manuel, un horaire ou une nouvelle grille peut modifier ce qui sera réellement diffusé. Les bandeaux sont distincts du guide et des touches de volume.

**Dépannage rapide.** Si **En cours** ne répond pas, vérifiez que cette option précise est cochée, que la TV est réveillée et que la transition est terminée. Dans une VM en profil `headless`, la vidéo est décodée sans surface d’affichage : la capture de vidéo seule ne permet pas de voir le guide.

## 09 · Sélectionner un épisode sur la TV

1. Activez **Choix d’épisode sur la TV**. Depuis la lecture normale, **Épisodes** affiche les titres de la chaîne courante. Depuis un guide, le bouton utilise la chaîne surlignée, même si ce n’est pas celle que vous regardez.
2. Montez ou descendez pour choisir un titre. Utilisez gauche ou droite pour passer d’une page à l’autre si la liste est longue. **OK** démarre l’épisode choisi. **Retour** revient au guide parent ou à la lecture.
3. Si le lecteur indique « Épisode indisponible », vérifiez le support et les exclusions. Dans **Médiathèque → Analyse**, actualisez les dossiers puis enregistrez. Un épisode absent n’est pas remplacé par un chemin arbitraire.

![Sélecteur d’épisodes sur la TV, avec le titre actif surligné](images/episodes.png)

**Publicités et jingles.** Déposez vos clips courts dans `_breaks` sous la racine média. Après actualisation, vérifiez le compteur de clips dans **Programmes → Chaînes**, activez **Publicités et jingles** et appliquez. À la fin naturelle d’un épisode, le lecteur intercale un clip, puis lance l’épisode prévu. Les clips passent à tour de rôle. Il n’y a pas d’insertion à chaque zapping ni de régie publicitaire externe. Une coupure bloquée est limitée à cinq minutes.

**Mode coucher.** Appuyez sur **Coucher**. Si l’épisode a au plus 25 minutes à jouer, la veille est préparée pour sa fin. Sinon, ou si la durée est inconnue, le délai est de 15 minutes au plus. La fin naturelle peut déclencher une veille plus tôt. Un second appui annule la minuterie. Elle reste active pendant un changement de chaîne ; elle n’éteint pas Linux.

## 10 · Enregistrer les touches de la télécommande IR

L’apprentissage concerne les codes de touches Linux d’un **récepteur dédié** configuré sur la box, par exemple un FLIRC. Il ne reprogramme pas le récepteur et n’enregistre pas les signaux infrarouges bruts. Si deux boutons émettent le même code, attribuez-leur d’abord deux codes distincts dans le récepteur.

**Aucun code reçu ?** Testez une touche connue, puis relancez l’écoute pour le nouveau bouton. Si seul ce dernier reste silencieux, programmez-le dans le logiciel FLIRC sur une touche clavier libre avant de recommencer. Pour obtenir OK directement avec les réglages par défaut, sélectionnez **Entrée** dans FLIRC puis appuyez sur ce bouton. N’effacez pas le reste des associations. Si aucun bouton ne répond, vérifiez que le récepteur est ouvert. Une touche reçue (`KEY_…` ou `BTN_…`) sans action apparaît provisoirement dans la liste ; elle n’est mémorisée qu’après enregistrement.

**Si un bouton ne donne rien.** Testez une touche connue, puis le nouveau bouton, avec une écoute distincte pour chacun. Si seul le nouveau est invisible, associez-le dans le logiciel du récepteur USB : cliquez sur une touche clavier libre, puis appuyez sur le bouton physique. Pour valider, choisissez Entrée (`KEY_ENTER`). Gardez les associations existantes : utilisez l’apprentissage manuel, sans réinitialiser le récepteur. Rebranchez le récepteur, vérifiez qu’il est ouvert et relancez l’écoute. Saisir un code dans Studio ne programme pas le récepteur.

**OK / Valider.** Dans **Lecteur → Télécommande**, cliquez sur **Écouter une touche**, appuyez sur un bouton libre, choisissez **OK / Valider** et cliquez sur **Enregistrer la touche**. Ne choisissez pas la touche de veille.

**Guide TV et association.** Activez **Guide illustré** dans **Lecteur → Affichage TV**. Dans **Lecteur → Télécommande**, choisissez **Muet** (par défaut), **Info** ou **Désactivé**, puis **Enregistrer le raccourci**. Pendant la lecture, hors menus, maintenez la touche trois secondes puis relâchez pour ouvrir le Guide. Un appui bref sur Muet coupe ou rétablit le son. En veille, le même appui long ouvre l’association. Sur l’écran de choix du rôle, il valide le choix. Si le récepteur émet plusieurs clics au lieu d’un maintien, affectez un bouton libre à **OK / Valider**.

**Affectations** affiche une ligne par code reconnu, même sans personnalisation. « 0 Studio · 0 YAML · 57 par défaut » signifie que 57 codes clavier ont une action par défaut, pas que 57 boutons ont été détectés. Les associations bouton infrarouge → code clavier restent dans le récepteur programmable. **Afficher les codes par action** permet de les regrouper par fonction. Le filtre `keyboard_name_filter` sélectionne le récepteur ; il ne décrit pas ses boutons physiques. Une affectation **Studio** est prioritaire sur `input.key_overrides` (**YAML**), puis sur l’action **Par défaut**. Pour identifier un bouton sans le modifier, utilisez **Écouter une touche** et ne cliquez pas sur **Enregistrer la touche**.

**Veille / réveil** suspend ou reprend la lecture sans éteindre la machine. Recherchez « veille » pour voir les codes associés. Avec le volume du lecteur, si `power_off_on_min_volume` est actif et `power_off_command` vide, appuyer de nouveau sur **Volume −** à zéro hors mode muet met aussi Studio en veille. Une commande d’arrêt système configurée localement peut changer ce comportement. **Quitter le lecteur** n’est pas une extinction de Linux.

**Éteindre l’appareil (option FLIRC).** Si la carte affiche « Éteindre la box », maintenez une touche affectée à la veille pendant **3 secondes**, relâchez au message puis faites un **appui bref sur la même touche dans les 10 secondes**. Fermez d’abord le guide ou la mosaïque. Attendez l’apparition du compte à rebours. Sans message sur la TV, ne confirmez pas. Une autre touche ou l’expiration annule la demande. Pour un essai sans extinction, laissez simplement expirer le message. Ni la commande web ni le HDMI-CEC ne peuvent confirmer. L’appui bref reste la veille ou le réveil ; un arrêt complet nécessite un moyen de redémarrer la machine.

1. Ouvrez **Lecteur → Télécommande**. Vérifiez l’état du récepteur. Cliquez sur **Écouter une touche**, puis appuyez une seule fois sur le bouton dans les **15 secondes**. La touche captée n’exécute pas son ancienne action pendant l’apprentissage. **Annuler l’écoute** arrête la demande.
2. Vérifiez **Code Linux**. Par exemple, utilisez `KEY_F4` pour un bouton libre. Si le code est connu, saisissez-le manuellement. Choisissez **Action sur la TV** → **Guide illustré** et cliquez sur **Enregistrer la touche**. Activez aussi l’option correspondante.
3. Testez le bouton. Dans **Affectations**, **Modifier** reprend la ligne ; **Rétablir** retire la personnalisation et rend la fonction de base. L’action **Désactiver** neutralise la touche. Les affectations restent après redémarrage.

![Exemple de personnalisation de KEY_F4 en Guide illustré](images/telecommande.png)

En dehors des menus, les flèches haut/bas changent de chaîne et gauche/droite règlent le volume. Dans un menu, elles déplacent la sélection. `KEY_OK` et `KEY_ENTER` valident ; `KEY_BACK` revient en arrière ou rappelle la dernière chaîne. Évitez les touches de sortie `KEY_ESC` et `KEY_Q` pour les fonctions courantes.

Si **Écouter** est indisponible, contrôlez `keyboard_name_filter` ou `keyboard_devices`, les droits du compte sur le récepteur et le module `evdev`. Le code reçu expire côté lecteur après 30 secondes ; seule une affectation explicitement enregistrée devient permanente.

**Exporter** sauvegarde uniquement les affectations personnalisées de Studio dans `nostalgiabox-ir.json`. Ce n’est ni une copie du récepteur, ni une sauvegarde du fichier YAML. Avant d’**Importer**, exportez vos réglages actuels. Vérifiez les changements proposés : confirmer remplace les affectations Studio ; une touche omise revient à sa définition YAML ou par défaut.

## 11 · Régler l’image et les profils CRT

Dans **Lecteur → Image**, choisissez **Sans CRT · couleurs d’origine**, **Tube doux**, **Arcade**, **Cassette VHS**, **Noir et blanc**, **Cinéma 35 mm**, **Dessin animé** ou **Télé portable**. Chaque profil règle les effets et les couleurs, sans toucher au format ni aux transitions. La mire est indicative : le téléviseur ne change qu’après **Enregistrer le brouillon**. **Cadrer en 4:3** conserve les proportions en ajoutant des bandes.

La courbure et les coins dessinent le tube ; le vignettage assombrit les bords. Réglez séparément les lignes de balayage, les phosphores RVB, le halo, le flou, le grain et le décalage des couleurs. Ajustez ensuite luminosité, contraste, saturation, gamma et teinte. Pour un appareil peu puissant, commencez sans effet et montez progressivement. Désactiver le tube garde les valeurs.

En haut de **Lecteur → Affichage TV**, l’écran réagit à la police, à la couleur du texte et des points de volume éteints, et au halo. Cliquez sur **Bandeau**, **Volume et message** ou **Zapper** pour tester les durées ; zéro seconde garde le bandeau ou le volume affiché. **Vue fixe** réunit le bandeau et le volume. Les guides sont générés avec le moteur TV et des programmes fictifs. L’animation des effets et les textes restent des simulations, pas des captures du téléviseur.

**Polices rétro incluses.** Dans **Lecteur → Affichage TV**, choisissez une police et comparez le bandeau, les chiffres et le volume sur l’aperçu hors ligne.

- **Arcade et pixels** : Press Start 2P, Silkscreen, Jersey 10 et Tiny5.
- **Terminal et VHS** : VT323 et Share Tech Mono.
- **Génériques** : Audiowide, Faster One et Rubik Mono One.
- **Manuscrites et groovy** : Pacifico, Lobster et Modak.
- **Lignes, relief et contours** : Monoton, Bungee Inline, Bungee Shade et Bungee Outline.

Le menu ne propose que les polices disponibles sur le lecteur. Les polices privées déjà reconnues restent utilisables. Le navigateur reçoit des aperçus en image, jamais les fichiers de police. Si une police privée sélectionnée disparaît, le lecteur revient à VT323 au démarrage sans perdre vos chaînes.

Les polices rétro et leurs licences SIL OFL 1.1 figurent dans `nostalgiabox/assets/fonts/`. Les fichiers proviennent de [Google Fonts](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl), avec la [version statique de Tiny5](https://github.com/google/fonts/tree/f265cc2d8e08067dac782ba633458b97661ab85d/ofl/tiny5) pour le rendu TV.

Dans **Lecteur → Affichage TV**, choisissez la transition **Sans effet**, **Neige** ou **Parasites numériques**, sa durée et le maintien de l’image sans effet. Dans **Image**, **Réinitialiser aussi le format et les transitions** remet les effets, les couleurs, le cadrage et les transitions à leur valeur de départ dans le brouillon. Vérifiez les deux pages avant d’enregistrer.

**Profils CRT à distance** fait défiler temporairement Tube doux, VHS, Sans filtre puis Studio. Une modification dans Studio ou la désactivation de l’option rend le réglage enregistré. Ce raccourci ne remplace pas le profil permanent ni la sortie audio.

![Image : mire, préréglages, cadrage et filtres du tube](images/image.png)

## 12 · Régler la lecture, le son et le réseau

**Lecteur → Lecture.** Choisissez la chaîne de départ et, en mode reprise, la priorité éventuelle à la dernière chaîne mémorisée. Les modes sont **Reprise par chaîne**, **Départ décalé** et **Diffusion continue simulée**. Les décalages minimum et maximum s’appliquent aux nouveaux épisodes hors reprise et diffusion continue. Dans **Programmes → Chaînes**, laissez la graine vide pour changer de mélange à chaque démarrage.

**Lecteur → Son et sous-titres.** Réglez volume de départ, pas de volume, sortie, piste audio préférée et sous-titres selon les pistes disponibles. Testez **Automatique** après changement de matériel. Dans **Lecteur → Veille**, la veille à volume minimum requiert un appui supplémentaire à zéro sur la télécommande. Une ancienne commande d’arrêt système configurée localement peut rester prioritaire. Sous **Lecteur → Affichage TV**, choisissez police, couleurs, halo et durée des messages.

**Lecteur → Lecture.** Ajustez le cache en secondes et sa limite mémoire. Le préchargement du suivant concerne la reprise. La relance après blocage et l’intervalle de sauvegarde sont séparés. Dans **Médiathèque → Analyse**, **Inclure les sous-dossiers** et les extensions s’appliquent à toutes les chaînes. Vérifiez qu’aucune ne devient vide.

**Système → Sauvegardes → Configuration portable.** En administration, enregistrez le brouillon et les options TV puis choisissez **Exporter la configuration**. Sur le nouveau lecteur, préparez les médias et passez en veille. Avec **Importer et prévisualiser**, vérifiez les noms des chaînes et les options avant de confirmer. **Aperçu avant le dernier import** permet de revenir aux réglages d’avant l’import. Voir le [périmètre du transfert](MIGRATION.md).

![Export et import des réglages Studio](images/backups.png)

**Restaurer la version précédente** annule seulement une édition locale des chaînes, des horaires et des réglages du lecteur. Cette opération peut changer le programme en cours. Elle ne modifie ni le logiciel, ni les fichiers vidéo, ni les touches, ni les options TV, ni les clés.

![Lecteur : démarrage, cache et sauvegarde des positions](images/settings.png)

**Système → Réseau**. Administrateur : choisissez une carte Ethernet ou Wi-Fi, puis DHCP ou IPv4 fixe. En mode fixe, indiquez une adresse privée libre, le masque, éventuellement la passerelle et les DNS. La métrique règle la priorité des routes.

- **Accès HTTPS automatique**. Pour écouter sans dépendre du Wi-Fi, utilisez `NBX_BIND=auto` plutôt qu’une adresse fixe. Studio suit les IPv4 privées des cartes Ethernet et Wi-Fi actives, même après un changement de bail. Conservez les restrictions `NBX_ALLOW`. Réservez les adresses et incluez-les dans le certificat : celui-ci ne se régénère pas automatiquement.
- **Accès HTTPS supplémentaire** : depuis l’adresse principale, choisissez une autre carte active et confirmez. Réservez son adresse sur le routeur et vérifiez le certificat pour les deux IP. Les clients autorisés restent les mêmes. Conservez la connexion principale : elle reste nécessaire au démarrage du panneau. Un changement de bail ne transfère pas automatiquement l’accès à une nouvelle adresse.
- **[IPv4](INSTALLATION.md)**. Faites l’essai hors lecture, avec un accès de secours. La carte se reconnecte : vérifiez la nouvelle adresse et le certificat avant de confirmer dans les 120 secondes. Sans confirmation, le service tente de rétablir la configuration précédente. Le bail DHCP peut changer.

## 13 · Suivre la lecture et les nouvelles vidéos

**Système → Informations** se rafraîchit toutes les cinq secondes lorsque l’onglet est visible. **Actualiser** demande un relevé immédiat. Le haut indique l’émission et sa progression pendant la lecture. Cette consultation ne réveille pas le lecteur. Un tiret indique une mesure indisponible, pas une valeur nulle.

**Bibliothèque** totalise les épisodes des chaînes : une vidéo partagée par plusieurs chaînes peut donc compter plusieurs fois. Comparez la définition, le format, le décodage, le tampon et les images perdues. Sur une source réseau qui saccade, comparez le même fichier en local avant d’augmenter le cache. Les capteurs disponibles dépendent de la carte et du système. **Montage externe** ne garantit pas que chaque NAS répond ; consultez **Stockage** pour le détail.

![Relevé de lecture, des chaînes, de la machine, des connexions et des versions](images/information.png)

**Médiathèque → Analyse → Détection des nouvelles vidéos.** Une fois cette option activée, le lecteur compare deux analyses stables à environ une minute d’intervalle avant d’appliquer un changement. Laissez la copie se terminer. Les listes manuelles restent fixes et l’option ne crée pas de chaîne pour chaque nouveau dossier. Un partage manquant ne doit pas vider une chaîne en cours. Si l’éditeur était déjà ouvert, rechargez-le après avoir sauvegardé votre brouillon.

Pour un résultat immédiat, lancez **Médiathèque → Analyse → Actualiser les dossiers**, vérifiez les titres puis **Enregistrer le brouillon**. Laissez 15 secondes entre deux demandes. Les formats reconnus sont MP4, MKV, AVI, M4V, MOV, WebM, MPG, MPEG et TS, sous réserve du filtre d’extensions et du décodeur. Placez les fichiers dans un sous-dossier de la racine. Le catalogue accepte jusqu’à 30 000 entrées parcourues sous les dossiers de premier niveau et 16 niveaux supplémentaires. Au-delà, réduisez la racine ou répartissez les collections avant de relancer la recherche.

### Retrouver ou corriger un film

Dans **Médiathèque → Catalogue**, chaque vidéo occupe une ligne. Le titre, l’année et le numéro d’épisode sont déduits du nom si possible. Les extraits et les différentes résolutions restent accessibles. Filtrez par année, genre ou état de la fiche. Dans **Fiche → Fichier**, vous pouvez vérifier le nom complet avant d’apporter une correction. Une correction est locale : elle ne renomme pas la vidéo et ne change pas la grille horaire.

Une fiche peut recevoir une affiche JPEG (64 Kio maximum). Vider le cache des affiches préserve les fiches et les fichiers vidéo. En cas de source indisponible, le dernier catalogue connu sert à la consultation, pas à la lecture. Studio n’interroge ni TVDB ni IMDb.

**Fiches automatiques** → **Activer** : confirmez une seule fois les recherches en ligne. Aucun compte n’est obligatoire. Le lecteur traite les vidéos déjà indexées puis les nouveaux fichiers après analyse, même navigateur fermé. Pour détecter les ajouts sans intervention, activez aussi **Détection des nouvelles vidéos**. La passerelle envoie le titre déduit, l’année et le numéro d’épisode quand ils sont connus, jamais le chemin complet ni la vidéo. Un titre déduit peut venir du nom du dossier. Désactiver les recherches conserve les fiches et ne rappelle pas une requête déjà partie.

Les extraits reconnus, les sources hors ligne et les fiches déjà enregistrées sont exclus. Les résultats incertains restent sans modification ; les erreurs temporaires sont réessayées. Le filtre **Fiches automatiques** distingue les résultats enregistrés automatiquement des corrections manuelles. Les champs et la langue dépendent de la source. **Fiches incomplètes** permet de repérer les vidéos auxquelles il manque le résumé ou le genre. Pour corriger une fiche, modifiez-la et enregistrez-la : elle ne sera pas remplacée par un traitement ultérieur.

**Sources sans clé.** Pour un film, [Wikidata](https://www.wikidata.org/) fournit des données structurées en français (CC0), dont une description souvent courte, sans affiche. Pour un épisode, [TVmaze](https://www.tvmaze.com/) fournit selon disponibilité le titre, le résumé parfois en anglais, la date, la durée, le genre et une affiche de série. Les textes TVmaze sont convertis en texte brut et peuvent être raccourcis ; données et adaptations sont sous [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). La référence de la fiche indique la source. Une année connue doit correspondre. Sinon, seul un titre unique parmi les correspondances exactes est accepté. Pour une série, indiquez aussi la saison et le numéro, par exemple `Sherlock (2010)/Saison 1/02 - Le Banquier aveugle.mp4` ou `Sherlock.S01E02.mp4`.

**TMDB est facultatif.** Si une clé est présente, Studio essaie d’abord TMDB. Dans le catalogue, **Langue des fiches TMDB** définit la langue des prochaines recherches manuelles et automatiques pour tous les utilisateurs du lecteur. Le français est utilisé par défaut. Les fiches existantes ne sont pas réécrites. Pour changer la langue d’une fiche existante, relancez une recherche manuelle et vérifiez le résultat avant de l’enregistrer. Certaines traductions peuvent manquer chez le fournisseur. Les classifications d’âge restent françaises. En haut du **Catalogue**, ouvrez **TMDB · ajouter une clé API**. Avec un accès administrateur, saisissez la clé API v3 ou le jeton de lecture TMDB puis choisissez **Enregistrer la clé**. La valeur reste sur le lecteur et ne s’affiche plus. L’enregistrement ne vérifie pas la clé en ligne. **Retirer la clé** conserve les fiches. Si la clé est gérée par le système, elle est prioritaire et seul l’administrateur système peut la changer.

Dans la fiche, **Titre de recherche TMDB** et **Année (facultative)** reprennent les valeurs de la fiche sans les modifier. Choisissez **Film** ou **Série**. Pour un épisode, vérifiez son numéro dans la fiche (par exemple `S01E03`) et utilisez l’année de première diffusion de la série. Cliquez sur **Rechercher sur TMDB** ou appuyez sur **Entrée** dans un champ de recherche. Sans résultat, le titre est sélectionné : corrigez-le ou effacez l’année, puis appuyez de nouveau sur **Entrée**.

Un seul résultat préremplit la fiche et charge l’affiche si elle est disponible. S’il y en a plusieurs, cliquez sur celui qui convient. Les champs et l’affiche modifiés à la main depuis l’ouverture de la fiche sont conservés. Si les détails sont indisponibles, choisissez un autre résultat ou relancez la recherche. Vérifiez les informations, puis cliquez sur **Enregistrer la fiche** pour les conserver. L’application aux autres épisodes reste facultative.

Ouvrir une fiche ne lance pas de recherche. Sans activation des fiches automatiques, actualiser les dossiers ne fait aucune requête aux fournisseurs. Vous pouvez toujours renseigner les champs manuellement sur une box dont la base locale est disponible.

## 14 · Monter un NAS ou retrouver le disque USB

**Médiathèque → Stockage** indique les **montages détectés par le lecteur** dans le dossier des médias : chemin local, type (par exemple SMB/CIFS) et mode de montage. Un partage déjà monté par Linux reste utilisable même sans profil Studio. Seuls les **profils gérés** permettent d’agir sur un support. Pour revoir l’état, cliquez sur **Actualiser**. La préparation initiale se fait sur la machine : voir [politique et droits](MAINTENANCE.md). L’interface ne demande pas le mot de passe du NAS.

1. Sur la carte du profil, vérifiez la source et la destination. Cliquez sur **Monter** et confirmez. Attendez **Monté en lecture seule**. Si un point est déjà occupé ou non conforme, ne forcez pas son démontage.
2. Actualisez les dossiers dans **Médiathèque → Analyse**, puis ouvrez le nom du profil dans **Programmes → Chaînes**. Sélectionnez sa sous-arborescence, enregistrez et lancez un titre. Monter le disque ne l’associe pas automatiquement à une chaîne.
3. Sur un profil USB autorisé, choisissez **Activer la reconnexion**. La préférence est conservée pour l’identifiant et l’UUID du volume. L’agent vérifie sa présence au démarrage puis environ toutes les 15 secondes. Pour actualiser aussi les titres, activez séparément **Nouvelles vidéos**.
4. Avant retrait, mettez le lecteur en veille et attendez la fin des analyses. **Désactiver la reconnexion** → **Démonter** → attendez la confirmation. Si le support est occupé, arrêtez la lecture qui le retient. Un autre disque n’est pas automatiquement accepté à la place du précédent.

Si l’assistant de sources a été activé à la place des profils classiques, choisissez un support autorisé, testez la lecture, puis indiquez un nom et un mode de connexion. Retirer une configuration ne supprime pas les vidéos. Un montage géré par le système et accessible en écriture à l’hôte ne peut pas être démonté par Studio, même si le lecteur le voit en lecture seule.

Avec l’assistant, **Monter** sur un disque USB autorisé vérifie la lecture et enregistre la source en mode manuel. Un partage système autorisé et protégé peut être monté ou démonté sans l’ajouter à Studio. Un volume simplement détecté reste en consultation seule.

![Cartes des profils de démonstration SMB, NFS et USB](images/storage.png)

L’agent n’installe pas de partage serveur et ne formate pas les supports. En VM, vérifiez le transfert USB. Un profil absent est différent d’un support absent : le premier relève de la politique, le second du matériel ou de la connexion.

## 15 · Mettre à jour sans confondre les opérations

**Système → Mises à jour → Lecteur.** La version et le mode d’installation concernent le lecteur en cours. Une copie sans dépôt Git se met à niveau par déploiement d’une nouvelle archive, en préservant la configuration et les données. Un clone présent ailleurs ne met pas à jour cette copie.

**Consulter les branches et releases GitHub.** Le dépôt proposé est `Flobul/NostalgiaBox-Studio`. Si GitHub le signale privé ou introuvable, Studio ne bascule pas automatiquement sur un autre projet. Choisissez un dépôt puis lancez la consultation. Sélectionnez une branche pour voir la date de son dernier commit, même sans release. Les releases sont communes au dépôt. Cette consultation n’installe rien et n’autorise pas un nouveau profil de mise à jour.

**Attention : installer le projet d’origine `landonbtw/NostalgiaBox` à la place de Studio supprime l’interface web.** Le consulter ne modifie pas le lecteur.

**Profils Git.** Sélectionnez **Dossier du clone**, **Dépôt HTTPS** et **Branche source** parmi les combinaisons approuvées. Pour votre fork, ajoutez le profil dans `/etc/nbx-maint/policy.json` comme expliqué dans [Maintenance](MAINTENANCE.md). **Vérifier la version** compare les révisions sans remplacer les fichiers du lecteur. Contrôlez les identifiants et le nombre de commits. **Appliquer cette version** exige une confirmation. Un clone modifié ou un historique divergent est refusé. Après succès, redémarrez localement le lecteur pour charger la nouvelle version. Le panneau et les composants privilégiés restent séparés.

**Système d’exploitation.** Le nombre de mises à jour connues provient des données locales. **Détails techniques** regroupe leur date, les versions et la liste des paquets. En mode **Consultation uniquement**, Studio ne peut rien installer. Sinon, cliquez sur **Rechercher les mises à jour** pour obtenir une proposition sans rien installer. Vérifiez le résultat puis confirmez **Appliquer les mises à jour Linux**. Des services peuvent redémarrer : laissez le lecteur allumé. Studio ne redémarre pas la machine automatiquement.

Un seul travail à la fois. Un aperçu est valable au maximum dix minutes, pour une seule confirmation. Si la connexion tombe, utilisez **Actualiser** pour vérifier ce qui a réellement abouti avant de recommencer. Même sans l’agent, **Image de la TV** fonctionne avec la clé administrateur.

![Mises à jour, sélection du fork et véritable capture JPEG ; APT désactivé dans cet exemple](images/updates.png)

## 16 · Intégrations et dépannage

**Voix.** Le pont Google Home passe par Sinric Pro, un service externe facultatif. Configurez d’abord l’appareil TV, le module et les trois clés locales selon [Intégrations](INTEGRATIONS.md). Dans **Système → Intégrations**, cochez ensuite l’option, appliquez et confirmez la connexion. Associez le compte dans Google Home. Pour tester, demandez un volume précis puis observez **Zapper**. Le lecteur prend aussi en charge la veille, le réveil, la sourdine et les chaînes numérotées. La disponibilité des formulations dépend du service.

**Pilotage externe.** Ouvrez **Système → Intégrations → API locale**. L’adresse de votre lecteur et les exemples HTTP, Jeedom (bloc PHP de scénario) et Home Assistant (commande REST et `secrets.yaml`) y figurent. Le bouton **Télécharger le kit Jeedom** fournit le client PHP et le certificat public. Transférez à part la clé de pilotage indiquée par `LoadCredential=automation:` sur le lecteur (par exemple `/etc/nbxweb/jeedom.token`), jamais la clé d’administration. Faites reconnaître le certificat HTTPS du lecteur par votre serveur domotique. Commencez par `GET /api/state` avant d’envoyer `POST /api/command` : l’exemple de volume remet le son à 25 %. Les commandes `mute` et `standby` inversent l’état ; après un délai dépassé, relisez-le avant de réessayer. Ce droit ne permet ni de modifier les chaînes, ni de prendre une capture, ni de lancer une mise à jour. Voir [Intégrations](INTEGRATIONS.md).

| Symptôme | Action à essayer en premier |
| --- | --- |
| Aucun accès depuis le téléphone | Vérifier l’IP de la box, le port, le certificat et la liste des clients admis. La configuration initiale n’écoute que sur la boucle locale. |
| Clé refusée ou accès limité | Utiliser la clé admin. Ne pas la coller dans l’URL. Après renouvellement, se reconnecter. |
| Dossier absent | Vérifier le point de montage, les droits du lecteur et la racine. Terminer le brouillon, puis actualiser les dossiers. |
| Enregistrement refusé | Vérifier les numéros, les jours, les exclusions et les chaînes vides. En cas de conflit, noter le brouillon avant de recharger. |
| Aucune capture | Réveiller le lecteur, lancer un programme, attendre la fin de la transition. Le profil sans écran peut fournir la vidéo seule. |
| Une touche ne réagit pas | Vérifier le récepteur, son code Linux et l’option TV associée. Essayer la même commande depuis Zapper. |
| Maintenance indisponible | Vérifier l’agent, ses droits et sa politique locale, puis **Réessayer**. Les autres onglets n’en dépendent pas. |
| Un réglage a disparu | Vérifier quelle page l’enregistre et si une autre session a sauvegardé. Consulter **Système → Sauvegardes** avant de remplacer les données. |

**Avant une migration**, sauvegardez séparément la configuration, les positions, les affectations IR, les profils et les médias. La procédure complète est dans [Migration](MIGRATION.md).
