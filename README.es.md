# NostalgiaBox · Studio

[Français](README.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · **Español** · [Português](README.pt.md) · [Nederlands](README.nl.md)

> Traducción automática. Consulta el original francés antes de ejecutar órdenes de administración. Las capturas muestran la interfaz en francés.
>
> **Usa el instalador solo en un equipo nuevo. No lo ejecutes nunca para actualizar una instalación existente.**

Convierte tus vídeos en canales de televisión en una **Raspberry Pi, un mini-PC, un PC o una máquina virtual con Linux**. Controla la reproducción con el mando o el panel web local. Las opciones de TV están desactivadas inicialmente. La reproducción local no requiere micrófono ni cuenta en la nube.

**[Instalar Studio](docs/INSTALLATION.es.md)** · **[Guía ilustrada](docs/GUIDE.es.md)** · [Migración y copias de seguridad](docs/MIGRATION.es.md) · [Almacenamiento y actualizaciones](docs/MAINTENANCE.es.md) · [Google Home y Jeedom](docs/INTEGRATIONS.es.md)

![Una guía ilustrada de seis canales de demostración](docs/images/mosaique.png)

- Studio funciona sin conexión en siete idiomas: francés, inglés, alemán, español, italiano, neerlandés y portugués. Cada navegador recuerda su propio idioma.
- Para la primera instalación, usa `scripts/install-studio.sh` de este paquete, no el instalador original. El ejemplo empieza en el canal 2, en la carpeta `Videos`.
- ¿Ya tienes Studio? Consulta primero la guía de migración. Las actualizaciones con Git requieren una copia de trabajo sin cambios locales. El modo de copia funciona sin repositorio remoto.
- Por defecto, el panel HTTPS solo es accesible desde el propio equipo. Para montar unidades USB, SMB y NFS o actualizar mediante Git y APT se necesitan el agente opcional y perfiles autorizados en el equipo. Las capturas de pantalla no requieren el agente.
- Para comprobar el paquete, sigue las [pruebas locales](docs/INSTALLATION.es.md). Las capturas muestran datos de ejemplo, no un equipo en producción.
