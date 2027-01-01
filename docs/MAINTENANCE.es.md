# Mantenimiento opcional de NostalgiaBox

[Français](MAINTENANCE.md) · [English](MAINTENANCE.en.md) · [Deutsch](MAINTENANCE.de.md) · [Italiano](MAINTENANCE.it.md) · **Español** · [Português](MAINTENANCE.pt.md) · [Nederlands](MAINTENANCE.nl.md) · [Guía ilustrada](GUIDE.es.md)

> Traducción automática. Consulta el original francés antes de ejecutar órdenes de administración. Las capturas muestran la interfaz en francés.

El reproductor y el mando funcionan sin este componente. Si no hay socket, ambas pestañas de administración indican que el mantenimiento no está disponible y permiten reintentarlo. No hay órdenes alternativas mediante `sudo`.

## Administración en Studio 1.5.0

- **Información**: un guion indica que no hay datos. La CPU y la velocidad requieren dos mediciones. Los registros filtrados muestran hora, prioridad y categorías conocidas, no mensajes completos. SMART depende del disco, los permisos y `smartctl`. La falta de datos no garantiza que el disco esté sano. El paquete Debian `smartmontools` proporciona esta herramienta. La consulta manual no requiere supervisión continua.
- **Servicios**: los reinicios están desactivados de forma predeterminada. Un administrador local puede definir `NBX_SERVICE_RESTART=1` en el entorno de `nbx-maint`. Confirma en Studio con el reproductor en espera. Recarga y comprueba el estado: aceptar la solicitud no garantiza el éxito. Se excluye la recuperación de red.
- **Almacenamiento**: el montaje automático de un USB autorizado espera a que el reproductor esté libre. Tras desmontarlo manualmente, desconéctalo y vuelve a conectarlo. No hay desmontaje forzado. El explorador solo muestra el índice. Despliega carpetas en el árbol o elige un nivel de la ruta. Atrás y Siguiente conservan la página consultada.
- **Canales**: sin selección explícita de archivos, se puede usar una carpeta de reserva distinta al reconstruir la programación si todas las habituales están desconectadas. No hay cambio instantáneo durante la reproducción.
- **Copias**: exportación manual o cada uno o siete días. La programación está desactivada inicialmente. Tras verificar la escritura, la pasarela conserva de 1 a 30 exportaciones (7 por defecto) en su directorio privado `snapshots/`. Descarga una copia externa. No incluye medios ni imagen del sistema. Revisa la vista previa antes de restaurar.

Consulta las [herramientas de red](NETTOOLS.md) y las [versiones del reproductor](RELEASES.md). Un archivo TAR no basta. Instala `care.py` y `release.py` con los demás módulos del agente.

## Instalación local (tarjeta ARM, PC o VM Linux )

Prerrequisitos: systemd, Python sistema ≥ 3.9 con biblioteca estándar, cuentas separadas y no privatizadas `nostalgiabox` (jugador) y `nbxweb` (grupo `nbxweb` ). Reserve la última cuenta en el puente HTTPS. Ninguno de ellos tendrá derechos administrativos, acceso al motor de contenedores o escribir en unidades, ejecutables del sistema o archivos de políticas.

Dependiendo de los perfiles: Git y CA certificados para HTTPS, `apt-get` para Debian y derivados, `mount` / `umount` de util-linux, `cifs-utils` para SMB, `nfs-common` para NFS, udev y controlador de kernel para el sistema de archivos USB. Los ejecutables esperados están en `/usr/bin`. En un VM, transmite el dispositivo USB, no sólo un disco virtual.

**Fuentes de confianza separadas.** El operador examina el componente y lo despliega desde un archivo o un área de preparación protegida de raíz. Nunca comience estos comandos del clon que puede ser modificado por `nostalgiabox`, ni señale el servicio o un enlace simbólico a él. El servidor HTTPS, el panel montado y sus unidades también deben ser instalados por separado. Las Git actualizaciones del reproductor no duplican nada especial.

Ejemplo para **primera instalación**, root, de la raíz de esta copia verificada:

```sh
install -d -o root -g root -m 0755 /usr/local/lib/nbx-maint /usr/local/lib/nbx-maint/maintenance
install -o root -g root -m 0644 maintenance/*.py /usr/local/lib/nbx-maint/maintenance/
install -o root -g root -m 0644 maintenance/nbx-maint.service /etc/systemd/system/nbx-maint.service
install -d -o root -g root -m 0700 /etc/nbx-maint /etc/nbx-maint/credentials
install -o root -g root -m 0600 maintenance/policy.example.json /etc/nbx-maint/policy.example.json
install -d -o root -g root -m 0755 /srv/nostalgiabox /srv/nostalgiabox/media
```

Crear **Local** `/etc/nbx-maint/policy.json`, propietario raíz, modo `0600`, adaptando el ejemplo. No active perfiles ficticios. `{}` es una política válida sin ningún derecho. Nunca sobreescriba ninguna política o secretos existentes al actualizar. Todos los directorios de archivos protegidos, raíz de medios y clon deben pertenecer a root, sin enlace de grupo o escritura u otros. La raíz de los medios es un directorio local dedicado, no la configuración o carpeta de datos editable del reproductor.

Después de la configuración, verificación fuera de la red y luego comenzar:

```sh
/usr/bin/python3 -I -S -B -c 'import sys; sys.path.insert(0,"/usr/local/lib/nbx-maint"); from maintenance.policy import load; load()'
systemctl daemon-reload
systemctl enable --now nbx-maint.service
systemctl status nbx-maint.service
stat -c '%a %U:%G %n' /run/nbx-maint/control.sock
```

Resultado esperado para el socket: `660 root:nbxweb`. La unidad prepara `/run/nbx-maint` y `/var/lib/nbx-maint`; permanece en el espacio de montaje del host. No añadir a él `PrivateTmp`, `PrivateMounts` o un aislamiento de los caminos que enmascarar sus montajes al jugador. Se lanza `/usr/bin/python3 -I -S -B /usr/local/lib/nbx-maint/maintenance/__main__.py` desde `/`, sin venv, `site` ni importación del jugador. **No hay conexión** desde `/usr/local/lib/nbx-maint` alrededor de `/opt/nostalgiabox`.

Cualquier cambio de política requiere `systemctl restart nbx-maint.service` **después de la terminación del trabajo**. Cada operación relee la política antes de comenzar; una diferencia bloquea el trabajo y la reconexión de automóviles hasta reiniciar. Un reinicio invalida las previsiones y pierde la historia en memoria. Los soportes ya montados permanecen montados. No eliminar un perfil antes de haber desmontado.

## Política

Ver [`maintenance/policy.example.json`](../maintenance/policy.example.json). Los cuatro campos son opcionales: `git` y `mounts` son por defecto listas vacías, `apt` es `false`, `media_root` es `/srv/nostalgiabox/media`. Se rechazan las claves desconocidas o repetidas y los tipos incorrectos. Límites: 64 Kio, 16 perfiles por lista, `id` únicos en su lista (1 a 40 caracteres ASCII, alfanumérico inicial luego alfanumérico, `_` o `-` ). Los caminos y las fuentes se limitan a 240 caracteres; ningún espacio, opciones, `..` o metacaracter de shell.

### Ejemplo: su tenedor y un disco USB

En el reproductor, levante el sistema de archivos y el UID del volumen de datos con `lsblk -o NAME,TRAN,FSTYPE,UUID,MOUNTPOINTS`. Identificar el volumen correcto sin confiar en el nombre `sda` o `sdb`. Para la unidad, compruebe la carpeta de trabajo con `systemctl show nostalgiabox.service -p WorkingDirectory`. La ruta de depósito, raíz de medios y punto de montaje son **tres ubicaciones diferentes**.

Ejemplo de `/etc/nbx-maint/policy.json` para una instalación Git. Reemplazar la cuenta, rama, ruta, UUID y tipo de volumen. En modo de copia, utilice `"git": []`; sin disco, `"mounts": []`. Si una política ya existe, guardarla y completar las listas en lugar de reemplazar el archivo.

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

1. Compruebe el archivo con el comando Python de la sección anterior. Espere hasta que las tareas estén terminadas y comiencen o reiniciar el agente. **Actualizaciones** debe proponer la ruta y rama elegida. Para proponer dos bifurcaciones o dos ramas, añadir una segunda entrada en `git` con otro `id`.
2. En **Biblioteca → Almacenamiento**, el montaje `archives` y luego activar su reconexión si lo desea. Con este ejemplo, el directorio es `/srv/nostalgiabox/media/archives`. En **Programación**, actualice las carpetas y abra `archives` para elegir un subcarpeta. El nombre mostrado es el del perfil, no el nombre del hardware del disco.
3. Para añadir un NAS, tome la entrada SMB o NFS del archivo de muestra, con otro `id`. Para eliminar un perfil, primero desactivar su posible reconexión, eliminarlo y luego eliminar su entrada y volver a revisar la política. Los vídeos no se eliminan.

### Reproductor · Git

Cada entrada aprueba **un triplet**: `path` absoluto del clon existente, `repo` HTTPS público sin identificadores, puerto explícito, parámetro o redirección, fuente `branch`. Añadir un perfil con otro `id` para cada combinación adicional. Los tres selectores se filtran entre sí. El navegador sólo envía el identificador.

- El clon auto-contenido, completo y dedicado pertenece a `nostalgiabox` y no es inscriptible por el grupo u otros. Prepararlo, así como su venv editable, **en virtud de esta cuenta**, nunca como root. Mantenga la configuración y los datos de trabajo fuera del clon. No utilice el árbol de trabajo enmarcado, submodules, configuración personalizada Git, filtro o mecanismo de autenticación. No Git no es compatible.
- "Ver versión" requiere una rama local y un árbol limpio (incluyendo archivos no rastreados). La referencia remota se lee por separado del clon. Si es necesario, `fetch` escribe objetos y `FETCH_HEAD` pero no los archivos del reproductor. La vista previa presenta los dos identificadores de compromiso, la rama local y el número de commits. Diferir historia o espalda: negativa.
- "Aplicar" comprueba el repositorio, rama y revisiones de nuevo y luego ejecuta `merge --ff-only --no-overwrite-ignore` **en la rama local actual** al commit previsto. La rama fuente puede llevar otro nombre. Ninguna rama cambia, resetea, estash, push, script del tenedor, instalación Python o llamada preferida Git. Git se lanza con el UID/GID real del jugador, sin grupos adicionales, ganchos, impulsos o configuración global. No modificar el clon en paralelo.
- Después del éxito, reinicie localmente `nostalgiabox.service` para cargar el nuevo código. Si las dependencias han cambiado, actualice el venv bajo la cuenta del jugador. Ni `nbxweb.service` ni el mantenimiento se actualizan o reanudan por acción Git.

### Sistema · APT

Activar explícitamente `"apt": true` sólo en una máquina donde las fuentes de paquetes del sistema, claves, ganchos y scripts se administran y aprueban localmente. "Actualizar índices y simular" ejecuta en realidad `apt-get update`, luego simula `upgrade --no-remove`. La interfaz muestra el total y total de cambios de versión simulados. No hay confirmación parcial: Más de 512 paquetes o una lista de más de 98 304 caracteres, use la consola local. Una configuración de dpkg de espera fuera de los paquetes propuestos también bloquea el procedimiento.

El servicio compara una nueva simulación completa con la vista previa antes de `apt-get --assume-yes --no-remove … upgrade`. No nombre de paquete, repositorio, opción o comando proporcionado por el navegador; no `dist-upgrade`, `autoremove` ni reiniciar máquina. Los paquetes de sistema pueden ejecutar sus propios scripts root y reiniciar los servicios. No ejecute otro gestor de paquetes en paralelo: la simulación y la instalación no son una sola transacción. Si el tiempo de instalación (1 h) es cortado, fallado o superado, verifique localmente APT y dpkg antes de cualquier recuperación. No detenga el servicio durante la instalación.

### Apoyo y participación

`media_root` debe ser una subcarpeta de `/srv`, `/mnt` o `/media`, distinto del clon. Cada destino es estrictamente `<media_root>/<id>`: carpeta creada bajo petición, vacía, protegida por la raíz, sin enlaces. Las monturas son **sólo lectura** ( `ro,nosuid,nodev,noexec` ). El servicio consulta `/proc/self/mountinfo`, rechaza los puntos ocupados, superpuestos o no compatibles y comprueba el resultado después de cada acción. No hay modificación de `fstab`, desmontaje forzado o retardado. Reserve estos destinos para el servicio; evite un segundo auto-montaje. Agregue el camino mostrado a la biblioteca de medios del jugador, y reinicie su análisis si es necesario.

- **SMB**: `type: "smb"`, `source: "//nas.example.org/Films"`, `credentials: "salon"`. SMB 3.0. Crear en el cuadro `/etc/nbx-maint/credentials/salon`, root `0600`, con líneas `username=…`, `password=…` y posiblemente `domain=…`, de acuerdo con el formato de `mount.cifs`. Utilice una cuenta NAS limitada a la reproducción. Ni alias, ni ruta del secreto, ni contenido transmitido al panel. No ponga los identificadores en la URL, repositorio o historia del.
- **NFS**: `type: "nfs"`, `source: "nas.example.org:/exports/series"`. NFSv4 en TCP, sin identificación proporcionada por el panel. Restringir la parte de exportación NAS y ajustar los derechos de lectura de la cuenta `nostalgiabox`.
- **USB**: `type: "usb"`, `uuid` sistema de archivos como se muestra en `/dev/disk/by-uuid`, `fs` entre `ext4`, `exfat`, `vfat`, `ntfs3` (si es compatible con el núcleo). Usando un medio de datos confiable: un UUID no es prueba de identidad física. El servicio comprueba el dispositivo de bloqueo, su USB ascendencia en sisfs y monturas existentes. Para ext4, mantenga los derechos necesarios Unix, el propio volumen requerido ( `noload` ).
- La ausencia de campo USB `reconnect` prohíbe el ajuste automático. Su presencia ( `false` o `true` ) permite al administrador cambiar el ajuste y da su valor inicial. La persistente `id:uuid` par preferencia en `/var/lib/nbx-maint/reconnect.json` es una prioridad. La verificación tiene lugar al inicio y cada 15 segundos o así, incluso sin una interfaz abierta, excepto para la operación simultánea. El servicio normalmente intenta desmantelar una antigua asamblea USB **anteriormente identificada** si ha perdido su apoyo, y luego aumentar el volumen aprobado cuando regresa. Si la asamblea está ocupada, deja de leer. Si la identidad es incierta después de la desconexión o reiniciar, compruebe localmente. Desactivar la reconexión antes de desmantelamiento manual. Un desmontaje no formatea ni apaga el soporte.

El punto de montaje vacío creado por el agente sigue siendo legible por el jugador después de desmantelamiento ( `0755`, root). Los derechos de una carpeta ya presente no se cambian. Verifique por separado que **Volumen montado** permite la reproducción y el rastreo de carpetas en `nostalgiabox`. Evite directorios del sistema y enlaces a fuera del volumen.

### Auxiliar de Fuentes (opcional, discapacitados sin autorización local)

No active el mago para la pantalla del catálogo solamente. Un montura existente detectado por el jugador no perfilado. El asistente reemplaza los perfiles clásicos, no se superpone con ellos. Cualquier modificación de estas autorizaciones se realiza localmente con los derechos del sistema, fuera del panel.

1. Ahorre la política y las preferencias. Verifique que el servicio utiliza una cuenta de jugador separada de la del panel, que `/run/nbx-maint` es visible desde el jugador y que el agente puede adjuntar el socket `/run/nbx-control/remote.sock`. Prepare `/srv/nostalgiabox/sources` (root, 0755, unlinked), fuera de la raíz principal y cualquier clon. No cree nada en el compartir principal.
2. En `/etc/nbx-maint/policy.json`, mantener `media_root` igual a la raíz principal, `mounts: []` y añadir `sources`, lista de sólo los soportes aprobados (16 máximo). Mismo formato SMB, NFS o USB como arriba, sin `reconnect`. Para observar una entrada del sistema, sólo un elemento puede tomar la forma `{"id":"principal","type":"smb","source":"//nas.example.org/Films","fstab":true}`; su fuente debe corresponder exactamente a la entrada existente. No duplicar el montaje. Una montura anfitriona de escritura permanece protegida contra las acciones de montaje y desmontaje; la adopción requiere confirmación y no reescribir `fstab`.
3. Si el directorio principal de medios es un punto de montaje, configura `NBX_STORAGE=1` y `NBX_REQUIRE_MOUNT=1` en el servicio del reproductor. Comprueba que el directorio sea de solo lectura y los montajes secundarios sean visibles y de solo lectura. Recarga las unidades tras los cambios. Reinicia el agente y el reproductor solo cuando no haya reproducción ni tareas en curso, conservando el estado de espera. Antes de añadir una fuente, comprueba las variables del proceso, los montajes visibles para el reproductor y el acceso al catálogo.
4. En **Almacenamiento**, en espera y sin análisis, prueba la reproducción antes de añadir una fuente. El montaje de una unidad USB autorizada en modo de solo lectura comprueba el acceso y guarda la fuente en modo manual. El recurso principal de `fstab` autorizado en `sources` se puede montar o desmontar sin adoptarlo. Tanto `fstab` como el montaje activo requieren `ro,nosuid,nodev,noexec`. El montaje bajo demanda también controla la unidad `.automount`. La detección por sí sola no concede permisos. Las preferencias están en `/var/lib/nbx-maint/sources.json`; el jugador recibe sólo los identificadores aprobados a través de `/run/nbx-maint/sources.json`. Un soporte adicional se monta bajo `/srv/nostalgiabox/sources/<id>`. Demostrar limpiamente y eliminar la preferencia antes de eliminar la autorización. Nunca forzar un desmontaje rechazado.

## Contrato de integración

`web/maintenance.js` está concatenado antes del script principal en el HTML protegido por CSP. Después de la autenticación de administrador, llame una vez `const cleanup = window.initMaintenance({api, notice})` con `#updatesContent` y `#storageContent` presentes. Al desconectar, llame a `cleanup()`: stop tracking, borrar ambos paneles, ignorancia de las respuestas tardías. Una acción ya iniciado continúa. `api('maintenance', corps)` devuelve el objeto JSON o levanta un error con `message`; `notice(texte, erreur)` recibe el resultado de la obra seguida.

Bridge HTTPS se reserva `POST /api/maintenance` a los administradores y utiliza una conexión Unix por solicitud en `/run/nbx-maint/control.sock`. Control local del par en `SO_PEERCRED` (UID `nbxweb` o root). Una única línea UTF-8 completada por LF, incluyendo una solicitud de un máximo de 4.096 bytes LF: `["maintenance",{...}]`. Respuesta: `[code,{...}]` seguido de LF. El puente restaura el código y el objeto, no el sobre. Si el servicio no está disponible, responder `503` con una clave `error`. No hay pasaje a través de la toma del jugador.

| Exact body (no se acepta otro campo) | Efecto |
| --- | --- |
| `{"action":"status"}` | `200`: `{git, apt, mounts, busy, job}`. |
| `{"action":"git_preview","id":"studio"}` | Revisa el triplete aprobado. |
| `{"action":"apt_preview"}` | Actualizar índices y simular. |
| `{"action":"apply","token":"…","confirm":true}` | Confirme exactamente la última vista previa válida. |
| `{"action":"mount","id":"films","confirm":true}` | Haz un perfil. |
| `{"action":"unmount","id":"films","confirm":true}` | Demuestra un perfil. |
| `{"action":"reconnect","id":"archives","enabled":true,"confirm":true}` | Activar o desactivar USB reconexión; `enabled` es un booleano. |

- Aparte de `status`, aceptación asincrónica `202` con `{job}`. **No confunda la aceptación con el éxito.** Pregunta `status` hasta `busy:false` y comprobar `job.id`. Sólo un trabajo a la vez, incluyendo la reconexión. Este último puede hacer `busy` verdadero sin reemplazar el último manual `job`. Sólo una historia en memoria, compartido entre los administradores.
- `job` es inicialmente `null`, de lo contrario `{id, action, profile, state}`. `profile`: ID o `null` para APT. `action`: medidas solicitadas, excepto `apply` resueltas en `git_apply` o `apt_apply`. `state`: `running`, `failed` con `error` texto o `done` con `result`. Resúmenes Git: `{local_branch,current,target,count}`; APT: `{count,packages}`. Otros éxitos: `{message}` y `current` para Git. Si `count > 0`, `job.token` y `job.expires_in` (segundos) están presentes por un máximo de 600 s. Uso único, invalidación del siguiente trabajo manual aceptado. La ficha no reemplaza la autenticación.
- `git` contiene perfiles `{id,path,repo,branch}`, `apt` un booleano. `mounts`: `{id,type,target,mounted,conflict,issue}` más `source` para NAS o `{uuid,fs,available,stale,reconnect}` para USB. `issue` es `null` o un mensaje; `reconnect:null` significa no autorizado.
- Rechazo inmediato: `400` formulario, `403` opción/profile prohibido, `409` trabajo concurrente o previsualización inválida, `503` indisponibilidad, siempre `{error: "…"}`. Después de un descanso, lea el estado de nuevo; **no vuelva a reproducir una mutación automáticamente**.

## Verificación y retirada

De las fuentes, sin privilegios:

```sh
python3 -B -m unittest discover -s tests -p 'test_maintenance*.py'
node --check web/maintenance.js
```

Las pruebas utilizan directorios temporales, un par de sockets y comandos simulados para operaciones preferidas. Git local es opcional e ignorado en raíz; Nodo es opcional para la prueba de interacción JS. No hay acceso NAS, APT o edición real. En una caja de recetas, comprobar por separado los derechos, visibilidad de volumen por el jugador, retiro/retorno USB, tanto previsualizaciones como exclusión durante un trabajo. Diagnósticos: `journalctl -u nbx-maint.service`, APT /dpkg troncos y estado de montaje host.

Para eliminar el componente: esperar el final de las operaciones, desactivar la reconexión, eliminar los perfiles entonces `systemctl disable --now nbx-maint.service`. Mantener o eliminar por separado la unidad, código instalado, política, preferencias y secretos bajo control del operador. Nunca remueva la raíz de los medios de comunicación.
