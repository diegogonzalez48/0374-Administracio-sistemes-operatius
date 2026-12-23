# 3. Informació del sistema

!!! abstract "Resultat d'aprenentatge"
    **RA2.** Administra processos del sistema descrivint-los i aplicant criteris de seguretat i eficiència.

    A la pràctica: Guia del laboratori · [A1](../a1-infraestructura-arrencada.md) i [A2](../a2-processos.md).

## 3.1 Estructura de directoris

### Linux

Un **sol arbre** que comença a `/`. Els discos es **munten** en un directori. L'organització segueix l'estàndard **FHS**.

| Directori | Contingut |
| --- | --- |
| `/etc` | Configuració del sistema, en text |
| `/usr` | Programes i biblioteques instal·lats per paquets |
| `/usr/local` | Programes instal·lats a mà |
| `/var` | Dades que canvien: registres, cues, bases |
| `/var/log` | Registres |
| `/home` | Fitxers dels usuaris |
| `/root` | Fitxers de l'administrador |
| `/srv` | Dades que serveix l'equip |
| `/opt` | Programes de tercers |
| `/tmp` | Temporals; es buiden |
| `/run` | Estat des de l'arrencada, en memòria |
| `/boot` | Nucli i carregador |
| `/dev`, `/proc`, `/sys` | **Virtuals**: no són al disc |

`/bin`, `/sbin` i `/lib` avui són enllaços a `/usr`.

### Windows

Un arbre **per unitat** (`C:`, `D:`).

| Directori o variable | Contingut |
| --- | --- |
| `C:\Windows` (`%SystemRoot%`) | Sistema |
| `C:\Windows\System32` | Executables i biblioteques de **64 bits** |
| `C:\Windows\SysWOW64` | Els de **32 bits** |
| `C:\Program Files` | Aplicacions |
| `C:\ProgramData` | Dades d'aplicacions, comunes |
| `C:\Users\berta` (`%USERPROFILE%`) | Perfil de l'usuari |
| `AppData\Roaming` i `Local` | Configuració: la primera segueix l'usuari en un domini |
| `C:\Windows\System32\config` | Fitxers del **registre** |
| `C:\Windows\System32\winevt\Logs` | Registres d'esdeveniments |

### Diferències

| | Linux | Windows |
| --- | --- | --- |
| Separador | `/` | `\` |
| Majúscules | Diferents | Iguals |
| Configuració | Fitxers de text a `/etc` | Sobretot el **registre** |
| Ocults | El nom comença per punt | Un atribut |
| Executable | Pel permís | Per l'extensió |

### El registre de Windows

Una base de dades jeràrquica amb claus i valors:

| Branca | Conté |
| --- | --- |
| `HKEY_LOCAL_MACHINE` (HKLM) | L'equip |
| `HKEY_CURRENT_USER` (HKCU) | L'usuari actual |
| `HKEY_USERS` | Tots els perfils carregats |
| `HKEY_CLASSES_ROOT` | Associacions de fitxers |
| `HKEY_CURRENT_CONFIG` | Maquinari actual |

S'exporta la clau abans de tocar-la, i sempre que es pugui es fa amb una directiva.

## 3.2 Cerca d'informació del sistema. Ordres. Eines gràfiques

| Pregunta | Linux | PowerShell |
| --- | --- | --- |
| Quin sistema? | `hostnamectl`, `cat /etc/os-release` | `Get-ComputerInfo` |
| Quin nucli? | `uname -r` | `[Environment]::OSVersion` |
| CPU | `lscpu` | `Get-CimInstance Win32_Processor` |
| Memòria | `free -h` | `Get-CimInstance Win32_PhysicalMemory` |
| Discos | `lsblk -f`, `df -h` | `Get-PhysicalDisk`, `Get-Volume` |
| PCI i USB | `lspci`, `lsusb` | `Get-PnpDevice` |
| Xarxa | `ip address`, `ip route` | `Get-NetIPConfiguration` |
| Temps engegat | `uptime` | `(Get-Uptime)` |
| Programari | `apt list --installed`, `dnf list installed` | `winget list` |
| Actualitzacions | `apt list --upgradable` | `Get-HotFix` |
| Qui hi ha | `who`, `last` | `quser` |

### Cercar fitxers

```bash title="Linux"
find /var/log -name '*.log' -mtime -1 -size +10M
grep -rn 'PermitRootLogin' /etc/ssh/
```

```powershell title="Windows"
Get-ChildItem C:\Dades -Recurse -Filter *.log |
  Where-Object LastWriteTime -gt (Get-Date).AddDays(-1)
Select-String -Path C:\Dades\*.log -Pattern 'error'
```

| Eina | Cerca | Característica |
| --- | --- | --- |
| `find` | Al disc | Actual, més lenta |
| `locate` | En un índex | Immediata, pot estar desfasada |
| `which`, `Get-Command` | Ordres | — |
| `man -k`, `Get-Help` | Documentació | — |

### Registres

| | Linux | Windows |
| --- | --- | --- |
| On | Diari de systemd i `/var/log` | Visor d'esdeveniments |
| Consultar | `journalctl -p err -b` | `Get-WinEvent` |
| Nivells | De 0 (`emerg`) a 7 (`debug`) | Crític, error, advertiment, informació |

```bash
journalctl -u nginx --since "1 hour ago" -p warning
```

```powershell
Get-WinEvent -FilterHashtable @{LogName='System'; Level=1,2; StartTime=(Get-Date).AddHours(-1)}
```

Filtrar **a l'origen** (`-FilterHashtable`) és molt més ràpid que portar-ho tot i filtrar amb `Where-Object`.

### Eines gràfiques

| Eina | Sistema |
| --- | --- |
| Informació del sistema (`msinfo32`) | Windows |
| Administrador de dispositius | Windows |
| Monitor de rendiment | Windows |
| Windows Admin Center | Windows, per web |
| **Cockpit** | Linux, per web |

### Interpretar

- **Memòria «plena»** a Linux no és un problema: el nucli l'aprofita per a la cau. La columna que importa és `available`.
- Un disc pot estar **ple d'inodes** i tenir espai (`df -i`).
- Un fitxer esborrat però **obert** continua ocupant espai fins que el procés el tanca (`lsof +L1`).

## 3.3 Sistema de fitxers virtual

El terme té dos sentits, i tots dos són importants.

### La capa VFS

El **VFS** (*Virtual File System*) és una capa del nucli que ofereix **les mateixes operacions** (obrir, llegir, escriure) per a qualsevol sistema de fitxers.

```text
   programa: open(), read(), write()
                │
              VFS
   ┌──────┬─────┴─────┬───────┐
  ext4   XFS         NFS     proc
```

Per això `cat` funciona igual amb un fitxer del disc, un de la xarxa o un de virtual. Elements:

| Element | Representa |
| --- | --- |
| **Superbloc** | Un sistema de fitxers muntat |
| **Inode** | Un fitxer: permisos, dates, blocs. **No** el nom |
| **Dentry** | La relació entre un nom i un inode |
| **Fitxer** | Un fitxer obert per un procés |

Com que el nom és a part, un inode pot tenir **diversos noms** (enllaços durs).

### Sistemes de fitxers virtuals

Semblen fitxers però **es generen en llegir-los**: no ocupen disc.

| Muntatge | Tipus | Conté |
| --- | --- | --- |
| `/proc` | procfs | Processos i estat del nucli |
| `/sys` | sysfs | Dispositius i controladors |
| `/dev` | devtmpfs | Dispositius |
| `/run`, `/dev/shm` | tmpfs | Fitxers en memòria |
| `/sys/fs/cgroup` | cgroup2 | Límits de recursos |

### `/proc`: els processos com a fitxers

Cada procés té un directori amb el seu PID:

| Fitxer | Informació |
| --- | --- |
| `/proc/PID/cmdline` | Ordre completa |
| `/proc/PID/exe` | Enllaç a l'executable |
| `/proc/PID/cwd` | Directori de treball |
| `/proc/PID/fd/` | Fitxers oberts |
| `/proc/PID/status` | Estat, usuari, memòria |
| `/proc/PID/environ` | Variables d'entorn |
| `/proc/PID/limits` | Límits |

`ps` i `top` no fan màgia: llegeixen `/proc`.

!!! warning "Secrets a la vista"
    Una contrasenya escrita com a argument surt a `cmdline`, que qualsevol usuari pot llegir. S'ha de passar per un fitxer amb permisos o per l'entrada estàndard.

### Estat i ajust del nucli

| Fitxer | Contingut |
| --- | --- |
| `/proc/cpuinfo`, `/proc/meminfo` | CPU i memòria |
| `/proc/loadavg` | Càrrega |
| `/proc/mounts` | Muntatges |
| `/proc/sys/` | **Paràmetres que es poden canviar** |

```bash
sysctl net.ipv4.ip_forward                 # llegir
sudo sysctl -w net.ipv4.ip_forward=1       # canviar fins al reinici
echo 'net.ipv4.ip_forward = 1' | sudo tee /etc/sysctl.d/90-encaminador.conf   # permanent
```

### I a Windows?

No té `/proc`. La informació s'obté amb **CIM/WMI**, comptadors de rendiment i API. PowerShell ofereix una idea semblant amb els **proveïdors**, que presenten altres coses com si fossin unitats:

```powershell
Get-ChildItem HKLM:\SOFTWARE      # registre
Get-ChildItem Cert:\LocalMachine  # certificats
Get-ChildItem Env:                # variables d'entorn
```

## Complements

### Recollir informació de manera repetible

Una fitxa de servidor feta amb un guió és millor que una de feta a mà: sempre té els mateixos camps i es pot comparar amb la del mes passat.

```bash
{ hostnamectl; lscpu | head -n 15; free -h; lsblk -f; ss -tulpn; } > "fitxa-$(hostname)-$(date +%F).txt"
```

| Camp | Per què |
| --- | --- |
| Sistema i versió | Saber fins quan té suport |
| Recursos | Planificar |
| Serveis i ports | Detectar el que sobra |
| Usuaris amb privilegis | Revisar |
| Còpies | Saber què es pot recuperar |

## Preguntes de repàs

??? question "Quin directori copiaries per guardar la configuració d'un servidor Linux?"
    `/etc`, i també les dades de `/srv`, `/var` i `/home` segons el servei.

??? question "Quina diferència hi ha entre `System32` i `SysWOW64`?"
    El primer conté els fitxers de 64 bits i el segon els de 32, tot i que els noms facin pensar el contrari.

??? question "`free` diu que queden 200 MB lliures de 16 GB. Cal més memòria?"
    No necessàriament: mira la columna `available`. La cau es pot alliberar quan cal.

??? question "`df` diu que el disc és ple, però `du` no troba els fitxers. Què pot ser?"
    Un fitxer esborrat que encara té obert un procés. Es veu amb `lsof +L1`.

??? question "Quant ocupa `/proc` al disc?"
    Res: el nucli en genera el contingut quan es llegeix.

??? question "Per què un inode no conté el nom del fitxer?"
    Perquè el nom és al directori. Així un mateix fitxer pot tenir diversos noms.

??? question "Has canviat un paràmetre amb `sysctl -w` i després de reiniciar ha tornat enrere. Què faltava?"
    Escriure'l en un fitxer a `/etc/sysctl.d/`.
