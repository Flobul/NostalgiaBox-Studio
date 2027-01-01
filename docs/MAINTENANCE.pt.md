# Manutenção opcional da NostalgiaBox

[Français](MAINTENANCE.md) · [English](MAINTENANCE.en.md) · [Deutsch](MAINTENANCE.de.md) · [Italiano](MAINTENANCE.it.md) · [Español](MAINTENANCE.es.md) · **Português** · [Nederlands](MAINTENANCE.nl.md) · [Guia ilustrado](GUIDE.pt.md)

> Tradução automática. Consulte o original francês antes de executar comandos administrativos. As capturas mostram a interface em francês.

O leitor e o comando funcionam sem este componente. Se não existir um socket, os dois separadores de administração indicam que a manutenção está indisponível e permitem tentar novamente. Não existe um comando alternativo através de `sudo`.

## Administração no Studio 1.5.0

- **Informações**: um traço indica uma medição indisponível. A CPU e o débito requerem duas medições. Os registos filtrados mostram hora, prioridade e categorias conhecidas, não as mensagens completas. O SMART depende do disco, das permissões e do `smartctl`. A ausência de dados não garante que o disco esteja saudável. O pacote Debian `smartmontools` fornece esta ferramenta. A leitura manual não requer monitorização contínua.
- **Serviços**: os reinícios estão desativados por predefinição. Um administrador local pode definir `NBX_SERVICE_RESTART=1` no ambiente de `nbx-maint`. Confirme no Studio com o leitor em espera. Atualize a página e verifique o estado: a aceitação não garante o sucesso. A recuperação da rede está excluída.
- **Armazenamento**: a montagem automática de um volume USB autorizado aguarda que o leitor esteja livre. Depois de o desmontar manualmente, desligue-o e volte a ligá-lo. Não há desmontagem forçada. O explorador mostra apenas o índice. Expanda as pastas na árvore ou escolha um nível do caminho. Voltar e Seguinte guardam a página consultada.
- **Canais**: sem seleção explícita de ficheiros, uma pasta de reserva distinta pode ser usada ao reconstruir a programação se todas as pastas habituais estiverem desligadas. Não há mudança instantânea durante a reprodução.
- **Cópias de segurança**: exportação manual, diária ou semanal. O agendamento começa desativado. Após verificar a escrita, o gateway guarda 1 a 30 exportações (7 por predefinição) na pasta privada `snapshots/`. Transfira uma cópia externa. Não inclui conteúdos multimédia nem uma imagem do sistema. Verifique a pré-visualização antes de restaurar.

Consulte as [ferramentas de rede](NETTOOLS.md) e as [versões do leitor](RELEASES.md). Um arquivo TAR não basta. Instale `care.py` e `release.py` com os outros módulos do agente.

## Instalação local (cartão ARM, PC ou VM Linux )

Pré-requisitos: systemd, sistema Python ≥ 3.9 com biblioteca padrão, contas separadas e não-privilegiadas `nostalgiabox` (leitor) e `nbxweb` (grupo `nbxweb` ). Reserve esta última conta na Ponte HTTPS. Nenhum deles deve ter quaisquer direitos administrativos, acesso ao motor do recipiente ou escrever em unidades, executáveis do sistema ou arquivos de política.

Dependendo dos perfis: Git e certificados CA para HTTPS, `apt-get` para Debian e derivados, `mount` / `umount` de util-linux, `cifs-utils` para SMB, `nfs-common` para NFS, udev e driver de kernel para o sistema de arquivos USB. Os executáveis esperados estão em `/usr/bin`. Em uma VM, transmita o dispositivo USB, não apenas um disco virtual.

**Fontes de confiança separadas.** O operador examina o componente e o implementa de um arquivo ou de uma área de preparação protegida por raiz. Nunca inicie estes comandos a partir do clone que pode ser modificado por `nostalgiabox`, nem aponte o serviço ou um link simbólico para ele. O servidor HTTPS, o painel montado e suas unidades também devem ser instalados separadamente. As atualizações de Git jogadores não duplicam nada de especial.

Exemplo para **primeira instalação**, raiz, a partir da raiz desta cópia verificada:

```sh
install -d -o root -g root -m 0755 /usr/local/lib/nbx-maint /usr/local/lib/nbx-maint/maintenance
install -o root -g root -m 0644 maintenance/*.py /usr/local/lib/nbx-maint/maintenance/
install -o root -g root -m 0644 maintenance/nbx-maint.service /etc/systemd/system/nbx-maint.service
install -d -o root -g root -m 0700 /etc/nbx-maint /etc/nbx-maint/credentials
install -o root -g root -m 0600 maintenance/policy.example.json /etc/nbx-maint/policy.example.json
install -d -o root -g root -m 0755 /srv/nostalgiabox /srv/nostalgiabox/media
```

Crie **Local** `/etc/nbx-maint/policy.json`, root downer, modo `0600`, adaptando o exemplo. Não ative perfis fictícios. `{}` é uma política válida sem quaisquer direitos. Nunca sobrescreva qualquer política ou segredos existentes ao atualizar. Todos os diretórios pai de arquivos protegidos, raiz de mídia e clone devem pertencer ao root, sem link de grupo ou escrita ou outros. A raiz de mídia é um diretório local dedicado, não a configuração ou pasta de dados editável do leitor.

Após a configuração, verificação fora da grelha e, em seguida, iniciar:

```sh
/usr/bin/python3 -I -S -B -c 'import sys; sys.path.insert(0,"/usr/local/lib/nbx-maint"); from maintenance.policy import load; load()'
systemctl daemon-reload
systemctl enable --now nbx-maint.service
systemctl status nbx-maint.service
stat -c '%a %U:%G %n' /run/nbx-maint/control.sock
```

Resultado esperado para o soquete: `660 root:nbxweb`. A unidade prepara `/run/nbx-maint` e `/var/lib/nbx-maint`; permanece no espaço de montagem do host. Não adicione a ele `PrivateTmp`, `PrivateMounts` ou um isolamento dos caminhos que mascarariam suas montagens para o leitor. Lança `/usr/bin/python3 -I -S -B /usr/local/lib/nbx-maint/maintenance/__main__.py` desde `/`, sem venv, `site` nem importação do leitor. **Sem ligação** desde `/usr/local/lib/nbx-maint` em torno `/opt/nostalgiabox`.

Qualquer alteração de política requer `systemctl restart nbx-maint.service` **após a conclusão do trabalho**. Cada operação reler a política antes de iniciar; uma diferença bloqueia o trabalho e a reconexão automática até reiniciar. Uma reinicialização invalida as antevisões e perde o histórico na memória. Os suportes já montados permanecem montados. Não remova um perfil antes de ter desmontado.

## Política

Veja [`maintenance/policy.example.json`](../maintenance/policy.example.json). Os quatro campos são opcionais: `git` e `mounts` são por padrão listas vazias, `apt` é `false`, `media_root` é `/srv/nostalgiabox/media`. Chaves desconhecidas ou repetidas e tipos incorretos são recusados. Limites: 64 Kio, 16 perfis por lista, `id` único em sua lista (1 a 40 caracteres ASCII, alfanumérico inicial então alfanumérico, `_` ou `-` ). Caminhos e fontes são limitados a 240 caracteres; nenhum espaço, opções, `..` ou metacaracterizador shell.

### Exemplo: seu garfo e um disco USB

No leitor, levante o sistema de arquivos eo UID do volume de dados com `lsblk -o NAME,TRAN,FSTYPE,UUID,MOUNTPOINTS`. Identifique o volume certo sem depender do nome `sda` ou `sdb`. Para a unidade, verifique a pasta de trabalho com `systemctl show nostalgiabox.service -p WorkingDirectory`. O caminho do repositório, raiz de mídia e ponto de montagem são **três locais diferentes**.

Exemplo de `/etc/nbx-maint/policy.json` para uma instalação Git. Substituir a conta, ramo, caminho, UUID e tipo de volume. Em modo cópia, use `"git": []`; sem disco, `"mounts": []`. Se já existir uma política, salve-a e complete as listas em vez de substituir o arquivo.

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

1. Verifique o arquivo com o comando Python da seção anterior. Espere até que as tarefas sejam concluídas e inicie ou reinicie o agente. **Atualizações** deve propor o caminho escolhido e branch. Para propor dois garfos ou dois branches, adicione um segundo item em `git` com outro `id`.
2. Em **Biblioteca → Armazenamento**, monte `archives` e então ative a sua reconexão, se desejar. Com este exemplo, o diretório é `/srv/nostalgiabox/media/archives`. Em **Programação**, atualize as pastas e abra `archives` para escolher uma subpasta. O nome mostrado é o do perfil, não o nome do hardware do disco.
3. Para adicionar um NAS, pegue a entrada SMB ou NFS do arquivo de exemplo com outro `id`. Para remover um perfil, primeiro desativar sua possível reconexão, removê-lo, em seguida, remover a sua entrada e verificar novamente a política. Vídeos não são excluídos.

### Leitor · Git

Cada entrada aprova **um trio**: `path` absoluto do clone existente, `repo` HTTPS público sem identificadores, porta explícita, parâmetro ou redirecionamento, fonte `branch`. Adicione um perfil com outro `id` para cada combinação adicional. Os três seletores filtram-se uns aos outros. O navegador envia apenas o identificador.

- O clone auto-suficiente, completo e dedicado pertence ao `nostalgiabox` e não é inscritível pelo grupo ou outros. Prepare-o, bem como o seu venv editável, **sob esta conta**, nunca como root. Mantenha a configuração e os dados de trabalho fora do clone. Não use worktree, submódulos, configuração personalizada Git, filtro ou mecanismo de autenticação. Não é suportado o Git no.
- A "Versão de verificação" requer uma ramificação local e uma árvore limpa (incluindo ficheiros não rastreados). A referência remota é lida separadamente do clone. Se necessário, o `fetch` escreve objectos e o `FETCH_HEAD`, mas não os ficheiros do leitor. A antevisão apresenta os dois identificadores de commits, a ramificação local e o número de commits. Differing history or back: recusa.
- O "Aplicar" verifica novamente o repositório, a ramificação e as revisões e executa `merge --ff-only --no-overwrite-ignore` **no ramo local atual** para o commit pré- previsto. O branch de origem pode carregar outro nome. Sem alterações de ramificações, reset, stash, push, script do garfo, instalação Python ou chamada Git preferida. O Git é lançado com o UID/GID real do leitor, sem grupos adicionais, ganchos, prompts ou configuração global. Não modifique o clone em paralelo.
- Após o sucesso, reinicie localmente `nostalgiabox.service` para carregar o novo código. Se as dependências tiverem mudado, atualize o venv sob a conta do leitor. Nem `nbxweb.service` nem manutenção são atualizadas ou reiniciadas pela ação Git.

### Sistema · APT

Para ativar explicitamente o `"apt": true` apenas em uma máquina onde as fontes de pacotes do sistema, chaves, ganchos e scripts são administrados e aprovados localmente. "Atualizar índices e simular" realmente executa `apt-get update`, então simula `upgrade --no-remove`. A interface mostra o total e o total de mudanças de versão simuladas. Nenhuma confirmação parcial: além de 512 pacotes ou uma lista de mais de 98 304 caracteres, use o console local. Uma configuração dpkg esperando fora dos pacotes propostos também bloqueia o procedimento.

O serviço compara uma nova simulação completa com a antevisão antes de `apt-get --assume-yes --no-remove … upgrade`. Nenhum nome de pacote, repositório, opção ou comando fornecido pelo navegador; no `dist-upgrade`, `autoremove` nem reinicialização da máquina. Os pacotes do sistema podem executar os seus próprios scripts de raiz e reiniciar serviços. Não inicie outro gerenciador de pacotes em paralelo: simulação e instalação não constituem uma única transação. Em caso de desligamento, falha ou exceder o atraso de instalação (1 h), verifique localmente APT e dpkg antes de qualquer recuperação. Não interrompa o serviço durante a instalação.

### Apoio e partilha

`media_root` deve ser uma sub-pasta de `/srv`, `/mnt` ou `/media`, distinta do clone. Cada destino é estritamente `<media_root>/<id>`: pasta criada a pedido, vazia, protegida por raiz, sem links. As montagens são **somente leitura** ( `ro,nosuid,nodev,noexec` ). O serviço consulta `/proc/self/mountinfo`, recusa os pontos ocupados, sobrepostos ou não conformes e verifica o resultado após cada ação. Nenhuma modificação de `fstab`, desmontagem forçada ou atraso. Reserve estes destinos para serviço; evite um segundo auto-montador. Adicione o caminho exibido para a biblioteca de mídia do leitor, em seguida, reinicie sua análise se necessário.

- **SMB**: `type: "smb"`, `source: "//nas.example.org/Films"`, `credentials: "salon"`. SMB 3.0. Criar na caixa `/etc/nbx-maint/credentials/salon`, raiz `0600`, com linhas `username=…`, `password=…` e possivelmente `domain=…`, de acordo com o formato de `mount.cifs`. Usar uma conta NAS limitada à reprodução. Nem alias, nem caminho de sigilo, nem conteúdo transmitido ao painel. Não colocar os identificadores no URL, repositório ou histórico do terminal.
- **NFS**: `type: "nfs"`, `source: "nas.example.org:/exports/series"`. NFSv4 no TCP, sem identificação fornecida pelo painel. Restrinja o lado de exportação NAS e ajusta os direitos de leitura da conta `nostalgiabox`.
- **USB**: `type: "usb"`, `uuid` do sistema de ficheiros, tal como mostrado em `/dev/disk/by-uuid`, `fs` entre `ext4`, `exfat`, `vfat`, `ntfs3` (se suportado pelo kernel). Use um meio de dados de confiança: um UUID não é prova de identidade material. O serviço verifica o dispositivo de bloco, a sua USB descida em sysfs e montagens existentes. Para ext4, manter os direitos Unix necessários, o próprio volume exigido ( `noload` ).
- A ausência do campo USB `reconnect` proíbe a configuração automática. A sua presença (`false` ou `true` ) permite que o administrador altere a configuração e dê o seu valor inicial. A preferência persistente por par `id:uuid` em `/var/lib/nbx-maint/reconnect.json` é prioritária. A verificação ocorre no início e a cada 15 segundos, mesmo sem uma interface aberta, a menos que a operação esteja a competir. O serviço tenta normalmente remover uma montagem antiga USB **previamente identificado** s. perdeu o seu suporte, depois para subir o volume aprovado após o seu regresso. Se a montagem estiver ocupada, pare a leitura. Se a identidade estiver incerta após uma desconexão ou reiniciar, verifique localmente. Desactivar a reconexão antes do desmantelamento manual. Uma desmontagem não formata nem desliga o suporte.

O ponto de montagem vazio criado pelo agente permanece legível pelo leitor após desmontar ( `0755`, root). Os direitos de uma pasta já presente não são alterados. Verifique separadamente que **Volume montado** permite a reprodução e a travessia de pastas em `nostalgiabox`. Evite diretórios do sistema e links para fora do volume.

### Assistente de Código (opcional, desativado sem autorização local)

Não habilitar o assistente para a exibição do catálogo apenas. Uma montagem existente permanece detectada pelo leitor sem perfil. O assistente substitui os perfis clássicos, não se sobrepõe a eles. Qualquer modificação destas permissões é feita localmente com os direitos do sistema, fora do painel.

1. Salve a política e as preferências. Verifique se o serviço usa uma conta de leitor separada da do painel, que `/run/nbx-maint` é visível do leitor e que o agente pode anexar o socket `/run/nbx-control/remote.sock`. Prepare `/srv/nostalgiabox/sources` (root, 0755, unlinked), fora da raiz principal e de qualquer clone. Não crie nada no compartilhamento principal.
2. Em `/etc/nbx-maint/policy.json`, manter `media_root` igual à raiz principal, `mounts: []` e adicionar `sources`, lista de suportes apenas aprovados (16 máximo). O mesmo formato SMB, NFS ou USB como acima, sem `reconnect`. Para observar uma entrada do sistema, apenas um elemento pode assumir o formulário `{"id":"principal","type":"smb","source":"//nas.example.org/Films","fstab":true}`; sua fonte deve corresponder exatamente à entrada existente. Não duplicar a montagem. Uma montagem do host de escrita permanece protegida contra ações de montagem e desmontagem; adoção requer confirmação e não reescrever `fstab`.
3. Se a pasta principal de conteúdos for um ponto de montagem, configure `NBX_STORAGE=1` e `NBX_REQUIRE_MOUNT=1` no serviço do leitor. Verifique se a pasta é só de leitura e se as montagens secundárias estão visíveis e são só de leitura. Recarregue as unidades após a alteração. Reinicie o agente e o leitor apenas quando não houver reprodução nem tarefas em curso, mantendo o estado de espera. Antes de adicionar uma fonte, verifique as variáveis do processo, as montagens visíveis para o leitor e o acesso ao catálogo.
4. Em **Armazenamento**, em standby e sem análise, teste a reprodução antes de adicionar uma fonte. A montagem de uma unidade USB autorizada em modo de só leitura verifica o acesso e guarda a fonte em modo manual. A partilha principal de `fstab` autorizada em `sources` pode ser montada ou desmontada sem a adotar. Tanto `fstab` como a montagem ativa requerem `ro,nosuid,nodev,noexec`. No modo a pedido, a operação também controla a unidade `.automount`. A deteção por si só não concede permissões. Preferências estão em `/var/lib/nbx-maint/sources.json`; o leitor recebe apenas os identificadores aprovados via `/run/nbx-maint/sources.json`. Um suporte adicional é montado sob `/srv/nostalgiabox/sources/<id>`. Demonstrar de forma limpa e remover a preferência antes de excluir a autorização. Nunca forçar uma desmontagem recusada.

## Contrato de integração

`web/maintenance.js` é concatenado antes do script principal no HTML protegido por CSP. Após a autenticação do administrador, ligue uma vez `const cleanup = window.initMaintenance({api, notice})` com `#updatesContent` e `#storageContent` presente. Na desconexão, ligue para `cleanup()`: pare de rastrear, apague ambos os painéis, desconhecimento das respostas tardias. Uma ação já iniciada continua. `api('maintenance', corps)` retorna o objeto JSON ou levanta um erro com `message`; `notice(texte, erreur)` recebe o resultado do trabalho seguido.

A ponte HTTPS reserva `POST /api/maintenance` para administradores e usa uma conexão Unix por solicitação em `/run/nbx-maint/control.sock`. Controle local do par em `SO_PEERCRED` (UID `nbxweb` ou raiz). Apenas uma linha UTF-8 completada por LF, pedido de 4.096 bytes máximo LF incluído: `["maintenance",{...}]`. Resposta: `[code,{...}]` seguido por LF. A ponte devolve o código e objeto, não o envelope. Se o serviço estiver faltando, responda `503` com uma chave `error`. Nenhuma passagem através do soquete do leitor.

| Corpo exato (sem outro campo aceito) | Efeito |
| --- | --- |
| `{"action":"status"}` | `200`: `{git, apt, mounts, busy, job}`. |
| `{"action":"git_preview","id":"studio"}` | Verifica o trigêmeo aprovado. |
| `{"action":"apt_preview"}` | Atualizar índices e simular. |
| `{"action":"apply","token":"…","confirm":true}` | Confirme exatamente a última visualização válida. |
| `{"action":"mount","id":"films","confirm":true}` | Faz um perfil. |
| `{"action":"unmount","id":"films","confirm":true}` | Demonstrar um perfil. |
| `{"action":"reconnect","id":"archives","enabled":true,"confirm":true}` | Activar ou desactivar a reconexão USB; `enabled` é um booleano. |

- Além de `status`, aceitação assíncrona `202` com `{job}`. **Não confunda aceitação com sucesso.** Pergunte `status` até `busy:false` e verifique `job.id`. Apenas um trabalho de cada vez, incluindo a reconexão. Este último pode fazer `busy` verdadeiro sem substituir o último manual `job`. Apenas um histórico na memória, compartilhado entre administradores.
- `job` é inicialmente `null`, caso contrário `{id, action, profile, state}`. `profile`: ID ou `null` para APT. `action`: acção solicitada, excepto `apply` resolvido em `git_apply` ou `apt_apply`. `state`: `running`, `failed` com `error` texto ou `done` com `result`. Visão geral Git: `{local_branch,current,target,count}`; APT: `{count,packages}`. Outros sucessos: `{message}` e `current` para Git. Se `count > 0`, `job.token` e `job.expires_in` (segundos) estão presentes para um máximo de 600 s. Uso único, invalidação do próximo trabalho manual aceito. O símbolo não substitui a autenticação.
- `git` contém perfis `{id,path,repo,branch}`, `apt` a booleano. `mounts`: `{id,type,target,mounted,conflict,issue}` mais `source` para NAS ou `{uuid,fs,available,stale,reconnect}` para USB. `issue` é `null` ou uma mensagem; `reconnect:null` significa não autorizado.
- Recusa imediata: `400` formulário, `403` opção / perfil proibido, `409` trabalho concorrente ou visualização inválida, `503` indisponibilidade, sempre `{error: "…"}`. Após uma pausa, leia o status novamente; **não repetir uma mutação automaticamente**.

## Verificação e retirada

Das fontes, sem privilégios:

```sh
python3 -B -m unittest discover -s tests -p 'test_maintenance*.py'
node --check web/maintenance.js
```

Os testes usam diretórios temporários, um par de soquetes e comandos simulados para operações preferenciais. Git local é opcional e ignorado em raiz; Node é opcional para o teste de interação JS. Sem acesso NAS, APT ou edição real. Em uma caixa de receita, separadamente verifique os direitos, visibilidade do volume pelo leitor, retirada/retorno USB, tanto pré-visualizações e exclusão durante um trabalho. Diagnósticos: `journalctl -u nbx-maint.service`, APT /dpkg logs e host mount status.

Para remover o componente: aguarde o fim das operações, desactivar a reconexão, remover os perfis e depois `systemctl disable --now nbx-maint.service`. Manter ou remover separadamente a unidade, o código instalado, a política, as preferências e os segredos sob controlo do operador. Nunca remova recursivamente a raiz da mídia.
