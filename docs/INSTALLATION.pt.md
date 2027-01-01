# Instalação do NostalgiaBox Studio

[Français](INSTALLATION.md) · [English](INSTALLATION.en.md) · [Deutsch](INSTALLATION.de.md) · [Italiano](INSTALLATION.it.md) · [Español](INSTALLATION.es.md) · **Português** · [Nederlands](INSTALLATION.nl.md)

> Tradução automática. Consulte o original francês antes de executar comandos administrativos. As capturas mostram a interface em francês.
>
> **Use o instalador apenas num sistema novo. Nunca o execute para atualizar uma instalação existente.**

[Guia ilustrado](GUIDE.pt.md) · [Migração e backup](MIGRATION.pt.md) · [Manutenção](MAINTENANCE.pt.md) · [Integrações](INTEGRATIONS.pt.md)

**Alvo: Linux com systemd, em equipamentos físicos ou virtuais.** Esta edição não impõe nenhuma marca de processador, placa gráfica, controle remoto ou disco. O instalador está reservado para uma máquina em branco. Ele cria usuários, gera segredos, instala o leitor e painel, e então ativa seus serviços. Não o lance em uma caixa existente para "atualizar".

## Qual perfil escolher?

| Alvo | Primeiro teste | O que verificar |
| --- | --- | --- |
| Raspberry Pi com Linux e ecrã HDMI, sem ambiente gráfico | `drm` | Controlador KMS, saída HDMI e som. O perfil reserva a consola tty1. Mantenha outra via de acesso ao equipamento. |
| Mini-PC, PC ou placa ARM dedicada com ecrã | `drm` sem ambiente gráfico ou `auto` se o mpv já tiver uma saída de vídeo acessível | A conta do serviço precisa de acesso ao dispositivo gráfico e à saída de áudio. Não é exigida uma marca específica. |
| Máquina virtual Linux sem ecrã ou servidor de testes | `headless` | Reprodução e painel web sem imagem nem som no sistema anfitrião. Verifique as capturas de ecrã. Para usar infravermelhos, atribua o recetor USB à máquina virtual. |
| Máquina virtual com ecrã ou equipamento em que a descodificação por hardware falha | `software` | Desativa a descodificação por hardware, não a imagem. Continua a ser necessária uma saída de vídeo funcional e capacidade de processamento suficiente. |

`auto` não força um motor de vídeo e não dá acesso ao serviço para o desktop de outro usuário. `drm` usa `vo=gpu` com o contexto DRM de mpv, para verificar o cartão e seu driver.[14] Não escolher este perfil se uma sessão gráfica já tem o dispositivo. `headless` usa null video e saídas de áudio; ele não transmite para um navegador. Efeitos CRT e exibição física exigem uma saída compatível. Para um novo dispositivo, primeiro validar um único arquivo, sem um filtro.

## Pré-requisito

- Linux com systemd como gerenciador de sistema, Python sistema 3.9 ou posterior (3.10 voz mínima), `venv`, OpenSSL com `-addext`, FFmpeg, libmpv, e utilitários de criação de conta. Unidades usam `LoadCredential=` para devolver segredos para HTTPS; fornecer um systemd que o suporta (247 ou posterior).[13]
- Exemplo abaixo para **Debian 13** com `libmpv2`.[9] Adapte o nome da biblioteca, ferramentas de compilação, cabeçalhos e pacotes ao repositório de distribuição. As atualizações do pacote do painel só gerenciam os sistemas **APT**.
- A conexão necessária para recuperar dependências durante a instalação, a menos que um espelho ou cache adequado já esteja no local. Reprodução local e controle remoto, em seguida, independente da nuvem.

```sh
python3 --version
systemctl --version
sudo apt-get update
sudo apt-get install python3 python3-venv python3-dev build-essential linux-libc-dev \
  libmpv2 mpv ffmpeg fonts-dejavu-core ca-certificates openssl git util-linux curl
```

Para armazenamento, também instalar `cifs-utils` para SMB e/ou `nfs-common` para NFS, se necessário. Para HDMI -CEC, fornecer um adaptador compatível e `cec-client`. A instalação básica favorece o controle remoto da web e um possível receptor FLIRC, sem CEC obrigatório.

## Preparando fontes

Use a cópia completa **Studio**, não um clone virgem. Verificar a presença de `deploy/config.yaml`, `nbxweb.py`, `web/`, `maintenance/` e `scripts/install-studio.sh`. Se você deixar o arquivo fonte, descomprima-o no alvo e então coloque-se em sua raiz. Ele contém arquivos de trabalho e não história Git. Para uma instalação privilegiada, use uma cópia revisada que nem o leitor nem outros usuários podem editar. O instalador não executa o script baixado pelo navegador.

**Repetição sem privilégios, opcional**:

```sh
essai=$(mktemp -d)
bash scripts/install-studio.sh --stage "$essai/racine"
```

O destino deve estar em falta. Este modo prepara os ficheiros, não os vídeos, contas, segredos ou serviços. Não passe esta pasta como um alvo para uma instalação real. Os caminhos de produção são os da próxima secção.

## Apenas para a primeira instalação

### A. De cópia ou de arquivo, sem Git

Em um **novo alvo**, a partir da raiz de Studio, escolha o comando **apenas um**. Modo de cópia pode ser usado imediatamente, mesmo que as alterações para este garfo ainda não foram comprometidas. Ele não cria `.git`. O botão de atualização Git não será capaz de atualizar esta cópia; use B se você precisar dele.

```sh
# TV dédiée sans bureau :
sudo bash scripts/install-studio.sh --install drm
```

```sh
# OU VM de test sans écran ni son :
sudo bash scripts/install-studio.sh --install headless
```

`auto` e `software` também são aceitos. Em caso de falha, levante o passo e os caminhos existentes. O L-installer não apaga nada para começar novamente; não force-o em uma instalação parcial.

### B. Com um clone Git atualizado do painel

Este método requer que **Studio arquivos já estão versionados** em um repositório de confiança, no branch local `studio`. Um pacote criado no commit original sozinho não contém alterações no diretório de trabalho. Não transforme uma instalação sem Git em um clone adicionando um `.git` arbitrário.

Na estação de preparação, **Sem sudo**, no clone limpo:

```sh
bash scripts/install-studio.sh --git-check && \
  git cat-file -e HEAD:scripts/install-studio.sh && \
  git cat-file -e HEAD:nbxweb.py && \
  git bundle create ../studio.bundle refs/heads/studio && \
  git bundle verify ../studio.bundle
```

Transfira o pacote e uma cópia do **A mesma revisão** para o alvo. Compare as impressões digitais dos arquivos transferidos e o SHA do controle com o resultado de `git bundle list-heads /chemin/absolu/studio.bundle`. O pacote é um arquivo de código, não um recipiente de segredos. No alvo, use um caminho absoluto para fora do clone e substitua `drm`, se necessário:

```sh
sudo bash scripts/install-studio.sh --install drm /chemin/absolu/studio.bundle
sudo -u nostalgiabox -H git -C /opt/nostalgiabox status --short --branch
```

O repositório local do leitor não precisa de um `origin` ou ID. O caminho do clone criado é `/opt/nostalgiabox`. Na política de manutenção, permite o depósito HTTPS do seu garfo e do seu ramo. Para alterar a fonte, declare as combinações aceites; só o histórico compatível, com antecedência rápida, pode ser aplicado. Escolha outro clone **Não te mexas.** o serviço: se você realmente mover o leitor, também adaptar o seu `WorkingDirectory`, `ExecStart` e venv. Nunca dê nenhum direito de administrador para a conta do leitor.

## Primeiro início

Os caminhos padrão são mostrados em [deploy](../deploy). `nostalgiabox.service` executa a unidade, `nbxweb.service` o servidor HTTPS sob uma conta separada. Ambos comunicam por `/run/nbx-control/remote.sock`. As pastas de status e configuração são separadas do código.

```sh
sudo systemctl status nostalgiabox.service nbxweb.service --no-pager
sudo journalctl -u nostalgiabox -u nbxweb -b -n 60 --no-pager
sudo openssl x509 -in /etc/nostalgiabox/cert -noout -dates -fingerprint -sha256
```

1. Coloque um vídeo pessoal compatível em `/srv/nostalgiabox/media/Videos/` (majuscule, sem sotaque). O leitor deve ser capaz de cruzar todas as pastas e reproduzir o arquivo. Não altere os direitos de todos NAS. A pasta `_breaks` está reservada para interlúdios.
2. Abra o **`https://127.0.0.1:8443/`** no leitor. De outro computador, você pode manter a conexão local com `ssh -N -L 127.0.0.1:8443:127.0.0.1:8443 utilisateur@adresse-de-la-box`, e então usar o mesmo URL neste computador. Use uma conta pessoal SSH, e não contas de serviço. Verifique a identidade da máquina SSH. A porta local deve permanecer 8443, caso contrário o cabeçalho da máquina será diferente.
3. O certificado auto- assinado é criado para `127.0.0.1` e válido para 365 dias. Verifique a impressão num canal de confiança antes de introduzir a chave. Para uma verificação da linha de comando no leitor: `sudo curl --cacert /etc/nostalgiabox/cert https://127.0.0.1:8443/ -o /dev/null -w '%{http_code}\n'` deve mostrar `200`. Não desactivar a verificação TLS.
4. Em um console privado, veja `/etc/nostalgiabox/admin` com `sudo less /etc/nostalgiabox/admin`. Escolha o idioma do painel, em seguida, digite a chave em **Chave de acesso** → **Iniciar sessão**. Não use o arquivo `automation` para administrar Studio. Não envie nenhuma chave por e-mail ou em uma URL.
5. Abra **Biblioteca → Analisar → Atualizar pastas** e aguarde até o final da pesquisa. Em **Programação → Canais**, verifique o canal **02 · Vidéos**, em seguida, clique em **Guardar rascunho**. Tente **Mudar de canal → Capturar imagem**. Veja [guia](GUIDE.pt.md) para substituir a pasta original, adicionar outros canais e ativar opções de TV.

## Abra o painel para um telefone de rede local

Mantenha o loop local se você não precisar de LAN. Caso contrário, reserve um IPv4 estável para o leitor e um para os clientes. Em `/etc/nostalgiabox/studio.env`, os seguintes valores são **exemplos a substituir**:

```ini
NBX_BIND=192.0.2.10
NBX_ALLOW=192.0.2.21/32,192.0.2.22/32
NBX_PORT=8443
```

`NBX_BIND` é o endereço do leitor, `NBX_ALLOW` contém os endereços de origem autorizados, separados por uma vírgula sem espaços. Mantenha as outras linhas. A ponte controla o endereço do par, o nome da máquina e a origem: use o IPv4 e o porto exatos, não `0.0.0.0`, um alias DNS ou redirecionamento de portas. O URL antigo no loop local não funcionará mais após este switch. Mantenha um acesso de administração local ou SSH.

Se o Wi-Fi obter o seu endereço após o início do serviço, Studio espera até dez minutos para que o endereço configurado esteja disponível, sem ouvir outras interfaces. Uma porta já utilizada continua a ser um erro imediato.

**Registos automáticos de dados.** Instale `nbx_metadata.py` e `nbx_public.py` ao lado de `nbxweb.py`, bem como os arquivos da web e unidade correspondentes. Atualizando apenas a página não é suficiente. A escolha do administrador é salva em `metadata.enabled` no diretório privado do serviço web. Sem ativação, nenhuma busca automática na Internet. Os registros permanecem na base do leitor, não em compartilhamento.

**Tecla opcional TMDB.** Instale também a nova unidade `nbxweb.service` ao atualizar: `StateDirectory=nbxweb-studio` reservas `/var/lib/nbxweb-studio` ao serviço (0700). A chave inserida no catálogo é salva em `tmdb` (0600), fora dos arquivos de mídia e do código. Um identificador systemd `LoadCredential=tmdb:…` já configurado permanece uma prioridade. Não anexe este diretório aos diagnósticos.

Instale um certificado e uma chave correspondentes ao endereço escolhido. Para um certificado auto assinado, em um **shell root no leitor**, após salvar o par existente e o arquivo de ambiente, adapte o IP e então prepare um par separado:

```sh
cd /etc/nostalgiabox
umask 077
openssl req -x509 -newkey rsa:3072 -nodes -days 365 -subj '/CN=NostalgiaBox' \
  -addext 'subjectAltName=IP:192.0.2.10' -keyout key.new -out cert.new
openssl x509 -in cert.new -noout -dates -fingerprint -sha256 -ext subjectAltName
```

Depois de verificar o IP e certificado, coloque os novos arquivos sob os nomes `key` e `cert` (root, `0600` ) e reinicie **apenas** `nbxweb.service`. Verifique a nova impressão digital no telefone. Se Jeedom é usado, também substitua sua cópia do certificado público. Restrinja o firewall local aos clientes esperados. Nunca redirecione esta porta da Internet. Em caso de problema, restaure o par antigo e `studio.env` juntos, em seguida, reinicie a ponte.

### Rede e acesso HTTPS

Utilize `NBX_BIND=auto` em vez de um endereço fixo para iniciar o Studio sem Wi-Fi. O Studio acompanha os IPv4 privados das placas Ethernet e Wi-Fi ativas mesmo quando mudam. Mantenha as restrições de `NBX_ALLOW`. Reserve os endereços e inclua-os no certificado, que não é regenerado automaticamente.

Instale `nbx_network.py` junto de `nbxweb.py`. Mantenha `NBX_BIND` e `NBX_ALLOW`. Inclua os dois IP no certificado (exemplo: `subjectAltName=IP:192.0.2.10,IP:192.0.2.11`) sem perder os nomes existentes. O Studio não altera o certificado nem a confiança do cliente.

A edição opcional requer uma configuração Debian simples com `ifupdown` e `iproute2`. Guarde uma cópia de `/etc/network/interfaces` e mantenha acesso local. Ficheiros incluídos não vazios e perfis complexos não são editáveis. Use `dhclient` para a métrica DHCP e `resolvconf` com integração ifupdown para DNS.

O serviço privilegiado está desativado por predefinição. Após instalar os ficheiros pertencentes a root, verifique os caminhos das unidades antes da ativação. A interface com escuta HTTPS fixa está protegida. Não pare o serviço durante o teste.

```sh
sudo install -o root -g root -m 0644 nbx_net_admin.py /usr/local/lib/nbxweb/
sudo install -o root -g root -m 0644 deploy/nbx-net-admin.service deploy/nbx-net-admin.socket /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nbx-net-admin.socket
```

## Adaptando a máquina

- **Comando**: em `/etc/nostalgiabox/config.yaml`, `input.keyboard: true` e `keyboard_name_filter: flirc` alvo o receptor padrão. Encontre o nome exato com `sudo -u nostalgiabox /opt/nostalgiabox/.venv/bin/python -m evdev.evtest` se este módulo está disponível, ou veja `/proc/bus/input/devices`. Para outro receptor, especifique uma parte específica do seu nome ou um `keyboard_devices` explícito em vez do filtro. Não capturar o teclado geral. Um receptor adicionado após o arranque pode exigir um reinício do leitor. Veja [Jogador → Controle remoto](GUIDE.pt.md).
- **Outras raizes de mídia**: Ajuste em conjunto `NBX_MEDIA_ROOT` em `studio.env`, `media_root` e os caminhos absolutos `channels[].path` no YAML, bem como `media_root` de manutenção. Cada canal deve inicialmente designar uma subpasta. Deixe `prefer_usb: false` com perfis USB. Mantenha a mesma árvore relativa para encontrar os episódios. Não selecione `/` ou uma pasta pessoal mascarada por `ProtectHome`.
- **Controlo por voz**: ver [Google Home e Jeedom](INTEGRATIONS.pt.md). O arquivo `voice.env` é dado apenas ao leitor. Não guarde segredos em YAML ou em `studio.env`.
- **Armazenamento/atualizações**: Siga o [Procedimento para a instalação do agente](MAINTENANCE.pt.md) para ativá- los. Está separado do leitor; não são concedidos direitos de sistema ao painel padrão. `apt` está desativado até que a política o permita. Os caminhos e exemplos de NAS do repositório não são seus perfis.
- **Mudança de perfil**: Editar `NBX_DISPLAY` em `studio.env`. Ao ir para `drm`, instale `deploy/drm.conf` como `/etc/systemd/system/nostalgiabox.service.d/console.conf`; deixando `drm`, salve e remova este único suplemento. Use `sudo systemctl daemon-reload` depois de mudar a unidade. Reinicie `nostalgiabox.service` após qualquer mudança na configuração local do leitor. Não é necessário reiniciá-lo para edições web regulares.

### Opção: Parar confirmado de um FLIRC dedicado

Desactivado por omissão. Para um receptor USB `20a0:0001` dedicado apenas ao leitor, com `keyboard_name_filter: flirc`, um serviço `nostalgiabox.service` sob o utilizador `nostalgiabox` e o seu grupo homônimo privado, deixe `power_off_command: []`. A unidade deve pertencer a este grupo, não ao servidor Web. Durante uma janela de manutenção, salve os ficheiros anteriormente em causa, verifique se nenhum outro aplicativo deve receber as chaves deste receptor, e depois instale os ficheiros da mesma versão das fontes:

```sh
sudo install -o root -g root -m 0644 deploy/99-nbx-flirc.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
# Choisir le nœud du FLIRC (et lui seul), après contrôle de son identité USB.
sudo udevadm info --query=property --name=/dev/input/eventN
sudo udevadm trigger --action=change --settle /sys/class/input/eventN
sudo udevadm info --query=property --name=/dev/input/eventN
# Ne poursuivre qu'après les contrôles ci-dessous.
sudo install -o root -g root -m 0644 deploy/nbx-power.py /usr/local/lib/nbx-power.py
sudo install -o root -g root -m 0644 deploy/nbx-power.socket deploy/nbx-power@.service /etc/systemd/system/
sudo install -D -o root -g root -m 0644 deploy/99-ir-power.conf /etc/systemd/system/nostalgiabox.service.d/99-ir-power.conf
sudo systemd-analyze verify nostalgiabox.service nbx-power.socket nbx-power@.service
sudo systemctl daemon-reload
sudo systemctl restart nostalgiabox.service
```

Substituir `eventN` pelo nó identificado; repetir para cada interface do receptor. No Debian 12, exigir `NBX_IR_DEDICATED=1`, **`nbx-flirc` presentes e `power-switch` ausentes de `CURRENT_TAGS`** (sem histórico `TAGS` ). A regra mantém uma etiqueta explícita: com udev 252, remover o último rótulo sem substituí-lo pode deixar o antigo no evento. Verifique se os descritores de `systemd-logind` em `/proc` já não apontam para este FLIRC, e que os botões no caso não mudaram. Se um controle falhar, não ative a parada e não tente a tecla Power. Não altere o comportamento de login geral.

O complemento inicia o socket com a unidade. Somente o processo principal, controlado por UID e PID, pode pedir-lhe para parar. Ao abrir o receptor, a unidade só envia `CHECK`. Verifique o log e **Leitor → Comando**; a confirmação é desabilitada sem qualquer saída de vídeo útil ou se o controle falhar. Nunca valide o desligamento real remotamente sem meios de reativar a máquina. Para desativar, remover `99-ir-power.conf`, recarregar systemd, reiniciar a unidade fora do programa, em seguida, parar `nbx-power.socket`. Mantenha a regra enquanto o FLIRC é usado para não renderizar a chave para logind.

## Testes de aceitação

Em um alvo de teste, verifique o início sem NAS, o HDMI, o som e as teclas, em seguida, o zapping, captura e retomada de duas canais após reiniciar. Verifique separadamente o retorno de armazenamento ea recusa de outros clientes. Em uma VM sem saída, validar o JPEG ea API sem concluir que a saída HDMI funciona. Não teste as atualizações reais em um sistema de produção sem backup e janela de desligamento.

Controlos de uma cópia de desenvolvimento isolada, **sem privilégios**:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,studio]'
.venv/bin/python -m pytest -q
bash -n scripts/install-studio.sh
shellcheck scripts/install-studio.sh
node --check web/controls.js && node --check web/maintenance.js
php integrations/jeedom/test.php
```

Para incluir testes SDK, adicione `voice` extra com Python 3.10+. Para reproduzir telas, instale Playwright no venv então Chromium, ou forneça `CHROME` com o caminho Chrome instalado e skip Chromium instalação. Use um diretório temporário privado e **curto** para soquetes Unix. Estes comandos usam conteúdo gerado localmente, não seus vídeos:

```sh
.venv/bin/python -m pip install playwright
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}"
.venv/bin/python -m playwright install chromium
sortie=$(mktemp -d)
HOME="$sortie" TMPDIR="$sortie" NBX_SHOTS="$sortie/images" \
  .venv/bin/python tests/studio_browser.py
```

A receita do navegador exercita API HTTPS, mpv sem tela e download JPEG. O sinal de IR é simulado; as capturas do menu de TV vêm da renderização do leitor. Nenhuma instalação, `apt-get upgrade`, flash remoto, chamada de conta do Google ou implantação de hardware é feita.

## Fontes

[9] https://packages.debian.org/trixie/libmpv2
[13] https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
[14] https://mpv.io/manual/stable