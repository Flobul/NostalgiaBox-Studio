# Google Home e Jeedom

[Français](INTEGRATIONS.md) · [English](INTEGRATIONS.en.md) · [Deutsch](INTEGRATIONS.de.md) · [Italiano](INTEGRATIONS.it.md) · [Español](INTEGRATIONS.es.md) · **Português** · [Nederlands](INTEGRATIONS.nl.md)

> Tradução automática. Consulte o original francês antes de executar comandos administrativos. As capturas mostram a interface em francês.

[Guia](GUIDE.pt.md) · [Instalação](INSTALLATION.pt.md) · [Manutenção](MAINTENANCE.pt.md)

Ambas as integrações são independentes. O painel web, pastas locais e trabalho de controle remoto sem eles. Uma ordem de voz ou Jeedom controla o **leitor**, não o setor de alimentação da tela.

## Google Home via Sinric Pro

**O que está a sair da rede.** L-option, inicialmente desativado, abre uma conexão ao serviço Sinric Pro. Não embarca em nenhum microfone ou reconhecimento de voz local. Nenhuma porta de caixa está aberta na Internet. O SDK escolhido é `sinricpro` 6.0.0 (mínimo Python 3.10). [6]

1. Em Sinric Pro, crie um dispositivo **TV** e dê-lhe um nome separado, por exemplo "Retro TV". Remova o seu ID e as duas chaves da aplicação. Não publique estes valores.
2. Na máquina que executa Studio, verifique o intérprete e depois instale a extensão de voz sob a conta do leitor, a partir da cópia confiável. Faça-o durante uma parada programada, não no meio de uma reprodução.

```sh
cd /opt/nostalgiabox
sudo -u nostalgiabox -H .venv/bin/python -c 'import sys; assert sys.version_info >= (3,10)'
sudo -u nostalgiabox -H .venv/bin/python -m pip install -e '.[studio,voice]'
sudo -u nostalgiabox -H .venv/bin/python -c 'from sinricpro import SinricProTV'
```

3. No leitor, crie ou edite `/etc/nostalgiabox/voice.env` com um editor local, proprietário `root:root`, direitos `0600`. Substitua os três valores no arquivo, não na linha de comando. Não copie nenhuma chave no navegador, logs ou Git.

```ini
SINRICPRO_APP_KEY=REMPLACER_PAR_LA_CLE_APPLICATION
SINRICPRO_APP_SECRET=REMPLACER_PAR_LE_SECRET_APPLICATION
SINRICPRO_DEVICE_ID=REMPLACER_PAR_IDENTIFIANT_TV
```

4. Inicie `sudo systemctl restart nostalgiabox.service` para ler o ambiente novamente. Em **Sistema → Integrações**, verifique **Google Home via Sinric Pro** → **Aplicar opções de TV** → confirmar a conexão externa. **Recarregar opções de TV** deve então indicar "conectado".
5. Em Google Home, adicione um dispositivo compatível Google Home de terceiros, procure **Sinric Pro**, combine com a mesma conta e coloque a TV na sala certa. Os títulos da aplicação variam de acordo com sua versão.[4][11]
6. Comece com um comando que possa verificar: «Regula o volume de Retro TV para 20 %». Confira o resultado em **Mudar de canal**. Teste depois a entrada e a saída do modo de espera. As frases e os comandos de canal aceites dependem do serviço e do idioma.

A ponte inclui passo/visão, variação de nível absoluto e volume, surdez, canal **por número** e movimento relativo entre canais. Uma ordem de volume ou canal não desperta a TV. As ações recebidas são filtradas e processadas no loop do leitor; nenhum comando de manutenção é exposto. Um sucesso local do SDK não atesta a associação da sua conta.

| Indicação | Verificação |
| --- | --- |
| Chaves a fornecer | Nomes precisos, ID do dispositivo correto, direitos do arquivo; reiniciar a unidade após a modificação. |
| Módulo a instalar | Verificar Python e importar `/opt/nostalgiabox/.venv`, não em Python do terminal. |
| Conexão em andamento ou impossível | Verificar conexão, tempo, certificados e status do serviço. Causa correta, desabilitar e reativar a opção. |
| Conectado, mas sem ação | Verifique a casa, quarto, conta associada e número do canal. Primeiro tente a partir do aplicativo. |

**Desativar**: Desmarcar a opção e aplicar. Para uma retirada permanente, desvincular o serviço no Google, remover as chaves dedicadas de Sinric Pro e remover os valores do arquivo local antes de reiniciar. A conta do leitor tem acesso às teclas de voz na memória: n-permitir apenas um garfo verificado para executar este código.

## Jeedom: controle remoto local

O [Cliente PHP](../integrations/jeedom/NostalgiaBox.php) usa PHP 7.4 ou superior com cURL e JSON. Ele envia HTTPS consultas locais: `GET /api/state` lê o estado, `POST /api/command` atua na reprodução. Não há necessidade de Google Home nem para abrir uma porta de Internet.

### No mini-PC que lê os vídeos

1. `NBX_ALLOW` é a lista de **fontes** endereços autorizados pelo serviço `nbxweb`. Este não é nem uma chave nem um campo a ser criado em Jeedom. Se o endereço Jeedom já está coberto, não mude nada. Caso contrário, manter entradas existentes e apenas adicionar o seu IPv4 seguido de `/32` (por exemplo `,192.0.2.21/32` ) na configuração ativa do serviço. Dependendo da instalação: `/etc/nostalgiabox/studio.env` ou um suplemento `nbxweb.service` como `90-lan-access.conf`. Após uma modificação de unidade, recarregar systemd; reiniciar `nbxweb` apenas se necessário.
2. **Tecla piloto** pertence ao leitor. Esta não é nem a chave API Jeedom, nem a chave de administração Studio, nem um código de associação. Para identificar os caminhos realmente usados, sem mostrar os segredos:

```sh
systemctl cat nbxweb.service | grep -E '^LoadCredential=(automation|cert):/'
```

A linha `LoadCredential=automation:` indica o arquivo a ser copiado. Exemplo: `/etc/nbxweb/jeedom.token` em uma instalação existente, `/etc/nostalgiabox/automation` em uma instalação padrão. Não cries uma segunda. A linha `cert:` indica o certificado **público**.

### No servidor Jeedom

1. Em **Studio → Sistema → Integrações → API local**, escolha **Transferir kit Jeedom** com acesso administrativo. O ZIP contém `NostalgiaBox.php` e `NostalgiaBox.crt`, sem segredo. Fora da interface, o cliente também está em `integrations/jeedom/` **arquivo interno Studio**. Nunca copiar a chave privada HTTPS.
2. Crie `/etc/jeedom/nostalgiabox/` no servidor Jeedom, fora da raiz web. Descompacte ambos os arquivos. Compare a impressão pública em ambas as máquinas com `openssl x509 -in FICHIER -noout -fingerprint -sha256` adaptando `FICHIER`.
3. Transferir o arquivo driver separadamente por SSH, sob o nome `/etc/jeedom/nostalgiabox/automation`, sem extensão. Reserve sua leitura para o administrador e para a conta PHP Jeedom (por exemplo, root downer, dedicado grupo PHP, pasta `0750`, chave `0640` ). Não cole seu conteúdo em um script, URL ou diário.
4. Primeiro tente ler sozinho num bloco de código de cenário **sem tag PHP**. Substitua o endereço pelo IPv4 do mini- PC coberto pelo seu certificado. O código abaixo não altera o texto ou volume.

```php
$dir = '/etc/jeedom/nostalgiabox';
require_once $dir . '/NostalgiaBox.php';
$tv = new NostalgiaBox(trim(file_get_contents($dir . '/automation')), '192.0.2.10', 8443);
$etat = $tv->state();
$scenario->setLog('État du lecteur : ' . $etat['status']);
```

- `state()` prevê, nomeadamente, `status`, `standby`, `channel`, `channels`, `volume`, `muted`, `schedule` e `revision`. Os estados possíveis são `playing`, `switching`, `waiting`, `standby`.
- `command('channel', 2)` seleciona uma canal existente de 0 a 999. `command('volume', 25)` define o nível do leitor de 0 a 100 e remove o modo mudo.
- `up`, `down`, `last`, `info`, `mute` e `standby` não têm qualquer valor. **`mute` e `standby` são roqueiros**: Leia o status antes de enviá-los. Em espera, só o comando `standby` é aceito.
- Em caso de erro do TLS, verifique o endereço, data e cópia do certificado. Não desactivar a sua verificação. Após um atraso excedido, releia o estado antes de qualquer nova ordem. Não grave a chave ou o conteúdo completo do estado nos registos.

A verificação `php integrations/jeedom/test.php` testa a validação local sem entrar em contato com a TV. Para a receita real, comece com `state()` desde Jeedom antes da primeira mudança de canal. Uma renovação de certificado também requer substituir sua cópia em Jeedom.

## Fontes

[4] https://help.sinric.pro/de/pages/google-home
[6] https://pypi.org/project/sinricpro/6.0.0
[11] https://support.google.com/googlehome/answer/9159862?hl=fr
