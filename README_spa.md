<!-- =============================================================================
HYDRA-UMC-UPDATER - Installs and updates the HYDRA-UMC projects
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-UPDATER banner" width="100%">
</p>

# 📦 HYDRA-UMC-UPDATER

<p align="center"><a href="README.md">🇺🇸 English</a> | 🇪🇸 <b>Español</b> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 📦 Detecta, instala y actualiza a mano todo el ecosistema HYDRA-UMC

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Language-Python%203.10%2B-blue.svg" alt="Language">
  <img src="https://img.shields.io/badge/Core-stdlib%20only-brightgreen.svg" alt="Core">
  <img src="https://img.shields.io/badge/Desktop-PySide6%20%7C%20Qt%20Quick-367BF5.svg" alt="Desktop">
  <img src="https://img.shields.io/badge/Tests-1122%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.6.5-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-established-2EA44F.svg" alt="Maturity">
</p>

---

> **Estado de seguridad física y de ciberseguridad:** este ecosistema no es un sistema de seguridad certificado. Todavía no existe una ruta de E-STOP por hardware, ni límites ni enclavamientos aplicados por el firmware; los comandos de movimiento solo han movido máquinas reales en una impresora 3D y en una máquina de pick and place (no en una CNC ni en un láser), y ninguna parada de aquí es una función de seguridad; las imágenes de firmware se comprueban con CRC-32 y una firma Ed25519, y una compilación de versión rechaza las claves de desarrollo publicadas (los cargadores de URTC detrás del relé ya no usan una clave compartida: la placa principal verifica un registro Ed25519 contra una tabla de claves públicas, y una placa de expansión instala una imagen solo cuando la placa principal le ha confirmado esa imagen exacta); TLS y TLS mutuo son opcionales y están desactivados por defecto; aún no se ha poblado ni probado ninguna placa propia. Lee la [línea base de seguridad](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) y el [modelo de amenazas](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md) antes de fiarte de cualquier afirmación de aquí para la seguridad de una persona.

---

## 📋 De un vistazo

| | |
|---|---|
| Versión | `0.6.5` |
| Madurez | Establecido |
| Tests | 1148 (`python -m pytest -q tests`) |
| Tecnología | Python 3.10+ / PySide6 / Qt Quick (QML) / Tkinter (legacy fallback) / Git / GitHub raw content |
| Destino | El PC de quien lo usa |
| En hardware real | No aplica: nada de esto se ejecuta en hardware |

**Ir a:** [Resumen](#-resumen) · [Arquitectura](#-arquitectura) · [Seguridad y protección](#-seguridad-y-protección) · [Configuración](#-configuración) · [Inicio rápido](#-inicio-rápido) · [Pruebas](#-pruebas) · [Resolución de problemas](#-resolución-de-problemas) · [Estructura del repositorio](#-estructura-del-repositorio) · [Proyectos relacionados](#-proyectos-relacionados)

## 🚦 Estado del proyecto

Cada línea es una parte de este repositorio y la luz dice hasta dónde llega hoy. Se escribe con lo que el repositorio puede demostrar (pruebas, compilaciones, ejecuciones), no con lo previsto.

🟢 Hecho y verificado · 🟡 Funciona, con límites conocidos · 🟠 Hecho a medias o sin verificar · 🔴 Sin hacer o sin funcionar · ⚪ No aplica

| Área | Estado | Qué significa aquí |
|---|---|---|
| Software | 🟢 | Completo para su propósito y estable; la comprobación de honestidad de este README lista los límites conocidos |
| Pruebas | 🟢 | 1148 pruebas automáticas, ejecutadas en cada cambio |
| Hardware real | ⚪ | No aplica: nada de esto se ejecuta en hardware |
| Seguridad | 🟡 | El control de acceso, los límites de entrada o las firmas están implementados y probados en un ordenador; nadie ajeno al proyecto los ha revisado |
| Despliegue | 🟠 | Publicado como release; instalarlo en un equipo limpio está documentado pero no consta |
| Documentación | 🟢 | README en ocho idiomas, comprobado contra el manifiesto en cada cambio |

## 🎯 Resumen

HYDRA-UMC-UPDATER es una pequeña herramienta - GUI con ventana por
defecto, CLI completa con `--cli` - pensada para ejecutarse tanto en la
CM5 real como en la propia máquina Windows/Linux/macOS de un
desarrollador (cualquier workspace con el mismo tipo de checkout) que
responde a tres preguntas sobre cada otro proyecto real que descubre a
través del propio manifiesto `hydra-umc.project.json` de cada checkout
vecino - el número en sí nunca está fijado aquí, ya que crece con el
propio ecosistema:

1. **¿Qué hay instalado aquí de verdad, y en qué versión?**
2. **¿Cuál es la última versión publicada en GitHub?**
3. **Si GitHub tiene una versión más nueva, déjame elegir un proyecto o un lote secuencial confirmado.**

Ese último punto es deliberado y no negociable: esta herramienta nunca cambia
un proyecto por iniciativa propia. Una acción sobre un proyecto seleccionado
siempre exige confirmación explícita. La GUI también puede ofrecer **Instalar
todos los faltantes** o **Actualizar todos los desfasados**; ambos son lotes
secuenciales confirmados por separado y sujetos a las mismas puertas de
manifiesto, versión y seguridad. Nunca existe actualización automática nocturna
sin una persona aprobando la acción exacta. La confirmación muestra los proyectos exactos del lote, en el orden en que se ejecutarán.

Tampoco todo proyecto descubierto pertenece a la CM5 en sí - algunos son herramientas que un desarrollador ejecuta desde su propio PC (el firmware se compila y se flashea DESDE un puesto de trabajo, no se compila EN la célula), o apps que se instalan en un móvil/reloj. El manifiesto de cada proyecto registra cuál es cuál (ver sección 3), y la tabla de proyectos de la GUI puede filtrar por él - por defecto se muestran todos los proyectos, así que ni el propio actualizador ni el SDK quedan ocultos.

Ejemplo ilustrativo (el número exacto de proyectos y cada número de
versión de abajo están inventados para mostrar la forma de la salida,
no son una ejecución realmente capturada - el número real es siempre
el que `registry.py` descubre hoy, nunca una cifra fija en este
documento):

```
$ hydra-umc-updater --cli status
Workspace root: /home/pi/HYDRA-UMC
PROJECT           MATURITY     ROLE      STACK       LOCAL     GITHUB    STATE
-----------------------------------------------------------------------------
HYDRA-UMC         functional   firmware  firmware-c  0.0.7     0.0.7     up to date
HYDRA-UMC-SERVER  functional   service   node        0.0.5     0.0.9     OUTDATED
HYDRA-UMC-STUDIO  functional   client    node        0.0.8     0.1.3     OUTDATED
...
59/59 installed, 2 outdated
Run `hydra-umc-updater update <project>` to update one by hand - never automatic, see this tool's own README.

$ hydra-umc-updater --cli update HYDRA-UMC-SERVER
Updating HYDRA-UMC-SERVER into /home/pi/HYDRA-UMC ...
OK  Updated /home/pi/HYDRA-UMC/HYDRA-UMC-SERVER to v0.0.9 (commit 1a2b3c4d5e6f) after a verified build; previous installation kept at /home/pi/HYDRA-UMC/HYDRA-UMC-SERVER.backup-9f3c2d1a
```

Ejecutar `hydra-umc-updater` sin argumentos (o hacer doble clic) abre la
misma información en una ventana - una tabla de proyectos, un filtro por
destino de despliegue, y botones de Instalar/Actualizar para la fila
seleccionada.

<p align="center">
  <img src="images/HYDRA_UMC_UPDATER_INTERFACE_1.png" alt="Vista general real del escritorio de HYDRA-UMC-UPDATER" width="100%">
</p>

## 🧩 Papel en HYDRA-UMC

**HYDRA-UMC-UPDATER** encuentra, instala y actualiza los proyectos de HYDRA-UMC en la máquina donde se ejecuta, a mano y de uno en uno. Una versión nueva se clona y se compila antes en una carpeta de preparación y solo después se coloca en su sitio, la anterior queda como copia de seguridad y cada intento deja una línea de evidencia. Tiene línea de comandos y una ventana de escritorio que llaman al mismo núcleo. Está escrito para el banco piloto con la CM5 y se ejerce en él; el mismo flujo de actualización está pensado para servir a la plataforma objetivo NVIDIA Jetson Orin NX de 16 GB (JetPack o Debian) cuando exista esa placa, y nada de ello ha funcionado allí.

## 🏛️ Arquitectura

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-UPDATER architecture" width="100%">
</p>

### CÓMO FUNCIONA REALMENTE UNA COMPROBACIÓN/ACTUALIZACIÓN

- **Origen de la versión**: la convención "cuentakilómetros" de
  auto-incremento de este ecosistema (cada bump explícito incrementa un
  número de versión que vive DENTRO de un archivo fuente -
  `pyproject.toml`, `Cargo.toml`, `version.go`, `package.json`,
  `version.properties`, `pubspec.yaml`, o un `#define` de firmware, según
  el stack del proyecto) nunca ha creado un tag de git ni un GitHub
  Release para ese incremento. Por eso esta herramienta lee el MISMO
  archivo que el propio `bump_version.py`/script de build de cada
  proyecto ya escribe, directamente desde la rama por defecto del repo
  vía el servidor de contenido raw de GitHub - no la API de Releases, que
  reportaría que todos los proyectos no tienen ningún release.
- **Detección local**: para cada proyecto descubierto,
  comprueba si existe un directorio con ese nombre exacto bajo la raíz
  del workspace (la disposición estándar del ecosistema - cada proyecto
  como directorio hermano, lo mismo que ya asumen build-frontend.sh y el
  propio descubrimiento de HYDRA-UMC-SUITE), y si existe, lee su propia
  copia local de ese mismo archivo de versión.
- **Una sola implementación de parseo** (`version_parse.py`) se comparte
  entre la lectura local y la descarga de GitHub, así que un checkout
  local y una descarga de GitHub nunca se interpretan con dos regex que
  puedan desincronizarse de forma independiente.
- **Instalar/actualizar**: `git clone` (instalar) compila después como
  un paso aparte. Actualizar un checkout YA EXISTENTE es atómico por
  verificación en su lugar: el candidato se clona, se fusiona con
  fast-forward (nunca un reset forzado, así que los cambios locales
  reales fallan de forma visible en vez de descartarse), y se compila/
  verifica en un clon de staging completamente independiente PRIMERO -
  la instalación real solo se toca (mediante dos renombrados de
  directorio consecutivos, conservando la instalación anterior en
  `<nombre>.backup-xxxxxxxx`, sin borrarla) si esa compilación de staging
  realmente tiene éxito. Un fallo de compilación, un checkout divergente/
  sucio, un corte de luz o un disco lleno en cualquier momento antes de
  esa promoción final dejan la instalación anterior completamente
  intacta y operativa - ver el propio docstring de `clone_or_pull` en
  `install.py`. El propio remoto git del clon de staging se restaura al
  origen real de GitHub justo después de crearse (un clon local simple
  lo dejaría apuntando a la ruta de instalación antigua, terminando en
  silencio con todas las actualizaciones futuras una vez promovido), y
  los datos locales reales del checkout instalado (todo lo que git
  considera sin seguimiento o ignorado - `data/settings.json` y
  similares, excluyendo artefactos de build regenerables) se trasladan
  al clon de staging antes de compilar, de modo que el estado operativo
  real de un proyecto sobrevive a una actualización en vez de quedar
  varado en el checkout `.backup` conservado. En cualquier caso esto ejecuta el `build-test.sh`/
  `build-test.bat` propio de ese proyecto (la comprobación no-versionada
  - ver sección 3) si lo tiene. Esta herramienta nunca reimplementa los
  pasos de build propios de un proyecto.

- **Puerta de firma, activada por defecto**: el script `build-test` de un candidato es código que el propio candidato trae consigo. Antes de ejecutarlo, el actualizador pasa `git verify-commit` sobre el candidato aceptado en el clon de staging y, si el commit no tiene una firma en la que esta máquina confíe (una clave gpg en el llavero, o un firmante ssh en `gpg.ssh.allowedSignersFile`), se detiene ahí: no se compila ni se ejecuta nada y la instalación en uso queda intacta. Un tren de versiones firmado vale como firma de los commits que nombra. Desactivar la puerta es explícito: `HYDRA_UMC_UPDATER_REQUIRE_SIGNED=0` o `require_signed_commits: false` en los ajustes.

- **Un `.venv` nuevo tras cada promoción**: si la instalación sustituida tenía un `.venv`, el checkout promovido recibe uno nuevo (`python -m venv`, y después `pip install -r requirements.txt` si el proyecto tiene ese fichero) en lugar de ninguno; el viejo se queda dentro del `.backup`. Se desactiva con `HYDRA_UMC_UPDATER_RECREATE_VENV=0` o con el ajuste guardado `recreate_venv`. Si no se puede crear, la actualización se da por fallida y nombra la copia de seguridad que aún guarda el viejo.
- **Más redes de seguridad**: una sola instalación o actualización a la vez por espacio de trabajo (fichero de bloqueo); límite de tiempo en cada comando git y en cada build-test, sin pedir credenciales; un error inesperado es un resultado fallido en la ventana y en el fichero de evidencia, nunca una ventana bloqueada en "trabajando"; la puerta de firma cubre también una primera instalación y puede cambiarse en los ajustes guardados (`require_signed_commits`; un fichero de ajustes ilegible cuenta como activada), con un aviso rojo en la ventana mientras está desactivada; un commit local que impide el avance rápido se nombra en la negativa; una instalación nueva cuya compilación falla se vuelve a eliminar; las carpetas de staging obsoletas se limpian al empezar una ejecución, y `--cli prune-backups [--keep N] [--dry-run]` elimina las carpetas `<nombre>.backup-xxxxxxxx` antiguas solo bajo petición.

<p align="center">
  <img src="images/HYDRA_UMC_UPDATER_INTERFACE_2.png" alt="Checkpoints reales durante la instalación o actualización de HYDRA-UMC-UPDATER" width="100%">
</p>

### ARQUITECTURA Y DECISIONES DE DISEÑO

- **GUI Qt Quick por defecto, `--cli` para headless.** `main.py` comprueba
  `--cli` antes de importar el runtime opcional PySide6. La CLI funciona en
  una CM5 sin pantalla ni dependencia de escritorio; sin argumentos inicia
  QML cuando esta disponible y Tkinter queda solo como fallback temporal.
- **La GUI con ventana es real, multilingüe en 8 idiomas (`i18n.py`) - `--cli` deliberadamente no lo es.** Cada widget real se reetiqueta en vivo desde un `Combobox` de idioma (en/es/fr/it/de/zh/ja/pt, los mismos 8 que publican el dashboard público y todos los README), detectado a partir de una preferencia guardada o del propio locale del sistema operativo. Los nombres de proyectos/familias y el propio texto real de `notes`/`tech` de cada proyecto permanecen sin traducir - `registry.py` es su única fuente de verdad, y 8 copias paralelas de documentación de ingeniería real dejarían de serlo. La salida de `--cli` permanece solo en inglés a propósito: está pensada para ser scripteada/canalizada, donde un texto estable y buscable con grep importa más que la localización.
- **`deploy` es una clasificación, no una restricción.** Tratar todo
  proyecto descubierto como "algo que pertenece a la CM5" era un error - los repos
  de firmware se compilan y se flashean DESDE un PC (la CM5 solo necesita
  el binario resultante vía CAN-OTA, nunca el código fuente de este repo),
  y varias herramientas (URTC-FLASHER, HYDRA-UMC-SUITE,
  HYDRA-UMC-TOOL-CLI, ...) están pensadas para correr en el propio puesto
  de trabajo de un operador, no dentro de la célula misma. El campo
  `deploy` de `registry.py` ("cm5" / "user-pc" / "mobile" / "wearable" / "dev-server")
  registra eso, y el filtro de la GUI lo usa como punto de partida
  razonable - nunca como una restricción dura, ya que esta misma
  herramienta también está pensada para correr en el PC de un
  desarrollador, donde todo proyecto descubierto es igual de válido de inspeccionar.
- **Esta herramienta no contiene lógica de compilación por stack.** El ecosistema abarca 7 toolchains (Python, Rust, Go, Node/TS, Android/Kotlin, Flutter, firmware ARM). Reimplementar `npm install && npm run build` / `cargo build --release` / `./gradlew assembleDebug` / etc. AQUÍ crearía un segundo lugar que dice saber compilar cada proyecto, garantizado a desviarse de las comprobaciones reales (y ya correctas) del propio proyecto. En su lugar, `install.py` ejecuta solo el `build-test.sh` no versionante del propio proyecto (`build-test.bat` en Windows), que verifica sin incrementar ninguna versión; un proyecto que no lo tenga se rechaza con "No non-versioning build-test.sh/.bat found".
- Lo que se **instala** es la release publicada (o el commit de un tren), no la punta de la rama que se muestra como versión. Primero se rechazan los cambios y commits locales; después la release se aplica con `git reset --hard`.
- **Contenido raw de GitHub, no la API de Releases.** Ver sección 2 - la
  convención de versionado de este ecosistema nunca crea un tag/release,
  así que la API de Releases sería activamente incorrecta aquí, no solo
  menos conveniente.
- **Un fallo de red transitorio recibe un reintento real; una respuesta
  definitiva nunca.** Cada petición real a GitHub (`_urlopen_with_retries`
  de `github_client.py`) reintenta hasta 3 veces con backoff, pero solo
  cuando la conexión nunca llegó a obtener respuesta alguna (DNS/timeout/
  reset). Un estado HTTP real que GitHub sí devolvió - 404, 500 o un 403 sin `Retry-After` -
  nunca se reintenta: GitHub ya respondió, y volver a golpearlo solo
  gastaría más límite de peticiones para el mismo resultado.
- **Un catálogo remoto malformado falla de forma ruidosa; un proyecto
  malformado no.** Si el propio listado de repositorios de GitHub es
  inalcanzable o no se puede parsear, `discover_remote_projects()` lanza
  una excepción - tanto `gui.py` como `main.py` ya la capturan y caen de
  vuelta a la lista de proyectos descubierta localmente en vez de mostrar
  un escaneo roto o vacío. El manifiesto malformado de un solo
  repositorio, en cambio, se aísla en la propia lista `errors` de ese
  escaneo y nunca aborta el descubrimiento del resto - una prueba real
  con servidor de fixtures (`tests/test_github_client.py`) demuestra
  ambos caminos.
- **La CLI es explícita; los lotes de la GUI se confirman.** Los comandos
  `install`/`update` de CLI reciben un nombre de proyecto. La GUI puede ejecutar
  **Instalar todos los faltantes** o **Actualizar todos los desfasados**, pero
  solo tras una confirmación independiente y de forma secuencial a través de
  las mismas puertas de seguridad. No existe actualización automática sin
  supervisión.
- **Solo librería estándar.** `urllib` para las descargas de GitHub
  (`github_client.py`), `subprocess` para las llamadas a git/scripts de
  build (`install.py`), nada más - que una herramienta responsable de
  mantener sanas las dependencias de TODOS los demás proyectos se quede
  sin dependencias propias es deliberado.
- **Simplificación conocida**: HYDRA-UMC y URTC son repos de firmware
  multi-componente reales (6 y 4 binarios versionados de forma
  independiente cada uno - ver su propio `VERSION_CHECKLIST.txt`/
  `build_firmware.sh`) sin un único número de versión. `registry.py`
  sigue UN componente representativo por repo - suficiente para
  responder "¿este repo está más o menos al día?", no un sustituto del
  propio `firmware_manifest.json` de `build_firmware.sh` para un flasheo
  real.

- **Orden de un lote y deshacer una promoción:** un proyecto cuyo manifiesto enumera repositorios en `depends_on` se instala o actualiza después de los que nombra y que están en el mismo lote (primero el SDK, el actualizador al final; una dependencia fuera del lote se ignora y un ciclo no puede perder un proyecto). Tras una promoción la comprobación de salud se puede repetir (`HYDRA_UMC_UPDATER_HEALTH_RETRIES`) y, con `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY=1` (desactivado por defecto), una comprobación que sigue fallando restaura la instalación anterior y da la actualización por fallida.
- **Desplegar en el dispositivo tras una promoción (desactivado por defecto):** con `HYDRA_UMC_UPDATER_OS_DEPLOY=1` (o el ajuste guardado `os_deploy`) el actualizador ejecuta `hydra-umc-os deploy <PROYECTO> --apply` de HYDRA-UMC-OS cuando la copia está promovida: el instalador del proyecto conserva el programa en uso, instala el promovido, reinicia la unidad si está en marcha, sondea su ruta de salud y devuelve el programa anterior si no vuelve, de modo que la comprobación de salud posterior mira el servicio reiniciado y no el proceso viejo. Un proyecto sin instalador que siga el contrato de despliegue es una actualización normal; un despliegue que no aguantó, falló o no pudo arrancar se da como actualización fallida (con `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY=1` también se repone la copia anterior). El actualizador en sí sigue sin reiniciar nada; no se ha probado contra una unidad real del dispositivo.

- **Trenes de versiones (desactivados por defecto):** un conjunto probado de versiones, descrito por un fichero con la versión y el commit exacto de cada repositorio, se puede instalar junto con `train plan|apply|rollback`. Antes de instalar nada, el plan comprueba que el fichero está bien formado y que su resumen coincide, que cada commit fijado forma parte del historial publicado con un manifiesto de la versión y el resumen indicados, que se cumplen las versiones mínimas y `depends_on` y que no hay ciclos ni bajadas de versión inesperadas; un tren defectuoso no instala nada. `apply` y `rollback` son simulaciones sin `--yes` y necesitan el interruptor `version_trains`, y el estado anterior al primer cambio se guarda para la reversión. El fichero del tren se puede firmar (`train sign` escribe junto a él una firma Ed25519) y, mientras los trenes están activados, se exige por defecto una firma válida de la clave pública fijada en la configuración (interruptor `require_signed_trains`); sin ella, con una firma incorrecta o sin el paquete `cryptography`, el tren se rechaza. La firma se ha probado solo con claves efímeras. Probado con repositorios Git temporales, aún no con la familia real. `train make --out FICHERO` escribe un tren con su resumen a partir del generador de versiones del SDK (fírmalo después con `train sign`), y `train rollback --remove-new --yes` mueve además a la papelera del actualizador, dentro del espacio de trabajo, los repositorios que el tren clonó por primera vez (nunca se borran; se rechaza si alguno tiene cambios sin confirmar o ha avanzado). Tampoco se retira un repositorio del que depende otro repositorio instalado (`depends_on`), y `train trash --list` muestra la papelera mientras `train trash --empty --yes --i-understand` la borra para siempre (irreversible, solo dentro de esa papelera, nunca por sí sola).

- **Comprobar una release de imagen firmada (solo lee):** `image verify release.json IMAGEN --trusted-keys FICHERO` comprueba la firma Ed25519 de la release de una imagen del sistema operativo (formato `hydra-image-release/1`, con su propio dominio) contra un fichero de claves públicas de confianza, que puede tener varias claves y revocar las antiguas, y después el nombre, el tamaño y el SHA-256 de la imagen y, con `--require-tag`, que la etiqueta esté firmada (`git verify-tag`) y sobre el mismo commit. Sin claves de confianza, sin firma o si algo no coincide, la rechaza con el motivo en los ocho idiomas y código de salida 1, y no se aplica nada. Probado con claves efímeras; no se ha ejecutado con una imagen real ni con el dispositivo.
- **Instalar un paquete firmado de modelos compilados (desactivado por defecto):** `package verify PAQUETE.zip --public-key FICHERO` lee y comprueba un paquete hecho por HYDRA-UMC-DETECTION-HEF (`bundle.json` con el SHA-256 de cada elemento, `registry.json`, su firma Ed25519 y los ficheros `.hef`), y `package install PAQUETE.zip --public-key FICHERO --models-registry registry.json --models-dir CARPETA` lo coloca, pero solo con el interruptor `model_bundles` activo (`HYDRA_UMC_UPDATER_MODEL_BUNDLES=1` o el ajuste guardado). Todo se comprueba antes de escribir el primer fichero: nombres, número y tamaño de los elementos, cada hash, la firma del registro con la clave pública de su dueño y el hash de cada modelo contra su entrada del registro; un modelo que pasaría a una versión más antigua, o que desaparecería del registro, se rechaza salvo que se dé `--allow-downgrade`. El registro y la firma anteriores se guardan como `.prev`. Los rechazos se explican en los ocho idiomas con código de salida 1. Probado con claves efímeras y, cuando el servicio de detección está al lado, con paquetes hechos por ese mismo servicio; no se ha ejecutado en un nodo con acelerador Hailo.

## 🖼️ Capturas de pantalla

Capturadas en un banco de pruebas con datos de ejemplo inventados y sin ninguna instalación real detrás.

<p align="center">
  <img src="images/screenshots/overview.png" alt="La ventana" width="100%">
</p>

<p align="center"><em>La ventana: los proyectos encontrados con su madurez, pila, versión local y de GitHub y estado, las acciones de actualización segura del seleccionado y el registro de actividad.</em></p>

## 🔒 Seguridad y protección

| Amenaza | Defensa | Dónde |
|---|---|---|
| Una versión nueva que no compila deja un proyecto a medio actualizar | El candidato se clona, fusiona y compila antes en una carpeta de preparación aparte; la carpeta instalada no se toca hasta que eso funciona, y luego dos renombrados la colocan y guardan la anterior como `<name>.backup` | `install.py` |
| Una actualización que en realidad es un retroceso, o que descarta trabajo local | Se valida el manifiesto descargado y se rechaza una versión inferior; solo se usa una fusión de avance rápido, y una edición local rastreada detiene la actualización con un aviso claro | `install.py`, `project_manifest.py` |
| Ejecutar código de un commit que no es del mantenedor | Por defecto el commit clonado debe pasar `git verify-commit` (o venir nombrado en un tren de versiones firmado) antes de ejecutar nada de lo que trae; una herramienta ausente, un commit sin firmar o una clave desconocida cuentan como no firmado | `install.py` |

**Lo que nunca hace:** actualizar por su cuenta. Cada instalación y actualización es una orden que alguien ejecuta, y el `GITHUB_TOKEN` que puede leer es opcional y solo necesita acceso de lectura.

## ⚙️ Configuración

| Variable | Por defecto | Qué fija |
|---|---|---|
| `GITHUB_TOKEN` | ninguno | token de solo lectura opcional; sin él GitHub permite 60 peticiones por hora |
| `HYDRA_UMC_UPDATER_REQUIRE_SIGNED` | `1` | se exige una firma válida en el commit clonado; `0`, `false`, `no` u `off` desactiva la comprobación |
| `HYDRA_UMC_UPDATER_RECREATE_VENV` | activado | `0` no crea entorno virtual tras la promoción: el checkout nuevo no tiene y el anterior queda en el `.backup` |
| `HYDRA_UMC_UPDATER_TRAINS` | desactivado | `1` activa los trenes de versiones |
| `HYDRA_UMC_UPDATER_REQUIRE_SIGNED_TRAINS` | activado | `0` acepta un tren sin firma |
| `HYDRA_UMC_UPDATER_TRAIN_PUBKEY` | - | clave pública con la que se comprueba un tren firmado |
| `HYDRA_UMC_UPDATER_REQUIRE_SIGNED_PACKAGES` | activado | un paquete necesita firma válida; solo el ajuste guardado lo desactiva |
| `HYDRA_UMC_UPDATER_MODEL_BUNDLES` | desactivado | `1` permite instalar paquetes firmados de modelos |
| `HYDRA_UMC_WORKSPACE` | la carpeta superior | carpeta de trabajo cuando no se da `--workspace` |
| `--workspace` | la carpeta que contiene esta | carpeta que contiene una subcarpeta por proyecto |
| `HYDRA_UMC_UPDATER_HEALTH_RETRIES` | `1` | Intentos de la comprobación de salud tras una promoción (máximo 10), con una espera creciente entre ellos (`HYDRA_UMC_UPDATER_HEALTH_RETRY_DELAY`, 2 s duplicados cada vez, máximo 30 s), para dar tiempo a que un servicio arranque |
| `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY` | desactivado | `1` restaura la instalación anterior cuando la comprobación de salud sigue fallando y da la actualización por fallida, conservando al lado la copia promovida |
| `HYDRA_UMC_UPDATER_OS_DEPLOY` | desactivado | `1` ejecuta `hydra-umc-os deploy <PROYECTO> --apply` tras una promoción, de modo que el programa del dispositivo es el promovido (reiniciado si está en marcha, comprobado, repuesto si no aguanta); `HYDRA_UMC_UPDATER_OS_DEPLOY_COMMAND` indica otro comando |
| `HYDRA_UMC_UPDATER_NO_CACHE` | desactivado | `1` desactiva la caché que se guarda en el directorio personal junto al fichero de ajustes |

## 🚀 Inicio rápido

Requiere Python 3.10 o superior.

```bash
./build.sh  # Linux, macOS (build.bat on Windows)
./run.sh --cli status --offline
./run.sh --cli status --workspace ~/hydra
./run.sh --cli install HYDRA-UMC-DATALAKE
./run.sh --cli update HYDRA-UMC-DATALAKE
./run.sh --cli prune-backups --keep 2 --dry-run
```

## 🧪 Pruebas

1122 pruebas automáticas se ejecutan con `python -m pytest -q tests`. No necesitan hardware ni nada fuera de esta máquina.

El CI ejecuta `HYDRA_UMC_CI=1 python tools/ci_validate.py`, que comprueba el manifiesto, los documentos, los ocho README y las imágenes.

## 🏗️ Compilación y publicación

```bash
chmod +x build.sh   # una sola vez
./build.sh          # crea .venv, pip install -e ., compile-check de todo
./run.sh                                # GUI con ventana (por defecto)
./run.sh --cli status                   # qué está instalado, versión local vs. GitHub
./run.sh --cli status --offline         # lo mismo, sin comprobar GitHub
./run.sh --cli install <NOMBRE-PROYECTO> # clona + compila un proyecto aún no instalado
./run.sh --cli update  <NOMBRE-PROYECTO> # actualiza + recompila un proyecto ya instalado
./run.sh --cli prune-backups --keep 2  # elimina las carpetas <nombre>.backup-xxxxxxxx antiguas (conserva las 2 más recientes de cada una)
```

En Windows: `build.bat`, y luego `run.bat` (GUI) / `run.bat --cli status`
/ `run.bat --cli install <nombre>` / `run.bat --cli update <nombre>`.

La GUI preferida necesita el runtime Qt opcional (`pip install -e ".[gui]"`;
`build.bat`/`build.sh` ya lo instalan). `--cli` no tiene dependencia grafica y
es la entrada correcta para una CM5 headless. Si Qt no esta disponible, la
antigua ventana Tkinter es solo un fallback de compatibilidad.

**Solución de problemas**

- `status` muestra `?` en la versión local o de GitHub de un proyecto: su fichero de versión existe, pero la entrada `native_version` del `hydra-umc.project.json` de ese proyecto ya no coincide con dónde vive realmente su versión - corrige el manifiesto de ese proyecto.
- `status` muestra `-` en GitHub sin ningún error: ejecuta `status` (sin
  `--offline`) - `-` solo aparece cuando la comprobación de GitHub se
  omitió por completo.
- `install`/`update` falla con "No non-versioning build-test.sh/.bat found": ese proyecto aún no tiene `build-test.sh`/`build-test.bat` - añádele el estándar del ecosistema (debe verificar sin subir ninguna versión).
- `git merge --ff-only failed`: el checkout local tiene un historial divergente o commits locales (el mensaje los nombra) - muévelos o descártalos (`git status`/`git log` en el directorio de ese proyecto) antes de reintentar `update`. Las ediciones sin confirmar de ficheros versionados se rechazan de entrada. Esta herramienta nunca fuerza el reseteo de un checkout.

## 🩺 Resolución de problemas

| Ves | Porque | Haz |
|---|---|---|
| `unauthenticated requests are capped at 60/hour` | Se alcanzó el límite de GitHub para peticiones sin token | Espera, usa `status --offline` o define un `GITHUB_TOKEN` de solo lectura |
| the update stops and names changed files | Se editó en esta máquina un fichero rastreado del proyecto | Haz commit, guarda o descarta esa edición tú mismo y vuelve a ejecutar `update` |

## 📂 Estructura del repositorio

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-UPDATER" width="100%">
</p>

<details>
<summary>Versión en texto del árbol</summary>

```text
HYDRA-UMC-UPDATER/
├── src/hydra_umc_updater/     código fuente
│   ├── __init__.py            Descripción y versión del paquete
│   ├── registry.py            ProjectEntry - sin catálogo estático; se construye en tiempo de descubrimiento desde el manifiesto propio de cada repo
│   ├── project_manifest.py    Lee/valida un hydra-umc.project.json propio de cada repositorio
│   ├── ecosystem_catalog.py   Parser del catálogo público de descubrimiento del ecosistema de JuanenRac
│   ├── version_parse.py       UNA implementación de extracción por regex, local+GitHub
│   ├── detect.py              Escanea una raíz de workspace para ver qué está instalado
│   ├── github_client.py       Descarga concurrente del contenido raw + reintento/backoff real ante errores de red transitorios
│   ├── install.py             git clone/pull + delega en el script de build propio
│   ├── i18n.py                Traducciones reales y completas de la GUI (8 idiomas)
│   ├── qt_gui.py              Puente Qt Quick hacia los servicios reales de descubrimiento/actualizacion
│   ├── qml/Main.qml           Shell de escritorio con tema, checkpoints y About
│   ├── gui.py                 Fallback Tkinter si PySide6 no esta disponible
│   ├── main.py                Despacho: GUI por defecto, --cli para status/install/update
│   ├── evidence.py            Una línea de evidencia por cada intento de instalación o actualización: proyecto, antes, después, commit y resultado
│   ├── updater_core.py        Los nombres que cambian entre los actualizadores de las familias (id del ecosistema, fichero de manifiesto, prefijo de variables, carpeta de estado) en un solo perfil
│   ├── evidence_export.py     Exporta la evidencia de los intentos a un fichero de salida encadenado por hash y, si se pide, al lago de datos; apagado por defecto
│   ├── deploy_plan.py         Compara los manifiestos del espacio de trabajo con lo que ejecuta el dispositivo y lista los pasos de despliegue en orden de dependencias; solo lee
│   ├── image_release.py       Comprueba release.json, su firma Ed25519 contra un fichero de claves públicas de confianza, el SHA-256 de la imagen y, si se pide, la etiqueta firmada; solo lee y rechaza ante cualquier duda
│   ├── model_bundle.py        Comprueba por completo un zip firmado de modelos del servicio de detección (nombres y tamaños, cada hash, la firma de su registro con la clave pública del dueño, cada modelo contra su entrada) antes de escribir nada y luego lo coloca guardando el registro anterior como .prev; una versión anterior se rechaza salvo que se pida; desactivado por defecto
│   ├── release_channel.py     Encuentra la release publicada más nueva (nunca un borrador; una prerelease solo en el canal de pruebas) y el commit al que apunta su etiqueta; rechaza si no hay ninguna, así nunca se instala el HEAD de la rama
│   ├── package_release.py     Verifica un .tgz con su .sha256 y su firma Ed25519 con la clave fijada de las releases, comprueba sus miembros y lo instala junto a su sitio guardando una copia; un paquete sin firma o mal firmado se rechaza con un motivo
│   ├── assets/                Los iconos de la aplicación (HYDRA_UMC_ICON.ico y .svg)
│   ├── i18n_pt.py             Traducción al portugués de la interfaz
│   └── settings.py            Ajustes del usuario guardados (la raíz del espacio de trabajo y las demás elecciones que la interfaz recuerda entre arranques)
├── tests/                     Tests reales: github_client, i18n, install, project_manifest, registry
├── docs/                      documentos del proyecto
├── images/                    Banner y capturas del README
├── tools/                     herramientas del proyecto y comprobaciones del CI
├── .github/                   flujo de CI y plantillas de incidencias
├── .env.example               Plantilla de variables de entorno
├── build.sh / build.bat       venv + instalación editable + compile-check
├── run.sh / run.bat           GUI por defecto / entrada CLI
├── run-gui.vbs                Lanzador grafico Windows sin ventana de consola
├── bump_version.py            Incremento de versión tipo cuentakilómetros (solo lo ejecuta el comando `bump` explícito)
├── bump_manifest_version.py   Sincroniza la versión de hydra-umc.project.json con la nativa (--sync)
├── CHANGELOG.md               qué cambió en cada versión
├── build-test.sh              comprobación de compilación sin cambios
├── hydra-umc.project.json     manifiesto: versión, madurez, familia
├── pyproject.toml             metadatos del paquete
└── test.sh                    ejecuta las pruebas
```

</details>

## 🗺️ Hoja de ruta y límites conocidos

**Límites conocidos hoy**

- Un ejecutable de GUI independiente empaquetado (PyInstaller, siguiendo
  la propia convención `build_exe.bat`/`.sh` de HYDRA-UMC-SUITE) para una
  instalación con doble clic sin ningún paso de `pip`/venv - hoy la GUI
  todavía necesita `./build.sh` primero, igual que la CLI.
- Comprobación previa opcional de dependencias por proyecto (avisar de
  toolchains faltantes - sin Rust/Go/SDK de Android/Flutter instalado -
  antes de que un `install` falle a mitad de camino).
- Seguimiento por componente para el firmware multi-binario propio de
  HYDRA-UMC/URTC (ver la "simplificación conocida" de la sección 3), en
  cuanto haya una necesidad real más allá del único componente
  representativo que se sigue hoy.

## 🌍 Idiomas

Este README y los documentos del repositorio existen en ocho idiomas: inglés, español, alemán, francés, italiano, japonés, chino y portugués (Portugal). Se escriben a la vez y el CI comprueba que los ocho ficheros tengan las mismas secciones y los mismos enlaces.

## 🔗 Proyectos relacionados

Este proyecto es parte del ecosistema de robótica HYDRA-UMC del mismo autor (JuanenRac / Electro Hobby 3D). Vale la pena conocerlo, ya que una petición podría en realidad ser sobre alguno de estos en vez de sobre este repositorio.

**Directamente Relacionados**
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — el diseño de la placa madre del brazo robótico: host NVIDIA Jetson Orin NX + STM32H757 de doble núcleo (la CM5 queda como banco piloto), pensado para coordinar hasta 8 brazos herramienta por CAN-OTA/SPI-OTA (firmware en fase temprana; todavía no hay ninguna placa poblada).
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — centro de mando de enjambre de escritorio (PySide6) para varios servidores a la vez, empaquetado como ejecutable independiente — otra herramienta Python independiente pensada para ejecutarse junto al controlador de celda, el hermano más cercano en cuanto a rol (una utilidad enfocada del lado del CM5, no parte del propio camino de control del robot).
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — depende de este proyecto como una librería real para su propio descubrimiento del ecosistema en GitHub al construir una imagen nueva de la CM5, en vez de una segunda implementación que pueda divergir de forma independiente.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — coordinador de incidencias de mantenimiento: un rol edge de bajo privilegio recopila un snapshot de inventario/salud saneado, un rol control-plane lo renderiza de solo lectura y pide a un proveedor de IA que sugiera un diagnóstico - nunca aplica un parche ni despliega nada.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — host de desarrollo reproducible (Raspberry Pi 5 / CM5) que almacena el código del ecosistema y ejecuta tareas acotadas de compilación/pruebas bajo una cola duradera; un rol de desarrollo dedicado, explícitamente distinto de un CM5 operativo.

**También Forma Parte del Ecosistema**

*Hardware y Plataforma Base*
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — capa de producto reproducible sobre Raspberry Pi OS para el CM5: agente de solo lectura, config/perfiles validados, aprovisionamiento WiFi de primer contacto.
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — el contrato JSON-Schema compartido y la barrera de software de puerta de trabajos contra la que cada bridge valida sus comandos (no es una función de seguridad certificada).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — registro declarativo y validador de manifiestos de adaptador para conectores de máquinas externas; extiende la propia idea de contrato del SDK a máquinas externas sin sustituir a los proyectos de pasarela industrial.

*Backend Central y Clientes*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — el backend headless real (REST/WebSocket) con el que habla de verdad cada cliente de control.
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — panel de control web con visualización 3D multi-robot en tiempo real.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — app nativa de control para Android con inicio de sesión biométrico y un compañero Wear OS emparejado.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — app de control para iOS/iPadOS (SwiftUI) con sincronización en tiempo real por WebSocket.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — interfaz táctil nativa para la pantalla táctil DSI de 7" a bordo, embebida en el propio CM5.
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — creador/editor gráfico de URDF de escritorio que envía los modelos terminados al propio catálogo de STUDIO.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — editor de escritorio de modelos STL, que transforma/reemplaza/quita/añade piezas reales en el mismo catálogo de modelos que también edita HYDRA-UMC-EDITOR-URDF.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — barrera de coordinación para flotas AGV/AMR mediante un publicador MQTT VDA 5050 (probado solo contra una flota emulada).
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — coordinador de alto nivel para celdas CNC con acceso a estado/bytes de control GRBL (probado solo contra un emulador).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — barrera de coordinación para droides con patas/humanoides, con un emisor de comandos para Boston Dynamics Spot (probado solo contra un emulador).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — coordinador de celdas láser que lee 3 señales GPIO de llave/carcasa/enclavamiento (probado solo contra un chip simulado; no puede armar ni disparar un láser).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — coordinador de alto nivel seguro para el flujo de placas de pick-and-place OpenPnP.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — barrera de coordinación segura para impresoras 3D Moonraker/Klipper, con comandos de trabajo reales y controlados.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — coordinador con un transporte ROS 2 rclpy importado de forma perezosa (todavía no ejecutado contra una instalación de ROS 2).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — barrera de coordinación para UAV equipados con cámara, con un emisor de comandos MAVLink (probado solo contra un emulador).

*Nodo IA de Visión (Hailo-8)*
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — nodo de integración para el pipeline de visión Hailo-8, con una comprobación real de disponibilidad de hardware por etapa.
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — registro real de modelos compilados con verificación de carga segura por arquitectura Hailo/checksum.
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — generador real de pipeline GStreamer + config MediaMTX, con una frontera de integración HailoRT real.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — ley de corrección Position-Based Visual Servoing con autorización condicionada al estado de zona; todavía sin estimación de pose por cámara.
- **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — lógica v0 de invasión de zona, vigencia de calibración y solicitud de E-STOP que toma las posiciones de los objetos de un fichero; ningún detector la alimenta y todavía no hay un E-STOP físico conectado.

*Nodo IA Cognitivo (Hailo-10)*
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — nodo de integración para el pipeline cognitivo Hailo-10 (orquestación de LLM/VLA/voz).
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — codificación/decodificación real de tokens de acción y generación de trayectoria para un modelo Vision-Language-Action.
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — front-end de voz real (VAD + analizador de intención) con un relé a Watch acotado y con confirmación.
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — descomposición real de tareas basada en reglas y recuperación semántica de errores sobre códigos de error del MCU.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — búsqueda real de documentos TF-IDF (solo librería estándar) sobre los propios documentos Markdown de este ecosistema.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — técnico de mantenimiento con IA local y con puertas de política para el propio ecosistema - observa, diagnostica y propone arreglos; los dos niveles de riesgo más altos están deliberadamente sin implementar todavía.

*Orquestación y Enjambre*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — nodo de integración con un contrato real de informe de salud gRPC/Protobuf y una máquina de estados de misión.
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — cola de trabajos real basada en prioridad con deduplicación, sobre una API HTTP real.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — watchdog de salud de flota real basado en gRPC, con reintento/backoff y detección de discrepancia de identidad.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — planificador de rutas 3D real basado en RRT, con validación real de colisión de obstáculos/espacio de trabajo.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — sincronización de estado real mediante CRDT LWW-Element-Map, con pruebas de propiedades para convergencia multi-celda.

*Gemelo Digital y Simulación*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — nodo de integración para el motor de gemelo digital, con un contrato real de sincronización por compatibilidad de versión.
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — enrutador hardware-in-the-loop con un enclavamiento de software por colisión entre simulación y hardware real (probado sin hardware real).
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — cinemática directa real y validación de límites articulares sobre un subconjunto real de URDF.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — generador real de escenas 2D procedurales con exportación de anotaciones YOLO/COCO.

*Datos y Analítica*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — almacén de series temporales real respaldado por sqlite3, con una API HTTP real de ingesta/consulta.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — detector de anomalías real basado en FFT + línea base estadística, con monitorización de deriva.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — cálculo real de OEE/disponibilidad sobre el histórico de DATALAKE, con exportación CSV reproducible.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — pipeline real de ingesta CAN/WebSocket hacia DATALAKE, con deduplicación por secuencia.

*Pasarela Industrial*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — nodo de integración que retransmite a protocolos industriales, con una capa real de lista blanca de comandos/contrapresión.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — espacio de direcciones OPC-UA real, verificado con una sesión de cliente real del protocolo binario.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — broker MQTT real con autenticación por cliente opcional y ACL de tópicos.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — endpoints XML reales `/probe` y `/current` de MTConnect, con salida en modo degradado.

*Herramientas Complementarias y Operaciones del Ecosistema*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — paneles de Resúmenes Inteligentes y Resaltado de Anomalías sobre DATALAKE/ANOMALY-DETECTOR, con un respaldo estadístico honesto.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — CLI de flota con un contrato real y estable de códigos de salida, cliente real y en vivo de la propia API de HYDRA-UMC-SERVER.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — app compañera de WearOS con patrones de alerta háptica y un relé de voz al teléfono emparejado (todavía no ejecutada en un reloj físico).

## 📚 Documentación

Dónde leer más:

* **[docs/CLI_REFERENCE.md](docs/CLI_REFERENCE.md)** — cada subcomando de `--cli`, salida real capturada de una instalación real, y el contrato de códigos de salida.
* **[docs/QML_DESKTOP_GUI.md](docs/QML_DESKTOP_GUI.md)** — cómo está estructurado el cliente de escritorio Qt Quick/QML, y cómo sigue siendo una superficie de control real sobre el mismo backend que usa `--cli`, no una segunda implementación.
* [Base de seguridad del ecosistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Modelo de amenazas del ecosistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Historial de cambios de este repositorio](CHANGELOG.md)
* [Licencia de este repositorio](LICENSE.md)

## 🤝 Contribuir y comunidad

* Antes de un pull request ejecuta `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (o `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`): debe imprimir `CI_VALIDATION=PASS`. No ejecutes `build.sh` ni `build.bat` para esta comprobación; compilar no es comprobar.
* Los ocho README se escriben desde una sola fuente en HYDRA-UMC-DOCS; no los edites a mano. Cambia la fuente y vuelve a escribirlos con `tools/make_readmes.py`.
* No afirmes en un README lo que no se ha ejecutado: di «simulado» o «sin probar en hardware» cuando esa sea la verdad.
* Mira [CONTRIBUTING.md](CONTRIBUTING.md), el [código de conducta](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) y [SUPPORT.md](SUPPORT.md).

## 👤 AUTOR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENCIA

GPL-3.0-or-later - [LICENSE](LICENSE).
