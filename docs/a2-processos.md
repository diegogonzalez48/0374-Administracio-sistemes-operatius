# A2 · Processos i serveis del sistema

> **RA2.** Administra processos del sistema descrivint-los i aplicant criteris de seguretat i eficiència.

!!! abstract "A2 · Processos i serveis (9 h, setmanes 4–6)"
    - **Pt2.1** Control de processos a Linux i Windows: treballs, prioritats, senyals, `/proc/<PID>`.
    - **Pt2.2** Serveis: `systemctl`, una unitat pròpia, `journalctl`; serveis de Windows.
    - **Pt2.3** Repte: identificar i aturar un procés desconegut.
    - **D2** Processos i serveis habituals de cada servidor.

## 1. Què és un procés

Un **programa** és un fitxer executable al disc. Un **procés** és un programa en execució: codi carregat a la
memòria més tot l'estat que el sistema necessita per executar-lo i aturar-lo en qualsevol moment.

El nucli guarda aquest estat al **PCB** (*Process Control Block*; a Linux, l'estructura `task_struct`):

| Camp del PCB | Exemple |
| --- | --- |
| Identificador | **PID** (procés) i **PPID** (procés pare) |
| Estat | En execució, preparat, bloquejat… |
| Context de CPU | Comptador de programa, registres |
| Memòria | Taules de pàgines, segments de codi, dades i pila |
| Credencials | UID/GID (Linux), testimoni d'accés amb SID (Windows) |
| Fitxers oberts | Descriptors (`/proc/<PID>/fd`) |
| Planificació | Prioritat, temps de CPU consumit |

Cada procés neix d'un altre: a Linux amb `fork()` (còpia del pare) i `exec()` (carrega un altre programa); a
Windows amb `CreateProcess()`. Per això els processos formen un **arbre** (`pstree`), amb `systemd` (PID 1) a
l'arrel a Linux.

### 1.1 Tipus de processos

| Tipus | Característiques | Exemples |
| --- | --- | --- |
| Interactius | Associats a un terminal o una sessió; esperen l'usuari | `bash`, `vim`, `explorer.exe` |
| Per lots (*batch*) | S'executen sense interacció, sovint programats | Una còpia de seguretat de `cron` (A7) |
| Dimonis / serveis | En segon pla, sense terminal, arrencats pel sistema | `sshd`, `cupsd`, `sssd`; a Windows, serveis dins de `svchost.exe` |

### 1.2 Procés, fil i treball

| Concepte | Definició | Com es veu |
| --- | --- | --- |
| **Procés** | Unitat de propietat de recursos: espai de memòria propi, fitxers, credencials | `ps -e`, Gestor de tasques |
| **Fil** (*thread*) | Unitat d'execució dins d'un procés. Els fils comparteixen memòria i fitxers però tenen pila i registres propis | `ps -eLf` (columna LWP), `top -H`, `/proc/<PID>/task/`; a Windows, columna *Threads* |
| **Treball** (*job*) | Concepte de l'intèrpret d'ordres: un o més processos (una canonada) llançats des d'una sessió, en primer o segon pla | `jobs`, `fg`, `bg`; a PowerShell, `Start-Job`, `Get-Job` |

Crear un fil és molt més barat que crear un procés i la comunicació entre fils és directa (memòria compartida),
però un error en un fil pot fer caure tot el procés.

## 2. Estats i transicions

```text
                     planificador
   nou ──▶ PREPARAT ◀──────────────▶ EN EXECUCIÓ ──▶ acabat (zombi fins que el pare en recull l'estat)
              ▲      expropiació /         │
              │      fi del quàntum        │ espera E/S o un esdeveniment
              │                            ▼
              └──────── esdeveniment ─── BLOQUEJAT
```

A Linux, `ps` i `top` mostren l'estat amb una lletra:

| Codi | Estat | Significat |
| --- | --- | --- |
| `R` | *Running / runnable* | En execució o a la cua de preparats |
| `S` | *Interruptible sleep* | Esperant un esdeveniment (la majoria dels processos) |
| `D` | *Uninterruptible sleep* | Esperant E/S de disc o de xarxa; no respon ni a `SIGKILL` (un NFS penjat en deixa molts) |
| `T` | *Stopped* | Aturat per un senyal (`Ctrl+Z`, `SIGSTOP`) o en depuració |
| `Z` | *Zombie* | Ha acabat però el pare encara no ha recollit el codi de sortida (`wait()`) |
| `I` | *Idle* | Fil del nucli inactiu |

Un **zombi** no consumeix CPU ni memòria, només una entrada de la taula de processos; si se n'acumulen, el
problema és el pare. Un **orfe** és un procés el pare del qual ha acabat: l'adopta `systemd`.

## 3. Interrupcions, excepcions i crides al sistema

El processador no executa només el codi d'un procés: cal reaccionar a esdeveniments. Hi ha tres mecanismes:

| Mecanisme | Origen | Síncron? | Exemples |
| --- | --- | --- | --- |
| **Interrupció de maquinari (IRQ)** | Un dispositiu extern a la CPU | No (arriba en qualsevol moment) | La targeta de xarxa ha rebut un paquet, el disc ha acabat una lectura, el rellotge marca el final del quàntum |
| **Excepció** | La mateixa CPU en executar una instrucció | Sí | Divisió per zero, fallada de pàgina (*page fault*), instrucció il·legal (com executar AVX2 en un Opteron) |
| **Crida al sistema** (*trap*) | El programa demana un servei al nucli de manera voluntària | Sí | `read()`, `fork()`, `open()` |

En tots tres casos la CPU desa el context, passa a mode nucli i executa la rutina de servei corresponent. Les
interrupcions del rellotge són les que permeten al planificador **expropiar** la CPU a un procés i donar-la a un altre.

```bash
$ cat /proc/interrupts | head       # comptador d'IRQ per CPU i dispositiu
$ vmstat 1 5                        # columnes in (interrupcions/s) i cs (canvis de context/s)
```

A Windows, el Monitor de rendiment (`perfmon`) té els comptadors *Processor → Interrupts/sec* i *% Interrupt Time*.

## 4. Planificació i prioritats

El planificador decideix quin procés preparat fa servir cada CPU. A Linux, els processos normals tenen un valor
**nice** de **−20** (més prioritat) a **+19** (menys prioritat); per defecte 0. Només root pot baixar el nice.

```bash
$ nice -n 10 tar czf /tmp/copia.tgz /srv     # llança amb menys prioritat
$ ps -o pid,ni,pri,cmd -p 4321
# renice -n -5 -p 4321                       # canvia la prioritat d'un procés en marxa
# renice -n 5 -u backup                      # tots els processos d'un usuari
```

A Windows hi ha **classes de prioritat**: *Idle (Baixa)*, *Below Normal*, *Normal*, *Above Normal*, *High*
(*Alta*) i *Realtime* (*Temps real*, perillós: pot deixar el sistema sense resposta).

```powershell
PS> $p = Get-Process -Name notepad
PS> $p.PriorityClass = 'BelowNormal'
PS> Start-Process robocopy -ArgumentList 'C:\dades','\\alma01\copia','/MIR' -WindowStyle Hidden
```

## 5. Gestió de processos

### 5.1 Linux: observar

```bash
$ ps aux                         # tots els processos (estil BSD): USER PID %CPU %MEM VSZ RSS TTY STAT START TIME COMMAND
$ ps -ef --forest                # estil System V amb arbre: UID PID PPID ...
$ ps -eo pid,ppid,user,stat,ni,%cpu,%mem,cmd --sort=-%cpu | head
$ pstree -p                      # arbre amb PID
$ pgrep -a sshd                  # PID i línia d'ordres dels processos que coincideixen
$ top                            # interactiu: P (CPU), M (memòria), k (matar), r (renice), H (fils)
$ htop                           # versió millorada, amb arbre (F5) i filtres (F4)
```

### 5.2 Linux: treballs en primer i segon pla

```bash
$ sleep 600 &                    # en segon pla: [1] 5123
$ jobs -l                        # treballs de la sessió actual
$ fg %1                          # al primer pla
^Z                               # Ctrl+Z: atura (SIGTSTP) → estat T
$ bg %1                          # continua en segon pla
$ nohup ./copia.sh &> copia.log &  # sobreviu al tancament del terminal (ignora SIGHUP)
$ disown %1                      # el treu de la llista de treballs de l'intèrpret
```

### 5.3 Linux: senyals

Un **senyal** és una notificació asíncrona a un procés. El procés pot capturar-lo, ignorar-lo o deixar
l'acció per defecte, excepte `SIGKILL` i `SIGSTOP`, que no es poden capturar.

| Senyal | Núm. | Acció per defecte | Ús habitual |
| --- | --- | --- | --- |
| `SIGHUP` | 1 | Acabar | S'ha tancat el terminal; molts dimonis el fan servir per **rellegir la configuració** |
| `SIGINT` | 2 | Acabar | `Ctrl+C` |
| `SIGKILL` | 9 | Acabar (no es pot capturar) | Últim recurs: no deixa netejar fitxers temporals ni bloquejos |
| `SIGTERM` | 15 | Acabar | **Petició educada** d'acabar; és el senyal per defecte de `kill` |
| `SIGSTOP` / `SIGCONT` | 19 / 18 | Aturar / continuar | Pausar un procés |

```bash
$ kill 5123                      # SIGTERM
$ kill -HUP $(pgrep -o sshd)     # recarrega la configuració del dimoni
$ kill -9 5123                   # només si no respon a SIGTERM
$ pkill -u alumne1 sleep         # per nom i usuari
$ killall -s TERM firefox
```

!!! tip "Ordre correcte"
    Primer `SIGTERM` (15), espera uns segons, i només llavors `SIGKILL` (9). Un `kill -9` directe pot deixar
    fitxers a mig escriure.

### 5.4 Windows

| Eina | Ús |
| --- | --- |
| Gestor de tasques (`taskmgr`) | Processos, detalls (PID, usuari, prioritat), serveis, rendiment |
| Monitor de recursos (`resmon`) | CPU, memòria, disc i xarxa per procés; identificadors oberts i ports |
| Process Explorer (Sysinternals) | Arbre de processos, signatura digital, DLL, comprovació a VirusTotal |
| `tasklist` / `taskkill` | Línia d'ordres clàssica |

```powershell
PS> Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 Id,ProcessName,CPU,WS
PS> Get-Process -Id 4321 | Select-Object Id,ProcessName,Path,StartTime,Threads
PS> Get-CimInstance Win32_Process -Filter "ProcessId=4321" | Select-Object ProcessId,ParentProcessId,CommandLine
PS> Stop-Process -Id 4321                       # equivalent a acabar la tasca
PS> Stop-Process -Name notepad -Force
PS> taskkill /PID 4321 /T /F                    # /T: també els fills
```

## 6. El sistema de fitxers `/proc/<PID>`

Cada procés té un directori a `/proc` amb el seu PID. És la manera de preguntar al nucli què és realment un procés,
independentment del nom que aparegui a `ps` (que el mateix procés pot falsejar).

| Entrada | Què conté |
| --- | --- |
| `/proc/<PID>/cmdline` | Línia d'ordres, amb els arguments separats per `\0` |
| `/proc/<PID>/exe` | Enllaç a l'executable real. Si l'han esborrat, mostra `(deleted)` |
| `/proc/<PID>/cwd` | Directori de treball |
| `/proc/<PID>/fd/` | Descriptors de fitxers oberts (fitxers, sòcols, canonades) |
| `/proc/<PID>/status` | Nom, estat, PPID, UID/GID, memòria, nombre de fils |
| `/proc/<PID>/environ` | Variables d'entorn |
| `/proc/<PID>/maps` | Regions de memòria i biblioteques carregades |
| `/proc/<PID>/task/` | Un subdirectori per cada fil |

```bash
$ PID=$(pgrep -o sshd)
$ tr '\0' ' ' < /proc/$PID/cmdline; echo
$ ls -l /proc/$PID/exe
# ls -l /proc/$PID/fd | head
$ grep -E 'Name|State|PPid|Uid|Threads' /proc/$PID/status
```

## 7. Serveis

### 7.1 systemd

```bash
$ systemctl status sshd                     # estat, PID principal, últimes línies del registre
# systemctl start|stop|restart|reload sshd
# systemctl enable --now cups               # arrencar ara i a cada inici
# systemctl disable bluetooth
# systemctl mask avahi-daemon               # impedeix que s'arrenqui, ni manualment ni per dependència
$ systemctl is-active sshd; systemctl is-enabled sshd
$ systemctl list-units --type=service --state=running
$ systemctl --failed
$ journalctl -u sshd --since "1 hour ago"
$ journalctl -f                             # seguiment en directe
```

Un servei propi es descriu amb un fitxer d'unitat a `/etc/systemd/system/` (els de paquet són a `/usr/lib/systemd/system/`):

```ini
# /etc/systemd/system/vigila-disc.service
[Unit]
Description=Vigilància de l'espai en disc
After=network-online.target

[Service]
Type=simple
User=monitor
ExecStart=/usr/local/bin/vigila-disc.sh
Restart=on-failure
RestartSec=10
# Opcions de confinament
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes

[Install]
WantedBy=multi-user.target
```

```bash
# systemctl daemon-reload
# systemctl enable --now vigila-disc.service
# systemctl kill -s KILL vigila-disc.service   # simula una fallada: amb Restart=on-failure torna a arrencar
$ systemd-analyze security vigila-disc.service
```

Sense `-s KILL`, `systemctl kill` envia `SIGTERM`: systemd ho considera un final net i, amb `Restart=on-failure`,
**no** torna a arrencar el servei. Amb `systemctl stop` tampoc, perquè és una aturada demanada.

Per modificar un servei de paquet sense tocar el fitxer original: `systemctl edit sshd` (crea un fitxer
*drop-in* a `/etc/systemd/system/sshd.service.d/override.conf`).

### 7.2 Windows

```powershell
PS> Get-Service | Where-Object Status -eq 'Running'
PS> Get-Service -Name Spooler | Select-Object Name,Status,StartType
PS> Set-Service -Name Spooler -StartupType Automatic
PS> Restart-Service -Name Spooler
PS> Get-CimInstance Win32_Service -Filter "Name='Spooler'" | Select-Object Name,ProcessId,PathName,StartName
PS> sc.exe qc Spooler                     # configuració, inclòs el compte del servei
```

Tipus d'inici: *Automatic*, *Automatic (Delayed Start)*, *Manual*, *Disabled*. Molts serveis comparteixen
procés dins de `svchost.exe`; `tasklist /svc` mostra quins serveis hi ha a cada un.

## 8. Processos no identificats: protocol d'actuació

Quan apareix un procés que no reconeixes (consumeix molta CPU, té un nom estrany, obre connexions), segueix un
protocol en lloc de matar-lo directament:

1. **Observar sense alterar.** Anota PID, usuari, hora d'inici, línia d'ordres i pare.
2. **Identificar l'executable real.** `ls -l /proc/<PID>/exe`; si diu `(deleted)`, és molt sospitós.
3. **Mirar què fa.** Connexions (`ss -tunap | grep <PID>`), fitxers oberts (`ls -l /proc/<PID>/fd`, `lsof -p <PID>`).
4. **Preservar evidències.** Copia l'executable (`cp /proc/<PID>/exe /root/evidencia.bin`), calcula'n el hash
   (`sha256sum`) i, si es pot, fes una instantània de la VM a Proxmox (amb memòria).
5. **Buscar com ha arribat i com persisteix.** Unitats de systemd noves, `crontab -l` de cada usuari,
   `/etc/cron.d`, `~/.ssh/authorized_keys` (vegeu A7).
6. **Aturar i desactivar.** `kill -STOP` per congelar, després `SIGTERM`/`SIGKILL`; desactiva el mecanisme d'arrencada.
7. **Informar.** Al responsable de seguretat, amb les evidències. Si cal, aïlla la VM de la xarxa.

A Windows, **Process Explorer** mostra si l'executable té signatura vàlida i el pot comprovar a VirusTotal;
**Autoruns** llista tot el que s'arrenca automàticament (serveis, claus `Run` del registre, tasques programades).

Aquest mateix procés, amb eines forenses (Volatility, bolcats de memòria), és el que fa C038 A7 (vegeu l'[Annex II](annex-c038.md)).

## 9. Comprovació

```bash
$ ps -eo pid,ppid,stat,ni,cmd | grep -E 'sleep|vigila'      # treballs i prioritats aplicats
$ systemctl status vigila-disc.service                     # el servei propi s'ha reiniciat sol
$ journalctl -u vigila-disc.service -n 20
PS> Get-Process -Id 4321 | Select-Object PriorityClass
PS> Get-Service Spooler | Select-Object Status,StartType
```

**D2:** taula dels processos i serveis habituals de cada servidor (nom, funció, procés pare, usuari, ports) i
informe del repte Pt2.3 amb les evidències de cada pas del protocol.

## Autoavaluació

??? question "Quina diferència hi ha entre un procés en estat S i un en estat D?"
    Tots dos esperen, però S espera un esdeveniment i es pot interrompre amb un senyal; D espera una operació
    d'E/S del nucli i no respon a cap senyal, ni a `SIGKILL`, fins que l'operació acaba.

??? question "Per què `kill -9` hauria de ser l'últim recurs?"
    Perquè el procés no pot capturar `SIGKILL` i no té ocasió de tancar fitxers, alliberar bloquejos ni esborrar
    temporals. `SIGTERM` li permet acabar de manera ordenada.

??? question "Una interrupció de rellotge és una interrupció de maquinari o una excepció?"
    De maquinari: la genera un dispositiu extern a la unitat d'execució (el temporitzador) de manera asíncrona.
    Les excepcions les provoca la mateixa instrucció que s'està executant.

??? question "Què indica que `/proc/<PID>/exe` acabi en `(deleted)`?"
    Que l'executable s'ha esborrat del disc mentre el procés continuava en marxa. És una tècnica habitual de
    programari maliciós per dificultar l'anàlisi; el contingut encara es pot copiar des de `/proc/<PID>/exe`.

??? question "Què fa `systemctl mask` que no fa `systemctl disable`?"
    `disable` només treu l'arrencada automàtica; el servei es pot iniciar a mà o per dependència. `mask` l'enllaça
    a `/dev/null` i n'impedeix qualsevol arrencada.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 2a Descriu el concepte de procés del sistema, tipus, estats i cicle de vida. | 1, 2 |
| 2b Utilitza interrupcions i excepcions per descriure els esdeveniments interns del processador. | 3 |
| 2c Diferencia entre procés, fil i treball. | 1.2 |
| 2d* Realitza tasques de creació, manipulació i acabament de processos (primer i segon pla, prioritats, senyals). | 4, 5 |
| 2e* Utilitza el sistema de fitxers com a mitjà lògic per al registre i identificació dels processos (`/proc/<PID>`). | 6 |
| 2f* Utilitza eines gràfiques i comandes per al control i seguiment dels processos del sistema. | 5, 7 |
| 2h* Pren mesures de seguretat davant l'aparició de processos no identificats. | 8 |
| 2i Documenta els processos habituals del sistema, la seva funció i la relació entre ells. | 9 |
