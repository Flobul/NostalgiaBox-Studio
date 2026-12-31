# Google Home y Jeedom

[Français](INTEGRATIONS.md) · [English](INTEGRATIONS.en.md) · [Deutsch](INTEGRATIONS.de.md) · [Italiano](INTEGRATIONS.it.md) · **Español** · [Português](INTEGRATIONS.pt.md) · [Nederlands](INTEGRATIONS.nl.md)

> Traducción automática. Consulta el original francés antes de ejecutar órdenes de administración. Las capturas muestran la interfaz en francés.

[Guía](GUIDE.es.md) · [Instalación](INSTALLATION.es.md) · [Mantenimiento](MAINTENANCE.es.md)

Ambas integraciones son independientes. El panel web, carpetas locales y control remoto trabajan sin ellas. Un orden de voz o Jeedom controla el **reproductor**, no el sector de suministro de energía de la pantalla.

## Google Home vía Sinric Pro

**Lo que está saliendo de la red.** L-opción, inicialmente deshabilitada, abre una conexión al servicio Sinric Pro. No aborda ningún micrófono o reconocimiento de voz local. No hay puerto de caja abierto en Internet. El SDK elegido es `sinricpro` 6.0.0 ( mínimo Python 3.10). [6]

1. En Sinric Pro, crear un dispositivo **TV** y darle un nombre separado, por ejemplo "Retro TV". Quitar su ID y las dos teclas de aplicación. No publicar estos valores.
2. En la máquina que funciona Studio, comprueba el intérprete y luego instala la extensión de voz bajo la cuenta del reproductor, desde la copia de confianza. Hazlo durante una parada programada, no en medio de una reproducción.

```sh
cd /opt/nostalgiabox
sudo -u nostalgiabox -H .venv/bin/python -c 'import sys; assert sys.version_info >= (3,10)'
sudo -u nostalgiabox -H .venv/bin/python -m pip install -e '.[studio,voice]'
sudo -u nostalgiabox -H .venv/bin/python -c 'from sinricpro import SinricProTV'
```

3. En el reproductor, crear o editar `/etc/nostalgiabox/voice.env` con un editor local, propietario `root:root`, derechos `0600`. Reemplazar los tres valores en el archivo, no en la línea de comandos. No copiar ninguna clave en el navegador, registros o Git.

```ini
SINRICPRO_APP_KEY=REMPLACER_PAR_LA_CLE_APPLICATION
SINRICPRO_APP_SECRET=REMPLACER_PAR_LE_SECRET_APPLICATION
SINRICPRO_DEVICE_ID=REMPLACER_PAR_IDENTIFIANT_TV
```

4. Lanzamiento `sudo systemctl restart nostalgiabox.service` para leer el ambiente de nuevo. En **Sistema → Integraciones**, ver **Google Home vía Sinric Pro** → **Aplicar opciones de TV** → confirmar la conexión externa. **Volver a cargar las opciones de TV** debe entonces indicar "conectado".
5. En Google Home, agregue un dispositivo compatible Google Home de terceros, busque **Sinric Pro**, coincida con la misma cuenta, luego coloque el televisor en la habitación correcta. Los títulos de la aplicación varían según su versión.[4][11]
6. Empieza con una orden que puedas comprobar: «Pon el volumen de Retro TV al 20 %». Verifica el resultado en **Cambiar de canal**. Prueba después la entrada y la salida del modo de espera. Las frases y órdenes de canal compatibles dependen del servicio y del idioma.

El puente incluye paso/luz, nivel absoluto y variación de volumen, sordera, canal **por número** y movimiento relativo entre canales. Un pedido de volumen o canal no despierta el televisor. Las acciones recibidas se filtran y procesan en el bucle de reproductor; no se expone el comando de mantenimiento. Un éxito local del SDK no da fe a la asociación de su cuenta.

| Indicación | Verificación |
| --- | --- |
| Keys to be provided | Nombres exactos, correcto ID de dispositivo, derechos de archivo; reiniciar la unidad después de la modificación. |
| Módulo para instalar | Comprobar Python e importar en `/opt/nostalgiabox/.venv`, no en Python de terminal. |
| Conexión en progreso o imposible | Echa un vistazo a la conexión, tiempo, certificados y estado de servicio. Causa correcta, opción deshabilitación y reactivación. |
| Conectado pero sin acción | Compruebe la casa, habitación, cuenta asociada y número de canal. Primero prueba desde la aplicación. |

**Desactivar**: Desmarque la opción y aplique. Para un retiro permanente, desvincular el servicio en Google, retire las teclas dedicadas de Sinric Pro y elimine los valores del archivo local antes de reiniciar. La cuenta del jugador tiene acceso a las teclas de voz en la memoria: no permitir sólo un tenedor verificado para ejecutar este código.

## Jeedom: control remoto local

El [Cliente PHP](../integrations/jeedom/NostalgiaBox.php) utiliza PHP 7.4 o superior con cURL y JSON. Envia HTTPS consultas locales: `GET /api/state` lee el estado, `POST /api/command` actúa en la reproducción. No es necesario Google Home ni abrir un puerto de Internet.

### En el mini-PC que lee los vídeos

1. `NBX_ALLOW` es la lista de **fuentes** direcciones autorizadas por servicio `nbxweb`. Esto no es una llave ni un campo que se creará en Jeedom. Si la dirección Jeedom ya está cubierta, no cambie nada. De lo contrario, mantenga las entradas existentes y sólo agregue su IPv4 seguido por `/32` (por ejemplo, `,192.0.2.21/32` ) en la configuración activa del servicio. Dependiendo de la instalación: `/etc/nostalgiabox/studio.env` o un suplemento `nbxweb.service` como `90-lan-access.conf`. Después de una modificación de la unidad, vuelva a cargar systemd; reiniciar `nbxweb` sólo si es necesario.
2. **Llave piloto** pertenece al reproductor. Esto no es clave API Jeedom, ni clave de administración Studio, ni código de asociación. Para identificar los caminos realmente utilizados, sin mostrar los secretos:

```sh
systemctl cat nbxweb.service | grep -E '^LoadCredential=(automation|cert):/'
```

La línea `LoadCredential=automation:` indica que el archivo se copiará. Ejemplo: `/etc/nbxweb/jeedom.token` en una instalación existente, `/etc/nostalgiabox/automation` en una instalación estándar. No creas un segundo. La línea `cert:` indica el certificado **público**.

### En el servidor Jeedom

1. En **Studio → Sistema → Integraciones → API local**, elija **Descargar el kit de Jeedom** con acceso al administrador. El ZIP contiene `NostalgiaBox.php` y `NostalgiaBox.crt`, sin secretos. Fuera de la interfaz, el cliente también está en `integrations/jeedom/` **archivo interior Studio**. Nunca copie la llave privada HTTPS.
2. Crear `/etc/jeedom/nostalgiabox/` en el servidor Jeedom, fuera de la raíz web. Descomprimir ambos archivos. Compare la impresión pública en ambas máquinas con `openssl x509 -in FICHIER -noout -fingerprint -sha256` adaptando `FICHIER`.
3. Transfiera el archivo de controlador por separado por SSH, bajo el nombre `/etc/jeedom/nostalgiabox/automation`, sin extensión. Reserve su lectura al administrador y a la cuenta PHP Jeedom (por ejemplo, propietario de raíz, grupo PHP dedicado, carpeta `0750`, clave `0640` ). No pegar su contenido en un script, URL o revista.
4. Primero intenta leer solo en un bloque de código de escenario **sin la etiqueta PHP**. Reemplazar la dirección con el IPv4 del mini-PC cubierto por su certificado. El código de abajo no cambia la cadena o volumen.

```php
$dir = '/etc/jeedom/nostalgiabox';
require_once $dir . '/NostalgiaBox.php';
$tv = new NostalgiaBox(trim(file_get_contents($dir . '/automation')), '192.0.2.10', 8443);
$etat = $tv->state();
$scenario->setLog('État du lecteur : ' . $etat['status']);
```

- `state()` proporciona en particular `status`, `standby`, `channel`, `channels`, `volume`, `muted`, `schedule` y `revision`. Los posibles estados son `playing`, `switching`, `waiting`, `standby`.
- `command('channel', 2)` selecciona una cadena existente de 0 a 999. `command('volume', 25)` establece el nivel del jugador de 0 a 100 y elimina el modo mudo.
- `up`, `down`, `last`, `info`, `mute` y `standby` no tienen ningún valor. **`mute` y `standby` son rockeros**: Lea el estado antes de enviarlos. En espera, sólo se acepta el comando `standby`.
- En caso de error TLS, compruebe la dirección, fecha y copia del certificado. No desactive su verificación. Después de un retraso excedido, vuelva a leer el estado antes de cualquier nuevo pedido. No registre la clave o el contenido de estado completo en los registros.

El cheque `php integrations/jeedom/test.php` prueba la validación local sin ponerse en contacto con la TV. Para la receta real, comience con `state()` desde Jeedom antes del primer cambio de canal. Una renovación de certificado también requiere reemplazar su copia en Jeedom.

## Fuentes

[4] https://help.sinric.pro/de/pages/google-home
[6] https://pypi.org/project/sinricpro/6.0.0
[11] https://support.google.com/googlehome/answer/9159862?hl=fr
