# NostalgiaBox Studio · Guia de utilização

[Français](GUIDE.md) · [English](GUIDE.en.md) · [Deutsch](GUIDE.de.md) · [Italiano](GUIDE.it.md) · [Español](GUIDE.es.md) · **Português** · [Nederlands](GUIDE.nl.md)

> Tradução automática. Consulte o original francês antes de executar comandos administrativos. As capturas mostram a interface em francês.

Com Studio, um canal pode tocar uma pasta inteira, uma seleção de episódios ou uma mistura de várias coleções. Você pode escolher um show com o controle remoto, preparar a semana do seu telefone e controlar a imagem sem estar na frente da TV.

[Instalar o Studio](INSTALLATION.pt.md) · [Migração e cópias de segurança](MIGRATION.pt.md) · [Configurar o armazenamento e as atualizações](MAINTENANCE.pt.md) · [Controle de voz e controle externo](INTEGRATIONS.pt.md)

As imagens deste guia foram produzidas com o painel HTTPS e o mecanismo de renderização de menus de TV, em mídias de demonstração. Mídias de recepção e armazenamento de IR são simuladas. Títulos de canais e perfis de amostra não são impostos sobre a sua instalação.

## 01 · O primeiro canal

**Para iniciar**, após a instalação, coloque um vídeo em `/srv/nostalgiabox/media/Videos/`. O nome `Videos` começa com um capital e não assume qualquer sotaque. A canal inicial é **2**. Funciona mesmo se você não tem NAS ou receptor de IR.

1. Abra o endereço HTTPS do leitor. Por padrão: `https://127.0.0.1:8443/` na máquina ou túnel descrito na instalação. Do telefone, use a caixa IP autorizada e marque o certificado.
2. No banner **Idioma da interface**, escolha **Français**, **English**, **Deutsch**, **Español**, **Italiano**, **Nederlands** ou **Português** (Portugal). A primeira vez, Studio usa o idioma do navegador, incluindo as suas variantes regionais, ou Inglês se não for oferecido. A sua escolha é armazenada neste navegador se for permitido armazenamento local. As traduções são integradas com Studio, incluindo manutenção. Esta escolha não altera os menus na TV, faixas de áudio, ou legendas. Digite a chave **admin** em **Chave de acesso**, em seguida, escolha **Iniciar sessão**. A chave permanece nesta guia: uma atualização completa da página ou uma desconexão da página.
3. Em **Biblioteca → Analisar**, escolha **Atualizar pastas** e aguarde até o final da pesquisa. Verifique o arquivo em **Programação → Canais → Todos os vídeos**, em seguida, escolha **Guardar rascunho**. Se sua mídia está em outro lugar, substituir a pasta desta primeira canal em vez de manter uma canal vazia.
4. Em **Direto**, escolha canal 2. Verifique o som, em seguida, **Capturar imagem**. Um primeiro JPEG confirma que o leitor decodifica o vídeo, não que o cabo HDMI ou alto-falantes funcionam.

**Direto** abre a partir do momento da conexão. Com o acesso da Administração, escolha uma categoria no banner: **Direto**, **Programação**, **Biblioteca**, **Leitor** ou **Sistema**. A primeira página da categoria abre e suas outras páginas aparecem logo abaixo. O controle chave só dá acesso ao controle remoto.

**Para encontrar uma configuração**, digite por exemplo `luminosite` na barra de pesquisa à direita das categorias. Ele permite que você encontre uma página ou configuração de qualquer cabeçalho. Selecione o resultado para acessar o cursor diretamente; Digite escolhe o primeiro resultado e Escape fecha a lista. Em **Biblioteca → Catálogo**, uma pesquisa separada é feita para vídeos, mesmo aqueles que não são atribuídos a nenhuma canal.

| Rubrica | Páginas |
| --- | --- |
| Direto | Mudar de canal |
| Programação | Canais, horários, grade de TV, transmissão |
| Biblioteca | Catálogo, História, Análise, Armazenamento |
| Leitor | Lendo, Som e Legendas, Imagem, Tela de TV, Controle Remoto, Assista |
| Sistema | Acesso, Integração, Atualizações, Informação, Backup |

**Onde gravar?** Canais, agendamentos e configurações compartilham um rascunho. A lista de páginas modificadas permanece visível enquanto navega. **Guardar rascunho** aplica o conjunto, **Recarregar rascunho** abandona as alterações em todas estas páginas após a confirmação. As opções de TV têm seus próprios botões, as chaves são salvas uma a uma e os comandos de zapping são imediatos. Nenhuma operação de manutenção começa ao gravar o rascunho.

O seletor de idioma permanece visível no cabeçalho antes de iniciar sessão e em todos os separadores. Para alterar a chave de acesso, termine a sessão.

### Idioma dos menus da TV

O idioma dos menus da TV é independente. No leitor, execute `sudo systemctl edit nostalgiabox.service` e adicione estas linhas na área editável:

```ini
[Service]
Environment=NBX_UI_LOCALE=de
```

Substituir `de` com o código desejado: `fr`, `en`, `de`, `es`, `it`, `nl` ou `pt`. Francês é usado por padrão. Salvar, então, após a reprodução, executar `sudo systemctl restart nostalgiabox.service`. Este comando interrompe a reprodução. Seus nomes de canal e arquivos não são traduzidos.

**Móvel**, abra o seletor à esquerda da pesquisa para alterar a categoria. Terminar com **Sair** em um dispositivo compartilhado.

![Opções de TV em uma tela de telefone](images/mobile.png)

### Ligar um navegador sem introduzir uma chave

**Sem controle remoto.** Deixe o televisor ligado na entrada do leitor, em reprodução ou em espera. Feche os menus do televisor. Na página de acesso HTTPS, escolha **Administração** (todas as definições) ou **Comando** (apenas controlo) e depois **Mostrar código na TV**. Os seis algarismos aparecem durante **5 segundos** apenas no televisor. No mesmo dispositivo, introduza o código e um nome para o navegador e clique em **Emparelhar**. Dispõe de **2 minutos** e de cinco tentativas, no máximo. Cada pedido substitui o código anterior. Podem ser apresentados até três códigos por minuto. Nunca partilhe o código. Se não o tiver pedido, não introduza nada.

**Alternativa sem tecla OK**: Deixe a TV ligada e coloque o **leitor** em standby. Mantenha **Sem som** três segundos, então solte. Escolha a função com **P+ / P−** e inicie novamente o suporte longo para exibir o código. Se você selecionou **Info** como atalho, use esta tecla em vez de Muet. Se o atalho estiver desativado, use OK.

Ao reproduzir, feche os menus de TV e aguarde até que o canal seja digitado. No controle remoto físico, pressione **OK**. Escolha **Comando** ou **Administração** com as setas ou **P+ / P−**. No mesmo controle remoto, confirme com **OK** ou segure a chave indicada três segundos e depois solte. Uma breve pressão sobre o último cancela a escolha. Em Studio, em HTTPS, dê um nome ao navegador (por exemplo, "comprimido da sala de estar") e digite o código de seis dígitos exibido na TV. Este nome é usado apenas para reconhecer e revogar um acesso, não logado. Escolha **Emparelhar**. O código pode ser usado apenas uma vez por dois minutos. Somente o controle remoto físico abre o menu de revogação na TV.

O navegador mantém o seu acesso por até 90 dias. Num dispositivo partilhado, feche a sessão após a utilização. Para remover um acesso, abra **Sistema → Acesso → Navegadores emparelhados**. Em caso de perda de acesso, pode revogar todos os navegadores do mesmo menu físico e, em seguida, associar um novo. As chaves existentes e a administração SSH são independentes desta associação.

## 02 · Mudar de canal e capturar a imagem

Clique em um canal ou use **P − / P +**. O botão **Voltar** entre lembra o último canal. **Info da TV** exibe as informações na TV, ao contrário da guia **Sistema → Informações** que as apresenta no navegador. Defina o volume com o cursor ou use **Sem som**. **Em espera** e o alarme é sobre o leitor, não a máquina inteira.

**Navegação na TV** controla os menus exibidos na TV. Primeiro, ativa as suas opções. As setas movem a seleção, **OK** válida, **Voltar** neste bloco fecha o menu ou retorna ao nível anterior.

**Imagem da TV** está disponível em dois locais: **Direto** e **Sistema → Atualizações**. Clique em **Capturar imagem**, em seguida, **Transferir JPEG**. A legenda especifica o tempo eo modo: a janela do leitor se a saída permite, se não o vídeo sozinho, sem os menus. A fotografia é mantida em 1.280 × 720 pixels. Ele é mantido na sessão do navegador, não arquivado no leitor. O arquivo baixado permanece no seu dispositivo.

Não é uma transmissão ao vivo ou uma cópia da secretária Linux. Em standby ou sem um programa, a captura é recusada. Espere um segundo entre duas aplicações. A chave piloto não permite a captura.

![Zapper, plataforma de navegação e imagem tirada em mpv](images/zapper.png)

## 03 · Selecionar várias pastas

**Exemplo: adicione uma coleção que ainda não está atribuída a nenhuma canal.** Copie os vídeos para `Archives/Voyages` sob a raiz da biblioteca de mídia ou monte o suporte a partir de **Biblioteca → Armazenamento**. Terminar o rascunho, em seguida, escolher **Biblioteca → Analisar → Atualizar pastas**. Uma vez que a pesquisa está concluída, abra **Programação → Canais**.

1. Escolha a canal em **Editar canal**, ou criar uma com **+ Canal**. O número deve ser único entre 0 e 999. O nome é limitado a 36 caracteres.
2. Sob **Pastas dos canais**, abra **› Arquivos** e depois **› Viagens**. O caminho, subpastas, o número de vídeos e até oito faixas aparecem. **↑ Subir um nível** retorna ao pai.
3. O **Substituir** usa a pasta aberta como a única fonte. Para manter os outros, suba um nível e clique em **+ Adicionar** ao lado de `Voyages`. A cruz de uma pasta remove esta fonte sem excluir nenhum arquivo.
4. Verifique os episódios e horários relevantes antes de confirmar uma retirada. **Guardar rascunho** aplica a nova grade. Uma nova leitura da configuração confirma a gravação.

Até **16 pastas por canal** e **32 canais**. O mesmo caminho presente sob duas seleções aninhadas é contado apenas uma vez no canal. O navegador passa pela raiz de mídia declarada, não pelo disco do telefone ou todo o sistema Linux. Links simbólicos, elementos ocultos e `_breaks` não são fontes de canal. Apenas pastas que o leitor pode navegar aparecem: uma pasta privada de NAS ou a pasta do sistema `lost+found` de um disco não deve impedir que o resto da biblioteca de mídia veja.

**E se o disco estiver noutro sítio?** Para um volume ou NAS, declare um novo perfil [armazenamento](MAINTENANCE.pt.md) e depois monte-o. Para mover toda a biblioteca de mídia local, siga "Outros Media Root" em [Instalação](INSTALLATION.pt.md). O seletor de pastas não se move ou copia os arquivos.

![Duas fontes no canal Horizons: pasta Horizons e subpasta Archives/Travel](images/programmes.png)

## 04 · Episódios, listas e canais mistos

**Algum episódio ou lista fixa?** Enquanto a seleção estiver vazia, o canal usa todos os vídeos elegíveis de suas pastas. O primeiro clique em **Adicionar** na lista de episódios passa por seleção manual. É diferente de **+ Adicionar** no explorador de pastas.

- Encontre um título, adicione- o e use o **↑** e **↓** para movê- lo. Escolha **Por ordem** para seguir esta lista; **Aleatório** mistura os episódios. A seleção manual aceita até 1.000 episódios por canal.
- **Remover** remove o título da lista, nunca o arquivo. Remova o último título ou escolha **Usar todas as pastas** retorna à seleção automática. **Remover canal** também remove seus horários após a confirmação, sem excluir os vídeos.
- Abra **Filtros de exclusão** para ignorar estações ( `1, 3` ) ou padrões ( `*bonus* ; *bande-annonce*` ). Mantenha pelo menos um vídeo utilizável por canal. Verifique que formatos e recursões em **Biblioteca → Analisar** não excluem um título escolhido.
- Para iniciar o **Reproduzir**, termine a edição, acorde o leitor se necessário e escolha um episódio da grade salva. Confirme: o título reinicia desde o início na TV.

**Criar uma mistura em dois minutos**

1. Em **Programação → Canais**, verifique **Criar canais mistos**, em seguida, **Aplicar opções de TV**. Colete as pastas desejadas na canal fonte.
2. Em **Canais mistos**, digite o prefixo, por exemplo `Mix`, e depois o número de novos canais. Escolha **Gerar rascunho**. O assistente distribui os vídeos das pastas, não apenas a seleção manual da canal de origem.
3. Verifique as canais, números e títulos propostos, em seguida, **Guardar rascunho**. O assistente não sobrescrever a canal original. Um rascunho não gravado pode ser abandonado com **Recarregar rascunho**.

O gerador aceita de 1 a 16 novos canais dentro dos limites dos assentos disponíveis, pelo menos um vídeo por canal e um total de 4.000 títulos por geração. As listas produzidas são fixas. Um novo vídeo não entra sem uma nova seleção. Desativar o assistente não remove os canais criados.

### Biblioteca inteligente · 1.6.0

No **Catálogo**, escolha **Ativar e analisar**. A análise local continua nas indexações seguintes e após reiniciar. Desative para parar a leitura sem apagar os resultados. Os originais não são alterados. O SHA-256 compara todo o conteúdo de ficheiros do mesmo tamanho. Faça a primeira análise fora das horas de maior utilização. Os avisos do `ffprobe` não substituem a descodificação integral. Os episódios em falta são deduzidos até ao último número conhecido, não até ao fim da temporada.

Abra a ficha para consultar as pistas e adicionar etiquetas, coleções, cartaz, faixa ou fundo (JPEG até 64 KiB por imagem). Partilham a cache local. Dê um nome aos filtros combinados para os reutilizar. Com capítulos de abertura reconhecidos e controlos de reprodução ativos, o comando web oferece **Saltar abertura**. Os tempos manuais em segundos têm prioridade. O salto nunca é automático.

Em **Canais → Canal dinâmico**, combine por exemplo Animação e os anos de 1990 a 1999. Pré-visualize antes das exclusões, aplique a regra e guarde o rascunho. A regra substitui a seleção fixa. Ative a pesquisa automática de novos vídeos. A data de adição corresponde à primeira indexação desde a versão 1.6.0. O idioma usa o código da pista analisada e Nunca visto usa o histórico.

## 05 · Programar a semana

**Exemplo: o primeiro episódio no sábado e domingo às 10:30 da manhã.** Em **Programação → Horários**, clique em **+ Horário**, conjunto **Hora de início** a `10:30`, escolha **Fim de semana**, corda e título em **Programa**. Finalizar com **Guardar rascunho**. Você também pode verificar todos os dias ou aplicar **Dias úteis** ou **Todos os dias**.

**Seguir o canal** usa o modo de reprodução do canal. Um episódio específico começa do início. A programação utiliza a hora local do leitor e não o ativa se estiver em espera. Sem hora de fim, fixa-se apenas o início. Com uma hora de fim, mesmo após a meia-noite, pode interromper à hora prevista ou deixar o vídeo terminar. Um trailer do mesmo canal pode passar antes se a duração for conhecida. Os interlúdios locais podem preencher espaços até cinco minutos se couberem no tempo disponível.

Pode definir 96 horários. Arraste uma emissão para uma hora ou selecione-a com o teclado ou por toque para ajustar os minutos. Mover um dia recorrente altera todas as semanas. Uma data específica substitui as repetições sobrepostas, salvo se estiverem bloqueadas. Duas datas ou duas repetições não se podem sobrepor, mesmo em canais diferentes. Desbloqueie e guarde antes de alterar ou eliminar uma faixa bloqueada.

No gerador de rascunhos, copie um dia ou uma semana ou prepare uma semana automática, uma noite temática, uma maratona, feriados ou episódios sazonais. Confira as datas e os títulos na pré-visualização, adicione-os ao rascunho e guarde. A maratona segue a ordem do canal; a noite temática segue a ordem de seleção.

![Um encontro de fim de semana na semana típica](images/horaires.png)

### Veja a grade e encontre um episódio

Em **Programação → Grelha de TV**, escolha um dos próximos 14 dias e avance em intervalos de três horas. **Agora** regressa à hora atual. Para exportar um canal, escolha 7 ou 14 dias e **Exportar em XMLTV**. O ficheiro começa agora e não no dia apresentado. Se a previsão estiver incompleta, experimente 7 dias.

Seleccione um programa para mostrar o seu registo sob a grelha, com a imagem e o resumo disponíveis. Os slots demasiado curtos para um botão estão no menu **Programação** sob o nome do canal. O nome do canal e **Ver canal** permitem- lhe fazer zap imediatamente, sem agendar uma marcação.

**≈** assinala uma estimativa e **◆** uma pausa cuja duração conhecida está incluída. As pausas, as mudanças de canal e as novas medições podem alterar a previsão. Com o histórico ativo, pode rever do início títulos já emitidos que ainda estejam disponíveis. **Voltar à emissão em direto** tem em conta o tempo decorrido. Limpar o histórico também limpa esta lista, sem apagar os vídeos.

![Demonstração de grade de TV no Chrome com vídeos de teste locais](images/epg.png)

A pesquisa no banner aceita várias palavras sem acentos, por exemplo `depart planetes`. Ele agrupa páginas e configurações, canais por número ou nome, programas e vídeos atuais. Um resultado de vídeo abre seu arquivo; um resultado de canal permite que você zap.

### Configurando a difusão

Com acesso ao administrador, abra **Programação → Definições de emissão**. Escolha o número de texto para rotação, recortes e logotipo. Os comandos de reprodução, histórico e tempo de tela dizem respeito a todo o leitor. Use **Guardar definições de emissão**: estas configurações não fazem parte do rascunho de texto. Enviar e apagar o logotipo são imediatos.

**Ordem cronológica** completa cada série antes de passar para a próxima. Exemplo: A S01E02 → A S01E10 → A S02E01 → B S01E01. Para filmes, o ranking usa os nomes de pastas e arquivos (2 antes de 10), não a data de lançamento TMDB. Este modo ignora a prioridade do invisível, sem excluir o histórico. Ele não reset a reprodução para zero.

**Ordem atual** mantém o comportamento anterior. **Baralhar a cada ciclo** altera a mistura em cada ciclo. **Rotação equilibrada** alterna a série, **Em blocos** canais vários episódios da mesma série, **Cronologia intercalada** interlaces a série seguindo a estação e números de episódios. **Evitar repetições** espaço reruns dentro do limite dos arquivos disponíveis. Exceto em ordem estrita ou cronologicamente, com história ativa, **Preferir episódios por ver** dá prioridade aos episódios ainda a serem descobertos.

O quadro abaixo de **Rotação** mostra até oito títulos do texto com o seu número na lista original. Esta não é a posição do directo: veja **Grelha de TV** para agendamentos. A configuração **Identidade visual** mostra o nome ou PNG do texto com a posição e opacidade seleccionadas. Em **Reprodução e acompanhamento**, tente saltar, offset de áudio e retome num exemplo a 12 min 30. As antevisão não alteram a reprodução. A envio e eliminação do PNG são imediatos.

![Visão geral de rotação, curativo e recuperação no Chrome](images/policies.png)

As seguintes opções estão desactivadas no início. Ative apenas as que lhe interessam:

- **Intervalos personalizados**: Solte os clipes em `_breaks` ou suas subpastas, então atualize a biblioteca. Escolha a pasta, frequência em episódios, jingles, número máximo de clipes e durações. O mínimo é um alvo de acordo com os clipes disponíveis e sua duração conhecida; o máximo interrompe o recorte. Sem personalização, a configuração geral permanece aplicável a menos que você verifique **Ignorar os intervalos gerais neste canal**.
- **Mostrar logótipo ou nome**: Escolha o canto e opacidade. Sem o logotipo PNG (640 × 360 máximo, cerca de 67 KB), o nome do canal serve como curativo.
- **Controlos de reprodução**: Desde **Direto**, pause, retome, mova ou retroceda do número de segundos seleccionado, repita ou altere o episódio. O turno de áudio é guardado em milissegundos. Combine as teclas da sua escolha em **Leitor → Comando**; as associações existentes não mudam automaticamente. Ao transmitir, o retorno a um canal junta- se ao directo.
- **Histórico local e continuação**: encontrar os episódios iniciados em **Direto → Continuar a ver**. **Biblioteca → Histórico** apresenta os progressos, datas e estatísticas por série e canal. Marque um episódio visto ou não visto, ou apague a história. Desactivar o seguimento não apaga os dados já gravados.
- **Limitar tempo de visualização**: Defina os intervalos de minutos e a semana e fim de semana permitidos separadamente, na hora local do leitor. Exemplo: `08:00-11:00,16:30-20:00`. Defina o reset e aviso. As pausas, saltos e interlúdios não consomem o orçamento. Ao expirar, o leitor estará em espera, possivelmente no final do episódio iniciado. O tempo restante é visível em **Direto**. As isenções de 15 ou 60 minutos são temporárias e canceláveis em **Definições de emissão**.

**Identidade do canal.** Escolha Vintage 70, VHS 80, TV 90, Satélite 2000, Moderno ou Personalizado. A pré-visualização não altera a emissão. Escolha o tipo de letra e a cor ou use cores sazonais. Ative o logótipo para animar o PNG ou o nome. A faixa aparece ao mudar de canal ou premir Info. Se a duração for conhecida, o programa seguinte é anunciado nos últimos 30 segundos.

O vídeo de abertura vem de `_breaks` e dura até 15 segundos ao sintonizar o canal. O varrimento e a pesquisa de frequência são efeitos visuais. Sem programa, escolha a mira ou o ecrã de encerramento e escreva até 48 caracteres. Desative o tema para voltar à apresentação habitual.

Após a análise, escolha um vídeo ou ficheiro de áudio (WAV, MP3, FLAC, M4A, OGG) em `_breaks` para a abertura. Os ficheiros de áudio ficam excluídos dos intervalos automáticos.

## 06 · Ativar as 12 opções de TV

Todos são **Desactivado no início**. Verifique uma função para ver o seu efeito sobre o alvo. **Exemplo apresentado** permite que você compare as opções verificadas ou retorne para **Apenas imagem de teste**. Os programas são fictícios: a pré-visualização não controla a TV e não conecta o serviço de voz.

**Aplicar opções de TV** ativa sem reiniciar todas as opções pendentes, incluindo as das outras páginas indicadas na confirmação. Elas são mantidas mudando de página e permanecem independentes do rascunho. **Recarregar opções de TV** permite abandoná-las após a confirmação. Este botão também reler o status da voz.

| Opção | Página de ajustamento | Utilização |
| --- | --- | --- |
| Guia ilustrado | Reprodutor → Vista TV | 4 ou 6 canais por página, com ou sem a sinopse do programa selecionado. |
| Mosaico | Reprodutor → Vista TV | 4 ou 6 miniaturas locais por página com o nome do canal ou o título do programa. Não são transmissões simultâneas. |
| Teletexto | Reprodutor → Vista TV | Paleta clássica ou âmbar, texto normal ou grande. Use ↑ ↓ para percorrer os canais e ← → para folhear as sinopses do programa atual e do seguinte. |
| No ar | Reprodutor → TV View | **Agora** ou `KEY_EPG`: programa de cada canal. |
| A seguir, ao mudar de canal | Reprodutor → TV View | Faixa de cabeça automática com actual e próximo título. |
| Seletor de episódios na TV | Reprodutor → TV View | **Episódios** ou `KEY_F2`: escolha no canal apontado. |
| Publicidade e separadores | Programas → Correntes | Um clipe local entre dois episódios. |
| Perfis CRT remotos | Jogador → Imagem | **CRT** ou `KEY_F3`: alterar temporariamente a renderização. |
| Modo de dormir | Leitor → Em espera | **Hora de dormir** ou `KEY_F6`: programar ou cancelar a entrada no modo de espera. |
| Criar canais mistos | Programas → Correntes | Gerar listas para verificar. |
| Detetar novos vídeos | Media Library → Análise | Verificação automática de mudança dupla. |
| Controlo por voz remoto | Sistema → Integração | Controle de voz opcional após a configuração da conta. |

![Visualização da TV: faixa de cabeça, volume e configurações](images/options.png)

## 07 · Mostrar o guia de TV ilustrado

Em **Direto**, prima **Guia**, ou use a chave atribuída no controle remoto. O menu aparece na televisão. O mosaico aparece diretamente se as ilustrações estiverem prontas. Se a primeira renderização exceder 350 ms ou se a carga falhar, o guia permanece em modo texto até que seja fechado para evitar alternar entre as duas apresentações. Feche e reabra o guia para tentar novamente o mosaico. O botão **Agora** abre outra visão: a lista de programas por canal. As setas atravessam o mosaico, **OK** abre o canal. Para ver seus episódios sem zapper, coloque em sua telha e, em seguida, pressione **Episódios**. O menu fecha após cerca de um minuto sem interação.

Configure cada vista em separado e experimente a pré-visualização mesmo com a vista desativada. Depois de aplicar as alterações, **Guia** (`KEY_HOME`) percorre apenas as vistas ativas pela ordem indicada e fecha o menu.

O mosaico adapta o tamanho das miniaturas ao número de canais: 2 × 2 para quatro, 3 × 2 para seis. O contador indica a página. Detalhes sob a seleção e a barra de progresso usam as informações disponíveis no leitor.

![Exemplo Studio calculado com o motor de renderização de TV e miniaturas de demonstração](images/guide-preview.png)

![TV em mosaico com ilustrações dos seis canais de demonstração](images/mosaique.png)

**Põe as suas próprias ilustrações.** Coloque `tile.jpg` ou `tile.png` perto do vídeo, no arquivo sazonal ou serial. O leitor procura primeiro perto do episódio, volta para a biblioteca e então tenta a pasta do canal. Isto permite ter ilustrações diferentes em um canal misto. Sem um arquivo elegível, uma miniatura numerada é produzida localmente.

```text
/srv/nostalgiabox/media/
├── Videos/
│   └── Premier.mp4
├── Horizons/
│   ├── tile.jpg
│   └── Saison 1/
│       ├── 01 - Le grand départ.mp4
│       └── 02 - Tous à bord.mp4
├── Archives/
│   └── Voyages/
│       └── Carnet de route.mp4
└── _breaks/
    └── Jingle.mp4
```

Por exemplo, use uma imagem de paisagem de 1.280 × 720, com o assunto no centro. Imagens sobredimensionadas (mais de 8 Mio, mais de 8.388.608 pixels ou um lado maior que 8.192 pixels) e links simbólicos são descartados. Não é necessário baixar cartazes.

## 08 · O que está a dar agora

O **Agora** mostra a lista de canais com o programa actual ou a que encontraria se os seleccionasse. A linha activa indica o canal para onde está a olhar. Com as setas, escolha outra linha e depois **OK** para zap. Use **Voltar** para fechar sem alterar o texto.

![Guia de TV para os programas actuais](images/direct.png)

O guia é construído a partir de seus vídeos. Não é um guia de canal de rádio ou um arquivo EPG fornecido pela Internet. **Retomar por canal** encontra o ponto armazenado. **Emissão contínua simulada** calcula a emissão a partir do relógio; enquanto o comprimento de um arquivo não foi medido, é uma estimativa.

**Zapping**, ativar **A seguir, ao mudar de canal** para ler os títulos atuais e próximos. A pré-visualização não consome um episódio da lista aleatória. Uma mudança manual, agenda ou nova grade pode alterar o que será realmente lançado. Bandas são distintas das teclas de guia e volume.

**Solução rápida de problemas.** Se **Agora** não responder, verifique se esta opção específica está assinalada, se a TV está acordada e se a transição está concluída. Num perfil VM `headless`, o vídeo é decodificado sem uma superfície de visualização: a captura de vídeo sozinho não permite que você veja o guia.

## 09 · Selecione um episódio na TV

1. Ativar **Seletor de episódios na TV**. Desde a reprodução normal, **Episódios** exibe os títulos da canal atual. De um guia, o botão usa a canal destacada, mesmo que não seja aquela que você está assistindo.
2. Suba ou desça para escolher um título. Use a esquerda ou a direita para mover de uma página para outra se a lista for longa. **OK** inicia o episódio escolhido. **Voltar** retorna ao guia pai ou para a jogada.
3. Se o leitor disser "Episódio Indisponível", verifique o suporte e exclusões. Em **Biblioteca → Analisar**, atualize as pastas e depois salve. Um episódio ausente não é substituído por um caminho arbitrário.

![Selector de episódios na TV, com título activo realçado](images/episodes.png)

**Publicidade e jingles.** Coloque seus clipes curtos em `_breaks` sob a raiz de mídia. Após atualização, verifique o contador de clipes em **Programação → Canais**, ative **Publicidade e separadores** e aplique. No final natural de um episódio, o intercalista um clipe, em seguida, lança o episódio agendado. Os clipes passam por sua vez. Não há inserção em cada zapping ou controle de publicidade externo. Um corte bloqueado é limitado a cinco minutos.

**Modo de dormir.** Prima **Hora de dormir**. Se faltarem 25 minutos ou menos, o leitor entra em espera no fim do episódio. Caso contrário, ou se a duração for desconhecida, o prazo máximo é de 15 minutos. Se a reprodução terminar naturalmente antes, o modo de espera pode começar mais cedo. Prima novamente para cancelar o temporizador. Mudar de canal não o cancela. O temporizador não desliga o Linux.

## 10 · Associar as teclas do comando de infravermelhos

A aprendizagem refere-se aos códigos-chave Linuxdsun **receptor dedicado** configurados no leitor, por exemplo, um FLIRC. Ele não reprograma o receptor e não grava sinais infravermelhos brutos. Se dois botões emitem o mesmo código, primeiro atribuir-lhes dois códigos separados no receptor.

**Algum código recebido?** Teste uma tecla conhecida, e depois reinicie o ouvinte para o botão novo. Se apenas o botão permanecer silencioso, programe- o no software FLIRC numa tecla de teclado livre antes de começar de novo. Para ficar OK com as configurações padrão, selecione **Enter** em FLIRC e pressione este botão. Não apague o resto das associações. Se nenhum botão responder, verifique se o receptor está aberto. Uma tecla recebida ( `KEY_…` ou `BTN_…` ) sem ação aparece provisoriamente na lista; ela é armazenada somente após a gravação.

**Uma tecla não responde?** Teste primeiro uma tecla que funcione e depois a nova. Inicie a escuta separadamente para cada uma. Se apenas a nova não for detetada, selecione uma tecla livre do teclado no software do recetor USB e prima o botão físico. Para confirmar, escolha Enter (`KEY_ENTER`). Use a aprendizagem manual sem repor as definições do recetor para conservar as associações. Volte a ligar o recetor, verifique se está aberto e reinicie a escuta. Introduzir um código no Studio não programa o recetor.

**OK / Validar.** Em **Leitor → Comando**, clique em **Escutar uma tecla**, pressione um botão livre, escolha **OK / Confirmar** e clique em **Guardar tecla**. Não selecione a chave de observação.

**Guia de TV e associação.** Ativar **Guia ilustrado** em **Leitor → Ecrã da TV**. Em **Leitor → Comando**, escolha **Sem som** (padrão), **Info** ou **Desativado**, em seguida, **Guardar atalho**. Durante a reprodução, fora de menus, segure o botão por três segundos e, em seguida, solte para abrir o Guia. Uma breve pressão sobre Muet corta ou restaura o som. Em standby, a mesma longa imprensa abre a associação. Na tela de seleção de papéis, ele valida a escolha. Se o receptor emite vários cliques em vez de um hold, atribuir um botão livre para **OK / Confirmar**.

**Associações de teclas** exibe uma linha por código reconhecido, mesmo sem personalização. « 0 Studio · 0 YAML · 57 por padrão » significa que 57 códigos de teclado têm uma ação padrão, não 57 botões foram detectados. Botão infravermelho → associações de código de teclado permanecem no receptor programável. **Mostrar códigos por ação** permite que eles sejam agrupados por função. O filtro `keyboard_name_filter` seleciona o receptor; ele não descreve seus botões físicos. **Studio** é dada prioridade em `input.key_overrides` ( **YAML** ), em seguida, na ação **Predefinição**. Para identificar um botão sem alterá-lo, use **Escutar uma tecla** e não clique em **Guardar tecla**.

**Espera / reativar** pausa ou retoma a reprodução sem desligar o aparelho. Procure «espera» para ver as teclas associadas. Com o volume do leitor, `power_off_on_min_volume` ativo e `power_off_command` vazio, premir de novo **Volume −** com o volume a zero e sem silêncio coloca também Studio em espera. Um comando local de encerramento pode alterar este comportamento. **Sair do leitor** não desliga Linux.

**Desligar o dispositivo (opção FLIRC).** Feche primeiro o guia ou o mosaico. Se o cartão permitir desligar, mantenha premida uma tecla de espera durante **3 segundos** e solte-a quando aparecer a mensagem. Aguarde a contagem decrescente na TV. Para confirmar, **prima brevemente a mesma tecla no prazo de 10 segundos**. Não confirme sem mensagem na TV. Outra tecla ou o fim da contagem cancela o pedido. Para testar sem desligar, deixe o tempo esgotar-se. Nem o comando web nem HDMI-CEC podem confirmar. Um toque breve normalmente ativa ou desativa o modo de espera. Após o encerramento completo, precisa de um meio de voltar a ligar o equipamento.

1. Abra **Leitor → Comando**. Verifique o estado do receptor. Clique em **Escutar uma tecla**, em seguida, pressione o botão uma vez no **15 segundos**. A chave capturada não executa sua ação antiga durante a aprendizagem. **Parar de escutar** para o pedido.
2. Verifique **Código Linux**. Por exemplo, use `KEY_F4` para um botão livre. Se o código for conhecido, insira-o manualmente. Escolha **Ação na TV** → **Guia ilustrado** e clique em **Guardar tecla**. Também ative a opção correspondente.
3. Teste o botão. Em **Associações de teclas**, **Editar** retoma a linha; **Restaurar** remove a personalização e faz a função básica. A ação **Desativar** neutraliza a chave. As atribuições permanecem após o reinício.

![Exemplo de personalização da KEY_F4 como um guia ilustrado](images/telecommande.png)

Para além dos menus, as setas para cima/para baixo alteram o texto e para a esquerda/para a direita ajustam o volume. Num menu, movem a selecção. A validação `KEY_OK` e `KEY_ENTER`; `KEY_BACK` devolve ou recorda o último texto. Evite as teclas de saída `KEY_ESC` e `KEY_Q` para as funções actuais.

Se o **Escutar** não estiver disponível, verifique `keyboard_name_filter` ou `keyboard_devices`, os direitos de conta no receptor e no módulo `evdev`. O código recebido expira no lado do leitor após 30 segundos; apenas uma atribuição gravada explicitamente torna-se permanente.

**Exportar** salva apenas atribuições personalizadas de Studio em `nostalgiabox-ir.json`. Não é nem uma cópia do receptor nem um backup do arquivo YAML. Antes de d-**Importar**, exporte suas configurações atuais. Verifique as alterações propostas: confirme substitui Studio atribuições; uma chave omitida retorna à sua definição YAML ou padrão.

## 11 · Ajustar a imagem e os perfis CRT

Em **Leitor → Imagem**, escolha **Sem CRT · cores originais**, **CRT suave**, **Arcade**, **Cassete VHS**, **Preto e branco**, **Película de 35 mm**, **Desenhos animados** ou **TV portátil**. Cada perfil ajusta os efeitos e cores, sem tocar no formato ou transições. O foco é indicativo: a TV só muda após **Guardar rascunho**. **Enquadrar em 4:3** mantém as proporções adicionando bandas.

A curvatura e os cantos desenham o tubo; a vinificação escurece as bordas. Defina as linhas de digitalização, fósforos RGB, halo, borrão, grão e deslocamento de cor separadamente. Depois ajuste o brilho, contraste, saturação, gama e matiz. Para um dispositivo não poderoso, inicie sem efeito e monte gradualmente. Desativando o tubo mantém os valores.

No topo de **Leitor → Ecrã da TV**, a pré-visualização reflete o tipo de letra, a cor do texto, os pontos de volume apagados e o brilho. Clique em **Faixa**, **Volume e mensagem** ou **Mudar de canal** para testar a duração. Zero segundos mantém a faixa ou o volume visível. **Imagem fixa** apresenta ambos. Os guias são gerados com o motor da TV e programas fictícios. Os efeitos animados e os textos são simulações, não capturas do televisor.

**Fontes Retro incluídas.** Em **Leitor → Ecrã da TV**, escolha uma fonte e compare o banner, números e volume na pré-visualização offline.

- **Arcada e pixels**: Pressione Start 2P, Silkscreen, Jersey 10 e Tiny5.
- **Terminal e VHS**: VT323 e Share Tech Mono.
- **Genéricos**: Audiowide, Mais Rápido One e Rubik Mono One.
- **Manuscritos e manuscritos**: Pacifico, Lagosta e Modak.
- **Linhas, relevos e contornos**: Monoton, Bungee Inline, Bungee Shade e Bungee Outline.

O menu só oferece fontes disponíveis no leitor. As fontes privadas já reconhecidas permanecem utilizáveis. O navegador recebe antevisões na imagem, nunca arquivos de fonte. Se uma fonte privada selecionada desaparecer, a unidade retorna ao VT323 no arranque sem perder suas canais.

As fontes retro e suas licenças SIL OFL 1.1 aparecem em `nostalgiabox/assets/fonts/`. Os arquivos vêm de [Google Fonts](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl), com [versão estática do Tiny5](https://github.com/google/fonts/tree/f265cc2d8e08067dac782ba633458b97661ab85d/ofl/tiny5) para a renderização de TV.

Em **Leitor → Ecrã da TV**, escolha a transição **Sem efeito**, **Ruído** ou **Falha digital**, sua duração e manutenção da imagem sem efeito. Em **Imagem**, **Repor também as proporções e transições** retorna os efeitos, cores, enquadramento e transições para o seu valor inicial no rascunho. Verifique ambas as páginas antes de salvar.

**Perfis CRT remotos** rola temporariamente o tubo macio, VHS, Sem filtro então Studio. Uma modificação em Studio ou desativação da opção torna a configuração salva. Este atalho não substitui o perfil permanente ou saída de áudio.

![Imagem: foco, predefinição, enquadramento e filtros de tubo](images/image.png)

## 12 · Configurar a reprodução, o som e a rede

**Leitor → A ler.** Escolha a canal inicial e, no modo de recuperação, a prioridade possível para a última canal armazenada. Os modos são **Retomar por canal**, **Começar com um desvio** e **Emissão contínua simulada**. Os deslocamentos mínimo e máximo se aplicam a novos episódios fora de recuperação e difusão contínua. Em **Programação → Canais**, deixar a semente vazia para mudar mistura em cada início.

**Leitor → Som e legendas.** Definir o volume inicial, sem volume, saída, faixa de áudio preferida e legendas de acordo com as faixas disponíveis. Teste **Automático** após a mudança de hardware. Em **Leitor → Em espera**, o relógio de volume mínimo requer suporte zero adicional no controle remoto. Um antigo comando de desligamento do sistema configurado localmente pode permanecer uma prioridade. Sob **Leitor → Ecrã da TV**, escolha fonte, cores, halo e duração da mensagem.

**Leitor → A ler.** Ajuste o cache em segundos e seu limite de memória. O pré-carregamento do próximo é para recuperação. O reinício após o bloqueio e o intervalo de backup são separados. Em **Biblioteca → Analisar**, **Incluir subpastas** e as extensões se aplicam a todas as canais. Verifique se nenhuma fica vazia.

**Sistema → Cópias de segurança → Configuração portátil.** Na administração, salvar o rascunho e opções de TV e, em seguida, escolher **Exportar definições**. No novo leitor, preparar a mídia e ir para standby. Com **Importar e pré-visualizar**, verifique os nomes do canal e opções antes de confirmar. **Pré-visualizar as definições anteriores à última importação** permite que você retorne às configurações pré-importação. Veja [Âmbito de aplicação da transferência](MIGRATION.pt.md).

![Exportação e importação de configurações Studio](images/backups.png)

**Restaurar versão anterior** cancela apenas uma edição local dos canais, horários e configurações do leitor. Esta operação pode alterar o programa atual. Ele não altera o software, arquivos de vídeo, chaves, opções de TV, ou chaves.

![Jogador: Boot, cache e posições de salvamento](images/settings.png)

**Sistema → Rede**. Como administrador, selecione Ethernet ou Wi-Fi e depois DHCP ou IPv4 fixo. Para um endereço fixo, introduza um IP privado livre, a máscara e, opcionalmente, o gateway e os servidores DNS. A métrica define a prioridade das rotas.

- **Acesso HTTPS automático**. Utilize `NBX_BIND=auto` em vez de um endereço fixo para iniciar o Studio sem Wi-Fi. O Studio acompanha os IPv4 privados das placas Ethernet e Wi-Fi ativas mesmo quando mudam. Mantenha as restrições de `NBX_ALLOW`. Reserve os endereços e inclua-os no certificado, que não é regenerado automaticamente.
- **Acesso HTTPS adicional**. A partir do endereço principal, confirme outro IPv4 privado ativo. Reserve-o no router e verifique o certificado para ambos os IP. Os clientes autorizados não mudam. O IP principal continua a ser necessário no arranque. O acesso não passa automaticamente para um novo IP.
- **[IPv4](INSTALLATION.pt.md)**. Teste fora da reprodução e com acesso alternativo. Após a reconexão, verifique o endereço e o certificado e confirme em 120 segundos. Sem confirmação, o serviço tenta restaurar as definições anteriores. O DHCP pode atribuir outro endereço.

## 13 · Acompanhar a reprodução e os novos vídeos

**Sistema → Informações** atualiza a cada cinco segundos quando a aba está visível. **Atualizar** requer uma leitura imediata. O topo indica a transmissão e sua progressão durante a reprodução. Esta consulta não desperta o leitor. Um traço indica uma medida indisponível, não um valor zero.

**Biblioteca** totaliza os episódios dos canais: um vídeo compartilhado por vários canais pode contar várias vezes. Compare a definição, formato, decodificação, buffer e imagens perdidas. Em uma fonte de rede que bate, compare o mesmo arquivo localmente antes de aumentar a cache. Os sensores disponíveis dependem do cartão e do sistema. **Montagem externa** não garante que cada NAS responda; veja **Armazenamento** para detalhes.

![Lendo registro, cordas, máquina, conexões e versões](images/information.png)

**Biblioteca → Analisar → Detecção de novos vídeos.** Assim que esta opção estiver activa, o leitor compara duas análises estáveis com cerca de um minuto de intervalo antes de aplicar uma alteração. Deixe a cópia terminar. As listas manuais permanecem fixas e a opção não cria uma canal para cada nova pasta. Uma partilha em falta não deverá esvaziar uma canal actual. Se o editor já estiver aberto, carregue- a novamente após gravar o seu rascunho.

Para um resultado imediato, execute **Biblioteca → Analisar → Atualizar pastas**, verifique os títulos em seguida **Guardar rascunho**. Deixe 15 segundos entre duas solicitações. Os formatos reconhecidos são MP4, MKV, AVI, M4V, MOV, WebM, MPG, MPEG e TS, sujeito ao filtro de extensão d e decodificador. Coloque os arquivos em uma subpasta raiz. O catálogo aceita até 30.000 entradas cobertas sob as pastas de primeiro nível e 16 níveis adicionais. Além disso, reduzir a raiz ou distribuir as coleções antes de reiniciar a pesquisa.

### Encontrar ou corrigir um filme

Em **Biblioteca → Catálogo**, cada vídeo ocupa uma linha. O título, ano e número de episódio são deduzidos do nome, se possível. Extratos e resoluções permanecem acessíveis. Filtrar por ano, gênero ou status do arquivo. Em **Ficha → Ficheiro**, você pode verificar o nome completo antes de fazer uma correção. Uma correção é local: ele não renomeia o vídeo e não altera o cronograma.

Um cartão pode receber um poster JPEG (até 64 Kio). Esvaziar o cache do poster preserva os arquivos e arquivos de vídeo. Em caso de fonte não disponível, o último catálogo conhecido é utilizado para consulta, não para leitura. Studio não questiona TVDB ou IMDb.

**Fichas automáticas** → **Ativar**: Confirmar as pesquisas online uma vez. Nenhuma conta é necessária. O leitor processa os vídeos já indexados e, em seguida, os novos arquivos após a análise, mesmo o navegador fechado. Para detectar adições sem intervenção, também ativa **Detetar novos vídeos**. O gateway envia o título deduzido, ano e número de episódio quando eles são conhecidos, nunca o caminho completo ou vídeo. Um título deduzido pode vir do nome da pasta. Desativar pesquisas mantém os registros e não lembra um pedido já parte.

Extratos reconhecidos, fontes offline e registros já salvos estão excluídos. Resultados indeterminados permanecem inalterados; erros temporários são recuperados. Filtrar **Fichas automáticas** distingue resultados gravados automaticamente de correções manuais. Campos e idioma dependem da fonte. **Fichas incompletas** permite que você localize vídeos faltando o resumo ou gênero. Para corrigir um arquivo, modifique-o e salve-o: ele não será substituído por um processamento posterior.

**Fontes sem chave.** Para um filme, [Wikidata](https://www.wikidata.org/) fornece dados estruturados em francês (CC0), incluindo uma descrição muitas vezes curta, sem um cartaz. Para um episódio, [TVmaze](https://www.tvmaze.com/) fornece, na disponibilidade, o título, o resumo às vezes em inglês, a data, a duração, o gênero e um cartaz serial. Textos TVmaze são convertidos em texto simples e podem ser encurtados; dados e adaptações são inferiores a [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). A referência do registro indica a fonte. Um ano conhecido deve corresponder. Caso contrário, apenas um título entre os jogos exatos é aceito. Para uma série, também indicar a estação e número, por exemplo `Sherlock (2010)/Saison 1/02 - Le Banquier aveugle.mp4` ou `Sherlock.S01E02.mp4`.

**TMDB é opcional.** Se uma chave estiver presente, Studio tenta primeiro TMDB. No catálogo, **Idioma das fichas do TMDB** define a língua do próximo manual e buscas automáticas para todos os usuários do leitor. O francês é usado por padrão. Os registros existentes não são reescritos. Para alterar a linguagem de um arquivo existente, reinicie uma pesquisa manual e verifique o resultado antes de salvá- lo. Algumas traduções podem estar faltando do provedor. As classificações de idade permanecem francesas. No topo de **Catálogo**, abra **TMDB · adicionar chave da API**. Com o acesso ao administrador, digite a chave API v3 ou o token TMDB e então escolha **Guardar a chave**. O valor permanece na unidade e não mostra mais. O registro não verifica a chave online. **Remover chave** mantém os registros. Se a chave for gerenciada pelo sistema, ela é prioridade e somente o administrador do sistema pode alterá- la.

No registro, **Título a pesquisar no TMDB** e **Ano (opcional)** tomam os valores do registro sem alterá-los. Escolha **Filme** ou **Série de TV**. Para um episódio, verifique seu número no registro (por exemplo, `S01E03` ) e use o primeiro ano de transmissão da série. Clique em **Pesquisar no TMDB** ou pressione **Enter** em um campo de pesquisa. Sem resultado, o título é selecionado: corrigi-lo ou apagar o ano, em seguida, pressione **Enter** novamente.

Apenas um resultado pré- preenchido o registro e carrega o cartaz se estiver disponível. Se existirem vários, clique no que é adequado. Os campos e o cartaz modificados manualmente desde a abertura do registro são mantidos. Se os detalhes estiverem indisponíveis, escolha outro resultado ou reinicie a pesquisa. Verifique as informações, em seguida, clique em **Guardar ficha** para mantê- la. A aplicação para outros episódios permanece opcional.

A abertura de um registo não inicia uma pesquisa. Sem activação dos registos de dados automáticos, a actualização das pastas não faz qualquer pedido aos fornecedores. Poderá sempre introduzir manualmente os campos numa caixa cuja base de dados local esteja disponível.

## 14 · Montar uma partilha NAS ou localizar um disco USB

**Biblioteca → Armazenamento** indica o **Montagens detectadas pela unidade** na pasta de mídia: caminho local, tipo (por exemplo, SMB / CIFS) e modo de montagem. Uma partição já montada por Linux permanece utilizável mesmo sem perfil Studio. Somente o **Perfis gerenciados** permite agir em um meio. Para rever o status, clique em **Atualizar**. A preparação inicial é feita na máquina: veja [política e direitos](MAINTENANCE.pt.md). A interface não solicita a senha de NAS.

1. No mapa do perfil, verifique a origem e o destino. Clique em **Montar** e confirme. Aguarde **Montado só para leitura**. Se um ponto já está ocupado ou não compatível, não force seu desmantelamento.
2. Atualizar pastas em **Biblioteca → Analisar**, então abrir o nome do perfil em **Programação → Canais**. Selecione sua sub- árvore, salvar e executar um título. Montar o disco não se vincula automaticamente a uma canal.
3. Em um perfil autorizado USB, escolha **Ativar reconexão**. A preferência é mantida para identificador de volume e UID. Agente verifica sua presença na inicialização e cerca de 15 segundos. Para atualizar também títulos, ative separadamente **Novos vídeos**.
4. Antes da remoção, coloque a unidade em standby e aguarde até que as análises sejam concluídas. **Desativar reconexão** → **Desmontar** → aguarde confirmação. Se o suporte estiver ocupado, pare a reprodução que a detém. Outro disco não é automaticamente aceito em vez do anterior.

Se o assistente de origem tiver sido activado em vez dos perfis convencionais, escolha um meio autorizado, teste a reprodução, em seguida, especifique um nome e modo de conexão. Remova uma configuração não exclui vídeos. Uma montagem gerida pelo sistema que seja acessível na escrita da máquina não pode ser desmontada em Studio, mesmo que o leitor a veja como somente leitura.

Ao montar uma unidade USB autorizada, o assistente verifica a leitura e guarda a fonte em modo manual. Pode montar ou desmontar uma partilha de sistema protegida e autorizada sem a adicionar ao Studio. A deteção por si só não concede permissões.

![Mapas de perfil de demonstração SMB, NFS e USB](images/storage.png)

O agente não instala o compartilhamento de servidor e não formata mídia. Na VM, verifique a transferência USB. Um perfil ausente é diferente de um suporte ausente: o primeiro é um problema de política, o último é um problema de hardware ou conexão.

## 15 · Escolher o método de atualização adequado

**Sistema → Atualizações → Jogador.** A versão e o modo de instalação dizem respeito à unidade atual. Uma cópia sem um repositório Git é atualizada, implementando um novo arquivo, preservando configurações e dados. Um clone presente em outro lugar não atualiza esta cópia.

**Ver sucursais e libertações GitHub.** O repositório proposto é `Flobul/NostalgiaBox-Studio`. Se GitHub o reportar em particular ou não, Studio não muda automaticamente para outro projeto. Escolha um repositório e então inicie a consulta. Selecione um branch para ver a data de seu último commit, mesmo sem lançamento. As versões são comuns ao repositório. Esta consulta não instala nada e não permite um novo perfil de atualização.

**Aviso: Instalar o projeto `landonbtw/NostalgiaBox` original em vez de Studio remove a interface web.** O visualizador não muda o leitor.

**Perfil Git.** Selecione **Pasta do clone**, **Repositório HTTPS** e **Ramo de origem** das combinações aprovadas. Para o seu garfo, adicione o perfil em `/etc/nbx-maint/policy.json` como explicado em [Manutenção](MAINTENANCE.pt.md). **Verificar versão** compara revisões sem substituir os arquivos do leitor. Verifique IDs e número de commits. **Aplicar esta versão** requer confirmação. Um clone modificado ou histórico divergente é recusado. Após o sucesso, reiniciar a unidade localmente para carregar a nova versão. O painel e componentes preferidos permanecem separados.

**Sistema operacional.** O número de atualizações conhecidas vem de dados locais. **Detalhes técnicos** agrupa sua data, versões e a lista de pacotes. No modo **Apenas consulta**, Studio não pode instalar nada. Caso contrário, clique em **Procurar atualizações** para obter uma proposta sem instalar nada. Verifique o resultado e confirme **Aplicar atualizações do Linux**. Os serviços podem reiniciar: deixe a unidade ligar. Studio não reinicia a máquina automaticamente.

Apenas uma tarefa de cada vez. Uma pré-visualização é válida por um máximo de dez minutos, para uma única confirmação. Se a conexão cair, use **Atualizar** para verificar o que realmente aconteceu antes de começar de novo. Mesmo sem o agente, **Imagem da TV** funciona com a chave de administração.

![Atualizações, seleção de garfos e captura verdadeira de JPEG; APT desabilitados neste exemplo](images/updates.png)

## 16 · Integração e solução de problemas

**Controlo por voz.** A ligação ao Google Home usa o Sinric Pro, um serviço externo opcional. Configure o dispositivo de TV, o módulo e as três chaves locais conforme indicado em [Integrações](INTEGRATIONS.pt.md). Ative a opção em **Sistema → Integrações**, aplique as alterações e confirme a ligação. Associe a conta no Google Home. Peça um volume específico e verifique o resultado em **Mudar de canal**. Pode ainda entrar e sair do modo de espera, silenciar o som e selecionar canais por número. As frases aceites dependem do serviço.

**Piloto externo.** Abrir **Sistema → Integrações → API local**. O endereço do seu leitor e exemplos HTTP, Jeedom (Script PHP block) e Home Assistant (REST command e `secrets.yaml` ) estão incluídos. O botão **Transferir kit Jeedom** fornece o cliente PHP e o certificado público. Transferir a chave do driver indicada por `LoadCredential=automation:` para o leitor (por exemplo, `/etc/nbxweb/jeedom.token` ), nunca a chave de administrador. Ter o certificado HTTPS do leitor reconhecido pelo seu servidor pessoal. Iniciar com `GET /api/state` antes de enviar `POST /api/command`: o exemplo de volume retorna o som para 25%. Os comandos `mute` e `standby` invertem o estado; após um período de tempo excedido, releia- o antes de tentar novamente. Este direito não lhe permite alterar as canais, capturar ou executar uma atualização. Veja [Integrações](INTEGRATIONS.pt.md).

| Sintomas | Ações a serem experimentadas primeiro |
| --- | --- |
| Sem acesso do telefone | Verifique o IP do leitor, porta, certificado e lista de clientes aceites. A configuração inicial só ouve o ciclo local. |
| Chave negada ou acesso limitado | Use a chave de administração. Não cole- a em URL. Após a renovação, reconecte- a. |
| Ficheiro em falta | Verifique o ponto de montagem, os direitos do leitor e a raiz. Termine o rascunho e depois atualize as pastas. |
| Registo recusado | Verifique números, dias, exclusões e canais vazios. Em caso de conflito, escreva o rascunho antes de recarregar. |
| Sem captura | Acorde o leitor, execute um programa, aguarde até que a transição termine. O perfil sem tela pode fornecer vídeo sozinho. |
| Uma chave não reage | Verifique o receptor, seu código Linux e a opção de TV associada. Tente o mesmo comando do Zapper. |
| Manutenção indisponível | Verifique o agente, seus direitos e sua política local, em seguida, **Tentar novamente**. As outras abas não dependem disso. |
| Um cenário desapareceu | Verifique em que página a gravação e se outra sessão foi salva. Veja o **Sistema → Cópias de segurança** antes de substituir os dados. |

**Antes da migração**, salvar configuração, posições, atribuições de IR, perfis e mídia separadamente. O procedimento completo está em [Migração](MIGRATION.pt.md).
