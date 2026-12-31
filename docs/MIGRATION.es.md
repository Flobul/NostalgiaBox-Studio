# Migrar sin perder canales ni ajustes del mando

[Français](MIGRATION.md) · [English](MIGRATION.en.md) · [Deutsch](MIGRATION.de.md) · [Italiano](MIGRATION.it.md) · **Español** · [Português](MIGRATION.pt.md) · [Nederlands](MIGRATION.nl.md)

> Traducción automática. Consulta el original francés antes de ejecutar órdenes de administración. Las capturas muestran la interfaz en francés.

[Instalación](INSTALLATION.es.md) · [Guía ilustrada](GUIDE.es.md) · [Mantenimiento](MAINTENANCE.es.md)

**No lanzar la nueva instalación en una unidad existente.** Se niegan los caminos y cuentas ya presentes. Modo `--stage` no implementa nada. En caso de duda, la preparación de otra tarjeta SD, un disco de prueba o un VM y mantener el sistema antiguo listo para reiniciar es el método más fácil.

## Transferencia entre dos lectores Studio

1. En la unidad original **Administración**, guardar sus cambios. En **Sistema → Copias de seguridad → Ajustes transferibles**, haga clic en **Exportar ajustes**. Mantenga el archivo JSON privado: contiene los nombres de sus cadenas y carpetas.
2. En el nuevo reproductor, haga las mismas carpetas, episodios y jingles disponibles bajo la nueva raíz, y luego termine el análisis. Configura el receptor dedicado si transfiere las teclas personalizadas. La salida de audio sigue siendo el destino.
3. Pon al jugador en espera. Elija **Importar y previsualizar** (maximum 3.5 Mio). Canales de control, selecciones, calendarios, logotipos, reglas de emisión, configuración de audio/video, opciones de TV y claves Studio. Confirme dentro de dos minutos. La vista previa por sí sola no cambia nada.
4. Revisa el resultado. Para cancelar la última transferencia, vuelva a dormir y utilice **Ver los ajustes anteriores a la última importación** y confirme. Este retorno es distinto de la restauración de la última edición local.

Este archivo no clona la máquina. Videos, jingles, registros de catálogos, posiciones e historia, configuración del sistema y YAML, programación interna de FLIRC, claves y accesos asociados permanecen separados. Los servicios externos utilizan la configuración local. Para preservar también los datos privados, planifique la copia de seguridad separada descrita a continuación.

## 1. Inventario anterior a la escala

- Anota el modo de reproducción, el canal, el episodio, el volumen, el estado de espera, el perfil de vídeo y el dispositivo de audio. Apunta las rutas reales de los archivos multimedia, los puntos de montaje, las versiones y la rama de Git, si procede. Distingue los archivos locales de los recursos compartidos y los montajes automáticos de los manuales.
- De Linux, consultar `systemctl status nostalgiabox nbxweb nbx-maint`, `systemctl cat nostalgiabox`, `findmnt` y `lsblk -f` localmente. Un servicio ausente es normal en algunas versiones. No publicar salidas o archivos de entorno.
- Comprueba que no hay actualizaciones o escritos de soporte en curso. Una parada interrumpe la reproducción. Decide en una ventana de cierre y cómo revisar el televisor si la nueva instalación falla.

## 2. Protección privada

Para una copia de seguridad consistente, deje que el trabajo sea completado, prevenga comandos remotos durante la intervención y cierre el disco correctamente durante la copia de su estado. Un cierre limpio registra la reanudación. No desconecte un volumen activo. Respete los nombres y ubicaciones de su instalación, no sólo los del ejemplo.

| Elemento | Que se mantenga |
| --- | --- |
| Ex jugador | `config.yaml`, posible `state_file`, `key_overrides`, fuentes, visuales, clips personalizados, scripts y unidades locales, referencia Git y trabajos no comprometidos. |
| Configuración Studio | `/etc/nostalgiabox/config.yaml`, `studio.env`, posiblemente `voice.env`, certificados y dos claves de acceso. Los secretos no entran en Git o en un archivo público. |
| Datos Studio | `/var/lib/nostalgiabox/settings.json`, `settings.previous.json`, `resume.json`, posiblemente `playback.json`, `remote.json`, `features.json` y el archivo `backups`. El marcador temporal `standby.once` no es una configuración permanente. |
| Difusión y vigilancia | En `/var/lib/nostalgiabox/`, mantener los archivos presentes: `station.json` (opciones), `airing.json` (marcas), `durations.json` (cache), `viewing.json` (historia privada y tiempo consumido) y la carpeta `logos/`. Copiarlos por separado de la configuración de cadena. No publicar estos datos personales. |
| Mantenimiento | `/etc/nbx-maint/` incluye políticas e identificadores, `/var/lib/nbx-maint/reconnect.json`, add-ons a systemd y reglas de montaje que le pertenecen. |
| Multimedia | Copia de seguridad separada de los vídeos originales, `tile.jpg`, `tile.png` y `_breaks`. No pasar por recursivamente los NAS o volúmenes montados inadvertidamente. |

Ejemplo **en una instalación Studio**: Desde una cáscara de raíz, para un nuevo archivo en una ubicación de copia de seguridad ya privada y protegida. Adapta la lista a las rutas actuales. Los siguientes comandos no guardan vídeos ni mantenimiento.

```sh
umask 077
archive=/root/nostalgiabox-avant-migration.tar.gz
test ! -e "$archive" && tar --one-file-system -C / -czf "$archive" etc/nostalgiabox var/lib/nostalgiabox
tar -tzf "$archive" >/dev/null
sha256sum "$archive"
```

Mantenga una copia encriptada fuera del reproductor y compruebe que los archivos pueden ser releídos en una carpeta privada. Nunca restaurar un archivo más de `/` sin examen. Las instantáneas automáticas del YAML (hasta cinco copias modificadas, controles sobre cada minuto) no reemplazan esta copia de seguridad.

## 3. Difundir sobre el nuevo objetivo

1. Instala Studio en el blanco. Deja la voz y el mantenimiento fuera del servicio. Primera prueba con un vídeo local no sensible, el panel de bucle local y nuevas teclas.
2. Reproduce las **caminos relativos** carpetas bajo la raíz de los medios. En caso de cambio de raíz, sintonía `NBX_MEDIA_ROOT`, `media_root`, el `path` de la YAML y la política de mantenimiento. No utilice un enlace simbólico para salir de la raíz. Una carpeta o archivo renoming cambia el ID del episodio.
3. Sólo tome la configuración útil de YAML: números, nombres, caminos, orden, filtros, periféricos, llaves. Mantenga un canal explícito para comenzar incluso con un disco ausente. Deja `power_off_command: []` a menos que haya revisado específicamente este antiguo comando. No reutiliza cuentas, UID o controladores de otra máquina ciega.
4. Para una migración de **de Studio a Studio**, detenga la unidad de destino antes de restaurar los archivos de estado. Devuelve los JSONs requeridos bajo `/var/lib/nostalgiabox` con propietario `nostalgiabox`, derechos `0600`, carpeta `0700`. No copie `.venv` o las tomas binarias, caches o extensiones de otra arquitectura. La configuración web válida tiene precedencia sobre los valores de inicio de la YAML.
5. Para una antigua configuración sin Studio, levante las cuerdas y llaves en el YAML y luego recrear las opciones específicas en **Programación → Canales** y **Reproductor → Mando a distancia**. La lectura de los viejos ajustes simples intenta coincidir con los números existentes; formatos extranjeros, títulos de renombre y posiciones de otra biblioteca no están garantizados. El archivo `remote.json` no es el microprograma FLIRC.
6. Compruebe los derechos de cuenta del jugador, reinicie el objetivo y el control **Sistema → Información**. También revise el estado de reserva: Deténgase y vuelva a encender el jugador no garantiza que el disco permanecerá apagado. Seleccione **Automático** si la salida vieja ya no existe.
7. Reactivar un almacenamiento a la vez, luego las opciones. Desactivar cualquier anterior automounter competidor antes de asignar el mismo volumen al agente. Transfiera las teclas de integración selectivamente y actualice el lado certificado Jeedom. Sólo un dispositivo debe utilizar el mismo ID de TV Sinric Pro.

## 4. Verificación y reversión

Controla una repetición en dos cadenas después de reiniciar, la presión de una llave real, navegando en una carpeta no utilizada, un horario cercano, una negativa a capturar en espera y reproducción de un video NAS. En el disco de recetas, prueba la reconexión después de la separación segura y la reconexión. No causa una desconexión repentina durante la reproducción. Compare resoluciones, sonido y carga del procesador en blanco.

**Cancelar**: en **Sistema → Copias de seguridad**, restaurar la versión anterior. Esto no devuelve el viejo software, opciones de TV, control remoto o llaves.

**Cancelación de la migración**: Parar la nueva instancia después del trabajo, desactivar su reconexión USB y eliminar sus soportes. Reemplaza la tarjeta original, disco o instante, controla las monturas y sólo reactiva una instancia. En caso de cambio de versión de software, también restaurar los datos de la misma copia de seguridad. No utilice `reset` Git eliminación forzada o recursiva de la carpeta multimedia. Una actualización APT ss cancela con las herramientas o respaldo del sistema, no en Studio.
