# Optional NostalgiaBox maintenance

[Français](MAINTENANCE.md) · **English** · [Deutsch](MAINTENANCE.de.md) · [Italiano](MAINTENANCE.it.md) · [Español](MAINTENANCE.es.md) · [Português](MAINTENANCE.pt.md) · [Nederlands](MAINTENANCE.nl.md) · [Illustrated guide](GUIDE.en.md)

> Machine translation. Check the French original before running administrative commands. Screenshots show the French interface.

The player and remote work without this component. If the socket is unavailable, both administrator tabs report that maintenance is unavailable and offer a retry. There is no fallback via `sudo`.

## Administration in Studio 1.5.0

- **Information**: a dash means no reading. CPU and throughput need two samples. Filtered logs show times, priorities and recognised categories, not raw messages. SMART depends on the drive, permissions and `smartctl`. A missing reading is not a clean bill of health. The Debian package `smartmontools` provides this tool. On-demand checks require no background monitoring.
- **Services**: restarts are disabled by default. A local administrator can set `NBX_SERVICE_RESTART=1` in the `nbx-maint` environment. Confirm in Studio with the player in standby. Reload and verify the state: acceptance does not guarantee success. Network rollback is excluded.
- **Storage**: automatic attachment of an approved USB volume waits for an idle player. After manual unmounting, unplug and reconnect it to try again. No forced unmounts. The explorer shows the index, not the whole file system. Expand folders in the tree or select any level of the path. Back and Next remember the page you visited.
- **Channels**: without an explicit file selection, a separate fallback folder can be used when rebuilding the schedule if all regular folders are offline. Playback does not switch instantly.
- **Backups**: export manually or every one or seven days. Scheduling is off by default. After a verified write the gateway keeps 1–30 exports (default 7) in its private `snapshots/` directory. Download a separate copy. Exports contain neither media nor a system image. Review the preview before restoring.

See [network tools](NETTOOLS.md) and [player releases](RELEASES.md). A TAR archive alone is insufficient. Install `care.py` and `release.py` with the other agent modules.

## Local installation (ARM card, PC or VM Linux )

Prerequisites: systemd, Python system ≥ 3.9 with standard library, separate and non-privileged accounts `nostalgiabox` (player) and `nbxweb` (group `nbxweb` ). Reserve the latter account at Bridge HTTPS. Neither of them shall have any administrative rights, access to the container engine or write in units, system executables or policy files.

Depending on the profiles: Git and CA certificates for HTTPS, `apt-get` for Debian and derivatives, `mount` / `umount` of util-linux, `cifs-utils` for SMB, `nfs-common` for NFS, udev and kernel driver for the USB file system. The expected executables are in `/usr/bin`. In a VM, transmit the USB device, not only a virtual disk.

**Separate sources of trust.** The operator examines the component and deploys it from an archive or a root protected preparation area. Never start these commands from the clone that can be modified by `nostalgiabox`, nor point the service or a symbolic link to it. The HTTPS server, the assembled panel and their units must also be installed separately. The Git player updates do not duplicate anything special.

Example for **first installation**, root, from the root of this verified copy:

```sh
install -d -o root -g root -m 0755 /usr/local/lib/nbx-maint /usr/local/lib/nbx-maint/maintenance
install -o root -g root -m 0644 maintenance/*.py /usr/local/lib/nbx-maint/maintenance/
install -o root -g root -m 0644 maintenance/nbx-maint.service /etc/systemd/system/nbx-maint.service
install -d -o root -g root -m 0700 /etc/nbx-maint /etc/nbx-maint/credentials
install -o root -g root -m 0600 maintenance/policy.example.json /etc/nbx-maint/policy.example.json
install -d -o root -g root -m 0755 /srv/nostalgiabox /srv/nostalgiabox/media
```

Create **Local** `/etc/nbx-maint/policy.json`, root owner, mode `0600`, by adapting the example. Do not activate fictitious profiles. `{}` is a valid policy without any rights. Never overwrite any existing policy or secrets when upgrading. All parent directories of protected files, media root and clone must belong to root, without group link or writing or others. The media root is a dedicated local directory, not the configuration or editable data folder of the player.

After configuration, off-grid verification and then start:

```sh
/usr/bin/python3 -I -S -B -c 'import sys; sys.path.insert(0,"/usr/local/lib/nbx-maint"); from maintenance.policy import load; load()'
systemctl daemon-reload
systemctl enable --now nbx-maint.service
systemctl status nbx-maint.service
stat -c '%a %U:%G %n' /run/nbx-maint/control.sock
```

Expected result for the socket: `660 root:nbxweb`. The unit prepares `/run/nbx-maint` and `/var/lib/nbx-maint`; it remains in the mounting space of the host. Do not add to it `PrivateTmp`, `PrivateMounts` or a isolation of the paths which would mask its mountings to the player. It launches `/usr/bin/python3 -I -S -B /usr/local/lib/nbx-maint/maintenance/__main__.py` since `/`, without venv, `site` nor import from the player. **No link** since `/usr/local/lib/nbx-maint` around `/opt/nostalgiabox`.

Any policy change requires `systemctl restart nbx-maint.service` **after completion of work**. Each operation rereads the policy before starting; a difference blocks the work and auto reconnection until restarting. A restart invalidates the previews and loses history in memory. The already mounted supports remain mounted. Do not remove a profile before having disassembled.

## Policy

See [`maintenance/policy.example.json`](../maintenance/policy.example.json). The four fields are optional: `git` and `mounts` are by default empty lists, `apt` is `false`, `media_root` is `/srv/nostalgiabox/media`. Unknown or repeated keys and incorrect types are refused. Limits: 64 Kio, 16 profiles per list, `id` unique in its list (1 to 40 characters ASCII, initial alphanumeric then alphanumeric, `_` or `-` ). Paths and sources are limited to 240 characters; no space, options, `..` or shell metacharacter.

### Example: your fork and a USB disk

On the player, raise the file system and the UID of the data volume with `lsblk -o NAME,TRAN,FSTYPE,UUID,MOUNTPOINTS`. Identify the right volume without relying on the name `sda` or `sdb`. For the player, check the working folder with `systemctl show nostalgiabox.service -p WorkingDirectory`. The repository path, media root and mount point are **three different locations**.

Example of `/etc/nbx-maint/policy.json` for a Git installation. Replace the account, branch, path, UUID and volume type. In copy mode, use `"git": []`; without disk, `"mounts": []`. If a policy already exists, save it and complete the lists instead of replacing the file.

```json
{
  "media_root": "/srv/nostalgiabox/media",
  "apt": false,
  "git": [
    {
      "id": "mon-fork",
      "path": "/opt/nostalgiabox",
      "repo": "https://github.com/VOTRE-COMPTE/NostalgiaBox.git",
      "branch": "studio"
    }
  ],
  "mounts": [
    {
      "id": "archives",
      "type": "usb",
      "fs": "exfat",
      "uuid": "ABCD-1234",
      "reconnect": false
    }
  ]
}
```

1. Check the file with the command Python of the previous section. Wait until the tasks are finished and start or restart the agent. **Updates** must propose the chosen path and branch. To propose two forks or two branches, add a second entry in `git` with another `id`.
2. In **Library → Storage**, mount `archives` and then activate its reconnection if you wish. With this example, the directory is `/srv/nostalgiabox/media/archives`. In **Programming**, update the folders and open `archives` to choose a subfolder. The name displayed is that of the profile, not the hardware name of the disk.
3. To add a NAS, take the SMB or NFS entry from the example file with another `id`. To remove a profile, first disable its possible reconnection, remove it, then remove its entry and recheck the policy. Videos are not deleted.

### Player · Git

Each entry approves **a triplet**: `path` absolute of the existing clone, `repo` HTTPS public without identifiers, explicit port, parameter or redirection, `branch` source. Add a profile with another `id` for each additional combination. The three selectors filter each other. The browser only sends the identifier.

- The self-contained, complete and dedicated clone belongs to `nostalgiabox` and is not inscriptible by the group or others. Prepare it, as well as its editable venv, **under this account**, never as root. Keep configuration and working data out of the clone. Do not use bound worktree, submodules, custom configuration Git, filter or authentication mechanism. No Git no is supported.
- "Check version" requires a local branch and a clean tree (including untracked files). The remote reference is read separately from the clone. If necessary, `fetch` writes objects and `FETCH_HEAD` but not the player files. The preview presents the two commit identifiers, the local branch and the number of commits. Differing history or back: refusal.
- "Apply" checks the repository, branch and revisions again and then executes `merge --ff-only --no-overwrite-ignore` **on the current local branch** to the previewed commit. The source branch can carry another name. No branch changes, reset, stash, push, script of the fork, installation Python or preferred Git call. Git is launched with the actual UID/GID of the player, without additional groups, hooks, prompts or global configuration. Do not modify the clone in parallel.
- After success, restart locally `nostalgiabox.service` to load the new code. If dependencies have changed, upgrade the venv under the player's account. Neither `nbxweb.service` nor maintenance are updated or restarted by action Git.

### System · APT

To explicitly activate `"apt": true` only on a machine where system package sources, keys, hooks and scripts are administered and approved locally. "Update indexes and simulate" actually executes `apt-get update`, then simulates `upgrade --no-remove`. The interface shows the total and total of simulated version changes. No partial confirmation: beyond 512 packages or a list of more than 98 304 characters, use the local console. A dpkg configuration waiting outside the proposed packages also blocks the procedure.

The service compares a new full simulation to the preview before `apt-get --assume-yes --no-remove … upgrade`. No packet name, repository, option or command provided by the browser; no `dist-upgrade`, `autoremove` nor machine restart. System packages can run their own root scripts and restart services. Do not launch another package manager in parallel: simulation and installation do not constitute a single transaction. In case of shutdown, failure or exceed of the installation delay (1 h), check locally APT and dpkg before any recovery. Do not stop the service during installation.

### Support and sharing

`media_root` must be a sub-folder of `/srv`, `/mnt` or `/media`, distinct from the clone. Each destination is strictly `<media_root>/<id>`: folder created on request, empty, root protected, without links. The mounts are **read-only** ( `ro,nosuid,nodev,noexec` ). The service consults `/proc/self/mountinfo`, refuses the occupied, superimposed or non-compliant points and checks the result after each action. No modification of `fstab`, forced disassembly or delayed. Book these destinations for service; avoid a second auto-mounter. Add the path displayed to the media library of the player, then restart its analysis if necessary.

- **SMB**: `type: "smb"`, `source: "//nas.example.org/Films"`, `credentials: "salon"`. SMB 3.0. Create on box `/etc/nbx-maint/credentials/salon`, root `0600`, with lines `username=…`, `password=…` and possibly `domain=…`, according to the format of `mount.cifs`. Use a NAS account limited to playback. Neither alias, nor path of secrecy, nor content transmitted to the panel. Do not put the identifiers in the URL, repository or history of the terminal.
- **NFS**: `type: "nfs"`, `source: "nas.example.org:/exports/series"`. NFSv4 on TCP, without identification provided by the panel. Restrict export side NAS and adjust the reading rights of account `nostalgiabox`.
- **USB**: `type: "usb"`, `uuid` of file system as displayed in `/dev/disk/by-uuid`, `fs` among `ext4`, `exfat`, `vfat`, `ntfs3` (if supported by the kernel). Use a trusted data medium: a UUID is not proof of material identity. The service checks the block device, its USB descent in sysfs and existing mounts. To ext4, keep the necessary Unix rights, own volume required ( `noload` ).
- The absence of the field USB `reconnect` prohibits automatic setting. Its presence (`false` or `true` ) allows the administrator to change the setting and gives its initial value. The persistent preference per pair `id:uuid` in `/var/lib/nbx-maint/reconnect.json` is priority. The check takes place at the start and every 15 seconds, even without an open interface, unless the operation is competing. The service attempts to normally remove an old mounting USB **previously identified** s. it has lost its support, then to climb up the approved volume upon its return. If the mounting is occupied, stop the reading. If the identity is uncertain after a disconnection or restart, check locally. Disable the reconnection before manual dismantling. A disassembly does not format or turn off the support.

The empty mount point created by the agent remains readable by the player after dismantling ( `0755`, root). The rights of a folder already present are not changed. Check separately that **Volume mounted** allows the playback and traversing of folders by `nostalgiabox`. Avoid system directories and links to outside of the volume.

### Source Assistant (optional, disabled without local authorization)

Do not enable the wizard for the catalog display only. An existing mount remains detected by the player without profile. The assistant replaces the classic profiles, it does not overlap with them. Any modification of these permissions is done locally with system rights, outside the panel.

1. Save the policy and preferences. Verify that the service uses a player account separate from that of the panel, that `/run/nbx-maint` is visible from the player and that the agent can attach the socket `/run/nbx-control/remote.sock`. Prepare `/srv/nostalgiabox/sources` (root, 0755, unlinked), out of the main root and any clone. Do not create anything in the main sharing.
2. In `/etc/nbx-maint/policy.json`, keep `media_root` equal to the main root, `mounts: []` and add `sources`, list of only approved supports (16 maximum). Same format SMB, NFS or USB as above, without `reconnect`. To observe a system input, only one element can take the form `{"id":"principal","type":"smb","source":"//nas.example.org/Films","fstab":true}`; its source must correspond exactly to the existing input. Do not duplicate the mounting. A writing host mount remains protected against mounting and disassembly actions; adoption requires confirmation and does not rewrite `fstab`.
3. If the main media root is a mount point, set `NBX_STORAGE=1` and `NBX_REQUIRE_MOUNT=1` in the player service. Check that the root is read-only and that secondary mounts are visible and read-only. Reload the units after editing. Restart the agent and player only when no playback or jobs are in progress, preserving standby. Before adding a source, verify the process environment, mounts visible to the player and access to the catalogue.
4. In **Storage**, on standby and without analysis, test the playback before adding a source. For an approved USB drive, mounting in read-only mode also checks read access and saves the source in manual mode. You can mount or unmount the primary share listed in `fstab` and approved in `sources` without adopting it. Both `fstab` and the active mount must have `ro,nosuid,nodev,noexec`. In on-demand mode the action also controls the `.automount` unit. Detection alone does not grant control. Preferences are in `/var/lib/nbx-maint/sources.json`; the player receives only the approved identifiers via `/run/nbx-maint/sources.json`. An additional support is mounted under `/srv/nostalgiabox/sources/<id>`. Demonstrate cleanly and remove the preference before deleting the authorization. Never force a disassembly refused.

## Integration contract

`web/maintenance.js` is concatenated before the main script in the HTML protected by CSP. After administrator authentication, call once `const cleanup = window.initMaintenance({api, notice})` with `#updatesContent` and `#storageContent` present. At disconnection, call `cleanup()`: stop tracking, erase both panels, ignorance of late responses. An action already started continues. `api('maintenance', corps)` returns the JSON object or raises an error with `message`; `notice(texte, erreur)` receives the result of the work followed.

The HTTPS Bridge reserves `POST /api/maintenance` to administrators and uses a Unix connection per request on `/run/nbx-maint/control.sock`. Local control of the pair by `SO_PEERCRED` (UID `nbxweb` or root). Only one UTF-8 line completed by LF, request of 4,096 bytes maximum LF included: `["maintenance",{...}]`. Answer: `[code,{...}]` followed by LF. The bridge returns the code and object, not the envelope. If the service is missing, answer `503` with a key `error`. No passage through the socket of the player.

| Exact body (no other field accepted) | Effect |
| --- | --- |
| `{"action":"status"}` | `200`: `{git, apt, mounts, busy, job}`. |
| `{"action":"git_preview","id":"studio"}` | Check the approved triplet. |
| `{"action":"apt_preview"}` | Update indexes and simulate. |
| `{"action":"apply","token":"…","confirm":true}` | Confirm exactly the last valid preview. |
| `{"action":"mount","id":"films","confirm":true}` | Make a profile. |
| `{"action":"unmount","id":"films","confirm":true}` | Demonstrate a profile. |
| `{"action":"reconnect","id":"archives","enabled":true,"confirm":true}` | Enable or disable USB reconnection; `enabled` is a boolean. |

- Apart from `status`, asynchronous acceptance `202` with `{job}`. **Do not confuse acceptance with success.** Ask `status` up to `busy:false` and check `job.id`. Only one work at a time, including reconnection. This latter can make `busy` true without replacing the last `job` manual. Only one history in memory, shared between administrators.
- `job` is initially `null`, otherwise `{id, action, profile, state}`. `profile`: ID or `null` for APT. `action`: action requested, except `apply` resolved in `git_apply` or `apt_apply`. `state`: `running`, `failed` with `error` text or `done` with `result`. Overview Git: `{local_branch,current,target,count}`; APT: `{count,packages}`. Other successes: `{message}` and `current` for Git. If `count > 0`, `job.token` and `job.expires_in` (seconds) are present for a maximum of 600 s. Single use, invalidation from the next accepted manual work. The token does not replace authentication.
- `git` contains profiles `{id,path,repo,branch}`, `apt` a boolean. `mounts`: `{id,type,target,mounted,conflict,issue}` plus `source` for NAS or `{uuid,fs,available,stale,reconnect}` for USB. `issue` is `null` or a message; `reconnect:null` means unauthorized.
- Immediate refusal: `400` form, `403` option/profile prohibited, `409` concurrent work or invalid preview, `503` unavailability, always `{error: "…"}`. After a break, read the status again; **do not replay a mutation automatically**.

## Verification and withdrawal

From the sources, without privileges:

```sh
python3 -B -m unittest discover -s tests -p 'test_maintenance*.py'
node --check web/maintenance.js
```

The tests use temporary directories, a pair of sockets and simulated commands for preferred operations. Git local is optional and ignored in root; Node is optional for the JS interaction test. No access NAS, APT or actual editing. On a recipe box, separately check the rights, volume visibility by the player, withdrawal/return USB, both previews and exclusion during a work. Diagnostics: `journalctl -u nbx-maint.service`, APT /dpkg logs and host mount status.

To remove the component: wait for the end of operations, disable the reconnection, remove the profiles then `systemctl disable --now nbx-maint.service`. Keep or remove separately the unit, installed code, policy, preferences and secrets under operator control. Never recursively remove the media root.
