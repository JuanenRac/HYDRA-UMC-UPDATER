<!-- =============================================================================
HYDRA-UMC-UPDATER - Installs and updates the HYDRA-UMC projects
Copyright (C) JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
============================================================================= -->

<p align="center">
  <img src="images/HYDRA_UMC_BANNER.svg" alt="HYDRA-UMC-UPDATER banner" width="100%">
</p>

# 📦 HYDRA-UMC-UPDATER

<p align="center"><a href="README.md">🇺🇸 English</a> | <a href="README_spa.md">🇪🇸 Español</a> | <a href="README_fra.md">🇫🇷 Français</a> | <a href="README_ita.md">🇮🇹 Italiano</a> | <a href="README_deu.md">🇩🇪 Deutsch</a> | <a href="README_zho.md">🇨🇳 简体中文</a> | <a href="README_jpn.md">🇯🇵 日本語</a> | 🇵🇹 <b>Português</b></p>

### 📦 Detetar, instalar e atualizar manualmente todo o ecossistema HYDRA-UMC

<p align="center">
  <img src="https://img.shields.io/badge/License-GPL%203.0--or--later-blue.svg" alt="GPL 3.0 or later">
  <img src="https://img.shields.io/badge/Language-Python%203.10%2B-blue.svg" alt="Language">
  <img src="https://img.shields.io/badge/Core-stdlib%20only-brightgreen.svg" alt="Core">
  <img src="https://img.shields.io/badge/Desktop-PySide6%20%7C%20Qt%20Quick-367BF5.svg" alt="Desktop">
  <img src="https://img.shields.io/badge/Tests-1121%20passing-2ea44f.svg" alt="Tests">
  <img src="https://img.shields.io/badge/Version-0.6.4-0f6cbd.svg" alt="Version">
  <img src="https://img.shields.io/badge/Maturity-established-2EA44F.svg" alt="Maturity">
</p>

---

> **Estado de segurança (safety e security):** este ecossistema não é um sistema de segurança certificado. Ainda não existe um caminho de E-STOP por hardware, nem limites ou interlocks impostos pelo firmware; os comandos de movimento só moveram máquinas reais numa impressora 3D e numa máquina pick and place (não numa CNC nem num laser), e nenhuma paragem aqui é uma função de segurança; as imagens de firmware são verificadas com CRC-32 e uma assinatura Ed25519, e uma compilação de versão recusa as chaves de desenvolvimento publicadas (os bootloaders do URTC atrás do relé já não usam uma chave partilhada: a placa principal verifica um registo Ed25519 contra uma tabela de chaves públicas, e uma placa de expansão só instala uma imagem quando a placa principal lhe confirmou essa imagem exata); TLS e TLS mútuo são opcionais e estão desativados por defeito; nenhuma placa própria foi ainda montada ou testada. Leia a [base de segurança](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md) e o [modelo de ameaças](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md) antes de confiar em qualquer afirmação aqui para a segurança de uma pessoa.

---

## 📋 Num relance

| | |
|---|---|
| Versão | `0.6.4` |
| Maturidade | Estabelecido |
| Testes | 1121 (`python -m pytest -q tests`) |
| Tecnologia | Python 3.10+ / PySide6 / Qt Quick (QML) / Tkinter (legacy fallback) / Git / GitHub raw content |
| Destino | O PC de quem o usa |
| Em hardware real | Não aplicável: nada aqui corre em hardware |

**Ir para:** [Visão geral](#-visão-geral) · [Arquitetura](#-arquitetura) · [Segurança e proteção](#-segurança-e-proteção) · [Configuração](#-configuração) · [Início rápido](#-início-rápido) · [Testes](#-testes) · [Resolução de problemas](#-resolução-de-problemas) · [Estrutura do repositório](#-estrutura-do-repositório) · [Projetos relacionados](#-projetos-relacionados)

## 🚦 Estado do projeto

Cada linha é uma parte deste repositório e a luz diz até onde chega hoje. É escrita com o que o repositório consegue demonstrar (testes, compilações, execuções), não com o que está previsto.

🟢 Feito e verificado · 🟡 Funciona, com limites conhecidos · 🟠 Feito a meio ou ainda por verificar · 🔴 Por fazer ou a não funcionar · ⚪ Não aplicável

| Área | Estado | O que significa aqui |
|---|---|---|
| Software | 🟢 | Completo para o seu propósito e estável; a verificação de honestidade deste README lista os limites conhecidos |
| Testes | 🟢 | 1121 testes automáticos, executados a cada alteração |
| Hardware real | ⚪ | Não aplicável: nada aqui corre em hardware |
| Segurança | 🟡 | O controlo de acesso, os limites de entrada ou as assinaturas estão implementados e testados num computador; ninguém fora do projeto os reviu |
| Implantação | 🟠 | Publicado como release; instalá-lo numa máquina limpa está documentado mas não registado |
| Documentação | 🟢 | README em oito idiomas, verificado contra o manifesto a cada alteração |

## 🎯 Visão geral

O HYDRA-UMC-UPDATER é uma pequena ferramenta - GUI com janela por defeito,
CLI completa com `--cli` - pensada para correr na própria CM5 real ou numa
máquina Windows/Linux/macOS de um programador (qualquer espaço de trabalho
obtido da mesma forma) que responde a três perguntas para cada outro projeto
real que descobre através do `hydra-umc.project.json` de cada cópia irmã - o
número em si nunca é codificado aqui, já que cresce com o ecossistema:

1. **O que está realmente instalado aqui, e em que versão?**
2. **Qual é a versão mais recente publicada no GitHub?**
3. **Se o GitHub for mais recente, deixe-me escolher um projeto ou um lote sequencial confirmado.**

Este último ponto é deliberado e inegociável: esta ferramenta nunca altera um
projeto pela sua própria iniciativa. Uma ação sobre um projeto selecionado
exige sempre uma confirmação explícita. A GUI pode também oferecer **Instalar
todos os em falta** ou **Atualizar todos os desatualizados**; cada uma é um
lote sequencial confirmado em separado, cujos projetos seguem as mesmas
portas de manifesto, versão e segurança. Uma célula de controlo de robôs
nunca deve atualizar-se automaticamente de um dia para o outro sem que uma
pessoa aprove a ação exata. A confirmação mostra os projetos exatos do lote, pela ordem em que serão executados.

Nem todos os projetos descobertos pertencem à própria CM5 - alguns são ferramentas que um programador executa a partir do seu próprio PC (o firmware é compilado e gravado A PARTIR de um posto de trabalho, não compilado NA célula) ou aplicações instaladas num telemóvel/relógio. O manifesto de cada projeto regista qual é o caso (ver secção 3) e a tabela de projetos da GUI pode filtrar por ele - por omissão são mostrados todos os projetos, pelo que nem o próprio atualizador nem o SDK ficam escondidos.

Exemplo ilustrativo (o número exato de projetos e todos os números de versão
abaixo são inventados para dar a forma da saída, não uma execução real
capturada - o número real é o que o `registry.py` descobrir hoje, nunca um
número fixo escrito neste documento):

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

Executar `hydra-umc-updater` sem argumentos (ou fazer duplo clique) abre antes
a mesma informação numa superfície de controlo de desktop escura: um painel
**Ecossistema local** com métricas em direto de descoberta/instalação/
atualização, uma árvore **Registo de projetos** guiada por manifesto e um
painel de **Atualização segura** para o projeto selecionado. A disposição torna
visíveis as proteções reais: descoberta por manifesto, uma única ação
explícita sobre um projeto, confirmação manual, compilação opcional e um
rasto de atividade no ecrã; a evidência completa dos comandos continua a ser
escrita no terminal de arranque.

<p align="center">
  <img src="images/HYDRA_UMC_UPDATER_INTERFACE_1.png" alt="HYDRA-UMC-UPDATER real desktop overview" width="100%">
</p>

## 🧩 Papel no HYDRA-UMC

O **HYDRA-UMC-UPDATER** encontra, instala e atualiza os projetos HYDRA-UMC na máquina onde corre, à mão e um projeto de cada vez. Uma versão nova é clonada e compilada primeiro numa pasta de preparação e só depois colocada no lugar, a anterior fica como cópia de segurança e cada tentativa deixa uma linha de evidência. Tem linha de comandos e uma janela de ambiente de trabalho que chamam o mesmo núcleo. Está escrito para o banco piloto com a CM5 e é exercido nele; o mesmo fluxo de atualização destina-se a servir a plataforma objetivo NVIDIA Jetson Orin NX de 16 GB (JetPack ou Debian) quando essa placa existir, e nada disto funcionou lá.

## 🏛️ Arquitetura

<p align="center">
  <img src="images/architecture.svg" alt="HYDRA-UMC-UPDATER architecture" width="100%">
</p>

### COMO FUNCIONA REALMENTE UMA VERIFICAÇÃO/ATUALIZAÇÃO

- **Fonte da versão**
  ecossistema (cada compilação real incrementa um número de versão que vive
  NUM ficheiro de código - `pyproject.toml`, `Cargo.toml`, `version.go`,
  `package.json`, `version.properties`, `pubspec.yaml` ou um `#define` de
  firmware, consoante a stack do projeto) nunca criou uma etiqueta git nem uma
  Release do GitHub para essa subida. Por isso esta ferramenta lê o MESMO
  ficheiro que o `bump_version.py`/script de compilação de cada projeto já
  escreve, diretamente do ramo por defeito do repositório através do anfitrião
  de conteúdo bruto do GitHub - não a API de Releases, que reportaria cada
  projeto como sem qualquer release.
- **Deteção local**: para cada projeto descoberto, verifica se existe uma
  diretoria com esse nome exato sob a raiz do espaço de trabalho (a disposição
  padrão do ecossistema - cada projeto como diretoria irmã, exatamente o que o
  `build-frontend.sh`/a descoberta do próprio HYDRA-UMC-SUITE já assumem) e,
  se sim, lê a SUA própria cópia local desse mesmo ficheiro de versão.
- **Uma única implementação de análise** (`version_parse.py`) é partilhada
  entre a leitura local e a obtenção do GitHub, pelo que uma cópia local e uma
  obtenção do GitHub nunca são interpretadas por duas regex que derivam de
  forma independente.
- **Instalar/atualizar**: o `git clone` (instalação) compila depois como um
  passo separado. Atualizar uma cópia EXISTENTE é, em vez disso, atómico por
  verificação: o candidato é clonado, fundido em fast-forward (nunca um
  reset forçado, para que edições locais reais falhem de forma ruidosa em vez
  de serem descartadas) e compilado/verificado primeiro num clone de staging
  totalmente independente - a instalação em uso só é tocada (através de duas
  mudanças de nome de diretoria consecutivas, ficando a instalação anterior
  em `<name>.backup-xxxxxxxx`, não apagada) se essa compilação de staging realmente
  tiver êxito. Uma falha de compilação, uma cópia divergente/suja, uma falha
  ou um disco cheio em qualquer ponto antes dessa promoção final deixam a
  instalação anterior completamente intacta e ainda operativa - ver o
  docstring do próprio `clone_or_pull` do `install.py`. O remoto git do
  próprio clone de staging é restaurado para o upstream real do GitHub logo
  depois de criado (um clone local simples apontá-lo-ia, de outro modo, para o
  caminho da instalação antiga, pondo fim em silêncio a todas as
  atualizações futuras depois de promovido), e os dados locais reais da
  cópia instalada (tudo o que o git considera não rastreado ou ignorado -
  `data/settings.json` e semelhantes, excluindo artefactos de compilação
  regeneráveis) são levados para o clone de staging antes de compilar, para
  que o estado operacional real de um projeto sobreviva a uma atualização em
  vez de ficar encalhado na cópia `.backup` guardada.
  De qualquer forma, isto executa o `build-test.sh`/`build-test.bat` do
  próprio projeto (a verificação que não sobe versões - ver a secção 3) que
  ele realmente tiver. Esta ferramenta nunca reimplementa os passos de
  compilação de um projeto.
- **Barreira de assinatura, ligada por predefinição**: o script `build-test` de um candidato é código que o próprio candidato traz. Antes de o executar, o atualizador corre `git verify-commit` sobre o candidato aceite no clone de staging e, se o commit não tiver uma assinatura em que esta máquina confie (uma chave gpg no porta-chaves, ou um assinante ssh em `gpg.ssh.allowedSignersFile`), para aí: nada é compilado nem executado e a instalação em uso fica intacta. Um comboio de versões assinado conta como assinatura dos commits que indica. Desligá-la é uma escolha explícita: `HYDRA_UMC_UPDATER_REQUIRE_SIGNED=0` ou `require_signed_commits: false` nas definições.

- **Um `.venv` novo após cada promoção**: se a instalação substituída tinha um `.venv`, a cópia promovida recebe um novo (`python -m venv`, e depois `pip install -r requirements.txt` quando o projeto tem esse ficheiro) em vez de nenhum; o antigo fica dentro do `.backup`. Desativa-se com `HYDRA_UMC_UPDATER_RECREATE_VENV=0` ou com a definição guardada `recreate_venv`. Se não for possível criá-lo, a atualização é dada como falhada e indica a cópia de segurança que ainda guarda o antigo.
- **Mais redes de segurança**: uma só instalação ou atualização de cada vez por área de trabalho (ficheiro de bloqueio); limite de tempo em cada comando git e em cada build-test, sem nunca pedir credenciais; um erro inesperado é um resultado falhado na janela e no ficheiro de evidências, nunca uma janela presa em "a trabalhar"; a barreira de assinatura abrange também uma primeira instalação e pode ser alterada nas definições guardadas (`require_signed_commits`; um ficheiro de definições ilegível conta como ativada), com um aviso vermelho na janela enquanto estiver desativada; um commit local que impede o avanço rápido é indicado na recusa; uma instalação nova cuja compilação falha é removida de novo; as pastas de staging antigas são limpas no início de uma execução, e `--cli prune-backups [--keep N] [--dry-run]` remove as pastas `<nome>.backup-xxxxxxxx` antigas apenas a pedido.

<p align="center">
  <img src="images/HYDRA_UMC_UPDATER_INTERFACE_2.png" alt="HYDRA-UMC-UPDATER installation or update checkpoints in progress" width="100%">
</p>

### ARQUITETURA E DECISÕES DE DESIGN

- **GUI Qt Quick por defeito, `--cli` para sem cabeça.** O `main.py` verifica
  o `--cli` antes de importar o runtime opcional PySide6, pelo que o modo CLI
  funciona numa CM5 genuinamente sem cabeça, sem ecrã nem dependência de
  desktop. A invocação simples arranca o cliente QML onde o runtime estiver
  instalado; o shell Tkinter mais antigo permanece apenas como recurso
  temporário de compatibilidade.
- **A GUI com janela é real e multilingue em 8 idiomas (`i18n.py`) - o `--cli` deliberadamente não é.** Cada widget real volta a etiquetar-se em direto a partir de uma `Combobox` de idioma (en/es/fr/it/de/zh/ja/pt, os mesmos 8 que o painel público e cada README distribuem), detetado a partir de uma preferência guardada ou do próprio locale do SO. Os nomes de projetos/famílias e o texto real de `notes`/`tech` de cada projeto ficam por traduzir - o `registry.py` é a sua fonte única de verdade, e 8 cópias paralelas de documentação de engenharia real deixariam de o ser. A saída do `--cli` fica só em inglês de propósito: destina-se a ser usada em scripts/encadeada, onde um texto estável e fácil de procurar importa mais do que a localização.
- **O `deploy` é uma classificação, não uma restrição.** Tratar cada projeto
  descoberto como «algo que pertence à CM5» estava errado - os repositórios de
  firmware compilam-se e gravam-se A PARTIR de um PC (a CM5 só precisa do
  binário resultante por CAN-OTA, nunca do código-fonte deste repositório), e
  várias ferramentas (URTC-FLASHER, HYDRA-UMC-SUITE, HYDRA-UMC-TOOL-CLI, ...)
  destinam-se a correr na estação de trabalho do operador, não dentro da
  própria célula. O campo `deploy` do `registry.py` («cm5» / «user-pc» /
  «mobile» / «wearable» / «dev-server») regista isso, e o filtro da GUI usa-o
  como ponto de partida sensato - nunca uma restrição rígida, já que esta
  mesma ferramenta se destina também a correr no PC de um programador, onde
  todo o projeto descoberto é legítimo de inspecionar.
- **Esta ferramenta não tem lógica de compilação por stack.** O ecossistema abrange 7 toolchains (Python, Rust, Go, Node/TS, Android/Kotlin, Flutter, firmware ARM). Reimplementar `npm install && npm run build` / `cargo build --release` / `./gradlew assembleDebug` / etc. AQUI criaria um segundo lugar que afirma saber compilar cada projeto, garantidamente a divergir das verificações reais (e já corretas) do próprio projeto. Em vez disso, o `install.py` executa apenas o `build-test.sh` não versionante do próprio projeto (`build-test.bat` no Windows), que verifica sem incrementar nenhuma versão; um projeto que não o tenha é recusado com "No non-versioning build-test.sh/.bat found".
- O que se **instala** é a release publicada (ou o commit de um comboio), não a ponta do ramo mostrada como versão. Primeiro são recusadas as alterações e os commits locais; depois a release é aplicada com `git reset --hard`.
- **Conteúdo bruto do GitHub, não a API de Releases.** Ver a secção 2 acima -
  a convenção de versionamento deste ecossistema nunca cria uma
  etiqueta/release, pelo que a API de Releases estaria ativamente errada
  aqui, e não apenas menos conveniente.
- **Uma falha de rede transitória recebe uma repetição real; uma resposta definitiva nunca.** Cada pedido real ao GitHub (o `_urlopen_with_retries` do `github_client.py`) repete até 3 vezes com backoff, mas só para uma ligação que nunca obteve resposta (DNS/timeout/reset). Um estado HTTP real que o GitHub realmente devolveu - 404, 500 ou um 403 sem `Retry-After` - nunca é repetido: o GitHub já respondeu, e martelá-lo outra vez apenas gastaria mais do limite de pedidos pelo mesmo resultado.
- **Um catálogo remoto malformado falha de forma ruidosa; um projeto malformado não.** Se a própria listagem de repositórios do GitHub for inalcançável ou impossível de analisar, o `discover_remote_projects()` levanta erro e a ponte de desktop recorre a uma lista de projetos descoberta localmente em vez de mostrar uma análise quebrada/vazia. O manifesto malformado de um único repositório, pelo contrário, é isolado na lista `errors` dessa análise e nunca aborta a descoberta do resto - um teste real com servidor de fixture (`tests/test_github_client.py`) prova ambos os caminhos.
- **As ações da CLI continuam explícitas; os lotes da GUI continuam confirmados.** Os comandos `install`/`update` da CLI recebem o nome de um projeto. A GUI de desktop pode também executar **Instalar todos os em falta** ou **Atualizar todos os desatualizados**, mas só depois de uma confirmação separada e em sequência através das mesmas portas de segurança. Não existe nenhuma atualização automática sem supervisão.
- **Só biblioteca padrão.** `urllib` para as obtenções do GitHub
  (`github_client.py`), `subprocess` para as chamadas ao git/scripts de
  compilação (`install.py`), nada mais - uma ferramenta responsável por manter
  sãs as dependências de todos os OUTROS projetos permanecer ela própria sem
  dependências é deliberado.
- **Simplificação conhecida**: o HYDRA-UMC é um repositório de firmware real
  de vários componentes (6 binários com versão independente - ver o seu
  `VERSION_CHECKLIST.txt`/`build_firmware.sh`) sem um único número de versão
  «o». O `registry.py` acompanha UM componente representativo por
  repositório - suficientemente bom para responder a «este repositório está
  mais ou menos atualizado», não um substituto do `firmware_manifest.json` do
  próprio `build_firmware.sh` para uma gravação real.

- **Ordem de um lote e anulação de uma promoção:** um projeto cujo manifesto lista repositórios em `depends_on` é instalado ou atualizado depois dos que nomeia e que estão no mesmo lote (primeiro o SDK, o atualizador no fim; uma dependência fora do lote é ignorada e um ciclo não pode fazer perder um projeto). Após uma promoção, a verificação de saúde pode ser repetida (`HYDRA_UMC_UPDATER_HEALTH_RETRIES`) e, com `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY=1` (desativado por omissão), uma verificação que continue a falhar repõe a instalação anterior e dá a atualização por falhada.
- **Implantar no dispositivo depois de uma promoção (desativado por omissão):** com `HYDRA_UMC_UPDATER_OS_DEPLOY=1` (ou a definição guardada `os_deploy`) o atualizador executa `hydra-umc-os deploy <PROJETO> --apply` do HYDRA-UMC-OS depois de a cópia ser promovida: o instalador do projeto guarda o programa em uso, instala o promovido, reinicia a unidade se estiver a correr, consulta a sua rota de saúde e repõe o programa anterior se não voltar, pelo que a verificação de saúde seguinte olha para o serviço reiniciado e não para o processo antigo. Um projeto sem instalador que siga o contrato de implantação é uma atualização normal; uma implantação que não aguentou, falhou ou não conseguiu arrancar é dada como atualização falhada (com `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY=1` a cópia anterior também é reposta). O atualizador em si continua a não reiniciar nada; não foi experimentado contra uma unidade real do dispositivo.

- **Comboios de versões (desativados por predefinição):** um conjunto testado de versões, descrito por um ficheiro com a versão e o commit exato de cada repositório, pode ser instalado em conjunto com `train plan|apply|rollback`. Antes de instalar o que quer que seja, o plano verifica que o ficheiro está bem formado e que o seu resumo coincide, que cada commit fixado faz parte do histórico publicado com um manifesto da versão e do resumo indicados, que as versões mínimas e o `depends_on` são cumpridos e que não há ciclos nem descidas de versão inesperadas; um comboio defeituoso não instala nada. `apply` e `rollback` são simulações sem `--yes` e precisam do interruptor `version_trains`, e o estado anterior à primeira alteração é guardado para a reversão. O ficheiro do comboio pode ser assinado (`train sign` escreve ao lado uma assinatura Ed25519) e, enquanto os comboios estão ativados, é exigida por predefinição uma assinatura válida da chave pública fixada na configuração (interruptor `require_signed_trains`); sem ela, com uma assinatura errada ou sem o pacote `cryptography`, o comboio é recusado. A assinatura foi testada apenas com chaves efémeras. Testado com repositórios Git temporários, ainda não com a família real. `train make --out FICHEIRO` escreve um comboio com o seu resumo a partir do gerador de versões do SDK (assine-o depois com `train sign`), e `train rollback --remove-new --yes` move ainda para o lixo do atualizador, dentro do espaço de trabalho, os repositórios que o comboio clonou pela primeira vez (nunca são apagados; recusado se algum tiver alterações por confirmar ou tiver avançado). Um repositório de que outro repositório instalado depende (`depends_on`) nunca é retirado, e `train trash --list` mostra o lixo enquanto `train trash --empty --yes --i-understand` o apaga de vez (irreversível, só dentro desse lixo, nunca por si só).

- **Verificação de uma versão de imagem assinada (só lê):** `image verify release.json IMAGEM --trusted-keys FICHEIRO` verifica a assinatura Ed25519 da versão publicada de uma imagem do sistema operativo (formato `hydra-image-release/1`, domínio próprio) contra um ficheiro de chaves públicas de confiança, que pode ter várias chaves e revogar as antigas, e depois o nome, o tamanho e o SHA-256 da imagem e, com `--require-tag`, que a etiqueta esteja assinada (`git verify-tag`) e no mesmo commit. Sem chaves de confiança, sem assinatura ou havendo diferença, é recusada com o motivo nos oito idiomas e código de saída 1, e não se aplica nada. Testado com chaves efémeras; não executado com uma imagem real nem com o dispositivo.
- **Instalar um pacote assinado de modelos compilados (desativado por defeito):** `package verify PACOTE.zip --public-key FICHEIRO` lê e verifica um pacote feito pelo HYDRA-UMC-DETECTION-HEF (`bundle.json` com o SHA-256 de cada elemento, `registry.json`, a sua assinatura Ed25519 e os ficheiros `.hef`), e `package install PACOTE.zip --public-key FICHEIRO --models-registry registry.json --models-dir PASTA` coloca-o no seu lugar, mas só com o interruptor `model_bundles` ativo (`HYDRA_UMC_UPDATER_MODEL_BUNDLES=1` ou a definição guardada). Tudo é verificado antes de escrever o primeiro ficheiro: nomes, número e tamanho dos elementos, cada hash, a assinatura do registo com a chave pública do seu dono e o hash de cada modelo contra a sua entrada do registo; um modelo que passaria para uma versão mais antiga, ou desapareceria do registo, é recusado a menos que se dê `--allow-downgrade`. O registo e a assinatura anteriores ficam como `.prev`. As recusas são explicadas nas oito línguas com código de saída 1. Testado com chaves efémeras e, quando o serviço de deteção está ao lado, com pacotes feitos por esse mesmo serviço; não executado num nó com acelerador Hailo.

## 🖼️ Capturas de ecrã

Capturadas numa bancada de testes com dados de exemplo inventados e sem qualquer instalação real por trás.

<p align="center">
  <img src="images/screenshots/overview.png" alt="A janela" width="100%">
</p>

<p align="center"><em>A janela: os projetos encontrados com a sua maturidade, pilha, versão local e do GitHub e estado, as ações de atualização segura do selecionado e o registo de atividade.</em></p>

## 🔒 Segurança e proteção

| Ameaça | Defesa | Onde |
|---|---|---|
| Uma versão nova que não compila deixa um projeto atualizado a meio | O candidato é primeiro clonado, fundido e compilado numa pasta de preparação à parte; a pasta instalada não é tocada até isso resultar, depois duas mudanças de nome colocam-na e guardam a antiga como `<name>.backup` | `install.py` |
| Uma atualização que na verdade é um retrocesso, ou que descarta trabalho local | O manifesto obtido é validado e uma versão inferior é rejeitada; só se usa uma fusão fast-forward, e uma edição local rastreada pára a atualização de forma clara | `install.py`, `project_manifest.py` |
| Executar código de um commit que não é do mantenedor | Por predefinição o commit clonado tem de passar `git verify-commit` (ou ser indicado por um comboio de versões assinado) antes de se executar o que traz; uma ferramenta em falta, um commit sem assinatura ou uma chave desconhecida contam como não assinado | `install.py` |

**O que nunca faz:** atualizar-se sozinho. Cada instalação e atualização é um comando que alguém executa, e o `GITHUB_TOKEN` que pode ler é opcional e só precisa de acesso de leitura.

## ⚙️ Configuração

| Variável | Predefinição | O que define |
|---|---|---|
| `GITHUB_TOKEN` | nenhum | token opcional só de leitura; sem ele o GitHub permite 60 pedidos por hora |
| `HYDRA_UMC_UPDATER_REQUIRE_SIGNED` | `1` | é exigida uma assinatura válida no commit clonado; `0`, `false`, `no` ou `off` desliga a verificação |
| `HYDRA_UMC_UPDATER_RECREATE_VENV` | ativo | `0` não cria ambiente virtual após a promoção: o novo checkout não tem e o antigo fica no `.backup` |
| `HYDRA_UMC_UPDATER_TRAINS` | desligado | `1` liga os comboios de versões |
| `HYDRA_UMC_UPDATER_REQUIRE_SIGNED_TRAINS` | ligado | `0` aceita um comboio sem assinatura |
| `HYDRA_UMC_UPDATER_TRAIN_PUBKEY` | - | chave pública com que se verifica um comboio assinado |
| `HYDRA_UMC_UPDATER_REQUIRE_SIGNED_PACKAGES` | ligado | um pacote precisa de assinatura válida; só a definição guardada o desliga |
| `HYDRA_UMC_UPDATER_MODEL_BUNDLES` | desligado | `1` permite instalar pacotes de modelos assinados |
| `HYDRA_UMC_WORKSPACE` | a pasta superior | pasta de trabalho quando não se dá `--workspace` |
| `--workspace` | a pasta que contém esta | pasta que contém uma subpasta por projeto |
| `HYDRA_UMC_UPDATER_HEALTH_RETRIES` | `1` | Tentativas da verificação de saúde após uma promoção (no máximo 10), com uma espera crescente entre elas (`HYDRA_UMC_UPDATER_HEALTH_RETRY_DELAY`, 2 s duplicados de cada vez, no máximo 30 s), para dar tempo a um serviço para arrancar |
| `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY` | desativado | `1` repõe a instalação anterior quando a verificação de saúde continua a falhar e dá a atualização por falhada, mantendo ao lado a cópia promovida |
| `HYDRA_UMC_UPDATER_OS_DEPLOY` | desativado | `1` executa `hydra-umc-os deploy <PROJETO> --apply` depois de uma promoção, para que o programa do dispositivo seja o promovido (reiniciado se estiver a correr, verificado, reposto se não aguentar); `HYDRA_UMC_UPDATER_OS_DEPLOY_COMMAND` indica outro comando |
| `HYDRA_UMC_UPDATER_NO_CACHE` | desativado | `1` desativa a cache guardada na pasta pessoal junto do ficheiro de definições |

## 🚀 Início rápido

Requer Python 3.10 ou superior.

```bash
./build.sh  # Linux, macOS (build.bat on Windows)
./run.sh --cli status --offline
./run.sh --cli status --workspace ~/hydra
./run.sh --cli install HYDRA-UMC-DATALAKE
./run.sh --cli update HYDRA-UMC-DATALAKE
./run.sh --cli prune-backups --keep 2 --dry-run
```

## 🧪 Testes

1121 testes automáticos correm com `python -m pytest -q tests`. Não precisam de hardware nem de nada fora desta máquina.

A CI executa `HYDRA_UMC_CI=1 python tools/ci_validate.py`, que verifica o manifesto, os documentos, os oito README e as imagens.

## 🏗️ Compilação e publicação

```bash
chmod +x build.sh   # uma única vez
./build.sh          # cria o .venv, pip install -e ., verifica a compilação de tudo
./run.sh                              # GUI com janela (por defeito)
./run.sh --cli status                 # o que está instalado, versão local vs. GitHub
./run.sh --cli status --offline       # o mesmo, saltando a verificação no GitHub
./run.sh --cli install <PROJECT-NAME> # clona + compila um projeto ainda não instalado
./run.sh --cli update  <PROJECT-NAME> # obtém + recompila um projeto já instalado
./run.sh --cli prune-backups --keep 2  # remove as pastas <nome>.backup-xxxxxxxx antigas (mantém as 2 mais recentes de cada)
```

No Windows: `build.bat` e depois `run.bat` (GUI) / `run.bat --cli status` /
`run.bat --cli install <name>` / `run.bat --cli update <name>`.

A GUI preferida precisa do runtime Qt opcional (`pip install -e ".[gui]"`; o
`build.bat`/`build.sh` já o instalam). O `--cli` não tem dependência de GUI e é
o ponto de entrada correto para uma CM5 sem cabeça. Se o Qt não estiver
disponível, o shell Tkinter mais antigo é apenas um recurso de compatibilidade.

**Resolução de problemas**

- O `status` mostra `?` na versão local ou do GitHub de um projeto: o seu ficheiro de versão existe, mas a entrada `native_version` do `hydra-umc.project.json` desse projeto já não corresponde ao sítio onde a versão realmente está - corrija o manifesto desse projeto.
- O `status` mostra `-` para o GitHub sem erro visível: execute o `status`
  (sem `--offline`) - o `-` só aparece quando a verificação no GitHub foi
  totalmente saltada.
- O `install`/`update` falha com "No non-versioning build-test.sh/.bat found": esse projeto ainda não tem `build-test.sh`/`build-test.bat` - acrescente-lhe o padrão do ecossistema (tem de verificar sem aumentar nenhuma versão).
- O `git merge --ff-only failed`: a cópia local tem um histórico divergente ou commits locais (a mensagem indica-os) - mova-os ou descarte-os (`git status`/`git log` na pasta desse projeto) antes de repetir o `update`. As alterações por confirmar em ficheiros seguidos são recusadas logo de início. Esta ferramenta nunca força o reset de uma cópia.

## 🩺 Resolução de problemas

| Vê | Porque | Faça |
|---|---|---|
| `unauthenticated requests are capped at 60/hour` | Atingiu-se o limite do GitHub para pedidos sem token | Espere, use `status --offline` ou defina um `GITHUB_TOKEN` só de leitura |
| the update stops and names changed files | Um ficheiro rastreado do projeto foi editado nesta máquina | Faça commit, guarde ou descarte essa edição e execute `update` outra vez |

## 📂 Estrutura do repositório

<p align="center">
  <img src="images/repository-structure.svg" alt="Repository structure of HYDRA-UMC-UPDATER" width="100%">
</p>

<details>
<summary>Versão em texto da árvore</summary>

```text
HYDRA-UMC-UPDATER/
├── src/hydra_umc_updater/     código-fonte
│   ├── __init__.py            Descrição e versão do pacote
│   ├── registry.py            ProjectEntry - sem catálogo estático; construído na descoberta a partir do manifesto de cada repositório
│   ├── project_manifest.py    Lê/valida um hydra-umc.project.json pertencente ao repositório
│   ├── ecosystem_catalog.py   Analisador do catálogo público de descoberta do ecossistema JuanenRac
│   ├── version_parse.py       UMA só implementação de extração por regex, local+GitHub
│   ├── detect.py              Analisa uma raiz de espaço de trabalho para ver o que está instalado
│   ├── github_client.py       Obtenção concorrente de conteúdo bruto + repetição/backoff real para erros de rede transitórios
│   ├── install.py             git clone/pull + delegação no script de compilação do próprio projeto
│   ├── i18n.py                Traduções reais e completas da GUI (8 idiomas)
│   ├── qt_gui.py              Ponte Qt Quick sobre os serviços reais de descoberta/atualização
│   ├── qml/Main.qml           Shell de desktop com tema: controlos, pontos de controlo e Acerca de
│   ├── gui.py                 Recurso Tkinter legado se o PySide6 não estiver disponível
│   ├── main.py                Despacho: GUI por defeito, --cli para status/install/update
│   ├── evidence.py            Uma linha de evidência por cada tentativa de instalação ou atualização: projeto, antes, depois, commit e resultado
│   ├── updater_core.py        Os nomes que mudam entre os atualizadores das famílias (id do ecossistema, ficheiro de manifesto, prefixo das variáveis, pasta de estado) num único perfil
│   ├── evidence_export.py     Exporta a evidência das tentativas para um ficheiro de saída encadeado por hash e, se pedido, para o data lake; desligado por defeito
│   ├── deploy_plan.py         Compara os manifestos da área de trabalho com o que o dispositivo executa e lista os passos de implantação por ordem de dependências; só lê
│   ├── image_release.py       Verifica o release.json, a sua assinatura Ed25519 contra um ficheiro de chaves públicas de confiança, o SHA-256 da imagem e, se pedido, a etiqueta assinada; só lê e recusa perante qualquer dúvida
│   ├── model_bundle.py        Verifica por completo um zip assinado de modelos do serviço de deteção (nomes e tamanhos, cada hash, a assinatura do seu registo com a chave pública do dono, cada modelo contra a sua entrada) antes de escrever o que quer que seja, e depois coloca-o no seu lugar mantendo o registo anterior como .prev; um retrocesso é recusado a menos que se peça; desativado por defeito
│   ├── release_channel.py     Encontra a versão publicada mais recente (nunca um rascunho, uma pré-versão só no canal de testes) e o commit da sua etiqueta; recusa se não houver nenhuma, pelo que a cabeça do ramo nunca é instalada
│   ├── package_release.py     Verifica um .tgz com o seu .sha256 e a sua assinatura Ed25519 pela chave fixada das versões, controla os membros e instala-o junto do seu lugar mantendo uma cópia; um pacote sem assinatura ou mal assinado é recusado com um motivo
│   ├── assets/                Os ícones da aplicação (HYDRA_UMC_ICON.ico e .svg)
│   ├── i18n_pt.py             Tradução da interface para português
│   └── settings.py            Definições do utilizador guardadas (a raiz da área de trabalho e as outras escolhas que a interface recorda entre arranques)
├── tests/                     Testes reais: github_client, i18n, install, project_manifest, registry
├── docs/                      documentos do projeto
├── images/                    Faixa e capturas de ecrã do README
├── tools/                     ferramentas do projeto e verificações da CI
├── .github/                   fluxo de CI e modelos de problemas
├── .env.example               Modelo de variáveis de ambiente
├── build.sh / build.bat       venv + instalação editável + verificação de compilação
├── run.sh / run.bat           GUI por defeito / ponto de entrada da CLI
├── run-gui.vbs                Lançador gráfico para Windows sem janela de consola
├── bump_version.py            Subida de versão ao estilo conta-quilómetros (executada só pelo comando `bump` explícito)
├── bump_manifest_version.py   Sincroniza a versão do hydra-umc.project.json com a nativa (--sync)
├── CHANGELOG.md               o que mudou em cada versão
├── build-test.sh              verificação de compilação sem alterações
├── hydra-umc.project.json     manifesto: versão, maturidade, família
├── pyproject.toml             metadados do pacote
└── test.sh                    executa os testes
```

</details>

## 🗺️ Roteiro e limites conhecidos

**Limites conhecidos hoje**

- Um executável autónomo da GUI empacotado (PyInstaller, em linha com a
  convenção `build_exe.bat`/`.sh` do próprio HYDRA-UMC-SUITE) para uma
  instalação com duplo clique sem qualquer passo de `pip`/venv - a GUI de hoje
  ainda precisa primeiro do `./build.sh`, tal como a CLI.
- Verificação prévia opcional de dependências por projeto (reportar cadeias
  de ferramentas em falta - sem Rust/Go/Android SDK/Flutter instalados - antes
  de um `install` falhar a meio).
- Acompanhamento por componente para o firmware de vários binários do próprio
  HYDRA-UMC (ver a «simplificação conhecida» na secção 3), quando houver uma
  necessidade real para lá do único componente representativo que hoje se
  acompanha.

## 🌍 Idiomas

Este README e os documentos do repositório existem em oito idiomas: inglês, espanhol, alemão, francês, italiano, japonês, chinês e português (Portugal). São escritos em conjunto e a CI verifica que os oito ficheiros têm as mesmas secções e as mesmas ligações.

## 🔗 Projetos relacionados

Este projeto faz parte do ecossistema de robótica HYDRA-UMC do mesmo autor (JuanenRac / Electro Hobby 3D). Vale a pena conhecê-los, porque um pedido pode ser, na verdade, sobre um destes e não sobre este repositório.

**Diretamente relacionados**
- **[HYDRA-UMC](https://github.com/JuanenRac/HYDRA-UMC)** — o desenho da placa-mãe do braço robótico: anfitrião NVIDIA Jetson Orin NX + STM32H757 de dois núcleos (a CM5 fica como banco piloto), pensado para orquestrar até 8 braços de ferramenta por CAN-OTA/SPI-OTA (firmware numa fase inicial; ainda sem placa montada).
- **[HYDRA-UMC-SUITE](https://github.com/JuanenRac/HYDRA-UMC-SUITE)** — centro de comando de enxame para desktop (PySide6) para vários servidores ao mesmo tempo, empacotado como executável independente — outra ferramenta Python autónoma pensada para correr ao lado do controlador da célula, a irmã mais próxima em papel (um utilitário focado do lado da CM5, não parte do caminho de controlo do robô em si).
- **[HYDRA-UMC-OS-REBUILDER](https://github.com/JuanenRac/HYDRA-UMC-OS-REBUILDER)** — depende deste projeto como biblioteca real para a sua própria descoberta do ecossistema no GitHub ao construir uma imagem nova da CM5, em vez de uma segunda implementação a derivar de forma independente.
- **[HYDRA-UMC-OPS-AGENT](https://github.com/JuanenRac/HYDRA-UMC-OPS-AGENT)** — coordenador de incidentes de manutenção: um papel de borda de poucos privilégios recolhe um inventário/estado higienizado, um papel de plano de controlo mostra-o só de leitura e pede a um fornecedor de IA que sugira um diagnóstico; nunca aplica um patch nem implanta nada.
- **[HYDRA-UMC-DEV-SERVER](https://github.com/JuanenRac/HYDRA-UMC-DEV-SERVER)** — anfitrião de desenvolvimento reproduzível (Raspberry Pi 5 / CM5) que guarda o código-fonte do ecossistema e executa tarefas limitadas de compilação/teste numa fila durável; um papel de desenvolvimento dedicado, explicitamente não um CM5 operacional.

**Também fazem parte do ecossistema**

*Hardware e plataforma centrais*
- **[HYDRA-UMC-OS](https://github.com/JuanenRac/HYDRA-UMC-OS)** — camada de produto reproduzível do Raspberry Pi OS para o CM5: agente só de leitura, configuração/perfis validados, aprovisionamento Wi-Fi de primeiro contacto.
- **[HYDRA-UMC-SDK](https://github.com/JuanenRac/HYDRA-UMC-SDK)** — o contrato JSON-Schema partilhado e a fronteira de software de controlo de trabalhos contra a qual cada bridge valida os seus comandos (não é uma função de segurança certificada).
- **[HYDRA-UMC-CONNECTOR-HUB](https://github.com/JuanenRac/HYDRA-UMC-CONNECTOR-HUB)** — registo declarativo de manifestos de adaptador e validador para conectores de máquinas externas; estende a ideia de contrato do SDK a máquinas externas sem substituir os projetos de gateway industrial.

*Backend central e clientes*
- **[HYDRA-UMC-SERVER](https://github.com/JuanenRac/HYDRA-UMC-SERVER)** — o back-end headless real (REST/WebSocket) com que todos os clientes de controlo realmente comunicam.
- **[HYDRA-UMC-STUDIO](https://github.com/JuanenRac/HYDRA-UMC-STUDIO)** — painel web de controlo com visualização 3D em tempo real de vários robôs.
- **[HYDRA-UMC-ANDROID-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-ANDROID-CONTROL)** — aplicação Android nativa de controlo, com início de sessão biométrico e um companheiro Wear OS emparelhado.
- **[HYDRA-UMC-IOS-CONTROL](https://github.com/JuanenRac/HYDRA-UMC-IOS-CONTROL)** — aplicação de controlo para iOS/iPadOS (SwiftUI) com sincronização WebSocket em tempo real.
- **[HYDRA-UMC-DSI](https://github.com/JuanenRac/HYDRA-UMC-DSI)** — interface tátil nativa para o ecrã tátil DSI de 7" integrado, executada no próprio CM5.
- **[HYDRA-UMC-EDITOR-URDF](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-URDF)** — criador/editor gráfico de URDF para desktop que envia os modelos concluídos para o catálogo do STUDIO.
- **[HYDRA-UMC-EDITOR-STL](https://github.com/JuanenRac/HYDRA-UMC-EDITOR-STL)** — editor de modelos STL para desktop que transforma/substitui/remove/adiciona peças reais no mesmo catálogo de modelos que o HYDRA-UMC-EDITOR-URDF também edita.
- **[HYDRA-UMC-BRIDGE-AMR](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-AMR)** — fronteira de coordenação para frotas AGV/AMR através de um publicador MQTT VDA 5050 (testado apenas contra uma frota emulada).
- **[HYDRA-UMC-BRIDGE-CNC](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-CNC)** — coordenador de células CNC de alto nível com acesso ao estado GRBL e aos bytes de controlo (testado apenas contra um emulador).
- **[HYDRA-UMC-BRIDGE-DROIDS](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-DROIDS)** — fronteira de coordenação para droides com patas/humanoides, com um emissor de comandos para o Boston Dynamics Spot (testado apenas contra um emulador).
- **[HYDRA-UMC-BRIDGE-LASER](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-LASER)** — coordenador de células laser que lê 3 sinais GPIO (chave, caixa e interlock) (testado apenas contra um chip simulado; não pode armar nem disparar um laser).
- **[HYDRA-UMC-BRIDGE-OPENPNP](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-OPENPNP)** — coordenador seguro de fluxo de placa de alto nível para pick-and-place com OpenPnP.
- **[HYDRA-UMC-BRIDGE-PRINTER3D](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-PRINTER3D)** — fronteira de coordenação segura para impressoras 3D Moonraker/Klipper, com comandos de trabalho reais protegidos por portas.
- **[HYDRA-UMC-BRIDGE-ROS2](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-ROS2)** — coordenador com um transporte ROS 2 baseado em rclpy importado sob demanda (ainda não executado contra uma instalação ROS 2).
- **[HYDRA-UMC-BRIDGE-UAV](https://github.com/JuanenRac/HYDRA-UMC-BRIDGE-UAV)** — fronteira de coordenação para UAV com câmara, com um emissor de comandos MAVLink (testado apenas contra um emulador).

*Nó de IA de visão (Hailo-8)*
- **[HYDRA-UMC-VISION-NODE](https://github.com/JuanenRac/HYDRA-UMC-VISION-NODE)** — centro de integração do pipeline de visão Hailo-8, com uma verificação real de prontidão de hardware por fase.
- **[HYDRA-UMC-DETECTION-HEF](https://github.com/JuanenRac/HYDRA-UMC-DETECTION-HEF)** — registo real de modelos compilados com verificação segura de carga por arquitetura Hailo e soma de verificação.
- **[HYDRA-UMC-VISION-STREAMER](https://github.com/JuanenRac/HYDRA-UMC-VISION-STREAMER)** — pipeline GStreamer real e gerador de configuração MediaMTX com uma fronteira de integração HailoRT real.
- **[HYDRA-UMC-VISUAL-SERVOING-API](https://github.com/JuanenRac/HYDRA-UMC-VISUAL-SERVOING-API)** — lei de correção de servovisão baseada em posição com autorização condicionada ao estado da zona; ainda sem estimativa de pose por câmara.
- **[HYDRA-UMC-SAFETY-ZONES](https://github.com/JuanenRac/HYDRA-UMC-SAFETY-ZONES)** — lógica v0 de violação de zonas, atualidade da calibração e pedido de E-STOP que lê as posições dos objetos de um ficheiro; nenhum detetor a alimenta e ainda não há E-STOP físico ligado.

*Nó de IA cognitiva (Hailo-10)*
- **[HYDRA-UMC-COGNITIVE-NODE](https://github.com/JuanenRac/HYDRA-UMC-COGNITIVE-NODE)** — centro de integração do pipeline cognitivo do Hailo-10 (orquestração de LLM/VLA/voz).
- **[HYDRA-UMC-VLA-ENGINE](https://github.com/JuanenRac/HYDRA-UMC-VLA-ENGINE)** — codificação/descodificação real de tokens de ação e geração de trajetórias para um modelo Visão-Linguagem-Ação.
- **[HYDRA-UMC-VOICE-UI](https://github.com/JuanenRac/HYDRA-UMC-VOICE-UI)** — front-end de voz real (VAD + analisador de intenções) com um relé para o relógio limitado e protegido por confirmação.
- **[HYDRA-UMC-SEMANTIC-PLANNER](https://github.com/JuanenRac/HYDRA-UMC-SEMANTIC-PLANNER)** — decomposição real de tarefas baseada em regras e recuperação semântica de erros sobre os códigos de erro do MCU.
- **[HYDRA-UMC-DOCS-QA](https://github.com/JuanenRac/HYDRA-UMC-DOCS-QA)** — pesquisa real de documentos TF-IDF só com a biblioteca padrão sobre a documentação Markdown deste ecossistema.
- **[HYDRA-UMC-LOCAL-TECHNICIAN](https://github.com/JuanenRac/HYDRA-UMC-LOCAL-TECHNICIAN)** — técnico de manutenção de IA local, protegido por políticas, para o próprio ecossistema: observa, diagnostica e propõe correções; os dois níveis de maior risco não estão implementados de propósito.

*Orquestração e enxame*
- **[HYDRA-UMC-ORCHESTRATOR](https://github.com/JuanenRac/HYDRA-UMC-ORCHESTRATOR)** — centro de integração com um contrato real de relatório de saúde gRPC/Protobuf e uma máquina de estados de missões.
- **[HYDRA-UMC-JOB-DISPATCHER](https://github.com/JuanenRac/HYDRA-UMC-JOB-DISPATCHER)** — fila real de trabalhos por prioridade com deduplicação, sobre uma API HTTP real.
- **[HYDRA-UMC-NODE-HEALING](https://github.com/JuanenRac/HYDRA-UMC-NODE-HEALING)** — vigilante real de saúde da frota por gRPC com repetição/recuo e deteção de identidade incoerente.
- **[HYDRA-UMC-PATH-PLANNER-3D](https://github.com/JuanenRac/HYDRA-UMC-PATH-PLANNER-3D)** — planeador real de trajetórias 3D baseado em RRT com validação real de colisões com obstáculos e espaço de trabalho.
- **[HYDRA-UMC-SWARM-SYNC](https://github.com/JuanenRac/HYDRA-UMC-SWARM-SYNC)** — sincronização real de estado CRDT LWW-Element-Map, testada por propriedades para a convergência de várias células.

*Gémeo digital e simulação*
- **[HYDRA-UMC-TWIN](https://github.com/JuanenRac/HYDRA-UMC-TWIN)** — centro de integração do motor de gémeo digital, com um contrato real de sincronização de compatibilidade de versões.
- **[HYDRA-UMC-HIL-BRIDGE](https://github.com/JuanenRac/HYDRA-UMC-HIL-BRIDGE)** — encaminhador hardware-in-the-loop com um interlock de software de colisão entre a simulação e o hardware real (testado sem hardware real).
- **[HYDRA-UMC-PHYSICS-REPLICA](https://github.com/JuanenRac/HYDRA-UMC-PHYSICS-REPLICA)** — cinemática direta real e validação de limites de juntas sobre um subconjunto real de URDF.
- **[HYDRA-UMC-SYNTHETIC-DATA-GEN](https://github.com/JuanenRac/HYDRA-UMC-SYNTHETIC-DATA-GEN)** — gerador procedural real de cenas 2D com exportação de anotações YOLO/COCO.

*Dados e análise*
- **[HYDRA-UMC-DATALAKE](https://github.com/JuanenRac/HYDRA-UMC-DATALAKE)** — armazém real de séries temporais sobre sqlite3 com uma API HTTP real de ingestão/consulta.
- **[HYDRA-UMC-ANOMALY-DETECTOR](https://github.com/JuanenRac/HYDRA-UMC-ANOMALY-DETECTOR)** — detetor real de anomalias por FFT e linha de base estatística, com monitorização de deriva.
- **[HYDRA-UMC-PRODUCTION-REPORTS](https://github.com/JuanenRac/HYDRA-UMC-PRODUCTION-REPORTS)** — cálculo real de OEE/disponibilidade sobre o histórico do DATALAKE, com exportação CSV reprodutível.
- **[HYDRA-UMC-TELEMETRY-COLLECTOR](https://github.com/JuanenRac/HYDRA-UMC-TELEMETRY-COLLECTOR)** — pipeline real de ingestão CAN/WebSocket para o DATALAKE, com deduplicação por sequência.

*Gateway industrial*
- **[HYDRA-UMC-GATEWAY-INDUSTRIAL](https://github.com/JuanenRac/HYDRA-UMC-GATEWAY-INDUSTRIAL)** — centro de integração que retransmite para protocolos industriais, com uma camada real de lista de comandos permitidos e contrapressão.
- **[HYDRA-UMC-OPCUA-SERVER](https://github.com/JuanenRac/HYDRA-UMC-OPCUA-SERVER)** — espaço de endereços OPC-UA real, verificado com uma sessão de cliente real do protocolo binário.
- **[HYDRA-UMC-MQTT-BROKER](https://github.com/JuanenRac/HYDRA-UMC-MQTT-BROKER)** — broker MQTT real com autenticação opcional por cliente e ACL de tópicos.
- **[HYDRA-UMC-MTCONNECT-ADAPTER](https://github.com/JuanenRac/HYDRA-UMC-MTCONNECT-ADAPTER)** — endpoints XML MTConnect `/probe` e `/current` reais com saída em modo degradado.

*Ferramentas complementares e operações do ecossistema*
- **[HYDRA-UMC-DASHBOARD-AI](https://github.com/JuanenRac/HYDRA-UMC-DASHBOARD-AI)** — painéis de Resumos Inteligentes e Realce de Anomalias sobre o DATALAKE/ANOMALY-DETECTOR, com um recurso estatístico honesto.
- **[HYDRA-UMC-TOOL-CLI](https://github.com/JuanenRac/HYDRA-UMC-TOOL-CLI)** — CLI da frota com um contrato de códigos de saída real e estável, um cliente vivo genuíno da API do HYDRA-UMC-SERVER.
- **[HYDRA-UMC-WATCH](https://github.com/JuanenRac/HYDRA-UMC-WATCH)** — aplicação companheira WearOS com padrões de alerta tátil e um relé de voz para o telemóvel emparelhado (ainda não executada num relógio físico).

## 📚 Documentação

Onde ler mais:

* **[docs/CLI_REFERENCE.md](docs/CLI_REFERENCE.md)** — cada subcomando `--cli`, saída real capturada de uma execução instalada e o contrato dos códigos de saída.
* **[docs/QML_DESKTOP_GUI.md](docs/QML_DESKTOP_GUI.md)** — como o cliente de desktop Qt Quick/QML está estruturado e como continua a ser uma superfície de controlo real sobre o mesmo back-end que o `--cli` usa, e não uma segunda implementação.
* [Base de segurança do ecossistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/SECURITY_BASELINE.md)
* [Modelo de ameaças do ecossistema](https://github.com/JuanenRac/HYDRA-UMC-DOCS/blob/main/docs/THREAT_MODEL.md)
* [Registo de alterações deste repositório](CHANGELOG.md)
* [Licença deste repositório](LICENSE.md)

## 🤝 Contribuir e comunidade

* Antes de um pull request execute `HYDRA_UMC_CI=1 py -3 tools/ci_validate.py` (ou `HYDRA_UMC_CI=1 python3 tools/ci_validate.py`): tem de imprimir `CI_VALIDATION=PASS`. Não execute `build.sh` nem `build.bat` para esta verificação; compilar não é verificar.
* Os oito README são escritos a partir de uma única fonte em HYDRA-UMC-DOCS; não os edite à mão. Altere a fonte e escreva-os de novo com `tools/make_readmes.py`.
* Não afirme num README o que não foi executado: diga «simulado» ou «não testado em hardware» quando for a verdade.
* Consulte [CONTRIBUTING.md](CONTRIBUTING.md), o [código de conduta](CODE_OF_CONDUCT.md), [SECURITY.md](SECURITY.md) e [SUPPORT.md](SUPPORT.md).

## 👤 AUTOR

**JuanenRac (Electro Hobby 3D)** · electrohobby3d@gmail.com

## 📜 LICENÇA

GPL-3.0-or-later - [LICENSE](LICENSE).
