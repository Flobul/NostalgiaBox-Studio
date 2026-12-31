# Google Home et Jeedom

**Français** · [English](INTEGRATIONS.en.md) · [Deutsch](INTEGRATIONS.de.md) · [Español](INTEGRATIONS.es.md) · [Italiano](INTEGRATIONS.it.md) · [Nederlands](INTEGRATIONS.nl.md) · [Português](INTEGRATIONS.pt.md)

[Guide](GUIDE.md) · [Installation](INSTALLATION.md) · [Maintenance](MAINTENANCE.md)

Les deux intégrations sont indépendantes. Le panneau web, les dossiers locaux et la télécommande fonctionnent sans elles. Un ordre vocal ou Jeedom commande le **lecteur**, pas l’alimentation secteur de l’écran.

## Google Home via Sinric Pro

**Ce qui sort du réseau.** L’option, désactivée au départ, ouvre une connexion au service Sinric Pro. Elle n’embarque ni microphone ni reconnaissance vocale locale. Aucun port de la box n’est à ouvrir sur Internet. Le SDK choisi est `sinricpro` 6.0.0 (Python 3.10 minimum).[6]

1. Dans Sinric Pro, créez un appareil **TV** et donnez-lui un nom distinct, par exemple « Télé rétro ». Relevez son identifiant et les deux clés de l’application. Ne publiez pas ces valeurs.
2. Sur la machine qui exécute Studio, vérifiez l’interpréteur puis installez l’extension voix sous le compte du lecteur, depuis la copie de confiance. Faites-le lors d’un arrêt planifié, pas au milieu d’une lecture.

```sh
cd /opt/nostalgiabox
sudo -u nostalgiabox -H .venv/bin/python -c 'import sys; assert sys.version_info >= (3,10)'
sudo -u nostalgiabox -H .venv/bin/python -m pip install -e '.[studio,voice]'
sudo -u nostalgiabox -H .venv/bin/python -c 'from sinricpro import SinricProTV'
```

3. Sur la box, créez ou modifiez `/etc/nostalgiabox/voice.env` avec un éditeur local, propriétaire `root:root`, droits `0600`. Remplacez les trois valeurs dans le fichier, pas dans la ligne de commande. Ne copiez aucune clé dans le navigateur, les journaux ou Git.

```ini
SINRICPRO_APP_KEY=REMPLACER_PAR_LA_CLE_APPLICATION
SINRICPRO_APP_SECRET=REMPLACER_PAR_LE_SECRET_APPLICATION
SINRICPRO_DEVICE_ID=REMPLACER_PAR_IDENTIFIANT_TV
```

4. Lancez `sudo systemctl restart nostalgiabox.service` pour relire l’environnement. Dans **Système → Intégrations**, cochez **Google Home via Sinric Pro** → **Appliquer les options TV** → confirmez la connexion externe. **Recharger les options TV** doit ensuite indiquer « connectée ».
5. Dans Google Home, ajoutez un appareil tiers compatible Google Home, recherchez **Sinric Pro**, associez le même compte, puis placez la TV dans la bonne pièce. Les intitulés de l’application varient suivant sa version.[4][11]
6. Commencez par un réglage vérifiable : « Règle le volume de Télé rétro à 20 % ». Contrôlez le résultat dans **Zapper**. Testez ensuite la veille et le réveil. La prise en charge des formulations et des commandes de chaîne dépend du service et de la langue.

Le pont comprend marche/veille, niveau absolu et variation de volume, sourdine, chaîne **par numéro** et déplacement relatif entre chaînes. Un ordre de volume ou de chaîne ne réveille pas la TV. Les actions reçues sont filtrées et traitées dans la boucle du lecteur ; aucune commande de maintenance n’est exposée. Un succès local du SDK n’atteste pas l’association de votre compte.

| Indication | Vérification |
| --- | --- |
| Clés à renseigner | Noms exacts, identifiant du bon appareil, droits du fichier ; redémarrer le lecteur après modification. |
| Module à installer | Vérifier Python et l’import dans `/opt/nostalgiabox/.venv`, pas dans le Python du terminal. |
| Connexion en cours ou impossible | Vérifier la connexion sortante, l’heure, les certificats et l’état du service. Corriger la cause, désactiver puis réactiver l’option. |
| Connectée mais aucune action | Vérifier la maison, la pièce, le compte associé et le numéro de chaîne. Essayer d’abord depuis l’application. |

**Désactiver** : décochez l’option et appliquez. Pour un retrait définitif, dissociez le service chez Google, révoquez les clés dédiées chez Sinric Pro et retirez les valeurs du fichier local avant de redémarrer. Le compte du lecteur a accès aux clés de voix en mémoire : n’autorisez qu’un fork vérifié à exécuter ce code.

## Jeedom : télécommande locale

Le [client PHP](../integrations/jeedom/NostalgiaBox.php) utilise PHP 7.4 ou supérieur avec cURL et JSON. Il envoie des requêtes HTTPS locales : `GET /api/state` lit l’état, `POST /api/command` agit sur la lecture. Pas besoin de Google Home ni d’ouvrir un port Internet.

### Sur le mini-PC qui lit les vidéos

1. `NBX_ALLOW` est la liste des adresses **sources** autorisées par le service `nbxweb`. Ce n’est ni une clé, ni un champ à créer dans Jeedom. Si l’adresse de Jeedom est déjà couverte, ne changez rien. Sinon, conservez les entrées existantes et ajoutez uniquement son IPv4 suivie de `/32` (par exemple `,192.0.2.21/32`) dans la configuration active du service. Selon l’installation : `/etc/nostalgiabox/studio.env` ou un complément de `nbxweb.service` comme `90-lan-access.conf`. Après une modification d’unité, rechargez systemd ; ne redémarrez `nbxweb` que si nécessaire.
2. La **clé de pilotage** appartient au lecteur. Ce n’est ni la clé API Jeedom, ni la clé d’administration du Studio, ni un code d’association. Pour repérer les chemins réellement utilisés, sans afficher les secrets :

```sh
systemctl cat nbxweb.service | grep -E '^LoadCredential=(automation|cert):/'
```

La ligne `LoadCredential=automation:` indique le fichier à copier. Exemple : `/etc/nbxweb/jeedom.token` sur une installation existante, `/etc/nostalgiabox/automation` sur une installation standard. N’en créez pas un second. La ligne `cert:` indique le certificat **public**.

### Sur le serveur Jeedom

1. Dans **Studio → Système → Intégrations → API locale**, choisissez **Télécharger le kit Jeedom** avec un accès administrateur. Le ZIP contient `NostalgiaBox.php` et `NostalgiaBox.crt`, sans secret. Hors interface, le client se trouve aussi dans `integrations/jeedom/` **à l’intérieur de l’archive Studio**. Ne copiez jamais la clé privée HTTPS.
2. Créez `/etc/jeedom/nostalgiabox/` sur le serveur Jeedom, hors de la racine web. Décompressez-y les deux fichiers. Comparez l’empreinte publique sur les deux machines avec `openssl x509 -in FICHIER -noout -fingerprint -sha256` en adaptant `FICHIER`.
3. Transférez séparément le fichier de pilotage par SSH, sous le nom `/etc/jeedom/nostalgiabox/automation`, sans extension. Réservez sa lecture à l’administrateur et au compte PHP Jeedom (par exemple propriétaire root, groupe PHP dédié, dossier `0750`, clé `0640`). Ne collez pas son contenu dans un scénario, une URL ou un journal.
4. Essayez d’abord la lecture seule dans un bloc code de scénario **sans balise PHP**. Remplacez l’adresse par l’IPv4 du mini-PC couverte par son certificat. Le code ci-dessous ne change ni la chaîne ni le volume.

```php
$dir = '/etc/jeedom/nostalgiabox';
require_once $dir . '/NostalgiaBox.php';
$tv = new NostalgiaBox(trim(file_get_contents($dir . '/automation')), '192.0.2.10', 8443);
$etat = $tv->state();
$scenario->setLog('État du lecteur : ' . $etat['status']);
```

- `state()` fournit notamment `status`, `standby`, `channel`, `channels`, `volume`, `muted`, `schedule` et `revision`. Les états possibles sont `playing`, `switching`, `waiting`, `standby`.
- `command('channel', 2)` choisit une chaîne existante de 0 à 999. `command('volume', 25)` règle le niveau du lecteur de 0 à 100 et retire le mode muet.
- `up`, `down`, `last`, `info`, `mute` et `standby` ne prennent pas de valeur. **`mute` et `standby` sont des bascules** : relisez l’état avant de les envoyer. En veille, seule la commande `standby` est acceptée.
- En cas d’erreur TLS, vérifiez l’adresse, la date et la copie du certificat. Ne désactivez pas sa vérification. Après un délai dépassé, relisez l’état avant toute nouvelle commande. N’enregistrez pas la clé ni le contenu intégral de l’état dans les logs.

Le contrôle `php integrations/jeedom/test.php` teste la validation locale sans contacter la TV. Pour la recette réelle, commencez par `state()` depuis Jeedom avant le premier changement de chaîne. Un renouvellement de certificat impose de remplacer aussi sa copie dans Jeedom.

## Sources

[4] https://help.sinric.pro/de/pages/google-home
[6] https://pypi.org/project/sinricpro/6.0.0
[11] https://support.google.com/googlehome/answer/9159862?hl=fr
