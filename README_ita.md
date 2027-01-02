<!-- =============================================================================
HYDRA-UMC-UPDATER - Installs and updates the HYDRA-UMC projects
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-UPDATER banner" width="100%">
</p>

# 📦 HYDRA-UMC-UPDATER

<p align="center"><a href="README.md">🇺🇸 English</a> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | 🇮🇹 <b>Italiano</b> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | <a href="README_por.md">🇵🇹 Português</a></p>

### 📦 Rileva, installa e aggiorna manualmente l'intero ecosistema HYDRA-UMC

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Language-Python%203.10%2B-blue.svg" alt="Language">
  <img src="https://img.shields.io/badge/Core-stdlib%20only-brightgreen.svg" alt="Core">
  <img src="https://img.shields.io/badge/Desktop-PySide6%20%7C%20Qt%20Quick-367BF5.svg" alt="Desktop">
  <img src="https://img.shields.io/badge/Tests-1148%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.6.5-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-established-2EA44F.svg" alt="Maturity">
</p>

---

> **Stato di sicurezza (safety e security):** questo ecosistema non è un sistema di sicurezza certificato. Non esiste ancora un percorso E-STOP hardware, né limiti o interblocchi imposti dal firmware; i comandi di movimento hanno mosso macchine reali solo su una stampante 3D e una macchina pick and place (non su una CNC né su un laser), e nessun arresto qui è una funzione di sicurezza; le immagini firmware sono controllate con CRC-32 e una firma Ed25519, e una compilazione di rilascio rifiuta le chiavi di sviluppo pubblicate (i bootloader di URTC dietro il relè non usano più una chiave condivisa: la scheda principale verifica un record Ed25519 rispetto a una tabella di chiavi pubbliche, e una scheda di espansione installa un'immagine solo se la scheda principale le ha confermato proprio quell'immagine); TLS e TLS reciproco sono opzionali e disattivati per impostazione predefinita; nessuna scheda propria è stata ancora assemblata o provata. Leggi la [base di sicurezza](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) e il [modello delle minacce](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md) prima di fidarti di qualsiasi affermazione qui per la sicurezza di una persona.

---

## 📋 In breve

| | |
|---|---|
| Versione | `0.6.5` |
| Maturità | Consolidato |
| Test | 1148 (`python -m pytest -q tests`) |
| Tecnologia | Python 3.10+ / PySide6 / Qt Quick (QML) / Tkinter (legacy fallback) / Git / GitHub raw content |
| Destinazione | Il PC di chi lo usa |
| Su hardware reale | Non applicabile: nulla qui gira su hardware |

**Vai a:** [Panoramica](#-panoramica) · [Architettura](#-architettura) · [Sicurezza e protezione](#-sicurezza-e-protezione) · [Configurazione](#-configurazione) · [Avvio rapido](#-avvio-rapido) · [Test](#-test) · [Risoluzione dei problemi](#-risoluzione-dei-problemi) · [Struttura del repository](#-struttura-del-repository) · [Progetti correlati](#-progetti-correlati)

## 🚦 Stato del progetto

Ogni riga è una parte di questo repository e il semaforo dice a che punto è oggi. È scritta in base a ciò che il repository può mostrare (test, compilazioni, esecuzioni), non a ciò che è previsto.

🟢 Fatto e verificato · 🟡 Funziona, con limiti noti · 🟠 Fatto a metà o non ancora verificato · 🔴 Non fatto o non funzionante · ⚪ Non applicabile

| Area | Stato | Cosa significa qui |
|---|---|---|
| Software | 🟢 | Completo per il suo scopo e stabile; la verifica di onestà di questo README elenca i limiti noti |
| Test | 🟢 | 1148 test automatici, eseguiti a ogni modifica |
| Hardware reale | ⚪ | Non applicabile: nulla qui gira su hardware |
| Sicurezza | 🟡 | Il controllo degli accessi, i limiti d'ingresso o le firme sono implementati e provati su un computer; nessuno al di fuori del progetto li ha rivisti |
| Distribuzione | 🟠 | Pubblicato come release; l'installazione su una macchina pulita è documentata ma non registrata |
| Documentazione | 🟢 | README in otto lingue, verificato rispetto al manifesto a ogni modifica |

## 🎯 Panoramica

HYDRA-UMC-UPDATER è un piccolo strumento - GUI con finestra per
impostazione predefinita, CLI completa con `--cli` - pensato per girare
sia sul vero CM5 sia sulla macchina Windows/Linux/macOS personale di uno
sviluppatore (qualsiasi workspace con lo stesso tipo di checkout) che
risponde a tre domande per ogni altro progetto reale che scopre tramite
il proprio manifesto `hydra-umc.project.json` di ciascun checkout
vicino - il numero stesso non è mai codificato in modo fisso qui, perché
cresce insieme all'ecosistema:

1. **Cosa c'è realmente installato qui, e in quale versione?**
2. **Qual è l'ultima versione pubblicata su GitHub?**
3. **Se GitHub ha una versione più recente, fammi scegliere un progetto o un lotto sequenziale confermato.**

Quest'ultimo punto è deliberato e non negoziabile: questo strumento non
modifica mai un progetto di propria iniziativa. Un'azione sul progetto
selezionato richiede sempre una conferma esplicita. La GUI può anche offrire
**Installa tutti i mancanti** o **Aggiorna tutti gli obsoleti**: sono lotti
sequenziali confermati separatamente e soggetti agli stessi controlli di
manifest, versione e sicurezza. Non esiste alcun aggiornamento automatico
notturno senza approvazione umana. La conferma mostra i progetti esatti del lotto, nell'ordine in cui verranno eseguiti.

Nemmeno tutti i progetti scoperti appartengono alla CM5 stessa - alcuni sono strumenti che uno sviluppatore esegue dal proprio PC (il firmware viene compilato e flashato DA una postazione di lavoro, non compilato SULLA cella) oppure app installate su un telefono/orologio. Il manifest di ogni progetto indica quale sia il caso (vedi sezione 3) e la tabella dei progetti della GUI può filtrare in base a esso - per impostazione predefinita sono mostrati tutti i progetti, così né l'updater stesso né l'SDK restano nascosti.

Esempio illustrativo (il numero esatto di progetti e ogni numero di
versione qui sotto sono inventati per la forma dell'output, non
un'esecuzione realmente catturata - il numero reale è sempre quello che
`registry.py` scopre oggi, mai una cifra fissa in questo documento):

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

Avviare `hydra-umc-updater` senza argomenti (o con doppio clic) apre la
stessa informazione in una finestra - una tabella di progetti, un filtro
per obiettivo di distribuzione, e pulsanti Installa/Aggiorna per la riga
selezionata.

<p align="center">
  <img src="images/HYDRA_UMC_UPDATER_INTERFACE_1.png" alt="Panoramica reale desktop di HYDRA-UMC-UPDATER" width="100%">
</p>

## 🧩 Ruolo in HYDRA-UMC

**HYDRA-UMC-UPDATER** trova, installa e aggiorna i progetti HYDRA-UMC sulla macchina in cui gira, a mano e un progetto alla volta. Una nuova versione viene prima clonata e compilata in una cartella di preparazione e solo dopo spostata al suo posto, la precedente resta come copia di sicurezza e ogni tentativo lascia una riga di evidenza. Ha una riga di comando e una finestra desktop che chiamano lo stesso nucleo. È scritto per il banco pilota CM5 ed esercitato su di esso; lo stesso flusso di aggiornamento è pensato per servire la piattaforma di destinazione NVIDIA Jetson Orin NX da 16 GB (JetPack o Debian) quando quella scheda esisterà, e nulla di ciò ha girato lì.

## 🏛️ Architettura

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-UPDATER architecture" width="100%">
</p>

### COME FUNZIONA DAVVERO UN CONTROLLO/AGGIORNAMENTO

- **Origine della versione**: la convenzione "contachilometri" di
  auto-incremento di questo ecosistema (ogni bump esplicito incrementa un
  numero di versione che vive DENTRO un file sorgente - `pyproject.toml`,
  `Cargo.toml`, `version.go`, `package.json`, `version.properties`,
  `pubspec.yaml`, o un `#define` di firmware, a seconda dello stack del
  progetto) non ha mai creato un tag git né una GitHub Release per
  quell'incremento. Questo strumento legge quindi lo STESSO file che il
  proprio `bump_version.py`/script di build di ogni progetto già scrive,
  direttamente dal branch predefinito del repo tramite l'host di
  contenuto raw di GitHub - non l'API delle Releases, che riporterebbe
  che tutti i progetti non hanno alcuna release.
- **Rilevamento locale**: per ogni progetto scoperto,
  controlla se esiste una directory con quel nome esatto sotto la radice
  del workspace (la disposizione standard dell'ecosistema - ogni
  progetto come directory sorella, esattamente ciò che già presuppongono
  build-frontend.sh e il proprio discovery di HYDRA-UMC-SUITE), e se sì,
  legge la propria copia locale di quello stesso file di versione.
- **Un'unica implementazione di parsing** (`version_parse.py`) è
  condivisa tra la lettura locale e il recupero da GitHub, così un
  checkout locale e un recupero da GitHub non vengono mai interpretati
  da due regex che potrebbero divergere indipendentemente.
- **Installare/aggiornare**: `git clone` (installazione) compila poi
  come passo separato. Aggiornare un checkout GIA' ESISTENTE è invece
  atomico-per-verifica: il candidato viene clonato, unito con
  fast-forward (mai un reset forzato, così vere modifiche locali
  falliscono rumorosamente invece di essere scartate), e compilato/
  verificato PRIMA in un clone di staging completamente indipendente -
  l'installazione reale viene toccata (tramite due rinomine di
  directory consecutive, con l'installazione precedente conservata in
  `<nome>.backup-xxxxxxxx`, mai cancellata) solo se quella build di staging ha
  davvero successo. Un fallimento di build, un checkout divergente/
  sporco, un crash o un disco pieno in qualsiasi momento prima di
  quella promozione finale lasciano l'installazione precedente
  completamente intatta e ancora operativa - vedi il docstring proprio
  di `clone_or_pull` in `install.py`. Il remote git proprio del clone di
  staging viene ripristinato verso il repository GitHub reale subito
  dopo la sua creazione (un semplice clone locale lo lascerebbe invece
  puntare al vecchio percorso di installazione, terminando in silenzio
  tutti i futuri aggiornamenti una volta promosso), e i dati locali
  reali propri del checkout installato (tutto ciò che git considera non
  tracciato o ignorato - `data/settings.json` e simili, esclusi gli
  artefatti di build rigenerabili) vengono trasferiti nel clone di
  staging prima che venga compilato, così lo stato operativo reale di un
  progetto sopravvive a un aggiornamento invece di restare bloccato nel
  checkout `.backup` conservato. In ogni caso questo esegue il
  `build-test.sh`/`build-test.bat` proprio di quel progetto (il
  controllo non-versionante - vedi sezione 3) se ce l'ha. Questo
  strumento non reimplementa mai i passi di build propri di un
  progetto.

- **Barriera di firma, attiva per impostazione predefinita**: lo script `build-test` di un candidato è codice che il candidato porta con sé. Prima di eseguirlo, l'updater lancia `git verify-commit` sul candidato accettato nel clone di staging e, se il commit non ha una firma di cui questa macchina si fida (una chiave gpg nel portachiavi, o un firmatario ssh in `gpg.ssh.allowedSignersFile`), si ferma lì: non viene compilato né eseguito nulla e l'installazione in uso resta intatta. Un treno di versioni firmato vale come firma dei commit che indica. Disattivarla è una scelta esplicita: `HYDRA_UMC_UPDATER_REQUIRE_SIGNED=0` o `require_signed_commits: false` nelle impostazioni.

- **Un `.venv` nuovo dopo ogni promozione**: se l'installazione sostituita aveva un `.venv`, il checkout promosso ne riceve uno nuovo (`python -m venv`, poi `pip install -r requirements.txt` se il progetto ha quel file) invece di nessuno; il vecchio resta nel `.backup`. Si disattiva con `HYDRA_UMC_UPDATER_RECREATE_VENV=0` o con l'impostazione salvata `recreate_venv`. Se non si riesce a crearlo, l'aggiornamento è segnalato come fallito e indica il backup che conserva il vecchio.
- **Altre reti di sicurezza**: una sola installazione o aggiornamento alla volta per area di lavoro (file di blocco); un limite di tempo su ogni comando git e su ogni build-test, senza mai chiedere credenziali; un errore imprevisto diventa un risultato fallito nella finestra e nel file di evidenze, mai una finestra bloccata su "in corso"; la barriera di firma copre anche una prima installazione e si può cambiare nelle impostazioni salvate (`require_signed_commits`; un file di impostazioni illeggibile vale come attivata), con un avviso rosso nella finestra finché è disattivata; un commit locale che impedisce il fast-forward è nominato nel rifiuto; una nuova installazione la cui build fallisce viene rimossa di nuovo; le cartelle di staging obsolete vengono ripulite all'inizio di un'esecuzione, e `--cli prune-backups [--keep N] [--dry-run]` rimuove le vecchie cartelle `<nome>.backup-xxxxxxxx` solo su richiesta.

<p align="center">
  <img src="images/HYDRA_UMC_UPDATER_INTERFACE_2.png" alt="Checkpoint reali durante installazione o aggiornamento di HYDRA-UMC-UPDATER" width="100%">
</p>

### ARCHITETTURA E DECISIONI DI DESIGN

- **GUI Qt Quick predefinita, `--cli` per headless.** `main.py` controlla
  `--cli` prima di importare il runtime PySide6 opzionale. La CLI funziona su
  una CM5 senza schermo né dipendenze desktop; senza argomenti avvia QML quando
  disponibile e Tkinter resta solo un fallback temporaneo.
- **La GUI con finestra è reale, multilingue in 8 lingue (`i18n.py`) - `--cli` deliberatamente non lo è.** Ogni widget reale si ri-etichetta dal vivo da una `Combobox` di lingua (en/es/fr/it/de/zh/ja/pt, le stesse 8 pubblicate dalla dashboard pubblica e da ogni README), rilevata da una preferenza salvata o dalla locale propria del sistema operativo. I nomi di progetti/famiglie e il testo reale `notes`/`tech` di ciascun progetto restano non tradotti - `registry.py` è la loro unica fonte di verità, e 8 copie parallele di documentazione ingegneristica reale impedirebbero che lo restasse. L'output di `--cli` resta volutamente solo in inglese: è pensato per essere scriptato/reindirizzato, dove un testo stabile e grep-abile conta più della localizzazione.
- **`deploy` è una classificazione, non una restrizione.** Trattare ogni
  progetto scoperto come "una cosa che appartiene al CM5" era sbagliato - i
  repository di firmware vengono compilati e flashati DA un PC (il CM5
  ha bisogno solo del binario risultante via CAN-OTA, mai del codice
  sorgente di questo repository), e diversi strumenti (URTC-FLASHER,
  HYDRA-UMC-SUITE, HYDRA-UMC-TOOL-CLI, ...) sono pensati per girare sul
  proprio posto di lavoro di un operatore, non dentro la cella stessa.
  Il campo `deploy` di `registry.py` ("cm5" / "user-pc" / "mobile" /
  "wearable" / "dev-server") registra questo, e il filtro della GUI lo usa come punto di
  partenza ragionevole - mai come restrizione rigida, dato che questo
  stesso strumento è anche pensato per girare sul PC personale di uno
  sviluppatore, dove ogni progetto scoperto è ugualmente valido da ispezionare.
- **Nessuna logica di build per stack in questo strumento.** L'ecosistema abbraccia 7 toolchain (Python, Rust, Go, Node/TS, Android/Kotlin, Flutter, firmware ARM). Reimplementare `npm install && npm run build` / `cargo build --release` / `./gradlew assembleDebug` / ecc. QUI creerebbe un secondo posto che pretende di sapere come compilare ogni progetto, destinato a divergere dai controlli reali (e già corretti) del progetto stesso. `install.py` esegue invece solo il `build-test.sh` non versionante del progetto (`build-test.bat` su Windows), che verifica senza incrementare alcuna versione; un progetto che non ne ha uno viene rifiutato con "No non-versioning build-test.sh/.bat found".
- Ciò che viene **installato** è la release pubblicata (o il commit di un treno), non la punta del ramo mostrata come versione. Prima si rifiutano le modifiche e i commit locali; poi la release si applica con `git reset --hard`.
- **Contenuto raw di GitHub, non l'API delle Releases.** Vedi la sezione
  2 - la convenzione di versionamento di questo ecosistema non crea mai
  un tag/release, quindi l'API delle Releases sarebbe attivamente
  sbagliata qui, non solo meno comoda.
- **Un errore di rete transitorio riceve un vero ritentativo; una
  risposta definitiva mai.** Ogni richiesta reale a GitHub
  (`_urlopen_with_retries` di `github_client.py`) riprova fino a 3 volte
  con backoff, ma solo quando la connessione non ha mai ottenuto alcuna
  risposta (DNS/timeout/reset). Uno stato HTTP reale che GitHub ha
  effettivamente restituito - 404, 500 o un 403 senza `Retry-After` - non viene mai riprovato:
  GitHub ha già risposto, e insistere consumerebbe solo altro rate limit
  per lo stesso risultato.
- **Un catalogo remoto malformato fallisce rumorosamente; un singolo
  progetto malformato no.** Se l'elenco stesso dei repository GitHub è
  irraggiungibile o non analizzabile, `discover_remote_projects()`
  solleva un'eccezione - sia `gui.py` che `main.py` la catturano già e
  ricadono sull'elenco dei progetti scoperti localmente invece di
  mostrare una scansione rotta o vuota. Il manifest malformato di un
  singolo repository, invece, viene isolato nella lista `errors` di
  quella scansione e non interrompe mai la scoperta del resto - un vero
  test con server di fixture (`tests/test_github_client.py`) dimostra
  entrambi i percorsi.
- **La CLI resta esplicita; i lotti GUI restano confermati.** I comandi CLI
  `install`/`update` richiedono un nome di progetto. La GUI può eseguire
  **Installa tutti i mancanti** o **Aggiorna tutti gli obsoleti**, ma solo dopo
  una conferma separata e in sequenza attraverso gli stessi controlli di
  sicurezza. Non esiste aggiornamento automatico non supervisionato.
- **Solo libreria standard.** `urllib` per i recuperi da GitHub
  (`github_client.py`), `subprocess` per le chiamate a git/script di
  build (`install.py`), nient'altro - che uno strumento responsabile di
  mantenere sane le dipendenze di TUTTI gli altri progetti resti esso
  stesso senza dipendenze è deliberato.
- **Semplificazione nota**: HYDRA-UMC e URTC sono veri repo di firmware
  multi-componente (6 e 4 binari versionati in modo indipendente
  ciascuno - vedi il proprio `VERSION_CHECKLIST.txt`/`build_firmware.sh`)
  senza un unico numero di versione. `registry.py` segue UN componente
  rappresentativo per repo - sufficiente per rispondere "questo repo è
  più o meno aggiornato?", non un sostituto del proprio
  `firmware_manifest.json` di `build_firmware.sh` per un flash reale.

- **Ordine di un lotto e annullamento di una promozione:** un progetto il cui manifesto elenca repository in `depends_on` viene installato o aggiornato dopo quelli che nomina e che sono nello stesso lotto (prima l'SDK, l'aggiornatore per ultimo; una dipendenza fuori dal lotto è ignorata e un ciclo non può far perdere un progetto). Dopo una promozione il controllo di salute può essere ripetuto (`HYDRA_UMC_UPDATER_HEALTH_RETRIES`) e, con `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY=1` (disattivo per impostazione predefinita), un controllo che continua a fallire rimette l'installazione precedente e dichiara l'aggiornamento fallito.
- **Distribuire sul dispositivo dopo una promozione (disattivato per impostazione predefinita):** con `HYDRA_UMC_UPDATER_OS_DEPLOY=1` (o l'impostazione salvata `os_deploy`) l'aggiornatore esegue `hydra-umc-os deploy <PROGETTO> --apply` di HYDRA-UMC-OS dopo la promozione della copia: l'installer del progetto conserva il programma in uso, installa quello promosso, riavvia l'unità se è in esecuzione, interroga la sua rotta di salute e rimette il programma precedente se non torna, così il controllo di salute successivo guarda il servizio riavviato e non il vecchio processo. Un progetto senza un installer conforme al contratto di distribuzione è un aggiornamento normale; una distribuzione che non ha retto, è fallita o non è partita viene segnalata come aggiornamento fallito (con `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY=1` viene rimessa anche la copia precedente). L'aggiornatore in sé continua a non riavviare nulla; non è stato provato contro un'unità reale del dispositivo.

- **Treni di versioni (disattivati per impostazione predefinita):** un insieme di versioni collaudato, descritto da un file con la versione e il commit esatto di ogni repository, si può installare in blocco con `train plan|apply|rollback`. Prima di installare qualsiasi cosa, il piano verifica che il file sia ben formato e che il suo digest coincida, che ogni commit fissato faccia parte della cronologia pubblicata con un manifesto della versione e del digest indicati, che le versioni minime e `depends_on` siano soddisfatte e che non ci siano cicli né retrocessioni inattese; un treno difettoso non installa nulla. `apply` e `rollback` sono simulazioni senza `--yes` e richiedono l'interruttore `version_trains`, e lo stato precedente alla prima modifica viene salvato per il ripristino. Il file del treno può essere firmato (`train sign` scrive accanto una firma Ed25519) e, finché i treni sono attivi, per impostazione predefinita è richiesta una firma valida della chiave pubblica fissata nella configurazione (interruttore `require_signed_trains`); senza di essa, con una firma errata o senza il pacchetto `cryptography`, il treno viene rifiutato. La firma è stata provata solo con chiavi effimere. Provato con repository Git temporanei, non ancora con la famiglia reale. `train make --out FILE` scrive un treno con il suo digest dal generatore di versioni dell'SDK (poi firmalo con `train sign`), e `train rollback --remove-new --yes` sposta inoltre nel cestino dell'updater, nell'area di lavoro, i repository che il treno ha clonato per la prima volta (mai eliminati; rifiutato se uno ha modifiche non committate o è andato avanti). Un repository da cui dipende un altro repository installato (`depends_on`) non viene mai rimosso, e `train trash --list` mostra il cestino mentre `train trash --empty --yes --i-understand` lo elimina definitivamente (irreversibile, solo dentro quel cestino, mai da solo).

- **Verifica di una release di immagine firmata (solo lettura):** `image verify release.json IMMAGINE --trusted-keys FILE` verifica la firma Ed25519 della release di un'immagine del sistema operativo (formato `hydra-image-release/1`, dominio proprio) con un file di chiavi pubbliche fidate, che può contenere più chiavi e revocare quelle vecchie, poi nome, dimensione e SHA-256 dell'immagine e, con `--require-tag`, che il tag sia firmato (`git verify-tag`) e sullo stesso commit. Senza chiavi fidate, senza firma o in caso di differenza viene rifiutata con il motivo nelle otto lingue e codice di uscita 1, e non viene applicato nulla. Provato con chiavi effimere; non eseguito su un'immagine reale né sul dispositivo.
- **Installare un pacchetto firmato di modelli compilati (disattivato per impostazione predefinita):** `package verify PACCHETTO.zip --public-key FILE` legge e controlla un pacchetto creato da HYDRA-UMC-DETECTION-HEF (`bundle.json` con lo SHA-256 di ogni elemento, `registry.json`, la sua firma Ed25519 e i file `.hef`), e `package install PACCHETTO.zip --public-key FILE --models-registry registry.json --models-dir CARTELLA` lo mette a posto, ma solo con l'interruttore `model_bundles` attivo (`HYDRA_UMC_UPDATER_MODEL_BUNDLES=1` o l'impostazione salvata). Tutto viene controllato prima di scrivere il primo file: nomi, numero e dimensione degli elementi, ogni hash, la firma del registro con la chiave pubblica del suo proprietario e l'hash di ogni modello rispetto alla sua voce del registro; un modello che passerebbe a una versione più vecchia, o sparirebbe dal registro, viene rifiutato a meno che non si dia `--allow-downgrade`. Il registro e la firma precedenti restano come `.prev`. I rifiuti sono spiegati negli otto idiomi con codice di uscita 1. Provato con chiavi effimere e, quando il servizio di rilevamento è accanto, con pacchetti fatti da quel servizio stesso; non eseguito su un nodo con acceleratore Hailo.

## 🖼️ Schermate

Catturate su un banco di prova con dati di esempio inventati e senza alcuna installazione reale dietro.

<p align="center">
  <img src="images/screenshots/overview.png" alt="La finestra" width="100%">
</p>

<p align="center"><em>La finestra: i progetti trovati con maturità, stack, versione locale e di GitHub e stato, le azioni di aggiornamento sicuro di quello selezionato e il registro delle attività.</em></p>

## 🔒 Sicurezza e protezione

| Minaccia | Difesa | Dove |
|---|---|---|
| Una nuova versione che non compila lascia un progetto aggiornato a metà | Il candidato viene prima clonato, unito e compilato in una cartella di preparazione separata; la cartella installata non viene toccata finché non riesce, poi due rinomine la mettono al suo posto e conservano la vecchia come `<name>.backup` | `install.py` |
| Un aggiornamento che in realtà è un ritorno indietro, o che scarta lavoro locale | Il manifesto recuperato è convalidato e una versione inferiore è rifiutata; si usa solo una fusione fast-forward, e una modifica locale tracciata ferma l'aggiornamento con un avviso chiaro | `install.py`, `project_manifest.py` |
| Eseguire codice di un commit che non è del manutentore | Per impostazione predefinita il commit clonato deve superare `git verify-commit` (o essere indicato da un treno di versioni firmato) prima che si esegua qualcosa di ciò che porta; uno strumento mancante, un commit non firmato o una chiave sconosciuta valgono come non firmato | `install.py` |

**Cosa non fa mai:** aggiornarsi da solo. Ogni installazione e aggiornamento è un comando che qualcuno esegue, e il `GITHUB_TOKEN` che può leggere è facoltativo e richiede solo accesso in lettura.

## ⚙️ Configurazione

| Variabile | Predefinito | Cosa imposta |
|---|---|---|
| `GITHUB_TOKEN` | nessuno | token opzionale di sola lettura; senza di esso GitHub consente 60 richieste all'ora |
| `HYDRA_UMC_UPDATER_REQUIRE_SIGNED` | `1` | è richiesta una firma valida sul commit clonato; `0`, `false`, `no` o `off` disattiva il controllo |
| `HYDRA_UMC_UPDATER_RECREATE_VENV` | attivo | `0` non crea un ambiente virtuale dopo la promozione: il nuovo checkout non ne ha e quello vecchio resta nel `.backup` |
| `HYDRA_UMC_UPDATER_TRAINS` | disattivo | `1` attiva i treni di versioni |
| `HYDRA_UMC_UPDATER_REQUIRE_SIGNED_TRAINS` | attivo | `0` accetta un treno non firmato |
| `HYDRA_UMC_UPDATER_TRAIN_PUBKEY` | - | chiave pubblica con cui si verifica un treno firmato |
| `HYDRA_UMC_UPDATER_REQUIRE_SIGNED_PACKAGES` | attivo | un pacchetto richiede una firma valida; solo l'impostazione salvata lo disattiva |
| `HYDRA_UMC_UPDATER_MODEL_BUNDLES` | disattivo | `1` consente di installare pacchetti di modelli firmati |
| `HYDRA_UMC_WORKSPACE` | la cartella superiore | cartella di lavoro quando `--workspace` non è indicato |
| `--workspace` | la cartella che contiene questa | cartella che contiene una sottocartella per progetto |
| `HYDRA_UMC_UPDATER_HEALTH_RETRIES` | `1` | Tentativi del controllo di salute dopo una promozione (al massimo 10), con un'attesa crescente tra l'uno e l'altro (`HYDRA_UMC_UPDATER_HEALTH_RETRY_DELAY`, 2 s raddoppiati ogni volta, al massimo 30 s), per dare a un servizio il tempo di avviarsi |
| `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY` | disattivo | `1` rimette l'installazione precedente quando il controllo di salute continua a fallire e dichiara l'aggiornamento fallito, conservando accanto la copia promossa |
| `HYDRA_UMC_UPDATER_OS_DEPLOY` | disattivo | `1` esegue `hydra-umc-os deploy <PROGETTO> --apply` dopo una promozione, così il programma sul dispositivo è quello promosso (riavviato se è in esecuzione, controllato, rimesso se non regge); `HYDRA_UMC_UPDATER_OS_DEPLOY_COMMAND` indica un altro comando |
| `HYDRA_UMC_UPDATER_NO_CACHE` | disattivo | `1` disattiva la cache conservata nella cartella personale accanto al file delle impostazioni |

## 🚀 Avvio rapido

Richiede Python 3.10 o successivo.

```bash
./build.sh  # Linux, macOS (build.bat on Windows)
./run.sh --cli status --offline
./run.sh --cli status --workspace ~/hydra
./run.sh --cli install HYDRA-UMC-DATALAKE
./run.sh --cli update HYDRA-UMC-DATALAKE
./run.sh --cli prune-backups --keep 2 --dry-run
```

## 🧪 Test

1148 test automatici si eseguono con `python -m pytest -q tests`. Non richiedono hardware né nulla al di fuori di questa macchina.

La CI esegue `HYDRA_UMC_CI=1 python tools/ci_validate.py`, che controlla il manifesto, i documenti, gli otto README e le immagini.

## 🏗️ Compilazione e rilascio

```bash
chmod +x build.sh   # una tantum
./build.sh          # crea .venv, pip install -e ., compile-check di tutto
./run.sh                               # GUI con finestra (predefinita)
./run.sh --cli status                  # cosa è installato, versione locale vs. GitHub
./run.sh --cli status --offline        # lo stesso, senza controllare GitHub
./run.sh --cli install <NOME-PROGETTO> # clona + compila un progetto non ancora installato
./run.sh --cli update  <NOME-PROGETTO> # aggiorna + ricompila un progetto già installato
./run.sh --cli prune-backups --keep 2  # rimuove le vecchie cartelle <nome>.backup-xxxxxxxx (mantiene le 2 più recenti di ciascuna)
```

Su Windows: `build.bat`, poi `run.bat` (GUI) / `run.bat --cli status` /
`run.bat --cli install <nome>` / `run.bat --cli update <nome>`.

La GUI preferita richiede il runtime Qt opzionale (`pip install -e ".[gui]"`;
`build.bat`/`build.sh` lo installano già). `--cli` non ha dipendenze GUI ed è
l'ingresso corretto per una CM5 headless. Senza Qt, la vecchia finestra
Tkinter resta solo un fallback di compatibilità.

**Risoluzione dei problemi**

- `status` mostra `?` per la versione locale o GitHub di un progetto: il suo file di versione esiste, ma la voce `native_version` del `hydra-umc.project.json` di quel progetto non corrisponde più a dove si trova davvero la sua versione - correggi il manifest di quel progetto.
- `status` mostra `-` per GitHub senza alcun errore mostrato: esegui
  `status` (senza `--offline`) - `-` appare solo quando il controllo
  GitHub è stato saltato del tutto.
- `install`/`update` fallisce con "No non-versioning build-test.sh/.bat found": quel progetto non ha ancora un `build-test.sh`/`build-test.bat` - aggiungigli quello standard dell'ecosistema (deve verificare senza incrementare alcuna versione).
- `git merge --ff-only failed`: il checkout locale ha una cronologia divergente o commit locali (il messaggio li nomina) - spostali o scartali (`git status`/`git log` nella directory di quel progetto) prima di riprovare `update`. Le modifiche non committate ai file tracciati vengono rifiutate subito. Questo strumento non forza mai il reset di un checkout.

## 🩺 Risoluzione dei problemi

| Vedi | Perché | Fai |
|---|---|---|
| `unauthenticated requests are capped at 60/hour` | È stato raggiunto il limite di GitHub per le richieste senza token | Attendi, usa `status --offline` o imposta un `GITHUB_TOKEN` di sola lettura |
| the update stops and names changed files | Un file tracciato del progetto è stato modificato su questa macchina | Fai commit, metti da parte o scarta tu stesso quella modifica, poi riesegui `update` |

## 📂 Struttura del repository

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-UPDATER" width="100%">
</p>

<details>
<summary>Versione testuale dell'albero</summary>

```text
HYDRA-UMC-UPDATER/
├── src/hydra_umc_updater/     codice sorgente
│   ├── __init__.py            Descrizione e versione del pacchetto
│   ├── registry.py            ProjectEntry - nessun catalogo statico; costruito a tempo di scoperta dal manifesto proprio di ogni repo
│   ├── project_manifest.py    Legge/valida un hydra-umc.project.json proprio del repository
│   ├── ecosystem_catalog.py   Parser del catalogo pubblico di scoperta dell'ecosistema di JuanenRac
│   ├── version_parse.py       UN'implementazione di estrazione regex, locale+GitHub
│   ├── detect.py              Scansiona una radice di workspace per ciò che è installato
│   ├── github_client.py       Recupero concorrente del contenuto raw + ritentativo/backoff reale per errori di rete transitori
│   ├── install.py             git clone/pull + delega allo script di build proprio
│   ├── i18n.py                Traduzioni reali e complete della GUI (8 lingue)
│   ├── qt_gui.py              Bridge Qt Quick verso i servizi reali di scoperta/aggiornamento
│   ├── qml/Main.qml           Shell desktop a tema con checkpoint e About
│   ├── gui.py                 Fallback Tkinter se PySide6 non è disponibile
│   ├── main.py                Dispatch: GUI predefinita, --cli per status/install/update
│   ├── evidence.py            Una riga di prova per ogni tentativo di installazione o aggiornamento: progetto, prima, dopo, commit ed esito
│   ├── updater_core.py        I nomi che cambiano tra gli updater delle famiglie (id dell'ecosistema, file del manifesto, prefisso delle variabili, cartella di stato) in un unico profilo
│   ├── evidence_export.py     Esporta le evidenze dei tentativi in un file di uscita concatenato con hash e, se richiesto, nel data lake; spento per impostazione predefinita
│   ├── deploy_plan.py         Confronta i manifesti dell'area di lavoro con ciò che esegue il dispositivo ed elenca i passi di distribuzione in ordine di dipendenza; solo lettura
│   ├── image_release.py       Verifica release.json, la sua firma Ed25519 con un file di chiavi pubbliche fidate, lo SHA-256 dell'immagine e, se richiesto, il tag firmato; solo lettura e rifiuto al minimo dubbio
│   ├── model_bundle.py        Controlla per intero uno zip firmato di modelli del servizio di rilevamento (nomi e dimensioni, ogni hash, la firma del suo registro con la chiave pubblica del proprietario, ogni modello rispetto alla sua voce) prima di scrivere qualcosa, poi lo mette a posto conservando il registro precedente come .prev; un downgrade è rifiutato salvo richiesta; disattivato per impostazione predefinita
│   ├── release_channel.py     Trova la release pubblicata più recente (mai una bozza, una pre-release solo sul canale di prova) e il commit del suo tag; rifiuta se non ce n'è, così la testa del ramo non viene mai installata
│   ├── package_release.py     Verifica un .tgz con il suo .sha256 e la sua firma Ed25519 con la chiave fissata delle release, controlla i membri e lo installa accanto al suo posto conservando una copia; un pacchetto non firmato o firmato male viene rifiutato con un motivo
│   ├── assets/                Le icone dell'applicazione (HYDRA_UMC_ICON.ico e .svg)
│   ├── i18n_pt.py             Traduzione portoghese dell'interfaccia
│   └── settings.py            Impostazioni utente salvate (la radice dell'area di lavoro e le altre scelte che l'interfaccia ricorda tra un avvio e l'altro)
├── tests/                     Test reali: github_client, i18n, install, project_manifest, registry
├── docs/                      documenti del progetto
├── images/                    Banner e schermate del README
├── tools/                     strumenti del progetto e controlli della CI
├── .github/                   workflow di CI e modelli di segnalazione
├── .env.example               Modello delle variabili d'ambiente
├── build.sh / build.bat       venv + installazione editabile + compile-check
├── run.sh / run.bat           GUI predefinita / ingresso CLI
├── run-gui.vbs                Launcher grafico Windows senza console
├── bump_version.py            Incremento di versione stile contachilometri (eseguito solo dal comando `bump` esplicito)
├── bump_manifest_version.py   Sincronizza la versione di hydra-umc.project.json con quella nativa (--sync)
├── CHANGELOG.md               cosa è cambiato in ogni versione
├── build-test.sh              controllo di build senza modifiche
├── hydra-umc.project.json     manifesto: versione, maturità, famiglia
├── pyproject.toml             metadati del pacchetto
└── test.sh                    esegue i test
```

</details>

## 🗺️ Roadmap e limiti noti

**Limiti noti oggi**

- Un eseguibile GUI autonomo pacchettizzato (PyInstaller, seguendo la
  propria convenzione `build_exe.bat`/`.sh` di HYDRA-UMC-SUITE) per
  un'installazione con doppio clic senza alcun passaggio `pip`/venv -
  oggi la GUI richiede ancora `./build.sh` prima, come la CLI.
- Controllo preliminare opzionale delle dipendenze per progetto
  (segnalare toolchain mancanti - nessun Rust/Go/SDK Android/Flutter
  installato - prima che un `install` fallisca a metà strada).
- Tracciamento per componente per il firmware multi-binario proprio di
  HYDRA-UMC/URTC (vedi la "semplificazione nota" nella sezione 3), non
  appena ci sarà una reale necessità oltre l'unico componente
  rappresentativo tracciato oggi.

## 🌍 Lingue

Questo README e i documenti del repository esistono in otto lingue: inglese, spagnolo, tedesco, francese, italiano, giapponese, cinese e portoghese (Portogallo). Sono scritti insieme e la CI verifica che gli otto file abbiano le stesse sezioni e gli stessi link.

## 🔗 Progetti correlati

Questo progetto fa parte dell'ecosistema robotico HYDRA-UMC dello stesso autore (JuanenRac / Electro Hobby 3D). Vale la pena conoscerlo, poiché una richiesta potrebbe in realtà riguardare uno di questi invece di questo repository.

**Direttamente Correlati**
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — il progetto della scheda madre del braccio robotico: host NVIDIA Jetson Orin NX + STM32H757 dual-core (la CM5 resta il banco pilota), pensato per coordinare fino a 8 bracci utensile via CAN-OTA/SPI-OTA (firmware in fase iniziale; nessuna scheda assemblata per ora).
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — centro di comando sciame desktop (PySide6) per più server contemporaneamente, pacchettizzato come eseguibile standalone — un altro strumento Python standalone pensato per essere eseguito accanto al controller di cella, il fratello più vicino per ruolo (un'utilità focalizzata lato CM5, non parte del percorso di controllo del robot stesso).
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — dipende da questo progetto come vera libreria per la propria scoperta dell'ecosistema su GitHub durante la costruzione di una nuova immagine della CM5, invece di una seconda implementazione che potrebbe divergere in modo indipendente.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — coordinatore di incidenti di manutenzione: un ruolo edge a basso privilegio raccoglie uno snapshot di inventario/salute sanificato, un ruolo control-plane lo rende in sola lettura e chiede a un provider di IA di suggerire una diagnosi - non applica mai una patch né distribuisce nulla.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — host di sviluppo riproducibile (Raspberry Pi 5 / CM5) che conserva il codice sorgente dell'ecosistema ed esegue attività delimitate di build/test tramite una coda durevole; un ruolo di sviluppo dedicato, esplicitamente distinto da un CM5 operativo.

**Fa Anche Parte dell'Ecosistema**

*Hardware e Piattaforma di Base*
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — livello prodotto riproducibile su Raspberry Pi OS per il CM5: agente in sola lettura, config/profili validati, provisioning WiFi al primo contatto.
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — il contratto JSON-Schema condiviso e la barriera software di controllo dei job contro cui ogni bridge valida i propri comandi (non è una funzione di sicurezza certificata).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — registro dichiarativo e validatore di manifesti adattatore per connettori di macchine esterne; estende la propria idea di contratto dell'SDK alle macchine esterne senza sostituire i progetti di gateway industriale.

*Backend Centrale e Client*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — il vero backend headless (REST/WebSocket) con cui parla davvero ogni client di controllo.
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — dashboard di controllo web con visualizzazione 3D multi-robot in tempo reale.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — app di controllo nativa per Android con login biometrico e un companion Wear OS abbinato.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — app di controllo per iOS/iPadOS (SwiftUI) con sincronizzazione WebSocket in tempo reale.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — interfaccia touch nativa per il touchscreen DSI da 7" a bordo, incorporata direttamente nel CM5.
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — creatore/editor grafico desktop di URDF che invia i modelli finiti al catalogo di STUDIO.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — editor desktop di modelli STL, che trasforma/sostituisce/rimuove/aggiunge veri pezzi nello stesso catalogo di modelli modificato anche da HYDRA-UMC-EDITOR-URDF.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — barriera di coordinamento per flotte AGV/AMR tramite un publisher MQTT VDA 5050 (testato solo contro una flotta emulata).
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — coordinatore ad alto livello per celle CNC con accesso a stato/byte di controllo GRBL (testato solo contro un emulatore).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — barriera di coordinamento per droidi con zampe/umanoidi, con un mittente di comandi per Boston Dynamics Spot (testato solo contro un emulatore).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — coordinatore per celle laser che legge 3 segnali GPIO di chiave/involucro/interblocco (testato solo contro un chip simulato; non può armare né far partire un laser).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — coordinatore ad alto livello sicuro per il flusso schede del pick-and-place OpenPnP.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — barriera di coordinamento sicura per stampanti 3D Moonraker/Klipper, con comandi di lavoro reali e controllati.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — coordinatore con un trasporto ROS 2 rclpy importato in modo lazy (non ancora eseguito contro un'installazione ROS 2).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — barriera di coordinamento per UAV dotati di fotocamera, con un mittente di comandi MAVLink (testato solo contro un emulatore).

*Nodo IA Visione (Hailo-8)*
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — hub di integrazione per la pipeline di visione Hailo-8, con un vero controllo di prontezza hardware per fase.
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — registro reale di modelli compilati con verifica di caricamento sicuro per architettura Hailo/checksum.
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — generatore reale di pipeline GStreamer + config MediaMTX, con una vera barriera di integrazione HailoRT.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — legge di correzione Position-Based Visual Servoing con autorizzazione condizionata allo stato di zona; ancora nessuna stima di posa da telecamera.
- **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — logica v0 di violazione zona, freschezza di calibrazione e richiesta E-STOP che legge le posizioni degli oggetti da un file; nessun rilevatore la alimenta e nessun E-STOP fisico è ancora collegato.

*Nodo IA Cognitivo (Hailo-10)*
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — hub di integrazione per la pipeline cognitiva Hailo-10 (orchestrazione LLM/VLA/voce).
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — vera codifica/decodifica di token d'azione e generazione di traiettoria per un modello Vision-Language-Action.
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — vero front-end vocale (VAD + parser di intenti) con un relay verso Watch limitato e soggetto a conferma.
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — vera scomposizione dei task basata su regole e recupero semantico degli errori sui codici errore MCU.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — vera ricerca documentale TF-IDF (solo libreria standard) sui documenti Markdown di questo ecosistema.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — tecnico di manutenzione IA locale e con cancelli di policy per l'ecosistema stesso - osserva, diagnostica e propone correzioni; i due livelli di rischio più alti non sono deliberatamente ancora implementati.

*Orchestrazione e Sciame*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — hub di integrazione con un vero contratto di health-report gRPC/Protobuf e una macchina a stati di missione.
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — vera coda di lavori basata su priorità con deduplicazione, su una vera API HTTP.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — vero watchdog di salute della flotta basato su gRPC, con retry/backoff e rilevamento di discrepanza d'identità.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — vero pianificatore di percorsi 3D basato su RRT, con vera validazione delle collisioni ostacolo/spazio di lavoro.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — vera sincronizzazione di stato CRDT LWW-Element-Map, con property test per la convergenza multi-cella.

*Gemello Digitale e Simulazione*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — hub di integrazione per il motore di gemello digitale, con un vero contratto di sincronizzazione per compatibilità di versione.
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — router hardware-in-the-loop con un interblocco software di collisione tra simulazione e hardware reale (testato senza hardware reale).
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — vera cinematica diretta e validazione dei limiti articolari su un vero sottoinsieme URDF.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — vero generatore procedurale di scene 2D con esportazione di annotazioni YOLO/COCO.

*Dati e Analisi*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — vero archivio di serie temporali basato su sqlite3, con una vera API HTTP di ingestione/query.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — vero rilevatore di anomalie FFT + baseline statistica, con monitoraggio della deriva.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — vero calcolo OEE/disponibilità sullo storico di DATALAKE, con esportazione CSV riproducibile.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — vera pipeline di ingestione CAN/WebSocket verso DATALAKE, con deduplicazione per sequenza.

*Gateway Industriale*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — hub di integrazione che inoltra ai protocolli industriali, con un vero livello di allowlist dei comandi/backpressure.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — vero spazio di indirizzi OPC-UA, verificato con una vera sessione client del protocollo binario.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — vero broker MQTT con autenticazione opzionale per client e ACL sui topic.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — veri endpoint XML `/probe` e `/current` di MTConnect, con output in modalità degradata.

*Strumenti Complementari e Operazioni dell'Ecosistema*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — pannelli Smart Summaries e Anomaly Highlighting su DATALAKE/ANOMALY-DETECTOR, con un fallback statistico onesto.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — CLI di flotta con un vero e stabile contratto di exit-code, un client live reale della stessa API di HYDRA-UMC-SERVER.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — app companion WearOS con schemi di avviso aptico e un relay vocale verso il telefono abbinato (non ancora eseguita su un orologio fisico).

## 📚 Documentazione

Dove leggere di più:

* **[docs/CLI_REFERENCE.md](docs/CLI_REFERENCE.md)** — ogni sottocomando `--cli`, output reale catturato da un'esecuzione reale installata, e il contratto dei codici di uscita.
* **[docs/QML_DESKTOP_GUI.md](docs/QML_DESKTOP_GUI.md)** — come è strutturato il client desktop Qt Quick/QML, e come resta una vera superficie di controllo sullo stesso backend usato da `--cli`, non una seconda implementazione.
* [Base di sicurezza dell'ecosistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Modello delle minacce dell'ecosistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Registro delle modifiche di questo repository](CHANGELOG.md)
* [Licenza di questo repository](LICENSE.md)

## 🤝 Contribuire e comunità

* Prima di una pull request esegui `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (oppure `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`): deve stampare `CI_VALIDATION=PASS`. Non eseguire `build.sh` né `build.bat` per questa verifica; compilare non è verificare.
* I otto README sono scritti da un'unica fonte in HYDRA-UMC-DOCS; non modificarli a mano. Cambia la fonte e riscrivili con `tools/make_readmes.py`.
* Non affermare in un README ciò che non è stato eseguito: scrivi «simulato» o «non provato su hardware» quando è la verità.
* Vedi [CONTRIBUTING.md](CONTRIBUTING.md), il [codice di condotta](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) e [SUPPORT.md](SUPPORT.md).

## 👤 AUTORE

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENZA

GPL-3.0-or-later - [LICENSE](LICENSE).
