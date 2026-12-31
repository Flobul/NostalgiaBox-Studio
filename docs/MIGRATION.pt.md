# Migrar sem perder os canais nem as definições do comando

[Français](MIGRATION.md) · [English](MIGRATION.en.md) · [Deutsch](MIGRATION.de.md) · [Italiano](MIGRATION.it.md) · [Español](MIGRATION.es.md) · **Português** · [Nederlands](MIGRATION.nl.md)

> Tradução automática. Consulte o original francês antes de executar comandos administrativos. As capturas mostram a interface em francês.

[Instalação](INSTALLATION.pt.md) · [Guia ilustrado](GUIDE.pt.md) · [Manutenção](MAINTENANCE.pt.md)

**Não inicie a nova instalação em uma unidade existente.** Recusa os caminhos e contas já presentes. O modo `--stage` não implementa nada. Em caso de dúvida, preparar outro cartão SD, um disco de teste ou uma VM e manter o sistema antigo pronto para reiniciar é o método mais fácil.

## Transferência entre dois leitores Studio

1. Na unidade original **Administração**, salve suas alterações. Em **Sistema → Cópias de segurança → Definições portáteis**, clique em **Exportar definições**. Mantenha o arquivo JSON privado: ele contém os nomes de suas canais e pastas.
2. No novo reprodutor, faça as mesmas pastas, episódios e jingles disponíveis sob a nova raiz, e depois termine a análise. Configure o receptor dedicado se transferir chaves personalizadas. A saída de áudio continua a ser a do destino.
3. Ponha o leitor em standby. Escolha **Importar e pré-visualizar** (máximo 3.5 Mio). Canais de controle, seleções, horários, logotipos, regras de transmissão, configurações de áudio/vídeo, opções de TV e chaves Studio. Confirme em dois minutos. Só a pré-visualização não muda nada.
4. Verifique o resultado. Para cancelar a última transferência, volte a dormir e use **Pré-visualizar as definições anteriores à última importação** e confirme. Este retorno é separado da restauração da última edição local.

Este arquivo não clona a máquina. Vídeos, jingles, registros de catálogos, posições e histórico, configurações do sistema e YAML, programação interna de FLIRC, chaves e acessos associados permanecem separados. Os serviços externos usam a configuração local. Para também preservar dados privados, planeie o backup separado descrito abaixo.

## 1. Inventário pré-parado

- Anote o modo de reprodução, o canal, o episódio, o volume, o estado de espera, o perfil de vídeo e o dispositivo de áudio. Registe os caminhos reais dos ficheiros multimédia, os pontos de montagem, as versões e o ramo Git, se aplicável. Distinga os ficheiros locais das partilhas de rede e as montagens automáticas das manuais.
- De Linux, consulte `systemctl status nostalgiabox nbxweb nbx-maint`, `systemctl cat nostalgiabox`, `findmnt` e `lsblk -f` localmente. Um serviço ausente é normal em algumas versões. Não publique saídas ou arquivos de ambiente.
- Verifique se não existem atualizações ou escritos de suporte em andamento. Uma parada interrompe a reprodução. Decida sobre uma janela de desligamento e como rever a TV se a nova instalação falhar.

## 2. Proteção privada

Para uma cópia de segurança consistente, deixe o trabalho ser concluído, evite comandos remotos durante a intervenção e desligue a unidade corretamente durante a cópia de seu status. Um desligamento limpo registra a retomada. Não desconecte um volume ativo. Respeite os nomes e locais de sua instalação, não apenas os do exemplo.

| Elemento | A manter |
| --- | --- |
| Ex-leitor | `config.yaml`, possível `state_file`, `key_overrides`, fontes, visuais, clipes personalizados, scripts e unidades locais, referência Git e trabalho de não compromisso. |
| Configuração Studio | `/etc/nostalgiabox/config.yaml`, `studio.env`, possivelmente `voice.env`, certificados e duas chaves de acesso. Segredos não entram em Git ou em um arquivo público. |
| Dados Studio | `/var/lib/nostalgiabox/settings.json`, `settings.previous.json`, `resume.json`, possivelmente `playback.json`, `remote.json`, `features.json` e ficheiro `backups`. O marcador temporário `standby.once` não é uma configuração permanente. |
| Divulgação e acompanhamento | Em `/var/lib/nostalgiabox/`, mantenha os arquivos presentes: `station.json` (opções), `airing.json` (marcas), `durations.json` (cache), `viewing.json` (história privada e tempo consumido) e pasta `logos/`. Copie-os separadamente das configurações de canal. Não publique esses dados pessoais. |
| Manutenção | `/etc/nbx-maint/` inclui política e identificadores, `/var/lib/nbx-maint/reconnect.json`, add-ons a systemd e regras de montagem que lhe pertencem. |
| Multimédia | Cópia de segurança separada dos vídeos originais, `tile.jpg`, `tile.png` e `_breaks`. Não passar recursivamente o NAS ou volumes inadvertidamente montados. |

Exemplo **numa instalação Studio**: A partir de uma shell root, para um novo arquivo em uma localização de backup já privada e protegida. Adapte a lista aos caminhos atuais. Os seguintes comandos não salvam vídeos ou manutenção.

```sh
umask 077
archive=/root/nostalgiabox-avant-migration.tar.gz
test ! -e "$archive" && tar --one-file-system -C / -czf "$archive" etc/nostalgiabox var/lib/nostalgiabox
tar -tzf "$archive" >/dev/null
sha256sum "$archive"
```

Mantenha uma cópia criptografada fora do player e verifique se os arquivos podem ser re- lidos em uma pasta privada. Nunca restaure um arquivo acima de `/` sem exame. Os instantâneos automáticos do YAML (até cinco cópias modificadas, controles aproximadamente a cada minuto) não substituem esta cópia de segurança.

## 3. Espalhe sobre o novo alvo

1. Instale Studio no alvo em branco. Deixe a voz e manutenção fora do serviço. Primeiro teste com um vídeo local não sensível, o painel de loop local e novas chaves.
2. Reproduza as **caminhos relativos** pastas sob a raiz de mídia. Em caso de mudança de raiz, afina `NBX_MEDIA_ROOT`, `media_root`, o `path` do YAML e a política de manutenção. Não use um link simbólico para sair da raiz. Uma pasta ou renomeação de arquivo muda o ID do episódio.
3. Apenas tome as opções úteis do YAML: números, nomes, caminhos, ordem, filtros, periféricos, chaves. Mantenha um canal explícito para iniciar mesmo com um disco ausente. Deixe o `power_off_command: []` a menos que tenha revisto especificamente este comando antigo. Não reutilize contas, UID ou drivers de outra máquina cega.
4. Para uma migração **de Studio para Studio**, pare a unidade de destino antes de restaurar arquivos de status. Devolva os JSONs necessários sob `/var/lib/nostalgiabox` com o proprietário `nostalgiabox`, direitos `0600`, pasta `0700`. Não copie `.venv` ou os soquetes binários, caches ou extensões de outra arquitetura. As configurações da web válidas têm precedência sobre os valores iniciais do YAML.
5. Para uma configuração antiga sem Studio, levante as cordas e chaves no YAML e, em seguida, recriar as escolhas específicas em **Programação → Canais** e **Leitor → Comando**. Ler configurações simples antigas tenta combinar números existentes; formatos estrangeiros, títulos e posições de renome de outra biblioteca não são garantidos. Arquivo `remote.json` não é o microprograma FLIRC.
6. Verifique os direitos da conta do leitor, reinicie no alvo e controle **Sistema → Informações**. Verifique também o estado de espera: Pare e ligue o leitor de volta não garante que a unidade permanecerá desligada. Selecione **Automático** se a saída antiga não existir mais.
7. Reactivar um armazenamento de cada vez, depois as opções. Desactivar qualquer automontagem anterior concorrente antes de atribuir o mesmo volume ao agente. Transferir as teclas de integração selectivamente e atualizar o lado do certificado Jeedom. Só um dispositivo deverá usar o mesmo ID TV Sinric Pro.

## 4. Verificação e reversão

Controlar uma repetição em duas canais após reiniciar, a pressão de uma chave real, navegar numa pasta não utilizada, um calendário fechado, uma recusa em capturar em standby e reprodução de um vídeo NAS. No disco da receita, testar a reconexão após desmontagem segura e reconexão. Não causar uma desconexão súbita durante a reprodução. Compare as resoluções, o som e a carga do processador no alvo.

**Cancelar Editar**: em **Sistema → Cópias de segurança**, restaurar a versão anterior. Isto não devolve o software antigo, opções de TV, controle remoto ou chaves.

**Cancelar migração**: Pare a nova instância após o trabalho, desabilite sua reconexão USB e remova seus suportes. Substitua o cartão original, o disco ou o instantâneo, controle as montagens e apenas reative uma instância. Em caso de mudança de versão de software, também restaure os dados do mesmo backup. Não use `reset` Git exclusão forçada ou recursiva da pasta de mídia. Uma atualização APT sss cancela com as ferramentas ou backup do sistema, não em Studio.
