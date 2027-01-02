# NostalgiaBox Studio · Guía de uso

[Français](GUIDE.md) · [English](GUIDE.en.md) · [Deutsch](GUIDE.de.md) · [Italiano](GUIDE.it.md) · **Español** · [Português](GUIDE.pt.md) · [Nederlands](GUIDE.nl.md)

> Traducción automática. Consulta el original francés antes de ejecutar órdenes de administración. Las capturas muestran la interfaz en francés.

Con Studio, un canal puede jugar una carpeta completa, una selección de episodios o una mezcla de varias colecciones. Usted puede elegir un espectáculo con el control remoto, preparar la semana desde su teléfono y controlar la imagen sin estar delante de la TV.

[Instalar Studio](INSTALLATION.es.md) · [Migración y copias de seguridad](MIGRATION.es.md) · [Configurar almacenamiento y actualizaciones](MAINTENANCE.es.md) · [Control de voz y control externo](INTEGRATIONS.es.md)

Las imágenes de esta guía se han producido con el panel HTTPS y el motor de renderizado de menús de televisión, en medios de demostración. Se simulan los medios de recepción y almacenamiento IR. Los títulos de canales y perfiles de muestra no se imponen a su instalación.

## 01 · Tu primer canal

**Para empezar**, después de la instalación, colocar un video en `/srv/nostalgiabox/media/Videos/`. El nombre `Videos` comienza con una capital y no toma ningún acento. La cadena inicial es **2**. Funciona incluso si no tiene NAS o receptor IR.

1. Abra la dirección HTTPS del reproductor. Por defecto: `https://127.0.0.1:8443/` en la máquina o túnel descrito en la instalación. Desde el teléfono, utilice la caja IP autorizada y compruebe el certificado.
2. En la barra **Idioma de la interfaz**, elija **Français**, **English**, **Deutsch**, **Español**, **Italiano**, **Nederlands** o **Português** (Portugal). La primera vez, Studio utiliza el idioma del navegador, incluyendo sus variantes regionales, o inglés si no se ofrece. Su elección se almacena en este navegador si se permite el almacenamiento local. Las traducciones están integradas con Studio, incluyendo las de mantenimiento. Esta opción no cambia los menús en la TV, pistas de audio o subtítulos. Introduzca la clave **admin** en **Clave de acceso**, y luego elija **Iniciar sesión**. La clave permanece en esta pestaña: una actualización completa de la página o una desconexión de la página.
3. En **Biblioteca → Analizar**, elegir **Actualizar carpetas** y esperar hasta el final de la búsqueda. Revisar el archivo en **Programación → Canales → Todos los vídeos**, luego elegir **Guardar borrador**. Si tus medios están en otro lugar, reemplazar la carpeta de esta primera cadena en lugar de guardar una cadena vacía.
4. En **En directo**, elija el canal 2. Revisar el sonido, luego **Capturar fotograma**. Un primer JPEG confirma que el jugador decodifica el vídeo, no ese cable HDMI o los altavoces funcionan.

**En directo** se abre desde el momento de la conexión. Con acceso a la Administración, elija una categoría en el banner: **En directo**, **Programación**, **Biblioteca**, **Reproductor** o **Sistema**. La primera página de la categoría se abre y sus otras páginas aparecen justo debajo. El control clave sólo da acceso al control remoto.

**Para encontrar un entorno**, escriba por ejemplo `luminosite` en la barra de búsqueda a la derecha de las categorías. Le permite encontrar una página o el ajuste de cualquier encabezado. Seleccione el resultado para acceder directamente al cursor; Enter elige el primer resultado y Escape cierra la lista. En **Biblioteca → Catálogo**, se realiza una búsqueda separada para los vídeos, incluso los que no se asignan a ninguna cadena.

| Heading | Páginas |
| --- | --- |
| En directo | Cambiar de canal |
| Programación | Canales, Horarios, TV Grid, Radiodifusión |
| Biblioteca | Catálogo, Historia, Análisis, Almacenamiento |
| Reproductor | Lectura, Sonido y Subtítulos, Imagen, Pantalla TV, Control remoto, Reloj |
| Sistema | Acceso, Integraciones, Actualizaciones, Información, Respaldo |

**¿Dónde grabar?** Canales, horarios y ajustes comparten un borrador. La lista de páginas modificadas sigue siendo visible mientras navega. **Guardar borrador** aplica el conjunto, **Volver a cargar el borrador** abandona los cambios en todas estas páginas después de la confirmación. Las opciones de TV tienen sus propios botones, las teclas se guardan uno por uno y los comandos de zapping son inmediatos. Ninguna operación de mantenimiento comienza cuando se registra el borrador.

El selector de idioma permanece visible en la cabecera antes de iniciar sesión y en todas las pestañas. Para cambiar la clave de acceso, cierre la sesión.

### Idioma de los menús de TV

El idioma de los menús de TV se configura por separado. En el reproductor, ejecuta `sudo systemctl edit nostalgiabox.service` y añade estas líneas en la zona editable:

```ini
[Service]
Environment=NBX_UI_LOCALE=de
```

Reemplazar `de` con el código deseado: `fr`, `en`, `de`, `es`, `it`, `nl` o `pt`. El francés se utiliza por defecto. Guardar entonces, después de la reproducción, ejecutar `sudo systemctl restart nostalgiabox.service`. Este comando interrumpe la reproducción. Tus nombres de cadena y archivos no se traducen.

**Móvil**, abrir el selector a la izquierda de la búsqueda para cambiar la categoría. Terminar con **Cerrar sesión** en un dispositivo compartido.

![Opciones de TV en una pantalla telefónica](images/mobile.png)

### Enlace de un navegador sin entrar en una clave

**Sin control remoto.** Deja el televisor encendido en la entrada del reproductor, en reproducción o en espera. Cierra los menús del televisor. En la página de acceso HTTPS elige **Administración** (todos los ajustes) o **Mando a distancia** (solo control) y después **Mostrar código en el televisor**. Los seis dígitos se muestran durante **5 segundos** únicamente en el televisor. En el mismo dispositivo introduce el código y un nombre para el navegador y pulsa **Vincular**. Dispones de **2 minutos** y cinco intentos como máximo. Cada solicitud sustituye al código anterior. Se permiten hasta tres códigos por minuto. Nunca compartas el código. Si no lo has solicitado, no introduzcas nada.

**Alternativa sin botón OK**: Deja la TV encendida y pon el **reproductor** en espera. Sostenga **Silencio** tres segundos, luego suelte. Elige el papel con **P+ / P−** y comienza de nuevo el soporte largo para mostrar el código. Si ha seleccionado **Info** como atajo, utilice esta llave en lugar de Muet. Si el atajo es deshabilitado, utilice OK.

Al jugar, cierre los menús de televisión y espere hasta que el canal sea introducido. En el control remoto físico, pulse **OK**. Elija **Mando a distancia** o **Administración** con las flechas o **P+ / P−**. En el mismo control remoto, confirme con **OK** o mantenga la llave indicada tres segundos y luego suelte. Una breve prensa sobre este último cancela la elección. En Studio, en HTTPS, dar un nombre al navegador (por ejemplo. "tabla de la sala de estar") e introduzca el código de seis dígitos que aparece en la TV. Este nombre solo se utiliza para reconocer y revocar un acceso, para no ser conectado. Elija **Vincular**. El código se puede utilizar sólo una vez por dos minutos. Sólo el control remoto físico abre el menú de revocación en la TV.

El navegador mantiene su acceso por hasta 90 días. En un dispositivo compartido, cierre la sesión después del uso. Para eliminar un acceso, abra **Sistema → Acceso → Navegadores vinculados**. En caso de pérdida de acceso, puede revocar todos los navegadores del mismo menú físico, luego asociar un nuevo. Las teclas existentes y administración SSH son independientes de esta asociación.

## 02 · Cambiar de canal y capturar la imagen

Haga clic en un canal o use **P − / P +**. El botón **Atrás** entre recuerda el último canal. **Información de TV** muestra la información en la TV, a diferencia de la pestaña **Sistema → Información** que los presenta en el navegador. Establecer el volumen con el cursor o utilizar **Silencio**. **Reposo** y la alarma es sobre el jugador, no toda la máquina.

**Navegación de TV** controla los menús mostrados en la TV. Primero activa sus opciones. Las flechas mueven la selección, **OK** válida, **Atrás** en esta almohadilla cierra el menú o regresa al nivel anterior.

**Imagen del televisor** está disponible en dos ubicaciones: **En directo** y **Sistema → Actualizaciones**. Haga clic en **Capturar fotograma**, luego **Descargar JPEG**. La leyenda especifica el tiempo y el modo: la ventana del jugador si la salida lo permite, si no vídeo solo, sin los menús. La fotografía se guarda en 1.280 × 720 píxeles. Se guarda en la sesión del navegador, no archivado en el reproductor. El archivo descargado permanece en su dispositivo.

No es una transmisión en vivo o una copia del escritorio Linux. En espera o sin un programa, se rechaza la captura. Espera alrededor de un segundo entre dos aplicaciones. La clave piloto no permite la captura.

![Zapper, almohadilla de navegación e imagen tomada en mpv](images/zapper.png)

## 03 · Seleccionar varias carpetas

**Ejemplo: añadir una colección que aún no se asigna a ninguna cadena.** Copiar los vídeos a `Archives/Voyages` bajo la raíz de la biblioteca de medios o montar el soporte de **Biblioteca → Almacenamiento**. Terminar el borrador, luego elegir **Biblioteca → Analizar → Actualizar carpetas**. Una vez que la búsqueda esté completa, abrir **Programación → Canales**.

1. Elija la cadena en **Editar canal**, o crear una con **+ Canal**. El número debe ser único entre 0 y 999. El nombre está limitado a 36 caracteres.
2. Bajo **Carpetas del canal**, abre **› Archivos** y luego **› Viajes**. El camino, subcarpetas, el número de vídeos y hasta ocho pistas aparecen. **↑ Subir un nivel** vuelve al padre.
3. **Sustituir** utiliza la carpeta abierta como la única fuente. Para mantener a otros, subir un nivel y hacer clic en **+ Añadir** al lado de `Voyages`. La cruz de una carpeta elimina esta fuente sin borrar ningún archivo.
4. Revisa los episodios y horarios pertinentes antes de confirmar un retiro. **Guardar borrador** aplica la nueva cuadrícula. Una nueva lectura de la configuración confirma la grabación.

Hasta **16 carpetas por canal** y **32 canales**. El mismo camino presente bajo dos selecciones anidadas se cuenta sólo una vez en el canal. El navegador se ejecuta a través de la raíz de medios declarada, no el disco telefónico o todo el sistema Linux. Enlaces simbólicos, elementos ocultos y `_breaks` no son fuentes de canal. Sólo las carpetas que el jugador puede navegar aparecen: un directorio privado de NAS o la carpeta del sistema `lost+found` de un disco no debe evitar que el resto de la biblioteca de los medios de los demás.

**¿Y si el registro está en otro lugar?** Para un volumen o un NAS, declarar un nuevo perfil [almacenamiento](MAINTENANCE.es.md) y luego montarlo. Para mover toda la biblioteca de medios locales, siga "Otros Media Root" en [Instalación](INSTALLATION.es.md). El selector de carpetas no mueve ni copia los archivos.

![Dos fuentes en el canal Horizons: Carpeta Horizontes y Subcarpeta Archivos/Travel](images/programmes.png)

## 04 · Episodios, listas y canales mixtos

**¿Algún episodio o lista fija?** Mientras la selección esté vacía, el canal utiliza todos los vídeos elegibles de sus carpetas. El primer clic en **Añadir** en la lista de episodios pasa por la selección manual. Es diferente de **+ Añadir** en el explorador de carpetas.

- Encontrar un título, añadirlo, y luego utilizar **↑** y **↓** para moverlo. Elija **En orden** para seguir esta lista; **Orden aleatorio** mezcla episodios. Selección manual acepta hasta 1.000 episodios por cadena.
- **Quitar** elimina el título de la lista, nunca el archivo. Eliminar el último título o elegir **Usar todas las carpetas** devuelve a la selección automática. **Quitar canal** también elimina sus horarios después de la confirmación, sin borrar los vídeos.
- Abrir **Filtros de exclusión** para ignorar las estaciones ( `1, 3` ) o patrones ( `*bonus* ; *bande-annonce*` ). Mantener al menos un vídeo utilizable por canal. Compruebe que los formatos y recursiones en **Biblioteca → Analizar** no excluyen un título elegido.
- Para empezar **Reproducir**, termine la edición, despierte al jugador si es necesario y elija un episodio de la red guardada. Confirme: el título se reinicia desde el principio en la TV.

**Crear una mezcla en dos minutos**

1. En **Programación → Canales**, comprobar **Crear canales mixtos**, luego **Aplicar opciones de TV**. Recoger las carpetas deseadas en la cadena fuente.
2. En **Canales mixtos**, escriba el prefijo, por ejemplo `Mix`, y luego el número de nuevos canales. Elija **Generar borrador**. El mago distribuye los vídeos de las carpetas, no sólo la selección manual de la cadena fuente.
3. Verifique las cuerdas, números y títulos propuestos, luego **Guardar borrador**. El mago no sobreescribirá la cadena original. Un borrador sin grabar puede ser abandonado con **Volver a cargar el borrador**.

El generador acepta de 1 a 16 nuevos canales dentro de los límites de los asientos disponibles, al menos un vídeo por canal y un total de 4.000 títulos por generación. Las listas producidas son fijadas. Un nuevo vídeo no entra sin una nueva selección. Desactivar el asistente no elimina los canales creados.

### Biblioteca inteligente · 1.6.0

En **Catálogo**, elige **Activar y analizar**. El análisis local continúa al indexar y tras reiniciar. Desactívalo para detener la lectura sin borrar resultados. No se modifican los originales. SHA-256 compara todo el contenido de archivos del mismo tamaño. Haz el primer análisis en horas de poca actividad. Los avisos de `ffprobe` no sustituyen la decodificación completa. Los episodios que faltan se deducen hasta el último número conocido, no hasta el final de temporada.

Abre la ficha para consultar pistas y añadir etiquetas, colecciones, cartel, banner o fondo (JPEG de hasta 64 KiB por imagen). Comparten la caché local. Pon nombre a los filtros combinados para reutilizarlos. Si hay capítulos de apertura reconocidos y controles de reproducción activos, el mando web ofrece **Saltar intro**. Los tiempos manuales en segundos tienen prioridad. El salto nunca es automático.

En **Canales → Canal dinámico**, combina por ejemplo Animación y los años 1990 a 1999. Previsualiza antes de las exclusiones, aplica la regla y guarda el borrador. La regla sustituye la selección fija. Activa la búsqueda automática para incorporar nuevos vídeos. Se usa la primera indexación desde 1.6.0 como fecha de incorporación, el código de la pista analizada para el idioma y el historial para Sin ver.

## 05 · Programar la semana

**Ejemplo: el primer episodio los sábados y domingos a las 10:30 a.m.** En **Programación → Horarios**, haga clic en **+ Franja horaria**, conjunto **Hora de inicio** a `10:30`, elegir **Fin de semana**, cadena y título en **Programa**. Terminar con **Guardar borrador**. También puede comprobar todos los días o aplicar **De lunes a viernes** o **Todos los días**.

**Según el canal** respeta su modo de reproducción. Un episodio concreto empieza desde el principio. Se usa la hora local del reproductor sin activarlo si está en reposo. Sin hora final solo se fija el inicio. Si se indica un final, incluso después de medianoche, se puede cortar a esa hora o dejar que acabe el vídeo. Puede emitirse antes un tráiler del mismo canal si se conoce su duración. Los interludios locales pueden cubrir huecos de hasta cinco minutos si caben.

Se admiten 96 horarios. Arrastre una emisión a una hora o selecciónela con el teclado o la pantalla táctil para ajustar los minutos. Mover un día recurrente lo cambia cada semana. Una fecha concreta sustituye las repeticiones que se solapen, salvo las bloqueadas. Dos fechas o dos repeticiones no pueden solaparse, ni siquiera entre canales. Desbloquee y guarde antes de modificar o eliminar una franja bloqueada.

Desde el generador de borradores, copie un día o una semana o prepare una semana automática, una noche temática, un maratón, días festivos o episodios de temporada. Revise las fechas y los títulos en la vista previa, añádalos al borrador y guarde. El maratón sigue el orden del canal; la noche temática, el de selección.

![Una cita de fin de semana en la semana típica](images/horaires.png)

### Ver la cuadrícula y encontrar un episodio

En **Programación → Programación de TV**, elija uno de los próximos 14 días y avance en intervalos de tres horas. **Ahora** vuelve a la hora actual. Para exportar un canal, elija 7 o 14 días y **Exportar a XMLTV**. El archivo empieza ahora, no el día mostrado. Si la previsión está incompleta, pruebe con 7 días.

Seleccione un programa para mostrar su registro bajo la cuadrícula, con la imagen y el resumen disponibles. Las ranuras demasiado cortas para un botón están en el menú **Programación** bajo el nombre del canal. El nombre del canal y **Ver canal** le permiten zap inmediatamente, sin programar una cita.

**≈** indica una estimación y **◆** una pausa cuya duración conocida está incluida. Las pausas, los cambios de canal y las nuevas mediciones pueden alterar la previsión. Con el historial activo puede volver a ver desde el inicio los títulos emitidos que sigan disponibles. **Volver al directo** tiene en cuenta el tiempo transcurrido. Al borrar el historial se borra también la lista, no los vídeos.

![Demostración TV Grid en Chrome con videos de prueba locales](images/epg.png)

Buscar el banner acepta varias palabras sin acentos, por ejemplo `depart planetes`. Se agrupa páginas y configuraciones, canales por número o nombre, programas y videos actuales. Un resultado de vídeo abre su archivo; un resultado de cadena le permite zap.

### Configuración de la difusión

Con acceso a la administración, abierto **Programación → Ajustes de emisión**. Elija el número de canal para la rotación, cortes y logotipo. Los comandos de reproducción, historia y tiempo de pantalla son todo sobre toda la unidad. Use **Guardar ajustes de emisión**: estos ajustes no son parte del borrador de cadena. El envío y eliminación del logotipo son inmediatos.

**Orden cronológico** completa cada serie antes de pasar a la siguiente. Ejemplo: A S01E02 → A S01E10 → A S02E01 → B S01E01. Para las películas, el ranking utiliza los nombres de carpetas y archivos (2 antes de 10), no la fecha de lanzamiento TMDB. Este modo ignora la prioridad de unseen, sin borrar la historia. No se restablece la reproducción a cero.

**Orden actual** mantiene el comportamiento anterior. **Mezclar de nuevo en cada ciclo** cambia la mezcla en cada ciclo. **Rotación equilibrada** alterna la serie, **Por bloques** canales varios episodios de la misma serie, **Cronología intercalada** interlaza la serie siguiendo los números de temporada y episodio. **Evitar repeticiones** espacio se reparte dentro del límite de los archivos disponibles. Excepto en estricto orden o cronológicamente, con la historia activa, **Dar prioridad a los episodios no vistos** da prioridad a los episodios que aún se descubren.

El marco bajo **Rotación** muestra hasta ocho títulos del canal con su número en la lista original. Esta no es la posición de la directa: ver **Programación de TV** para los horarios. El ajuste **Identidad visual** muestra el nombre o PNG de la cadena con la posición y opacidad elegidas. En **Reproducción y seguimiento**, prueba saltos, audio offset y reanudar un ejemplo a 12 min 30. Las previsualizaciones no cambian la lectura. La carga y eliminación del PNG son inmediatas.

![Resúmenes de rotación, aderezo y recuperación en Chrome](images/policies.png)

Las siguientes opciones son deshabilitadas al principio. Activar sólo los que te interesan:

- **Pausas personalizadas**: Dejar los clips en `_breaks` o sus subcarpetas, luego actualizar la biblioteca. Elige la carpeta, frecuencia en episodios, jingles, número máximo de clips y duración. El mínimo es un objetivo según los clips disponibles y su duración conocida; el máximo interrumpe el clipping. Sin personalización, el ajuste general sigue siendo aplicable a menos que compruebe **Ignorar los intermedios generales en este canal**.
- **Mostrar logotipo o nombre**: Elija la esquina y la opacidad. Sin logo PNG (640 × 360 máximo, alrededor de 67 KB), el nombre del canal sirve como un apósito.
- **Controles de reproducción**: en **En directo** puedes pausar, reanudar, avanzar o retroceder los segundos elegidos, volver al principio o cambiar de episodio. El desfase de audio se guarda en milisegundos. Asigna los botones en **Reproductor → Mando a distancia**. Las asignaciones existentes no cambian de forma automática. En emisión continua, al volver a un canal se retoma la emisión en directo.
- **Historial local de visualización y reanudación**: encontrar los episodios comenzados en **En directo → Seguir viendo**. **Biblioteca → Historial** presenta el progreso, fechas y estadísticas por serie y canal. Marcar un episodio visto o no visto, o borrar la historia. El seguimiento deshabilitado no borra los datos ya registrados.
- **Limitar el tiempo de visualización**: Establecer los minutos y la semana y fin de semana permitieron rangos por separado, en la hora local del jugador. Ejemplo: `08:00-11:00,16:30-20:00`. Establecer el reset y la advertencia. Los descansos, saltos e interludios no consumen el presupuesto. Al expirar, el jugador estará en espera, posiblemente al final del episodio comenzó. El tiempo restante es visible en **En directo**. Las exenciones de 15 o 60 minutos son temporales y cancelables en **Ajustes de emisión**.

**Identidad del canal.** Elija Vintage 70, VHS 80, TV 90, Satélite 2000, Moderno o Personalizado. La vista previa no afecta a la emisión. Ajuste la fuente y el color o use colores de temporada. Active el logotipo para animar el PNG o el nombre. La banda aparece al cambiar de canal o pulsar Info. Si se conoce la duración, se anuncia el siguiente programa en los últimos 30 segundos.

El clip de apertura procede de `_breaks` y dura hasta 15 segundos al sintonizar el canal. El barrido y la búsqueda de frecuencia son efectos visuales. Sin programa, elija la carta de ajuste o la pantalla de cierre y escriba hasta 48 caracteres. Desactive el tema para recuperar la vista habitual.

Tras el análisis, elija un vídeo o un archivo de audio (WAV, MP3, FLAC, M4A, OGG) de `_breaks` para la apertura. Los archivos de audio se excluyen de los interludios automáticos.

## 06 · Habilitar las 12 opciones de TV

Todos son **Desactivado al principio**. Compruebe una función para ver su efecto en el objetivo. **Vista previa** le permite comparar las opciones comprobadas o volver a **Solo carta de ajuste**. Los programas son ficticios: la vista previa no controla la televisión y no conecta el servicio de voz.

**Aplicar opciones de TV** se activa sin reiniciar todas las opciones pendientes, incluyendo las de las otras páginas indicadas en la confirmación. Se mantienen cambiando página y permanecen independientes del borrador. **Volver a cargar las opciones de TV** permite abandonarlas después de la confirmación. Este botón también relee el estado de la voz.

| Opción | Página de ajuste | Utilización |
| --- | --- | --- |
| Guía ilustrada | Reproductor → Vista de TV | 4 o 6 canales por página, con o sin la sinopsis del programa seleccionado. |
| Mosaico | Reproductor → Vista de TV | 4 o 6 miniaturas locales por página con el nombre del canal o del programa. No son emisiones simultáneas. |
| Teletexto | Reproductor → Vista de TV | Paleta clásica o ámbar y texto normal o grande. Use ↑ ↓ para recorrer los canales y ← → para leer las páginas de los programas actual y siguiente. |
| En emisión | Jugador → TV Ver | **Ahora** o `KEY_EPG`: programa de cada canal. |
| Siguiente programa al cambiar de canal | Jugador → TV Ver | Banda automática con título actual y siguiente. |
| Selector de episodios en el televisor | Jugador → TV Ver | **Episodios** o `KEY_F2`: elección en el canal apuntado. |
| Anuncios y sintonías | Programas → Cadenas | Un clip local entre dos episodios. |
| Perfiles CRT a distancia | Reproductor → Imagen | **CRT** o `KEY_F3`: cambiar temporalmente la renderización. |
| Modo nocturno | Reproductor → Reposo | **Hora de acostarse** o `KEY_F6`: programar o cancelar el paso al modo de espera. |
| Crear canales mixtos | Programas → Cadenas | Genera listas para comprobar. |
| Detectar vídeos nuevos | Mediateca → Análisis | Doble cheque automático de cambio. |
| Control por voz remoto | Sistema → Integraciones | Control de voz opcional después de la configuración de la cuenta. |

![Pantalla de TV: banda, volumen y configuración](images/options.png)

## 07 · Mostrar la guía de TV ilustrada

En **En directo**, pulse **Guía**, o utilice la llave asignada en el control remoto. El menú aparece en la TV. El mosaico aparece directamente si las ilustraciones están listas. Si la primera entrega supera los 350 ms o si la carga falla, la guía permanece en modo de texto hasta que se cierra para evitar alternar entre las dos presentaciones. Cerrar y reabrir la guía para probar de nuevo el mosaico. El botón **Ahora** abre otra vista: la lista de programas por canal. Las flechas corren a través del mosaico, **OK** abre el canal. Para ver sus episodios sin zapper, coloque en su baldosa y luego pulse **Episodios**. El menú se cierra después de un minuto sin interacción.

Cada vista se configura por separado y se puede previsualizar aunque esté desactivada. Tras aplicar los cambios, **Guía** (`KEY_HOME`) recorre solo las vistas activas en el orden indicado y luego cierra el menú.

El mosaico adapta el tamaño de las miniaturas al número de cuerdas: 2 × 2 para cuatro, 3 × 2 para seis. El contador indica la página. Detalles bajo la selección y la barra de progreso utilizan la información disponible en el jugador.

![Ejemplo Studio calculado con el motor de renderizado de TV y las miniaturas de demostración](images/guide-preview.png)

![TV mosaico con ilustraciones de los seis canales de demostración](images/mosaique.png)

**Pon sus propias ilustraciones.** Lugar `tile.jpg` o `tile.png` cerca del vídeo, en el archivo estacional o en serie. El jugador busca primero cerca del episodio, vuelve a la biblioteca y luego intenta la carpeta del canal. Esto permite tener diferentes ilustraciones en un canal mixto. Sin un archivo elegible, se produce una miniatura numerada localmente.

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

Por ejemplo, utilice una imagen paisajística de 1.280 × 720, con el sujeto en el centro. Se descartan imágenes de gran tamaño (más de 8 Mio, más de 8.388.608 píxeles o un lado superior a 8.192 píxeles) y enlaces simbólicos. No se requiere descarga de póster.

## 08 · Qué se está emitiendo

**Ahora** muestra la lista de cadenas con el programa actual o el que encontraría seleccionandolas. La línea activa indica el canal que estás mirando. Con las flechas, elige otra línea y luego **OK** para zap. Use **Atrás** para cerrar sin cambiar la cadena.

![Guía de TV para los programas actuales](images/direct.png)

La guía se construye a partir de sus vídeos. No es una guía de radio o un archivo EPG proporcionado por Internet. **Reanudar por canal** encuentra el punto almacenado. **Emisión continua simulada** calcula la emisión desde el reloj; mientras no se haya medido la longitud de un archivo, es una estimación.

**Zapping**, activar **Siguiente programa al cambiar de canal** para leer los títulos actuales y siguientes. La vista previa no consume un episodio de la lista aleatoria. Un cambio manual, un horario o una nueva red puede cambiar lo que realmente será liberado. Las bandas son distintas de la guía y las teclas de volumen.

**Solución rápida de problemas.** Si **Ahora** no responde, compruebe que esta opción específica está comprobada, que la TV está despierta y que la transición está terminada. En un perfil VM `headless`, el vídeo se decodifica sin una superficie de visualización: la captura de vídeo por sí sola no le permite ver la guía.

## 09 · Seleccione un episodio en TV

1. Activar **Selector de episodios en el televisor**. Desde la reproducción normal, **Episodios** muestra los títulos de la cadena actual. Desde una guía, el botón utiliza la cadena resaltada, incluso si no es la que está viendo.
2. Sube o baja para elegir un título. Usar izquierda o derecha para pasar de una página a otra si la lista es larga. **OK** comienza el episodio elegido. **Atrás** vuelve a la guía principal o a la obra.
3. Si el jugador dice "Unvailable Episode", compruebe el soporte y las exclusiones. En **Biblioteca → Analizar**, actualice las carpetas y luego guarde. Un episodio ausente no es reemplazado por un camino arbitrario.

![Selector de episodios en TV, con título activo destacado](images/episodes.png)

**Publicidad y jingles.** Coloca tus clips cortos en `_breaks` bajo la raíz de los medios. Después de actualizar, compruebe el contador de clips en **Programación → Canales**, active **Anuncios y sintonías** y aplique. Al final natural de un episodio, el reproductor intercal un clip, luego lanza el episodio programado. Los clips pasan a su vez. No hay inserción en cada zapping o control de publicidad externo. Un corte bloqueado se limita a cinco minutos.

**Modo nocturno.** Pulsa **Hora de acostarse**. Si quedan 25 minutos o menos de episodio, el reproductor entrará en espera al terminar. En caso contrario, o si se desconoce la duración, el plazo máximo es de 15 minutos. Si la reproducción termina antes de forma natural, el modo de espera puede activarse antes. Pulsa de nuevo para cancelar el temporizador. Cambiar de canal no lo cancela. No apaga Linux.

## 10 · Asignar los botones del mando IR

Aprender se refiere a los códigos clave Linuxdsun **receptor dedicado** configurados en el reproductor, por ejemplo un FLIRC. No reprograma el receptor y no registra señales infrarrojas crudas. Si dos botones emiten el mismo código, primero asignarlos dos códigos separados en el receptor.

**¿Algún código recibido?** Prueba una llave conocida, luego reinicia el oyente para el nuevo botón. Si sólo el botón permanece en silencio, programarlo en el software FLIRC en una tecla de teclado gratuita antes de comenzar de nuevo. Para obtener OK directamente con la configuración predeterminada, seleccione **Intro** en FLIRC y luego presione este botón. No borre el resto de las asociaciones. Si ningún botón responde, compruebe que el receptor está abierto. Una clave recibida ( `KEY_…` o `BTN_…` ) sin acción aparece provisionalmente en la lista; se almacena sólo después de la grabación.

**¿No responde un botón?** Prueba primero un botón que funcione y luego el nuevo. Inicia la escucha por separado para cada uno. Si solo falla el nuevo, selecciona una tecla libre en el programa del receptor USB y pulsa el botón físico. Para confirmar, elige Intro (`KEY_ENTER`). Usa el aprendizaje manual sin restablecer el receptor para conservar las asignaciones. Vuelve a conectar el receptor, comprueba que esté abierto y reinicia la escucha. Introducir un código en Studio no programa el receptor.

**Vale / Validar.** En **Reproductor → Mando a distancia**, haga clic en **Escuchar una tecla**, pulse un botón gratis, elija **OK / Confirmar** y haga clic en **Guardar tecla**. No seleccione la tecla de reloj.

**Guía de TV y asociación.** Activar **Guía ilustrada** en **Reproductor → Pantalla del televisor**. En **Reproductor → Mando a distancia**, elegir **Silencio** (por defecto), **Info** o **Desactivado**, entonces **Guardar acceso directo**. Durante la reproducción, fuera de los menús, mantenga el botón durante tres segundos y luego suelte para abrir la Guía. Una breve prensa sobre cortes Muet o restaura el sonido. En espera, la misma larga prensa abre la asociación. En la pantalla de selección de roles, valida la elección. Si el receptor emite varios clics en lugar de una sujeción, asigne un botón gratuito a **OK / Confirmar**.

**Asignación de teclas** muestra una línea por código reconocido, incluso sin personalización. « 0 Studio · 0 YAML · 57 por defecto » significa que 57 códigos de teclado tienen una acción predeterminada, no se han detectado 57 botones. Botón infrarrojo → asociaciones de código de teclado permanecen en el receptor programable. **Mostrar códigos por acción** permite que se agrupan por función. El filtro `keyboard_name_filter` selecciona el receptor; no describe sus botones físicos. **Studio** se da prioridad sobre `input.key_overrides` ( **YAML** ), luego sobre la acción **Predeterminado**. Para identificar un botón sin cambiarlo, utilice **Escuchar una tecla** y no haga clic en **Guardar tecla**.

**Reposo / reactivación** pausa o reanuda la reproducción sin apagar el equipo. Busca «espera» para ver los botones asignados. Con el volumen del reproductor, `power_off_on_min_volume` activo y `power_off_command` vacío, volver a pulsar **Volumen −** con el volumen a cero y sin silenciar pone también Studio en espera. Una orden de apagado local puede cambiar este comportamiento. **Salir del reproductor** no apaga Linux.

**Apagar el dispositivo (opción FLIRC).** Cierra primero la guía o el mosaico. Si la tarjeta ofrece la opción de apagar, mantén pulsado un botón de espera durante **3 segundos** y suéltalo al aparecer el mensaje. Espera la cuenta atrás en el televisor. Para confirmar, **pulsa brevemente el mismo botón en un plazo de 10 segundos**. Si no aparece ningún mensaje en la TV, no confirmes. Otro botón o el fin de la cuenta atrás cancela la solicitud. Para probar sin apagar, deja que se agote el tiempo. Ni el mando web ni HDMI-CEC pueden confirmar. Una pulsación breve normalmente activa o desactiva el modo de espera. Tras un apagado completo necesitarás un medio para encender el equipo.

1. Abrir **Reproductor → Mando a distancia**. Revisar el estado del receptor. Haga clic en **Escuchar una tecla**, luego pulse el botón una vez en el **15 segundos**. La clave capturada no ejecuta su acción antigua durante el aprendizaje. **Detener escucha** detiene la solicitud.
2. Verificar **Código de Linux**. Por ejemplo, utilice `KEY_F4` para un botón gratuito. Si el código es conocido, ingrese manualmente. Elija **Acción de TV** → **Guía ilustrada** y haga clic en **Guardar tecla**. También active la opción correspondiente.
3. Prueba el botón. En **Asignación de teclas**, **Editar** retoma la línea; **Restaurar** elimina la personalización y hace la función básica. La acción **Desactivar** neutraliza la clave. Las asignaciones permanecen después de reiniciar.

![Ejemplo de personalización de KEY_F4 como guía ilustrada](images/telecommande.png)

Aparte de los menús, las flechas arriba/abajo cambian la cadena y la izquierda/derecha ajustan el volumen. En un menú, mueven la selección. `KEY_OK` y `KEY_ENTER` validan; `KEY_BACK` vuelve atrás o recuerda la última cadena. Evite `KEY_ESC` y `KEY_Q` teclas de salida para funciones actuales.

Si **Escuchar** no está disponible, verifique `keyboard_name_filter` o `keyboard_devices`, los derechos de cuenta en el receptor y el módulo `evdev`. El código recibido expira en el lado del jugador después de 30 segundos; sólo una asignación explícitamente registrada se vuelve permanente.

**Exportar** guarda solamente asignaciones personalizadas de Studio en `nostalgiabox-ir.json`. No es una copia del receptor ni una copia de seguridad del archivo YAML. Antes d-**Importar**, exporta tu configuración actual. Revisa los cambios propuestos: confirma reemplaza las asignaciones Studio; una clave omitida retorna a su definición o defecto de YAML.

## 11 · Ajustar la imagen y los perfiles CRT

En **Reproductor → Imagen**, elegir **Sin CRT · colores originales**, **CRT suave**, **Arcade**, **Cinta VHS**, **Blanco y negro**, **Película de 35 mm**, **Dibujos animados** o **Televisor portátil**. Cada perfil ajusta los efectos y colores, sin tocar el formato o las transiciones. El foco es indicativo: el televisor sólo cambia después **Guardar borrador**. **Encuadrar en 4:3** retiene las proporciones añadiendo bandas.

La curvatura y las esquinas dibujan el tubo; el cultivo de la vid oscurece los bordes. Establezca las líneas de escaneo, fósforo RGB, halo, borrón, grano y color offset por separado. A continuación, ajustar el brillo, contraste, saturación, gamma y tinte. Para un dispositivo de baja potencia, comience sin efecto y sube gradualmente. Desactivar el tubo mantiene los valores.

En la parte superior de **Reproductor → Pantalla del televisor**, la vista previa refleja la fuente, el color del texto, el de los puntos de volumen apagados y el halo. Pulsa **Rótulo**, **Volumen y mensaje** o **Cambiar de canal** para probar la duración. Cero segundos mantiene visible la banda o el volumen. **Vista fija** muestra ambos. Las guías se generan con el motor de TV y programas ficticios. Los efectos animados y los textos son simulaciones, no capturas del televisor.

**Fuentes retro incluidas.** En **Reproductor → Pantalla del televisor**, elija una fuente y compare el banner, números y volumen en la vista previa offline.

- **Arcade y píxeles**: Presionar Inicio 2P, Silkscreen, Jersey 10 y Tiny5.
- **Terminal y VHS**: VT323 y Compártelo Mono Tech.
- **Genéricos**: Audiowide, Faster One y Rubik Mono One.
- **Manuscritos y groovy**: Pacífico, langosta y Modak.
- **Líneas, relieve y contornos**: Monoton, Bungee Inline, Bungee Shade y Bungee Outline.

El menú solo ofrece fuentes disponibles en el reproductor. Fuentes privadas ya reconocidas siguen siendo utilizables. El navegador recibe previsualizaciones en la imagen, nunca archivos de fuentes. Si una fuente privada seleccionada desaparece, la unidad vuelve a VT323 en el arranque sin perder sus cadenas.

Las fuentes retro y sus licencias SIL OFL 1.1 aparecen en `nostalgiabox/assets/fonts/`. Los archivos vienen de [Google Fonts](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl), con [versión estática de Tiny5](https://github.com/google/fonts/tree/f265cc2d8e08067dac782ba633458b97661ab85d/ofl/tiny5) para la renderización de TV.

En **Reproductor → Pantalla del televisor**, elegir el **Sin efecto**, **Nieve** o **Interferencia digital** transición, su duración y el mantenimiento de la imagen sin efecto. En **Imagen**, **Restablecer también la relación de aspecto y las transiciones** devuelve los efectos, colores, encuadres y transiciones a su valor inicial en el proyecto. Verifique ambas páginas antes de guardar.

**Perfiles CRT a distancia** pergaminos temporales Tubo suave, VHS, Sin filtro entonces Studio. Una modificación en Studio o desactivación de la opción hace que el ajuste se guarde. Este acceso directo no reemplaza el perfil permanente o salida de audio.

![Imagen: filtros de enfoque, preajuste, enmarcado y tubo](images/image.png)

## 12 · Configurar la reproducción, el sonido y la red

**Reproductor → Leyendo.** Elige la cadena inicial y, en modo de recuperación, la posible prioridad a la última cadena almacenada. Los modos son **Reanudar por canal**, **Iniciar con desfase** y **Emisión continua simulada**. Los offsets mínimos y máximos se aplican a nuevos episodios de recuperación y difusión continua. En **Programación → Canales**, deja la semilla vacía para cambiar la mezcla en cada inicio.

**Reproductor → Sonido y subtítulos.** Establecer volumen de inicio, sin volumen, salida, pista de audio preferida y subtítulos según pistas disponibles. Prueba **Automático** después de cambiar hardware. En **Reproductor → Reposo**, el reloj de volumen mínimo requiere soporte cero adicional en el control remoto. Un antiguo comando de apagado del sistema configurado localmente puede seguir siendo una prioridad. Bajo **Reproductor → Pantalla del televisor**, elegir fuente, colores, halo y duración del mensaje.

**Reproductor → Leyendo.** Ajustar la caché en segundos y su límite de memoria. La siguiente precarga es para la recuperación. El reinicio después del bloqueo y el intervalo de copia de seguridad están separados. En **Biblioteca → Analizar**, **Incluir subcarpetas** y las extensiones se aplican a todas las cadenas. Compruebe que ninguna se vuelve vacía.

**Sistema → Copias de seguridad → Configuración portátil.** En administración, ahorre el borrador y las opciones de televisión y luego elija **Exportar ajustes**. En el nuevo jugador, prepara los medios y ve a la espera. Con **Importar y previsualizar**, compruebe los nombres de los canales y las opciones antes de confirmar. **Ver los ajustes anteriores a la última importación** le permite volver a los ajustes pre-import. Ver [Alcance de la transferencia](MIGRATION.es.md).

![Exportación e importación de ajustes Studio](images/backups.png)

**Restaurar versión anterior** cancela sólo una edición local de los canales, horarios y ajustes del reproductor. Esta operación puede cambiar el programa actual. No cambia el software, archivos de vídeo, claves, opciones de TV o claves.

![Jugador: Bota, caché y guardar posiciones](images/settings.png)

**Sistema → Red**. Como administrador, elija Ethernet o Wi-Fi y luego DHCP o IPv4 fija. Introduzca una IP privada libre, la máscara y, si procede, la puerta de enlace y los DNS. La métrica establece la prioridad de las rutas.

- **Acceso HTTPS automático**. Use `NBX_BIND=auto` en lugar de una dirección fija para iniciar Studio sin Wi-Fi. Studio sigue las IPv4 privadas de las tarjetas Ethernet y Wi-Fi activas aunque cambien. Mantenga las restricciones de `NBX_ALLOW`. Reserve las direcciones e inclúyalas en el certificado, que no se regenera automáticamente.
- **Acceso HTTPS adicional**. Desde la dirección principal, confirme otra IPv4 privada activa. Resérvela en el router y compruebe el certificado para ambas IP. Los clientes autorizados no cambian. La IP principal sigue siendo necesaria al arrancar. Si cambia la IP, el acceso no se traslada automáticamente.
- **[IPv4](INSTALLATION.es.md)**. Haga la prueba sin reproducción y con otro acceso disponible. Al reconectar la interfaz, compruebe la dirección y el certificado antes de confirmar en 120 segundos. Sin confirmación, el servicio intenta restaurar los ajustes anteriores. DHCP puede asignar otra dirección.

## 13 · Seguir la reproducción y los vídeos nuevos

**Sistema → Información** refresca cada cinco segundos cuando la pestaña es visible. **Actualizar** requiere una lectura inmediata. La parte superior indica la emisión y su progresión durante la reproducción. Esta consulta no despierta al reproductor. Un dash indica una medida indisponible, no un valor cero.

**Biblioteca** totaliza los episodios de los canales: un vídeo compartido por varios canales puede contar varias veces. Compare la definición, formato, decodificación, amortiguación y imágenes perdidas. En una fuente de red que se desliza, compare el mismo archivo localmente antes de aumentar el caché. Los sensores disponibles dependen de la tarjeta y el sistema. **Montaje externo** no garantiza que cada NAS responda; vea **Almacenamiento** para detalles.

![Grabación de lectura, cadenas, máquina, conexiones y versiones](images/information.png)

**Biblioteca → Analizar → Detección de nuevos vídeos.** Una vez habilitada esta opción, el jugador compara dos escaneos estables a aproximadamente un minuto d'interval antes de aplicar un cambio. Deja que la copia termine. Las listas manuales permanecen fijas y la opción no crea una cadena para cada nueva carpeta. Un compartir perdido no debe vaciar una cadena actual. Si el editor ya estaba abierto, vuelva a cargarla después de guardar su borrador.

Para un resultado inmediato, lanzamiento **Biblioteca → Analizar → Actualizar carpetas**, comprobar los títulos entonces **Guardar borrador**. Deja 15 segundos entre dos solicitudes. Los formatos reconocidos son MP4, MKV, AVI, M4V, MOV, WebM, MPG, MPEG y TS, sujetos al filtro de extensión y decodificador. Coloque los archivos en un subcarpeta raíz. El catálogo acepta hasta 30.000 entradas bajo archivos de primer nivel y 16 niveles adicionales. Más allá de esto, reducir la raíz o dividir las colecciones antes de reiniciar la búsqueda.

### Encontrar o corregir una película

En **Biblioteca → Catálogo**, cada video ocupa una línea. El título, año y número de episodio se deducen del nombre si es posible. Extractos y resoluciones siguen siendo accesibles. Filtrar por año, género o estado del archivo. En **Ficha → Archivo**, puede comprobar el nombre completo antes de hacer una corrección. Una corrección es local: no renombra el vídeo y no cambia el horario.

Puedes añadir un cartel JPEG de hasta 64 KiB a cada ficha. Al vaciar la caché de carteles se conservan las fichas y los archivos de vídeo. Si la fuente no está disponible, puedes consultar el último catálogo conocido, pero no reproducir vídeos. Studio no consulta TVDB ni IMDb.

**Metadatos automáticos** → **Activar**: Sólo confirma las búsquedas online una vez. No se requiere cuenta. El reproductor procesa videos ya indexados y luego nuevos archivos después de escanear, incluso el navegador cerrado. Para detectar adiciones sin intervención, también active **Detectar vídeos nuevos**. La puerta de entrada envía el título deducido, año y número de episodio cuando son conocidos, nunca el camino completo o vídeo. Un título deducido puede provenir del nombre del archivo. Las búsquedas deshabilitadas guardan los registros y no recuerda una solicitud ya desaparecida.

Extractos reconocidos, fuentes offline y registros ya guardados están excluidos. Los resultados no alterados permanecen sin alterar; se recuperan errores temporales. Filtro **Metadatos automáticos** distingue los resultados registrados automáticamente de las correcciones manuales. Los campos y el idioma dependen de la fuente. **Fichas incompletas** le permite detectar vídeos que faltan el resumen o el género. Para corregir un archivo, modificarlo y guardarlo: no será reemplazado por un procesamiento posterior.

**Fuentes sin llave.** Para una película, [Wikidata](https://www.wikidata.org/) proporciona datos estructurados en francés (CC0), incluyendo una descripción a menudo corta, sin un póster. Para un episodio, [TVmaze](https://www.tvmaze.com/) proporciona, en disponibilidad, el título, el resumen a veces en inglés, la fecha, la duración, el género y un cartel de serie. Los textos TVmaze se convierten en texto simple y se pueden acortar; los datos y las adaptaciones son inferiores a [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). La referencia del registro indica la fuente. Un año conocido debe corresponder. De lo contrario, solo se acepta un título único entre los partidos exactos. Para una serie, también indican la temporada y el número, por ejemplo. `Sherlock (2010)/Saison 1/02 - Le Banquier aveugle.mp4` o `Sherlock.S01E02.mp4`.

**TMDB es opcional.** Si una clave está presente, Studio intenta primero TMDB. En el catálogo, **Idioma de las fichas de TMDB** define el idioma de las siguientes búsquedas manuales y automáticas para todos los usuarios del reproductor. El francés se utiliza por defecto. Los registros existentes no son reescritos. Para cambiar el idioma de un archivo existente, reinicie una búsqueda manual y compruebe el resultado antes de guardarlo. Algunas traducciones pueden faltar del proveedor. Las clasificaciones de edad siguen siendo francesas. En la parte superior de **Catálogo**, abrir **TMDB · añadir una clave de API**. Con acceso al administrador, introduzca la tecla API v3 o la ficha TMDB y luego elija **Guardar clave**. El valor permanece en la unidad y no se muestra más. El registro no verifica la clave en línea. **Quitar clave** mantiene los registros. Si la clave es gestionada por el sistema, es prioridad y sólo el administrador del sistema puede cambiarla.

En el registro, **Título que se buscará en TMDB** y **Año (opcional)** toman los valores del registro sin cambiarlos. Elija **Película** o **Serie de TV**. Para un episodio, compruebe su número en el registro (por ejemplo `S01E03` ) y utilice el primer año de emisión de la serie. Haga clic en **Buscar en TMDB** o pulse **Intro** en un campo de búsqueda. Sin resultado, el título es seleccionado: corregirlo o borrar el año, luego pulse **Intro** de nuevo.

Sólo un resultado pre-llena el registro y carga el póster si está disponible. Si hay varios, haga clic en el que es adecuado. Los campos y el póster modificado a mano desde la apertura del registro se mantienen. Si los detalles no están disponibles, elija otro resultado o reiniciar la búsqueda. Compruebe la información, luego haga clic en **Guardar ficha** para guardarlo. Aplicación a otros episodios sigue siendo opcional.

Abrir un registro no inicia una búsqueda. Sin la activación de los registros automáticos de datos, actualizar las carpetas no hace ninguna solicitud a los proveedores. Siempre puede introducir manualmente los campos en una caja cuya base de datos local está disponible.

## 14 · Montar un recurso compartido NAS o localizar una unidad USB

**Biblioteca → Almacenamiento** indica el **Montes detectados por la unidad** en la carpeta de medios: ruta local, tipo (por ejemplo SMB / CIFS) y modo de montaje. Una partición ya montada por Linux sigue siendo usable incluso sin perfil Studio. Sólo el **Perfiles gestionados** permite actuar en un medio. Para revisar el estado, haga clic en **Actualizar**. La preparación inicial se hace en la máquina: ver [políticos y derechos](MAINTENANCE.es.md). La interfaz no solicita la contraseña de NAS.

1. En el mapa de perfil, compruebe la fuente y el destino. Haga clic en **Montar** y confirme. Espere por **Montado en modo de solo lectura**. Si un punto ya está ocupado o no cumple, no obligue a su desmantelamiento.
2. Carpetas refrescantes en **Biblioteca → Analizar**, luego abre el nombre del perfil en **Programación → Canales**. Seleccione su sub-árbol, guarde y ejecute un título. Montar el disco no se vincula automáticamente a una cadena.
3. En un perfil autorizado USB, elija **Activar reconexión**. La preferencia se mantiene para el identificador de volumen y UID. El agente comprueba su presencia en el inicio y alrededor de 15 segundos. Para actualizar los títulos, active por separado **Nuevos vídeos**.
4. Antes de la eliminación, ponga la unidad en espera y espere hasta que se completen los análisis. **Desactivar reconexión** → **Desmontar** → esperar a la confirmación. Si el soporte está ocupado, detenga la reproducción que la sostiene. Otro disco no es aceptado automáticamente en lugar del anterior.

Si el asistente de origen ha sido activado en lugar de los perfiles convencionales, elija un medio autorizado, pruebe la reproducción y luego especifique un modo de nombre y conexión. Eliminar una configuración no elimina los vídeos. Un montaje gestionado por el sistema que es accesible en la escritura de host no puede ser desmantelado por Studio, incluso si el jugador lo ve como sólo lectura.

Al montar una unidad USB autorizada, el asistente comprueba la lectura y guarda la fuente en modo manual. Un recurso compartido del sistema protegido y autorizado se puede montar o desmontar sin añadirlo a Studio. La detección por sí sola no concede permisos.

![Perfil de demostración Mapas SMB, NFS y USB](images/storage.png)

El agente no instala el uso compartido del servidor y no formatea los medios. En VM, compruebe la transferencia USB. Un perfil ausente es diferente de un soporte ausente: el primero es un problema de política, este último es un hardware o cuestión de conexión.

## 15 · Elegir el método de actualización adecuado

**Sistema → Actualizaciones → Jugador.** La versión y el modo de instalación se refieren a la unidad actual. Una copia sin un repositorio Git se actualiza mediante el despliegue de un nuevo archivo, preservando la configuración y los datos. Un clon presente en otro lugar no actualiza esta copia.

**Ver ramas y versiones GitHub.** El repositorio propuesto es `Flobul/NostalgiaBox-Studio`. Si GitHub lo informa en privado o inalcanzable, Studio no cambia automáticamente a otro proyecto. Elige un repositorio y luego lanzar la consulta. Seleccione una rama para ver la fecha de su último compromiso, incluso sin liberación. Las versiones son comunes al repositorio. Esta consulta no instala nada y no permite un nuevo perfil de actualización.

**Advertencia: Instalar el proyecto original `landonbtw/NostalgiaBox` en lugar de Studio elimina la interfaz web.** El espectador no cambia el reproductor.

**Perfiles Git.** Seleccione **Carpeta del clon**, **Repositorio HTTPS** y **Rama de origen** de combinaciones aprobadas. Para su tenedor, agregue el perfil en `/etc/nbx-maint/policy.json` como se explica en [Mantenimiento](MAINTENANCE.es.md). **Comprobar versión** compara revisiones sin reemplazar archivos de la unidad. Compruebe los IDs y el número de commits. **Aplicar esta versión** requiere confirmación. Se rechaza un clon modificado o una historia divergente. Después del éxito, reinicie el disco localmente para cargar la nueva versión. El panel y los componentes preferidos permanecen separados.

**Sistema operativo.** El número de actualizaciones conocidas proviene de datos locales. **Detalles técnicos** agrupa su fecha, versiones y la lista de paquetes. En modo **Consulta únicamente**, Studio no puede instalar nada. De lo contrario, haga clic en **Buscar actualizaciones** para obtener una propuesta sin instalar nada. Compruebe el resultado y confirme **Aplicar actualizaciones de Linux**. Los servicios pueden reiniciar: dejar que la unidad encienda. Studio no reinicia la máquina automáticamente.

Sólo un trabajo a la vez. Una vista previa es válida por un máximo de diez minutos, para una confirmación única. Si la conexión cae, utilice **Actualizar** para comprobar lo que realmente sucedió antes de comenzar de nuevo. Incluso sin el agente, **Imagen del televisor** funciona con la clave de administración.

![Actualizaciones, selección de horquillas y captura JPEG verdadera; APT discapacitados en este ejemplo](images/updates.png)

## 16 · Integración y solución de problemas

**Control por voz.** La conexión con Google Home utiliza Sinric Pro, un servicio externo opcional. Configura el dispositivo de TV, el módulo y las tres claves locales según [Integraciones](INTEGRATIONS.es.md). Activa la opción en **Sistema → Integraciones**, aplica los cambios y confirma la conexión. Vincula la cuenta en Google Home. Pide un volumen concreto y comprueba el resultado en **Cambiar de canal**. También puedes activar y desactivar el modo de espera, silenciar el sonido y elegir canales por número. Las expresiones admitidas dependen del servicio.

**Pilotaje externo.** Abierto **Sistema → Integraciones → API local**. La dirección de su jugador y los ejemplos HTTP, Jeedom (Script PHP block) y Home Assistant (resT command y `secrets.yaml` ) están incluidos. El botón **Descargar el kit de Jeedom** proporciona al cliente PHP y el certificado público. Transfiera la tecla de controlador indicada por `LoadCredential=automation:` al reproductor (por ejemplo: `/etc/nbxweb/jeedom.token` ), nunca la clave de administración. Tenga el certificado HTTPS del reproductor reconocido por su servidor de inicio. Comience con `GET /api/state` antes de enviar `POST /api/command`: el ejemplo de volumen devuelve el sonido al 25%. Los comandos `mute` y `standby` revierten el estado; después de un período de tiempo excedido, releerlo antes de reintentar. Este derecho no le permite cambiar las cuerdas, tomar una captura o ejecutar una actualización. Véase [Integraciones](INTEGRATIONS.es.md).

| Síntomas | Medidas que se han de juzgar primero |
| --- | --- |
| No hay acceso desde el teléfono | Compruebe la IP del reproductor, puerto, certificado y lista de clientes aceptados. La configuración inicial sólo escucha el bucle local. |
| Acceso limitado o denegado | Utilice la clave de administración. No la pegue en URL. Después de la renovación, vuelva a conectarse. |
| Falta el archivo | Compruebe el punto de montaje, los derechos del jugador y la raíz. Terminar el borrador, luego actualizar las carpetas. |
| Inscripción rechazada | Compruebe los números vacíos, días, exclusiones y cadenas. En caso de conflicto, escriba el borrador antes de recargar. |
| No hay captura | Despierta al jugador, ejecuta un programa, espera hasta que termine la transición. El perfil sin pantalla puede proporcionar vídeo solo. |
| Una llave no reacciona | Compruebe el receptor, su código Linux y la opción de TV asociada. Pruebe el mismo comando de Zapper. |
| Mantenimiento no disponible | Compruebe el agente, sus derechos y su política local, entonces **Reintentar**. Las otras pestañas no dependen de él. |
| Un escenario ha desaparecido | Verifique qué página guarda y si se ha salvado otra sesión. Ver **Sistema → Copias de seguridad** antes de reemplazar los datos. |

**Antes de la migración**, guardar configuración, posiciones, asignaciones de IR, perfiles y medios por separado. El procedimiento completo es en [Migración](MIGRATION.es.md).
