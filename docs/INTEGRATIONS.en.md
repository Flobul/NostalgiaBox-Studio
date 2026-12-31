# Google Home and Jeedom

[Français](INTEGRATIONS.md) · **English** · [Deutsch](INTEGRATIONS.de.md) · [Italiano](INTEGRATIONS.it.md) · [Español](INTEGRATIONS.es.md) · [Português](INTEGRATIONS.pt.md) · [Nederlands](INTEGRATIONS.nl.md)

> Machine translation. Check the French original before running administrative commands. Screenshots show the French interface.

[Guide](GUIDE.en.md) · [Installation](INSTALLATION.en.md) · [Maintenance](MAINTENANCE.en.md)

Both integrations are independent. The web panel, local folders and remote control work without them. A voice order or Jeedom controls the **player**, not the power supply sector of the screen.

## Google Home via Sinric Pro

**What's coming out of the network.** L-option, initially disabled, opens a connection to the Sinric Pro service. It does not board any microphone or local voice recognition. No box port is open on the Internet. The chosen SDK is `sinricpro` 6.0.0 ( minimum Python 3.10). [6]

1. In Sinric Pro, create a **TV** device and give it a separate name, for example "Retro TV". Remove its ID and the two application keys. Do not publish these values.
2. On the machine that runs Studio, check the interpreter and then install the voice extension under the player's account, from the trusted copy. Do it during a scheduled stop, not in the middle of a playback.

```sh
cd /opt/nostalgiabox
sudo -u nostalgiabox -H .venv/bin/python -c 'import sys; assert sys.version_info >= (3,10)'
sudo -u nostalgiabox -H .venv/bin/python -m pip install -e '.[studio,voice]'
sudo -u nostalgiabox -H .venv/bin/python -c 'from sinricpro import SinricProTV'
```

3. On the player, create or edit `/etc/nostalgiabox/voice.env` with a local editor, owner `root:root`, rights `0600`. Replace the three values in the file, not in the command line. Do not copy any keys in the browser, logs or Git.

```ini
SINRICPRO_APP_KEY=REMPLACER_PAR_LA_CLE_APPLICATION
SINRICPRO_APP_SECRET=REMPLACER_PAR_LE_SECRET_APPLICATION
SINRICPRO_DEVICE_ID=REMPLACER_PAR_IDENTIFIANT_TV
```

4. Launch `sudo systemctl restart nostalgiabox.service` to read the environment again. In **System → Integrations**, check **Google Home via Sinric Pro** → **Apply TV options** → confirm the external connection. **Reload TV options** must then indicate "connected".
5. In Google Home, add a compatible Google Home third-party device, search for **Sinric Pro**, match the same account, then place the TV in the right room. The titles of the application vary according to its version.[4][11]
6. Start with a command you can verify: “Set Retro TV volume to 20%.” Check the result in **Switch channels**. Then test standby and wake. Supported phrases and channel commands depend on the service and language.

The bridge includes step/sight, absolute level and volume variation, deafness, **by number** channel and relative movement between channels. A volume or channel order does not wake up the TV. The received actions are filtered and processed in the player loop; no maintenance command is exposed. A local success of the SDK does not attest to the association of your account.

| Indication | Verification |
| --- | --- |
| Keys to be provided | Accurate names, correct device ID, file rights; restart drive after modification. |
| Module to install | Check Python and import in `/opt/nostalgiabox/.venv`, not in Python of terminal. |
| Connection in progress or impossible | Check out connection, time, certificates and service status. Correct cause, disable and reactivate option. |
| Connected but no action | Check the house, room, associated account and channel number. First try from the app. |

**Disable**: Uncheck the option and apply. For a permanent withdrawal, unlink the service at Google, remove the dedicated keys from Sinric Pro and remove the values from the local file before restarting. The player's account has access to the voice keys in memory: n-allow only a verified fork to run this code.

## Jeedom: local remote control

The [PHP client](../integrations/jeedom/NostalgiaBox.php) uses PHP 7.4 or higher with cURL and JSON. It sends HTTPS local queries: `GET /api/state` reads the state, `POST /api/command` acts on the playback. No need to Google Home nor to open an Internet port.

### On the mini-PC that reads the videos

1. `NBX_ALLOW` is the list of **sources** addresses authorized by `nbxweb` service. This is neither a key nor a field to be created in Jeedom. If the Jeedom address is already covered, do not change anything. Otherwise, keep existing entries and only add its IPv4 followed by `/32` (e.g. `,192.0.2.21/32` ) in the active configuration of the service. Depending on the installation: `/etc/nostalgiabox/studio.env` or a `nbxweb.service` supplement as `90-lan-access.conf`. After a unit modification, reload systemd; restart `nbxweb` only if necessary.
2. **Pilot key** belongs to the player. This is neither API Jeedom key, nor Studio administration key, nor an association code. To identify the actually used paths, without displaying the secrets:

```sh
systemctl cat nbxweb.service | grep -E '^LoadCredential=(automation|cert):/'
```

Line `LoadCredential=automation:` indicates the file to be copied. Example: `/etc/nbxweb/jeedom.token` on an existing facility, `/etc/nostalgiabox/automation` on a standard installation. Don't create a second one. Line `cert:` indicates certificate **public**.

### On server Jeedom

1. In **Studio → System → Integrations → Local API**, choose **Download the Jeedom kit** with admin access. The ZIP contains `NostalgiaBox.php` and `NostalgiaBox.crt`, without secret. Outside the interface, the client is also in `integrations/jeedom/` **inside archive Studio**. Never copy the HTTPS private key.
2. Create `/etc/jeedom/nostalgiabox/` on the Jeedom server, out of the web root. Unzip both files. Compare the public print on both machines with `openssl x509 -in FICHIER -noout -fingerprint -sha256` by adapting `FICHIER`.
3. Transfer the driver file separately by SSH, under the name `/etc/jeedom/nostalgiabox/automation`, without extension. Reserve its reading to the administrator and to the PHP Jeedom account (e.g. root owner, dedicated PHP group, folder `0750`, key `0640` ). Do not paste its content into a script, URL or journal.
4. First try reading alone in a **without PHP tag** scenario code block. Replace the address with the IPv4 of the mini-PC covered by its certificate. The code below does not change the channel or volume.

```php
$dir = '/etc/jeedom/nostalgiabox';
require_once $dir . '/NostalgiaBox.php';
$tv = new NostalgiaBox(trim(file_get_contents($dir . '/automation')), '192.0.2.10', 8443);
$etat = $tv->state();
$scenario->setLog('État du lecteur : ' . $etat['status']);
```

- `state()` provides in particular `status`, `standby`, `channel`, `channels`, `volume`, `muted`, `schedule` and `revision`. The possible states are `playing`, `switching`, `waiting`, `standby`.
- `command('channel', 2)` selects an existing channel from 0 to 999. `command('volume', 25)` sets the level of the player from 0 to 100 and removes the mute mode.
- `up`, `down`, `last`, `info`, `mute` and `standby` do not take any value. **`mute` and `standby` are rockers**: Read the status before sending them. On standby, only command `standby` is accepted.
- In case of TLS error, check the address, date and copy of the certificate. Do not disable its verification. After an exceeded delay, reread the status before any new order. Do not record the key or the full status content in the logs.

The `php integrations/jeedom/test.php` check tests the local validation without contacting the TV. For the actual recipe, start with `state()` since Jeedom before the first channel change. A certificate renewal also requires to replace its copy in Jeedom.

## Sources

[4] https://help.sinric.pro/de/pages/google-home
[6] https://pypi.org/project/sinricpro/6.0.0
[11] https://support.google.com/googlehome/answer/9159862?hl=fr
