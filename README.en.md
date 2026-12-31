# NostalgiaBox · Studio

[Français](README.md) · **English** · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Português](README.pt.md) · [Nederlands](README.nl.md)

> Machine translation. Check the French original before running administrative commands. Screenshots show the French interface.
>
> **Use the installer only on a fresh machine. Never run it to update an existing installation.**

Turn your videos into TV channels on a **Raspberry Pi, mini PC, desktop PC or Linux virtual machine**. Control playback with the remote or the local web panel. Optional TV features are off by default. Local playback requires neither a microphone nor a cloud account.

**[Install Studio](docs/INSTALLATION.en.md)** · **[Illustrated guide](docs/GUIDE.en.md)** · [Migration and backups](docs/MIGRATION.en.md) · [Storage and updates](docs/MAINTENANCE.en.md) · [Google Home and Jeedom](docs/INTEGRATIONS.en.md)

![An illustrated guide to six demonstration channels](docs/images/mosaique.png)

- Studio works offline in seven languages: French, English, German, Spanish, Italian, Dutch and Portuguese. Each browser remembers its own language.
- For a fresh installation, use the `scripts/install-studio.sh` script included here, not the original installer. The example starts on channel 2 in the `Videos` folder.
- Already running Studio? Read the migration guide first. Git updates require a clean working tree. Copy mode works without a remote repository.
- By default the HTTPS panel listens only on the loopback interface. USB, SMB and NFS mounts and Git and APT updates require the optional agent and approved profiles on the device. Taking screenshots does not require the agent.
- To check the package, run the [local tests](docs/INSTALLATION.en.md). Screenshots show demo data, not a live system.
