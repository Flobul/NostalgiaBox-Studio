# NostalgiaBox · Studio

[Français](README.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Español](README.es.md) · **Português** · [Nederlands](README.nl.md)

> Tradução automática. Consulte o original francês antes de executar comandos administrativos. As capturas mostram a interface em francês.
>
> **Use o instalador apenas num sistema novo. Nunca o execute para atualizar uma instalação existente.**

Transforme os seus vídeos em canais de televisão num **Raspberry Pi, mini-PC, PC ou máquina virtual Linux**. Controle a reprodução com o comando ou através do painel web local. As opções de TV estão inicialmente desativadas. A reprodução local não requer microfone nem conta na nuvem.

**[Instalar o Studio](docs/INSTALLATION.pt.md)** · **[Guia ilustrado](docs/GUIDE.pt.md)** · [Migração e cópias de segurança](docs/MIGRATION.pt.md) · [Armazenamento e atualizações](docs/MAINTENANCE.pt.md) · [Google Home e Jeedom](docs/INTEGRATIONS.pt.md)

![Um guia ilustrado para seis canais de demonstração](docs/images/mosaique.png)

- O Studio funciona sem ligação à Internet em sete idiomas: francês, inglês, alemão, espanhol, italiano, neerlandês e português. Cada navegador memoriza a sua própria escolha.
- Na primeira instalação, use `scripts/install-studio.sh` deste pacote e não o instalador original. O exemplo começa no canal 2, na pasta `Videos`.
- Já instalou o Studio? Consulte primeiro o guia de migração. As atualizações por Git exigem uma cópia de trabalho sem alterações locais. O modo de cópia funciona sem repositório remoto.
- Por predefinição, o painel HTTPS só está acessível no próprio equipamento. A montagem de unidades USB, SMB e NFS e as atualizações por Git e APT exigem o agente opcional e perfis autorizados no equipamento. Para fazer capturas de ecrã não é necessário o agente.
- Para verificar o pacote, siga os [testes locais](docs/INSTALLATION.pt.md). As capturas mostram dados de demonstração e não um sistema em produção.
