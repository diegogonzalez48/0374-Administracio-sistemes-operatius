# 2. Administració de processos del sistema

!!! abstract "Resultat d'aprenentatge"
    **RA2.** Administra processos del sistema descrivint-los i aplicant criteris de seguretat i eficiència.

    A la pràctica: Guia del laboratori · [A1](../a1-infraestructura-arrencada.md) i [A2](../a2-processos.md).

## 2.1 Processos. Tipus. Estats. Estructura

Un **programa** és un fitxer. Un **procés** és un programa **en execució**, amb la seva memòria, els seus fitxers oberts i la seva identitat. Un mateix programa pot tenir molts processos.

### Procés, fil i treball

| | Què és | Comparteix memòria? |
| --- | --- | --- |
| **Procés** | Programa en execució, aïllat | No |
| **Fil** (*thread*) | Una línia d'execució dins d'un procés | Sí, amb els altres fils |
| **Treball** (*job*) | Un o més processos que l'intèrpret gestiona junts | — |

A Windows, un *job object* agrupa processos per limitar-los com un conjunt; a Linux, ho fan els **cgroups**.

### Tipus

| Classificació | Tipus |
| --- | --- |
| Segons qui l'inicia | De sistema, d'usuari |
| Segons la interacció | **Primer pla**, **segon pla**, **dimoni** o servei |
| Segons el que fa | Intensiu en **CPU** o en **entrada i sortida** |
| Segons el mode | Mode **usuari** o mode **nucli** |

### Estructura

El sistema desa la informació de cada procés en un **bloc de control** (PCB):

| Camp | Contingut |
| --- | --- |
| **PID** i **PPID** | Identificador propi i del pare |
| **Estat** | Executant, esperant… |
| **Registres** i comptador | On s'havia quedat |
| **Memòria** | Codi, dades, monticle i pila |
| **Fitxers oberts** | Descriptors |
| **Identitat** | Usuari i grup, o testimoni a Windows |
| **Planificació** | Prioritat, temps consumit |

```text
 adreces altes   ┌──────────────┐
                 │ pila         │ ▼ crides i variables locals
                 │              │
                 │ monticle     │ ▲ memòria demanada
                 │ dades        │
                 │ codi         │
 adreces baixes  └──────────────┘
```

### Naixement i final

A Linux, un procés **es duplica** (`fork`) i després **carrega** un altre programa (`exec`). Tots descendeixen del primer, el PID 1. A Windows, `CreateProcess` ho fa en un sol pas.

En acabar, deixa un **codi de sortida**: 0 vol dir correcte. El pare l'ha de recollir.

| Cas | Què és | Problema |
| --- | --- | --- |
| **Zombi** | Ha acabat però el pare no n'ha recollit el codi | Ocupa una entrada de la taula; no es pot matar, cal actuar sobre el pare |
| **Orfe** | El pare ha mort | Cap: l'adopta el PID 1, o un procés que s'hagi declarat adoptant (*subreaper*), com el gestor d'usuari de systemd |

## 2.2 Fils d'execució

| | Diversos processos | Diversos fils |
| --- | --- | --- |
| Crear-los | Més lent | Ràpid |
| Comunicació | Canonades, sòcols | Memòria compartida |
| Si un falla | Els altres segueixen | **Pot caure tot el procés** |
| Risc | Poc | Condicions de carrera |

### Concurrència i paral·lelisme

- **Concurrència**: diverses tasques avancen alternant-se, encara que hi hagi un sol nucli.
- **Paral·lelisme**: s'executen de debò alhora, en nuclis diferents.

### Problemes

| Problema | Què passa | Solució |
| --- | --- | --- |
| **Condició de carrera** | El resultat depèn de l'ordre | Exclusió mútua (*mutex*) |
| **Interbloqueig** (*deadlock*) | A espera B i B espera A | Demanar els recursos sempre en el mateix ordre |
| **Inanició** | Un fil no arriba mai a executar-se | Planificació justa |

A Linux, `ps -eLf` mostra els fils; a Windows, el Monitor de recursos o Process Explorer.

## 2.3 Transicions d'estat

```text
              admès                assignat
   nou ─────────────► preparat ─────────────► executant ─────► acabat
                         ▲ ▲                     │  │
                         │ └──── temps esgotat ──┘  │ espera un recurs
                         │                          ▼
                         └──── recurs a punt ──── bloquejat
```

| Transició | Causa |
| --- | --- |
| Preparat → executant | El planificador li dona la CPU |
| Executant → preparat | S'ha acabat el seu torn |
| Executant → bloquejat | Demana una lectura de disc o de xarxa |
| Bloquejat → preparat | La dada ja hi és |

Un procés **no** passa de bloquejat a executant directament: torna a la cua.

### Estats a Linux

| Lletra | Estat |
| --- | --- |
| `R` | Executant o preparat |
| `S` | Espera interrompible |
| `D` | Espera **no** interrompible, normalment disc o xarxa |
| `T` | Aturat |
| `Z` | Zombi |
| `I` | Fil del nucli inactiu |

Un procés en `D` no es pot matar fins que respon el dispositiu. Molts en `D` indiquen un problema d'emmagatzematge.

### Interrupcions i excepcions

El nucli recupera el control gràcies a:

| | Origen | Exemple |
| --- | --- | --- |
| **Interrupció** de maquinari | Dispositiu, asíncrona | Ha arribat un paquet |
| **Excepció** | La mateixa instrucció, síncrona | Divisió per zero, fallada de pàgina |
| **Crida al sistema** | El programa ho demana | Obrir un fitxer |

El **rellotge** interromp periòdicament i permet repartir la CPU encara que un programa no la vulgui deixar. Una **fallada de pàgina** no és sempre un error: pot ser que la pàgina s'hagi de portar del disc.

El canvi d'un procés a un altre és el **canvi de context**: es desen els registres d'un i es carreguen els de l'altre. Té un cost.

## 2.4 Prioritats

El **planificador** decideix qui fa servir la CPU i quant de temps.

| Algorisme | Idea | Inconvenient |
| --- | --- | --- |
| **Primer a arribar** (FCFS) | Per ordre | Un de llarg fa esperar tothom |
| **El més curt primer** (SJF) | Minimitza l'espera | No se sap quant durarà |
| **Torn rotatori** (*round robin*) | Un tros de temps cadascú | Molts canvis si el tros és petit |
| **Prioritats** | El més important primer | Inanició |
| **Repartiment just** | Temps proporcional al pes | És el que fa Linux |

La planificació pot ser **apropiativa** (el sistema pot treure la CPU) o **cooperativa**. Tots els sistemes actuals són apropiatius.

### A la pràctica

| | Linux | Windows |
| --- | --- | --- |
| Escala | ***Nice***: de −20 (més prioritat) a 19 (menys) | Sis classes, d'*Idle* a *Realtime* |
| Iniciar | `nice -n 10 ordre` | `start /low ordre` |
| Canviar | `renice 5 -p 1234` | `(Get-Process -Id 1234).PriorityClass = 'BelowNormal'` |
| Disc | `ionice` | — |

Un usuari només pot **baixar** la prioritat. Pujar-la exigeix privilegis.

!!! warning "Realtime no és «més ràpid»"
    Un procés amb prioritat de temps real pot deixar sense CPU el ratolí, la xarxa i el mateix sistema.

### Limitar

La prioritat reparteix; no limita. Per posar un **sostre** cal un altre mecanisme: `ulimit` per procés, o **cgroups** per grup (`MemoryMax`, `CPUQuota` a systemd).

## 2.5 Gestió dels processos del sistema. Línia d'ordres. Entorn gràfic

| Acció | Linux | PowerShell |
| --- | --- | --- |
| Llistar | `ps aux`, `pgrep -a nginx` | `Get-Process` |
| Arbre | `pstree -p` | `Get-CimInstance Win32_Process` |
| En directe | `top`, `htop` | Administrador de tasques |
| Fitxers oberts | `lsof -p 1234` | Process Explorer |
| Ports | `ss -tulpn` | `Get-NetTCPConnection` |
| Iniciar en segon pla | `ordre &` | `Start-Process` |
| Acabar | `kill 1234` | `Stop-Process -Id 1234` |

### Senyals

| Senyal | Núm. | Efecte |
| --- | --- | --- |
| `SIGHUP` | 1 | Molts dimonis recarreguen la configuració |
| `SIGINT` | 2 | El de Ctrl+C |
| `SIGKILL` | 9 | Mata **sense deixar tancar res** |
| `SIGTERM` | 15 | Demana que acabi ordenadament |
| `SIGSTOP`, `SIGCONT` | 19, 18 | Atura i continua |

Primer `SIGTERM`, espera, i només si no respon, `SIGKILL`: pot deixar fitxers a mitges o bloquejos.

### Treballs

`Ctrl+Z` atura, `bg` continua en segon pla, `fg` torna al davant i `jobs` llista. En tancar la sessió, els treballs reben `SIGHUP`. Per evitar-ho: `systemd-run`, `tmux` o `nohup`.

### Memòria

| Columna | Significat |
| --- | --- |
| **VSZ** | Memòria virtual reservada; sol ser molt més gran que la real |
| **RSS** | Memòria física; compta també la compartida |
| **PSS** | La compartida, repartida entre qui la fa servir |

La **càrrega mitjana** de Linux compta processos en execució, preparats **i** en espera de disc. Una càrrega de 4 en una màquina de 4 nuclis és plena ocupació; en una de 16, poca cosa.

### Entorn gràfic

Administrador de tasques i Monitor de recursos a Windows; Monitor del sistema a GNOME; Cockpit per web. **Process Explorer** mostra l'arbre, la signatura i les biblioteques.

## 2.6 Seqüència d'arrencada del sistema. Dimonis

```text
UEFI ──► carregador ──► nucli ──► primer procés ──► serveis ──► inici de sessió
```

| Etapa | Linux | Windows |
| --- | --- | --- |
| Carregador | GRUB | Windows Boot Manager |
| Nucli | `vmlinuz` i `initramfs` | `ntoskrnl.exe` |
| Primer procés d'usuari | `systemd` (PID 1) | `smss.exe` |
| Serveis | Unitats de systemd | `services.exe` |
| Sessió | `getty`, gestor gràfic | `winlogon.exe` |

L'**initramfs** és un petit sistema en memòria amb els controladors necessaris per muntar l'arrel.

### Dimonis i serveis

Un **dimoni** (Linux) o **servei** (Windows) s'executa sense sessió i espera peticions.

| Acció | systemd | PowerShell |
| --- | --- | --- |
| Estat | `systemctl status sshd` | `Get-Service sshd` |
| Engegar, aturar | `start`, `stop` | `Start-Service`, `Stop-Service` |
| A l'arrencada | `enable`, `disable` | `Set-Service -StartupType` |
| Registres | `journalctl -u sshd` | `Get-WinEvent` |

`enable` no engega el servei **ara**, i `start` no fa que arrenqui **després**. `enable --now` fa totes dues coses.

### Unitats de systemd

| Tipus | Gestiona |
| --- | --- |
| `.service` | Un servei |
| `.socket` | Engega el servei quan arriba una connexió |
| `.timer` | Tasques programades |
| `.target` | Un grup d'unitats (`multi-user`, `graphical`) |
| `.mount` | Un muntatge |

```ini title="/etc/systemd/system/avisos.service"
[Unit]
Description=Servei d'avisos
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=/usr/local/bin/avisos
User=avisos
Restart=on-failure
NoNewPrivileges=yes
ProtectSystem=strict

[Install]
WantedBy=multi-user.target
```

`After` marca l'**ordre**; `Wants` i `Requires`, la **dependència**. Són coses diferents, i sovint calen totes dues.

`systemd-analyze blame` mostra què triga més.

## Complements

### Processos no identificats

Un procés desconegut no és necessàriament maliciós. Es comprova:

| Pregunta | Linux | Windows |
| --- | --- | --- |
| D'on ve el fitxer? | `ls -l /proc/1234/exe` | Propietat `Path` |
| De quin paquet és? | `dpkg -S`, `rpm -qf` | Signatura digital |
| Qui l'ha iniciat? | PPID | Procés pare |
| Amb qui parla? | `ss -tp` | `Get-NetTCPConnection` |
| Com arrenca? | Unitats, cron | Serveis, tasques, Autoruns |

Senyals de sospita: s'executa des de `/tmp` o `AppData`, té un nom gairebé igual al d'un altre (`svch0st`), el fitxer s'ha esborrat o el pare no és l'habitual.

Si ho sembla: **aïllar** l'equip, capturar evidències i **després** aturar-lo. Matar-lo primer pot fer perdre la informació.

### Documentar la normalitat

Una llista dels processos habituals d'un servidor acabat d'instal·lar, amb usuari, ports i dependències, és la **línia de base**. Sense ella, no es pot saber què sobra.

## Aprofundiment

Les sortides són reals, d'una màquina Linux de dos nuclis.

### Un zombi, en directe

Un programa crea un fill que acaba de seguida, i el pare no en recull el codi:

```text
  PID  PPID STAT COMMAND
 2211  2204 S    pare
 2212  2211 Z    pare
$ kill -9 2212
$ ps …
 2212  2211 Z    pare        ← continua igual
```

El `kill -9` no fa **res**: el procés ja és mort i només en queda la fitxa. Quan acaba el pare (2211), el PID 1 l'hereta i la neteja. Un zombi no gasta CPU ni memòria; mil zombis indiquen un **pare mal programat** i poden esgotar els PID.

### Dos fils i un comptador

Dos fils sumen un milió cadascun a la mateixa variable. El resultat hauria de ser 2 000 000:

| | 1a execució | 2a | 3a |
| --- | --- | --- | --- |
| Sense protecció | 1 081 375 | 1 006 528 | 1 017 227 |
| Amb *mutex* | 2 000 000 | 2 000 000 | 2 000 000 |

Sumar són **tres** passos: llegir, incrementar i escriure. Si dos fils llegeixen el mateix valor, una de les sumes es perd. El pitjor és que el resultat **canvia cada cop** i que amb poques dades potser surt bé: és un error que passa les proves i apareix en producció.

### Què fa de debò el valor *nice*

Dos processos que només gasten CPU, obligats a compartir **un sol nucli**:

```text
  PID  NI %CPU
 2243   0 90.0
 2244  10  9.6
```

La diferència de 10 punts dona aproximadament **deu vegades menys** CPU. Ara bé, si hi hagués un nucli lliure per a cada un, tots dos anirien al 100 %: *nice* **reparteix quan hi ha competència**, no limita.

| Vull… | Eina |
| --- | --- |
| Que la còpia de seguretat no molesti | `nice -n 19 ionice -c 3` |
| Que no passi mai de mig nucli | `CPUQuota=50%` (cgroup) |
| Que no es mengi la memòria | `MemoryMax=1G` |
| Provar-ho sense crear cap servei | `systemd-run --scope -p CPUQuota=50% ordre` |

### SIGTERM i SIGKILL, comparats

Un guió crea un fitxer de bloqueig i té previst esborrar-lo en acabar:

```bash
trap 'echo "SIGTERM: tanco i esborro el bloqueig"; rm -f d.lock; exit 0' TERM
```

| Senyal | Què fa | Codi | Bloqueig |
| --- | --- | --- | --- |
| `kill PID` | Escriu el missatge i neteja | 0 | Esborrat |
| `kill -9 PID` | Res: mor a l'instant | **137** | **Continua allà** |

137 és 128 + 9: un codi superior a 128 vol dir «mort per un senyal». 143 (128 + 15) és un SIGTERM sense tractar, i un **137 que ningú ha enviat** acostuma a ser el nucli, que ha matat el procés per falta de memòria (*OOM killer*). Es confirma amb `journalctl -k | grep -i oom`.

### Els límits, vistos per l'aplicació

```text
$ ulimit -n 10          # com a molt, 10 fitxers oberts
$ python3 programa.py
OSError: [Errno 24] Too many open files: '/etc/hostname'
```

*Too many open files* és un clàssic en servidors web i bases de dades: cada connexió és un fitxer obert. En un servei de systemd es canvia amb `LimitNOFILE=`, no amb `ulimit`. Abans de pujar el límit, cal mirar `ls /proc/PID/fd | wc -l` al llarg del temps: si no para de créixer, l'aplicació **no tanca** el que obre.

### Un servidor lent: el mètode

| Pas | Ordre | Si surt malament |
| --- | --- | --- |
| 1. Càrrega i nuclis | `uptime`, `nproc` | Càrrega per sobre dels nuclis: hi ha cua |
| 2. CPU o disc? | `vmstat 1 5` | Columna `r` alta: CPU. Columna `b` alta i `wa`: disc |
| 3. Qui? | `ps -eo pid,stat,pcpu,pmem,comm --sort=-pcpu`, i buscar `D` | Identificar el procés |
| 4. Memòria | `free -h`, columnes `si` i `so` de `vmstat` | Intercanvi continu: falta memòria |
| 5. Què ha canviat? | `journalctl --since`, `systemctl list-timers` | Actualització, còpia, pic d'ús |

Es mira **primer** i s'actua després. Reiniciar esborra les proves i, si la causa és una tasca programada, el problema tornarà a la mateixa hora.

### Per què no arrenca un servei

`systemctl status` ho diu gairebé tot si se sap llegir el codi:

| Missatge | Significat |
| --- | --- |
| `status=203/EXEC` | No s'ha pogut executar: ruta equivocada, sense permís o intèrpret inexistent |
| `status=217/USER` | L'usuari de `User=` no existeix |
| `status=226/NAMESPACE` | Una restricció (`ReadWritePaths`…) apunta a un directori que no hi és |
| `code=killed, signal=KILL` | OOM, o `TimeoutStopSec` esgotat |
| `Start request repeated too quickly` | S'ha reiniciat massa vegades; corregir la causa i fer `systemctl reset-failed` |

Després d'editar una unitat cal `systemctl daemon-reload`. I abans d'engegar-la, `systemd-analyze verify unitat.service`.

## Exercicis resolts

??? example "1. Calcular el temps d'espera"
    Tres processos arriben alhora: A necessita 8 ms, B 4 ms i C 2 ms. Compara l'espera mitjana amb FCFS (ordre A, B, C), SJF i torn rotatori de 2 ms.

    **FCFS:** esperen 0, 8 i 12 → mitjana **6,7 ms**. **SJF** (C, B, A): 0, 2 i 6 → **2,7 ms**. **Rotatori:** A(0–2) B(2–4) C(4–6) A(6–8) B(8–10) A(10–14). Acaben a 14, 10 i 6; l'espera és el final menys la CPU: 6, 6 i 4 → **5,3 ms**. SJF guanya, però s'ha de conèixer el futur; el rotatori fa que **tothom** comenci aviat.

??? example "2. Interpretar un `ps`"
    ```text
    USER     PID  PPID STAT %CPU COMMAND
    www-data 812     1 Ss    0.1 /usr/sbin/apache2
    www-data 4410  812 R    98.7 /tmp/.x/kworker
    root     95      2 I     0.0 [kworker/0:1]
    ```

    Què crida l'atenció?

    El 4410. Els `kworker` de debò són fils del nucli: van entre claudàtors, són de `root` i el pare és el PID 2. Aquest és un fitxer de `/tmp/.x`, fill del servidor web i gasta tota la CPU: probablement un miner que ha entrat per l'aplicació. S'aïlla, es capturen evidències (`/proc/4410/exe`, connexions) i després s'atura. El problema **de fons** és la web.

??? example "3. After i Requires"
    El servei `app` necessita la base de dades i sovint falla en arrencar la màquina, però engegat a mà va bé. A la unitat hi ha `Requires=mariadb.service`. Què falta?

    `After=mariadb.service`. Sense, systemd engega tots dos **alhora**. I si la base triga a acceptar connexions encara pot fallar: `Restart=on-failure` amb `RestartSec=5` ho cobreix.

??? example "4. Matar per nom"
    Un company proposa `pkill python` per aturar un guió encallat en un servidor compartit. Què li dius?

    Que en pot aturar d'altres: serveis i eines del sistema també són Python. Primer `pgrep -af python`, triar el PID, comprovar-ne el propietari i l'ordre completa, i `kill` només a aquell.

## Preguntes de repàs

??? question "Com es mata un zombi?"
    No es pot: ja és mort. Cal que el pare en reculli el codi de sortida o que el pare acabi.

??? question "Per què un procés no passa de bloquejat a executant directament?"
    Perquè quan arriba el recurs torna a la cua de preparats i ha d'esperar que el planificador li doni la CPU.

??? question "Un servidor va lent, la CPU és al 10 % i la càrrega és de 40. Què sospites?"
    Molts processos esperant disc o xarxa, en estat `D`.

??? question "Fas `systemctl enable nginx` i el web no respon. Per què?"
    `enable` només l'activa per a la propera arrencada. Falta `start` o `--now`.

??? question "Quin perill té `kill -9`?"
    El procés no pot desar ni tancar res: fitxers a mitges, bloquejos i dades corruptes.

??? question "Què guanya una aplicació amb fils i què hi arrisca?"
    Compartir memòria i crear-los de pressa; però una fallada pot tombar tot el procés i hi pot haver condicions de carrera.
