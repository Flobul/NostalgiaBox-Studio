# Migrate without losing channels or remote settings

[Français](MIGRATION.md) · **English** · [Deutsch](MIGRATION.de.md) · [Italiano](MIGRATION.it.md) · [Español](MIGRATION.es.md) · [Português](MIGRATION.pt.md) · [Nederlands](MIGRATION.nl.md)

> Machine translation. Check the French original before running administrative commands. Screenshots show the French interface.

[Installation](INSTALLATION.en.md) · [Illustrated guide](GUIDE.en.md) · [Maintenance](MAINTENANCE.en.md)

**Do not launch the new installation on an existing drive.** It refuses the paths and accounts already present. Mode `--stage` does not deploy anything. In case of doubt, preparing another SD card, a test disk or a VM and keeping the old system ready to restart is the easiest method.

## Transfer between two readers Studio

1. On the original **Administration** drive, save your changes. In **System → Backups → Portable settings**, click on **Export settings**. Keep the JSON file private: it contains the names of your channels and folders.
2. On the new player, make the same folders, episodes and jingles available under the new root, and then finish the analysis. Set up the dedicated receiver if you transfer custom keys. The audio output remains the one of the destination.
3. Set the player to standby. Choose **Import and preview** (max. 3.5 Mio). Control channels, selections, schedules, logos, broadcast rules, audio/video settings, TV options and keys Studio. Confirm within two minutes. The preview alone does not change anything.
4. Check the result. To cancel the last transfer, go back to sleep and use **Preview settings from before the last import** and confirm. This return is separate from the restoration of the last local edition.

This file does not clone the machine. Videos, jingles, catalogue records, positions and history, system settings and YAML, internal programming of FLIRC, keys and associated accesses remain separate. External services use the local configuration. To also preserve private data, plan the separate backup described below.

## 1. Pre-stop inventory

- Write down the playback mode, channel, episode, volume, standby state, video profile and audio device. Record the actual media paths, mount points, versions and Git branch if applicable. Distinguish local files from network shares and automatic mounts from manual ones.
- Out of Linux, consult `systemctl status nostalgiabox nbxweb nbx-maint`, `systemctl cat nostalgiabox`, `findmnt` and `lsblk -f` locally. An absent service is normal on some versions. Do not publish outputs or environment files.
- Check that there are no updates or support writings in progress. A stop interrupts the playback. Decide on a shutdown window and how to review the TV if the new installation fails.

## 2. Private protection

For a consistent backup, let the work be completed, prevent remote commands during the intervention and shut down the player properly during the copying of its status. A clean shutdown records the resumption. Do not disconnect an active volume. Respect the names and locations of your installation, not just those of the example.

| Element | To be retained |
| --- | --- |
| Former player | `config.yaml`, possible `state_file`, `key_overrides`, fonts, visuals, custom clips, scripts and local units, reference Git and non-commitment work. |
| Configuration Studio | `/etc/nostalgiabox/config.yaml`, `studio.env`, possibly `voice.env`, certificates and two access keys. Secrets do not go into Git or in a public archive. |
| Data Studio | `/var/lib/nostalgiabox/settings.json`, `settings.previous.json`, `resume.json`, possibly `playback.json`, `remote.json`, `features.json` and file `backups`. The temporary marker `standby.once` is not a permanent configuration. |
| Dissemination and monitoring | In `/var/lib/nostalgiabox/`, keep the files present: `station.json` (options), `airing.json` (marks), `durations.json` (cache), `viewing.json` (private history and time consumed) and folder `logos/`. Copy them separately from the channel settings. Do not publish these personal data. |
| Maintenance | `/etc/nbx-maint/` includes policy and identifiers, `/var/lib/nbx-maint/reconnect.json`, add-ons to systemd and mounting rules that belong to you. |
| Media | Separate backup of the original videos, `tile.jpg`, `tile.png` and `_breaks`. Do not go through recursively the NAS or volumes inadvertently mounted. |

Example **on an installation Studio**: From a root shell, for a new file in an already private and protected backup location. Adapt the list to the current paths. The following commands do not save videos or maintenance.

```sh
umask 077
archive=/root/nostalgiabox-avant-migration.tar.gz
test ! -e "$archive" && tar --one-file-system -C / -czf "$archive" etc/nostalgiabox var/lib/nostalgiabox
tar -tzf "$archive" >/dev/null
sha256sum "$archive"
```

Keep an encrypted copy out of the player and check that the files can be re-read in a private folder. Never restore an archive over `/` without examination. The automatic snapshots of the YAML (up to five modified copies, controls about every minute) do not replace this backup.

## 3. Spread over the new target

1. Install Studio on the blank target. Leave the voice and maintenance out of service. First test with a non-sensitive local video, the local loop panel and new keys.
2. Reproduce the **relative paths** folders under the media root. In case of root change, tune `NBX_MEDIA_ROOT`, `media_root`, the `path` of the YAML and the maintenance policy. Do not use a symbolic link to get out of the root. A folder or file renaming changes the episode ID.
3. Only take the useful YAML settings: numbers, names, paths, order, filters, peripherals, keys. Keep an explicit channel to start even with an absent disk. Leave `power_off_command: []` unless you have specifically reviewed this old command. Do not reuse accounts, UID or drivers of another blind machine.
4. For a **Studio to Studio** migration, stop the destination drive before restoring status files. Return the required JSONs under `/var/lib/nostalgiabox` with owner `nostalgiabox`, rights `0600`, folder `0700`. Do not copy `.venv` or the binary sockets, caches or extensions of another architecture. Valid web settings take precedence over the starting values of the YAML.
5. For an old configuration without Studio, raise the channels and keys in the YAML and then recreate the specific choices in **Programming → Channels** and **Player → Remote control**. Reading old simple settings tries to match existing numbers; foreign formats, renowned titles and positions of another library are not guaranteed. File `remote.json` is not the FLIRC microprogram.
6. Check the player account rights, restart on the target and control **System → Information**. Also check the standby state: Stop and turn the player back on does not guarantee that the player will remain off. Select **Automatic** if the old output no longer exists.
7. Reactivate one storage at a time, then the options. Disable any former competing automounter before assigning the same volume to the agent. Transfer the integration keys selectively and update the certificate side Jeedom. Only one device should use the same TV Sinric Pro ID.

## 4. Verification and rollback

Control a repeat on two channels after restarting, the pressure of a real key, browsing in an unused folder, a close schedule, a refusal to capture on standby and playback of a NAS video. On recipe disk, test the reconnection after safe disassembly and reconnection. Do not cause a sudden disconnection during playback. Compare resolutions, sound and load of the processor on target.

**Cancel Edit**: in **System → Backups**, restore the previous version. This does not return the old software, TV options, remote control or keys.

**Cancel migration**: Stop the new instance after work, disable its USB reconnection and remove its supports. Replace the original card, disk or instant, control the mounts and only reactivate one instance. In case of software version change, also restore the data from the same backup. Do not use `reset` Git forced or recursive deletion of the media folder. An update APT sss cancels with the tools or system backup, not in Studio.
