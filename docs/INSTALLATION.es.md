# Instalación de NostalgiaBox Studio

[Français](INSTALLATION.md) · [English](INSTALLATION.en.md) · [Deutsch](INSTALLATION.de.md) · [Italiano](INSTALLATION.it.md) · **Español** · [Português](INSTALLATION.pt.md) · [Nederlands](INSTALLATION.nl.md)

> Traducción automática. Consulta el original francés antes de ejecutar órdenes de administración. Las capturas muestran la interfaz en francés.
>
> **Usa el instalador solo en un equipo nuevo. No lo ejecutes nunca para actualizar una instalación existente.**

[Guía ilustrada](GUIDE.es.md) · [Migración y respaldo](MIGRATION.es.md) · [Mantenimiento](MAINTENANCE.es.md) · [Integraciones](INTEGRATIONS.es.md)

**Meta: Linux con systemd, en equipo físico o virtual.** Esta edición no impone ninguna marca de procesador, tarjeta gráfica, control remoto o disco. El instalador está reservado para una máquina en blanco. Crea usuarios, genera secretos, instala el reproductor y el panel, y luego activa sus servicios. No la ponga en una caja existente para "actualizar".

## ¿Qué perfil elegir?

| Meta | Primera prueba | Qué comprobar |
| --- | --- | --- |
| Raspberry Pi con Linux y pantalla HDMI, sin entorno de escritorio | `drm` | Controlador KMS, salida HDMI y sonido. El perfil reserva la consola tty1. Conserva otra vía de acceso al equipo. |
| Mini-PC, PC o placa ARM dedicada con pantalla | `drm` sin entorno de escritorio o `auto` si mpv ya dispone de una salida de vídeo accesible | La cuenta del servicio necesita acceso al dispositivo gráfico y a la salida de audio. No se exige una marca concreta. |
| Máquina virtual Linux sin pantalla o servidor de pruebas | `headless` | Reproducción y panel web sin imagen ni sonido en el anfitrión. Comprueba las capturas. Para usar infrarrojos, asigna el receptor USB a la máquina virtual. |
| Máquina virtual con pantalla o equipo en el que falla la decodificación por hardware | `software` | Desactiva la decodificación por hardware, no la imagen. Se necesita una salida de vídeo operativa y suficiente capacidad de CPU. |

`auto` no impone un motor de vídeo ni permite al servicio acceder al escritorio de otro usuario. `drm` utiliza `vo=gpu` con el contexto DRM de mpv. Comprueba la compatibilidad de la tarjeta y del controlador.[14] No elijas este perfil si una sesión gráfica ya controla el dispositivo. `headless` utiliza salidas de vídeo y audio nulas y no transmite contenido al navegador. Los efectos CRT y la visualización en una pantalla física requieren una salida compatible. En un equipo nuevo, prueba primero un solo archivo sin filtros.

## Prerrequisito

- Linux con systemd como gestor de sistema, Python sistema 3.9 o posterior (3.10 voz mínima), `venv`, OpenSSL con `-addext`, FFmpeg, libmpv y utilidades de creación de cuenta. Las unidades utilizan `LoadCredential=` para devolver secretos a HTTPS; proporcionar un systemd que lo soporta (247 o posterior).[13]
- Ejemplo a continuación para **Debian 13** con `libmpv2`.[9] Adaptar el nombre de la biblioteca, herramientas de compilación, encabezados y paquetes al repositorio de distribución. Las actualizaciones de paquetes de panel solo gestionan sistemas **APT**.
- Conexión necesaria para recuperar dependencias durante la instalación, a menos que ya exista un espejo o caché adecuado. Reproducción local y control remoto luego independiente de la nube.

```sh
python3 --version
systemctl --version
sudo apt-get update
sudo apt-get install python3 python3-venv python3-dev build-essential linux-libc-dev \
  libmpv2 mpv ffmpeg fonts-dejavu-core ca-certificates openssl git util-linux curl
```

Para almacenamiento, también instalar `cifs-utils` para SMB y/o `nfs-common` para NFS si es necesario. Para HDMI -CEC, proporcionar un adaptador compatible y `cec-client`. La instalación básica favorece el control remoto web y un posible receptor FLIRC, sin el CEC obligatorio.

## Preparación de fuentes

Utilice la copia completa **Studio**, no un clon virgen de corriente superior. Consulta la presencia de `deploy/config.yaml`, `nbxweb.py`, `web/`, `maintenance/` y `scripts/install-studio.sh`. Si usted deja el archivo fuente, descomprimirlo en el objetivo y luego colocarse a sí mismo en su raíz. Contiene archivos de trabajo y no historia Git. Para una instalación privilegiada, utilice una copia revisada que ni el reproductor ni otros usuarios pueden editar. El instalador no ejecuta script descargado por el navegador.

**Repetición sin privilegios, opcional**:

```sh
essai=$(mktemp -d)
bash scripts/install-studio.sh --stage "$essai/racine"
```

El destino debe faltar. Este modo prepara archivos, no venv, cuentas, secretos o servicios. No pase esta carpeta como un objetivo para una instalación real. Las rutas de producción son las de la siguiente sección.

## Solo para la instalación inicial

### A. De copia o archivo, sin Git

En un **nuevo objetivo**, desde la raíz de Studio, elija el comando **sólo uno**. modo de copia se puede utilizar inmediatamente, incluso si los cambios en este tenedor todavía no se han comprometido. No crea `.git`. El botón de actualización Git por lo tanto no será capaz de actualizar esta copia; use B si la necesita.

```sh
# TV dédiée sans bureau :
sudo bash scripts/install-studio.sh --install drm
```

```sh
# OU VM de test sans écran ni son :
sudo bash scripts/install-studio.sh --install headless
```

`auto` y `software` también son aceptados. En caso de fallo, levante el paso y los caminos existentes. El instalador L no borra nada para empezar de nuevo; no lo obligue a una instalación parcial.

### B. Con un clon Git hasta la fecha del panel

Este método requiere que **Studio archivos ya están versionados** en un repositorio de confianza, en la rama local `studio`. Un paquete creado en el commit original por sí solo no contiene cambios en el directorio de trabajo. No transformar una instalación sin Git en un clon al agregar un `.git` arbitrario.

En la estación de preparación, **Sin sudo**, en el clon limpio:

```sh
bash scripts/install-studio.sh --git-check && \
  git cat-file -e HEAD:scripts/install-studio.sh && \
  git cat-file -e HEAD:nbxweb.py && \
  git bundle create ../studio.bundle refs/heads/studio && \
  git bundle verify ../studio.bundle
```

Transfiera el paquete y una copia del **Mismo revisión** al objetivo. Compare las huellas dactilares de los archivos transferidos y la SHA del control al resultado de `git bundle list-heads /chemin/absolu/studio.bundle`. El paquete es un archivo de código, no un contenedor de secretos. En el objetivo, utilice un camino absoluto fuera del clon, y reemplazar `drm` si es necesario:

```sh
sudo bash scripts/install-studio.sh --install drm /chemin/absolu/studio.bundle
sudo -u nostalgiabox -H git -C /opt/nostalgiabox status --short --branch
```

El repositorio local del jugador no necesita un `origin` o IDs. El camino del clon creado es `/opt/nostalgiabox`. En la política de mantenimiento, permita el depósito HTTPS de su tenedor y su rama. Para cambiar de fuente, declarar las combinaciones aceptadas; sólo se puede aplicar la historia compatible, de antemano rápido. Elija otro clon **No te muevas.** el servicio: si realmente mueve el jugador, también adapte su `WorkingDirectory`, `ExecStart` y venv. Nunca le dé derechos de administración a la cuenta del jugador.

## Primer comienzo

Los caminos predeterminados se muestran en [deploy](../deploy). `nostalgiabox.service` ejecuta la unidad, `nbxweb.service` el servidor HTTPS bajo una cuenta separada. Ambos se comunican por `/run/nbx-control/remote.sock`. Las carpetas de estado y configuración están separadas del código.

```sh
sudo systemctl status nostalgiabox.service nbxweb.service --no-pager
sudo journalctl -u nostalgiabox -u nbxweb -b -n 60 --no-pager
sudo openssl x509 -in /etc/nostalgiabox/cert -noout -dates -fingerprint -sha256
```

1. Coloque un vídeo personal compatible en `/srv/nostalgiabox/media/Videos/` (majuscule, sin acento). El jugador debe ser capaz de cruzar todos los directorios y reproducir el archivo. No cambie los derechos de todos NAS. La carpeta `_breaks` está reservada para interludes.
2. Abra **`https://127.0.0.1:8443/`** en el reproductor. Desde otro ordenador, puede mantener la conexión local con `ssh -N -L 127.0.0.1:8443:127.0.0.1:8443 utilisateur@adresse-de-la-box`, luego utilizar la misma URL en este ordenador. Utilice una cuenta de personal SSH, no cuentas de servicio. Compruebe la identidad del host SSH. El puerto local debe permanecer 8443, de lo contrario el encabezado Host será diferente.
3. El certificado auto-firmado se crea para `127.0.0.1` y válido durante 365 días. Compruebe la impresión en un canal de confianza antes de entrar en la llave. Para un control de línea de comandos en el jugador: `sudo curl --cacert /etc/nostalgiabox/cert https://127.0.0.1:8443/ -o /dev/null -w '%{http_code}\n'` debe mostrar `200`. No deshabilitar el cheque TLS.
4. En una consola privada, ver `/etc/nostalgiabox/admin` con `sudo less /etc/nostalgiabox/admin`. Elija el idioma del panel, luego introduzca la clave en **Clave de acceso** → **Iniciar sesión**. No utilice el archivo `automation` para administrar Studio. No envíe ninguna clave por correo electrónico o en una URL.
5. Abrir **Biblioteca → Analizar → Actualizar carpetas** y esperar hasta el final de la búsqueda. En **Programación → Canales**, el canal de verificación **02 · Vidéos**, luego haga clic en **Guardar borrador**. Probar **Cambiar de canal → Capturar fotograma**. Ver [guía](GUIDE.es.md) para reemplazar la carpeta original, añadir otros canales y activar opciones de TV.

## Abra el panel a un teléfono de red local

Mantenga el bucle local si no necesita LAN. De lo contrario, reserve un IPv4 estable al jugador y uno a los clientes. En `/etc/nostalgiabox/studio.env`, los siguientes valores son **ejemplos que deben sustituirse**:

```ini
NBX_BIND=192.0.2.10
NBX_ALLOW=192.0.2.21/32,192.0.2.22/32
NBX_PORT=8443
```

`NBX_BIND` es la dirección del jugador, `NBX_ALLOW` contiene las direcciones de origen autorizadas, separadas por una coma sin espacios. Mantenga las otras líneas. El puente controla la dirección del par, el nombre del host y el origen: use el IPv4 exacto y el puerto, no `0.0.0.0`, un alias DNS o la redirección del puerto. La antigua URL en el bucle local ya no funcionará después de este interruptor. Mantenga un acceso de administración local o SSH.

Si el Wi-Fi recibe su dirección después de que el servicio comience, Studio espera hasta diez minutos para que la dirección configurada esté disponible, sin escuchar otras interfaces. Un puerto ya utilizado sigue siendo un error inmediato.

**Registros de datos automáticos.** Instala `nbx_metadata.py` y `nbx_public.py` al lado de `nbxweb.py`, así como los archivos web correspondientes y la unidad. Actualizar sólo la página no es suficiente. La elección del administrador se guarda en `metadata.enabled` en el directorio privado del servicio web. Sin activación, no hay búsqueda automática en Internet. Los registros permanecen en la base del reproductor, no en compartir.

**Opcional TMDB clave.** Instala también la nueva unidad `nbxweb.service` al actualizar: `StateDirectory=nbxweb-studio` se reserva `/var/lib/nbxweb-studio` al servicio (0700). La clave introducida en el catálogo se guarda en `tmdb` (0600), fuera de los archivos y códigos de medios. Un identificador systemd `LoadCredential=tmdb:…` ya configurado sigue siendo una prioridad. No adjunta este directorio a diagnósticos.

Instale un certificado y clave correspondiente a la dirección elegida. Para un certificado auto-firmado, en un **raíz de shell en el jugador**, después de guardar el par existente y el archivo del medio ambiente, adapte la IP y luego prepare un par separado:

```sh
cd /etc/nostalgiabox
umask 077
openssl req -x509 -newkey rsa:3072 -nodes -days 365 -subj '/CN=NostalgiaBox' \
  -addext 'subjectAltName=IP:192.0.2.10' -keyout key.new -out cert.new
openssl x509 -in cert.new -noout -dates -fingerprint -sha256 -ext subjectAltName
```

Después de comprobar la IP y el certificado, coloque los nuevos archivos bajo los nombres `key` y `cert` (root, `0600` ) y reiniciar **sólo** `nbxweb.service`. Compruebe la nueva huella en el teléfono. Si Jeedom se utiliza, también reemplazar su copia del certificado público. Restringir el firewall local a los clientes esperados. Nunca redirigir este puerto de Internet. En caso de problema, restaurar el viejo par y `studio.env` juntos, luego reiniciar el puente.

### Red y acceso HTTPS

Use `NBX_BIND=auto` en lugar de una dirección fija para iniciar Studio sin Wi-Fi. Studio sigue las IPv4 privadas de las tarjetas Ethernet y Wi-Fi activas aunque cambien. Mantenga las restricciones de `NBX_ALLOW`. Reserve las direcciones e inclúyalas en el certificado, que no se regenera automáticamente.

Instale `nbx_network.py` junto a `nbxweb.py`. Conserve `NBX_BIND` y `NBX_ALLOW`. Incluya ambas IP en el certificado (ejemplo: `subjectAltName=IP:192.0.2.10,IP:192.0.2.11`) sin perder los nombres anteriores. Studio no cambia el certificado ni la confianza del cliente.

La edición opcional requiere una configuración Debian sencilla con `ifupdown` e `iproute2`. Guarde una copia de `/etc/network/interfaces` y mantenga el acceso local. No se admiten inclusiones no vacías ni perfiles complejos. Use `dhclient` para la métrica DHCP y `resolvconf` con integración ifupdown para DNS.

El servicio privilegiado está desactivado por defecto. Tras instalar los archivos propiedad de root, compruebe las rutas de las unidades antes de activarlo. La interfaz con escucha HTTPS fija está protegida. No detenga el servicio durante la prueba.

```sh
sudo install -o root -g root -m 0644 nbx_net_admin.py /usr/local/lib/nbxweb/
sudo install -o root -g root -m 0644 deploy/nbx-net-admin.service deploy/nbx-net-admin.socket /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nbx-net-admin.socket
```

## Adaptación de la máquina

- **Mando a distancia**: en `/etc/nostalgiabox/config.yaml`, `input.keyboard: true` y `keyboard_name_filter: flirc` dirijan el receptor predeterminado. Encontrar el nombre exacto con `sudo -u nostalgiabox /opt/nostalgiabox/.venv/bin/python -m evdev.evtest` si este módulo está disponible, o ver `/proc/bus/input/devices`. Para otro receptor, especifique una parte específica de su nombre o un `keyboard_devices` explícito en lugar del filtro. No capte el teclado general. Un receptor añadido después de la bota puede requerir un reinicio del jugador. Véase [Jugador → Control remoto](GUIDE.es.md).
- **Otros medios de comunicación**: Ajustar juntos `NBX_MEDIA_ROOT` en `studio.env`, `media_root` y los caminos absolutos `channels[].path` en el YAML, así como `media_root` de mantenimiento. Cada cadena debe designar inicialmente un subcarpeta. Deja `prefer_usb: false` con perfiles USB. Mantenga el mismo árbol relativo para encontrar los episodios. No seleccione `/` o una carpeta personal enmascarada por `ProtectHome`.
- **Control por voz**: ver [Google Home y Jeedom](INTEGRATIONS.es.md). El archivo `voice.env` se da sólo al jugador. No almacene ningún secreto en YAML o en `studio.env`.
- **Almacenamiento/actualizaciones**: Siga el [procedimiento para la instalación del agente](MAINTENANCE.es.md) para activarlos. Está separado del reproductor; no se otorgan derechos de sistema al panel predeterminado. `apt` está desactivado hasta que la política lo permita. Los caminos y ejemplos de NAS del repositorio no son sus perfiles.
- **Cambio de perfil**: Editar `NBX_DISPLAY` en `studio.env`. Al ir a `drm`, instalar `deploy/drm.conf` como `/etc/systemd/system/nostalgiabox.service.d/console.conf`; al salir `drm`, guardar y eliminar este único suplemento. Usar `sudo systemctl daemon-reload` después de cambiar la unidad. Reiniciar `nostalgiabox.service` después de cualquier cambio en la configuración local del jugador. No es necesario reiniciarlo para las ediciones web regulares.

### Opción: Parada confirmada de un FLIRC dedicado

Discapacitados por defecto. Para un receptor USB `20a0:0001` dedicado sólo al reproductor, con `keyboard_name_filter: flirc`, un servicio `nostalgiabox.service` bajo el usuario `nostalgiabox` y su grupo homónimo privado, dejar `power_off_command: []`. La unidad debe pertenecer a este grupo, no al servidor web. Durante una ventana de mantenimiento, guardar los archivos previamente preocupados, comprobar que ninguna otra aplicación debe recibir las claves de este receptor, luego instalar los archivos de la misma versión de las fuentes:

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

Reemplazar `eventN` con el nodo identificado; repetir para cada interfaz receptor. En Debian 12, requieren `NBX_IR_DEDICATED=1`, **`nbx-flirc` presentes y `power-switch` ausentes de `CURRENT_TAGS`** (no historia `TAGS` ). La regla conserva una etiqueta explícita: con udev 252, la eliminación de la última etiqueta sin reemplazarla puede dejar la antigua en el evento. Compruebe que los descriptores `systemd-logind` en `/proc` ya no apuntan a este FLIRC, y que los botones en el caso no han cambiado. Si un control falla, no active la parada y no pruebe la tecla Power. No cambie el comportamiento global de inicio de sesión.

El complemento comienza la toma con la unidad. Sólo el proceso principal, controlado por UID y PID, puede pedirle que pare. Al abrir el receptor la unidad sólo envía `CHECK`. Compruebe el registro y **Reproductor → Mando a distancia**; la confirmación se desactiva sin ninguna salida útil de vídeo o si el control falla. Nunca valide el cierre real remotamente sin medios de volver a habilitar la máquina. Para deshabilitar, eliminar `99-ir-power.conf`, recargar systemd, reiniciar la unidad fuera del programa y luego detener `nbx-power.socket`. Mantenga la regla siempre y cuando el FLIRC se utilice para no renderizar la clave para iniciar sesión.

## Pruebas de aceptación

En un objetivo de prueba, compruebe el inicio sin NAS, el HDMI, el sonido y las teclas, luego el zapping, capturar y resumir de dos cadenas después de reiniciar. Verifique por separado el retorno del almacenamiento y la negativa de otros clientes. En un VM sin salida, valide el JPEG y la API sin concluir que la salida HDMI funciona. No probar las actualizaciones reales en un sistema de producción sin respaldo y ventana de apagado.

Controles de una copia de desarrollo aislada, **sin privilegios**:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,studio]'
.venv/bin/python -m pytest -q
bash -n scripts/install-studio.sh
shellcheck scripts/install-studio.sh
node --check web/controls.js && node --check web/maintenance.js
php integrations/jeedom/test.php
```

Para incluir pruebas SDK, añadir `voice` extra con Python 3.10+. Para reproducir pantallas, instalar Playwright en el venv luego Chromium, o proporcionar `CHROME` con la ruta Chrome instalada y saltar instalación Chromium. Utilice un directorio temporal privado y **corto** para conectores Unix. Estos comandos utilizan contenido generado localmente, no sus vídeos:

```sh
.venv/bin/python -m pip install playwright
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}"
.venv/bin/python -m playwright install chromium
sortie=$(mktemp -d)
HOME="$sortie" TMPDIR="$sortie" NBX_SHOTS="$sortie/images" \
  .venv/bin/python tests/studio_browser.py
```

La receta del navegador hace ejercicios API HTTPS, mpv sin pantalla y descarga JPEG. Se simula la señal IR; las capturas del menú de TV provienen de la renderización del reproductor. No se hace instalación, `apt-get upgrade`, flash remoto, llamada de cuenta de Google o despliegue de hardware.

## Fuentes

[9] https://packages.debian.org/trixie/libmpv2
[13] https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
[14] https://mpv.io/manual/stable