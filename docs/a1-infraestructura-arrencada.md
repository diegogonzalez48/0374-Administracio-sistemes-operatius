# A1 · Infraestructura del laboratori, arrencada i informació del sistema

> **RA2.** Administra processos del sistema descrivint-los i aplicant criteris de seguretat i eficiència.

!!! abstract "A1 · Infraestructura, arrencada i informació del sistema (9 h, setmanes 1–3)"
    - **Pt1.1** IPMI del SuperMicro: llapis FreeDOS amb Rufus, `IPMICFG.EXE`, accés per web i `ipmitool`.
    - **Pt1.2** Proxmox VE 9: ponts, emmagatzematge i màquines virtuals de servidor.
    - **Pt1.3** Seqüència d'arrencada i informació del sistema a Linux i Windows.
    - **D1** Inventari del laboratori i fitxa de cada servidor.

## 1. Arquitectura: hipervisor de tipus 1 i gestió fora de banda

Un **hipervisor de tipus 1** (*bare-metal*) s'executa directament sobre el maquinari i reparteix CPU, memòria,
disc i xarxa entre màquines virtuals. **Proxmox VE 9** és una distribució basada en **Debian 13** que combina
**KVM** (mòdul del nucli Linux que fa servir les extensions de virtualització de la CPU, AMD-V als Opteron) i
**QEMU** (emula el maquinari virtual: discos, targetes de xarxa, BIOS/UEFI). També gestiona contenidors **LXC**.

| Capa | Al nostre laboratori | Funció |
| --- | --- | --- |
| Maquinari | SuperMicro H8DGT-HF, 2× Opteron G34 | CPU, RAM, discos, NIC |
| Gestió fora de banda | BMC/IPMI | Control remot del maquinari, independent del sistema |
| Hipervisor | Proxmox VE 9 (Debian 13, KVM/QEMU) | Executa i administra les VM |
| Convidats | Windows Server 2025, AlmaLinux 10.3, Ubuntu 26.04 | Els servidors de l'organització simulada |

Una **VM** és un ordinador complet emulat (té el seu propi nucli); un **contenidor** (LXC, Docker) comparteix el
nucli de l'amfitrió i només aïlla processos, xarxa i sistema de fitxers.

## 2. Gestió fora de banda: IPMI

El **BMC** (*Baseboard Management Controller*) és un microcontrolador de la placa amb alimentació pròpia i port
de xarxa. Parla **IPMI 2.0** (*Intelligent Platform Management Interface*, 623/UDP, protocol RMCP+) i, als
servidors més nous, **Redfish** (API REST sobre HTTPS).

| Funció | Exemple |
| --- | --- |
| Control d'alimentació | Engegar, apagar, reiniciar en fred |
| Sensors i registre | Temperatures, ventiladors, tensions, *System Event Log* (SEL) |
| Consola remota | KVM sobre IP (pantalla, teclat i ratolí) i *Serial over LAN* (SOL) |
| Suports virtuals | Muntar una ISO remota com si fos un DVD |

### 2.1 Primera configuració amb FreeDOS i IPMICFG

Quan l'IPMI encara no té IP coneguda, es configura des del mateix servidor amb l'eina `IPMICFG` de SuperMicro:

1. Amb **Rufus**, crea un llapis USB arrencable amb **FreeDOS** (opció *Boot selection: FreeDOS*).
2. Copia-hi `IPMICFG.EXE` (paquet *IPMICFG* de la web de SuperMicro, versió DOS).
3. Arrenca el servidor des del llapis i executa:

```text
C:\> IPMICFG -dhcp off                 :: adreça estàtica
C:\> IPMICFG -m 10.0.99.10             :: IP de l'IPMI
C:\> IPMICFG -k 255.255.255.0          :: màscara
C:\> IPMICFG -g 10.0.99.1              :: passarel·la de la xarxa de gestió
C:\> IPMICFG -m                        :: mostra la configuració actual
C:\> IPMICFG -user list                :: usuaris (l'ADMIN per defecte sol ser l'ID 2)
C:\> IPMICFG -user setpwd 2 ********   :: canvia la contrasenya per defecte
```

!!! warning "Credencials per defecte i firmware antic"
    Les plaques d'aquesta generació surten de fàbrica amb l'usuari `ADMIN`/`ADMIN` i un firmware amb
    vulnerabilitats conegudes del protocol IPMI (vegeu l'[Annex II](annex-c038.md)). Per això: contrasenya nova
    el primer dia, xarxa de gestió aïllada i cap exposició a l'aula ni a internet.

### 2.2 Ús des de la xarxa de gestió

```bash
$ ipmitool -I lanplus -H 10.0.99.10 -U ADMIN -P '********' chassis status
$ ipmitool -I lanplus -H 10.0.99.10 -U ADMIN -P '********' power on
$ ipmitool -I lanplus -H 10.0.99.10 -U ADMIN -P '********' sdr list         # sensors
$ ipmitool -I lanplus -H 10.0.99.10 -U ADMIN -P '********' sel list         # registre d'esdeveniments
$ ipmitool -I lanplus -H 10.0.99.10 -U ADMIN -P '********' sol activate     # consola sèrie (sortir: ~.)
```

La interfície web del BMC (`https://10.0.99.10`) dona la consola KVM (en aquests models, sovint amb un visor Java).

## 3. Proxmox VE 9

### 3.1 Xarxa: ponts virtuals

Un **pont** (*bridge*) Linux és un commutador virtual dins de l'amfitrió. Les VM s'hi connecten com si fossin
equips d'un switch. La configuració és a `/etc/network/interfaces`:

```text
auto vmbr0
iface vmbr0 inet static
        address 192.168.150.10/24
        gateway 192.168.150.254
        bridge-ports eno1          # NIC física cap a l'aula
        bridge-stp off
        bridge-fd 0
        bridge-vlan-aware yes      # les VM poden anar a VLAN diferents (etiqueta per VM)
        bridge-vids 2-4094

auto vmbr1
iface vmbr1 inet manual
        bridge-ports none          # sense port físic: xarxa interna entre VM
        bridge-stp off
        bridge-fd 0
```

Aplica els canvis amb `ifreload -a`. A cada VM, *Hardware → Network Device* tria el pont i, si cal, el
**VLAN Tag** (per exemple, 10 per als servidors).

### 3.2 Emmagatzematge i ISO

- `local` (directori `/var/lib/vz`): ISO, plantilles i còpies de seguretat.
- `local-lvm` (LVM *thin*): discos de les VM, amb instantànies.
- Puja les ISO a *local → ISO Images*: Windows Server 2025, **AlmaLinux-10.3-x86_64_v2-dvd.iso**, Ubuntu 26.04 Server i `virtio-win.iso`.

### 3.3 Crear una VM des de la línia d'ordres

```bash
# qm create 121 --name alma01 --ostype l26 --cpu x86-64-v2-AES --cores 2 --memory 2048 \
    --scsihw virtio-scsi-single --scsi0 local-lvm:32 \
    --net0 virtio,bridge=vmbr0,tag=10 --agent enabled=1 \
    --cdrom local:iso/AlmaLinux-10.3-x86_64_v2-dvd.iso --boot order='scsi0;ide2'
# qm start 121
# qm list
# qm snapshot 121 base --description "Instal·lació neta"
```

Per a Windows Server 2025: `--ostype win11`, BIOS **OVMF** (UEFI) amb disc EFI i **TPM 2.0** virtual, i una
segona unitat de CD amb `virtio-win.iso` per carregar el controlador del disc durant la instal·lació.

### 3.4 Plantilles i clons

Una VM instal·lada i actualitzada es pot convertir en **plantilla** (`qm template 121`) i clonar-la
(`qm clone 121 122 --name ubu01 --full`). Abans, a Linux, buida l'identificador de màquina
(`truncate -s0 /etc/machine-id`) i, a Windows, generalitza amb `sysprep /generalize /oobe /shutdown`: si no, els
clons tindran el mateix identificador i el domini en rebutjarà algun.

## 4. Seqüència d'arrencada

### 4.1 Linux (AlmaLinux 10.3 i Ubuntu 26.04)

```text
UEFI (POST, NVRAM) ─▶ shimx64.efi ─▶ GRUB 2 ─▶ nucli vmlinuz + initramfs ─▶ systemd (PID 1) ─▶ default.target
```

| Fase | Què fa | On es configura |
| --- | --- | --- |
| UEFI | Prova el maquinari, llegeix les entrades d'arrencada de la NVRAM i carrega un `.efi` de la partició ESP (FAT32, `/boot/efi`) | `efibootmgr -v` |
| shim + GRUB 2 | *Secure Boot*: shim (signat per Microsoft) verifica GRUB; GRUB mostra el menú i carrega nucli i initramfs | `/etc/default/grub`, `grub2-mkconfig` (Alma) / `update-grub` (Ubuntu); a Alma, entrades BLS a `/boot/loader/entries/` |
| Nucli | Inicialitza CPU, memòria i controladors; munta l'initramfs com a arrel temporal | Paràmetres a la línia del nucli (`cat /proc/cmdline`) |
| initramfs | Carrega els mòduls per trobar el disc real (LVM, xifratge) i hi canvia l'arrel | `dracut` (Alma), `update-initramfs` (Ubuntu) |
| systemd (PID 1) | Arrenca les unitats en paral·lel segons les dependències fins al *target* per defecte | `/etc/systemd/system/`, `systemctl get-default` |

**Unitats i *targets* de systemd.** Una unitat descriu un recurs: `.service` (servei), `.socket`, `.timer`,
`.mount`, `.target` (grup d'unitats, l'equivalent dels antics nivells d'execució).

| *Target* | Antic nivell | Ús |
| --- | --- | --- |
| `poweroff.target` | 0 | Apagar |
| `rescue.target` | 1 | Manteniment, monousuari |
| `multi-user.target` | 3 | Servidor sense entorn gràfic (els nostres servidors) |
| `graphical.target` | 5 | Escriptori (Ubuntu Desktop) |
| `reboot.target` | 6 | Reiniciar |

```bash
$ systemctl get-default
# systemctl set-default multi-user.target
$ systemd-analyze                       # temps de firmware, carregador, nucli i espai d'usuari
$ systemd-analyze blame | head          # unitats que més triguen
$ systemd-analyze critical-chain        # cadena crítica fins al target
$ systemctl list-dependencies multi-user.target
$ journalctl -b                         # registre de l'arrencada actual (-b -1: l'anterior)
$ journalctl -b -p err                  # només errors
```

### 4.2 Windows Server 2025

```text
UEFI ─▶ bootmgfw.efi (Windows Boot Manager, BCD) ─▶ winload.efi ─▶ ntoskrnl.exe + HAL + controladors d'arrencada
     ─▶ smss.exe ─▶ csrss.exe + wininit.exe ─▶ services.exe (SCM) + lsass.exe ─▶ winlogon.exe ─▶ logonui / explorer.exe
```

| Component | Funció |
| --- | --- |
| `bootmgfw.efi` | Gestor d'arrencada; llegeix el magatzem **BCD** (`bcdedit /enum`) |
| `winload.efi` | Carrega el nucli, la HAL, el registre `SYSTEM` i els controladors marcats d'arrencada |
| `ntoskrnl.exe` | Nucli i executiu de Windows |
| `smss.exe` | *Session Manager*: primer procés en mode usuari; crea les sessions |
| `wininit.exe` | Arrenca `services.exe`, `lsass.exe` i (fins a versions recents) `lsm` |
| `services.exe` | *Service Control Manager*: arrenca els serveis segons el seu tipus d'inici |
| `lsass.exe` | Autoritat de seguretat local: autenticació, Kerberos/NTLM, polítiques. Objectiu habitual dels atacants |
| `winlogon.exe` | Gestiona l'inici i el tancament de sessió interactiva |

```powershell
PS> bcdedit /enum                       # entrades del BCD
PS> Get-CimInstance Win32_OperatingSystem | Select-Object LastBootUpTime
PS> Get-WinEvent -LogName System -MaxEvents 50 | Where-Object Id -in 12,13,6005,6006,6008
```

L'esdeveniment 12 (Kernel-General) marca l'inici del sistema, el 13 l'apagada i el 6008 una apagada inesperada.

## 5. Estructura de directoris i informació del sistema

### 5.1 FHS (*Filesystem Hierarchy Standard*)

| Directori | Contingut |
| --- | --- |
| `/etc` | Configuració del sistema (text pla): `ssh/`, `samba/`, `cups/`, `exports`, `crontab` |
| `/var/log` | Registres (`messages` a Alma, `syslog` a Ubuntu, `secure`/`auth.log`) i el diari de systemd a `/var/log/journal` |
| `/var/spool` | Cues: `cron/` (crontabs d'usuari), `cups/` (treballs d'impressió), `at/` |
| `/var/lib` | Dades d'estat dels serveis (`sss/`, `samba/`, `vz/` a Proxmox) |
| `/proc` | Sistema de fitxers virtual del nucli: processos i paràmetres (`/proc/<PID>`, `/proc/cpuinfo`, `/proc/sys`) |
| `/sys` | Sistema de fitxers virtual dels dispositius i controladors (*sysfs*) |
| `/home`, `/root` | Carpetes personals; amb SSSD, els usuaris del domini poden tenir `/home/empresa.lab/<usuari>` |
| `/usr/bin`, `/usr/sbin` | Programes (a les distribucions actuals `/bin` i `/sbin` són enllaços a `/usr`) |
| `/boot`, `/boot/efi` | Nucli, initramfs, GRUB i partició ESP |
| `/opt`, `/srv` | Programari addicional i dades servides (webs, recursos compartits) |

A Windows, l'equivalent: `C:\Windows\System32` (binaris i `config\` amb els fitxers del registre),
`C:\Windows\System32\winevt\Logs` (registres `.evtx`), `C:\ProgramData` i `C:\Users`.

### 5.2 Ordres d'informació del sistema

| Pregunta | Linux | Windows (PowerShell) |
| --- | --- | --- |
| Quin sistema i nucli? | `hostnamectl`, `uname -r`, `cat /etc/os-release` | `Get-ComputerInfo -Property OsName,OsVersion` |
| Quina CPU? | `lscpu`, `nproc` | `Get-CimInstance Win32_Processor` |
| Quanta memòria? | `free -h` | `Get-CimInstance Win32_ComputerSystem | Select TotalPhysicalMemory` |
| Quins discos i particions? | `lsblk -f`, `blkid` | `Get-Disk`, `Get-Volume` |
| Quant espai lliure? | `df -hT` | `Get-PSDrive -PSProvider FileSystem` |
| Quant temps encès? | `uptime` | `(Get-Date) - (gcim Win32_OperatingSystem).LastBootUpTime` |
| Quin maquinari PCI/USB? | `lspci`, `lsusb` | `Get-PnpDevice` |
| Eina gràfica | Cockpit (A4) | `msinfo32`, Gestor de tasques |

### 5.3 Sistemes de fitxers virtuals

`/proc` i `/sys` no ocupen disc: el nucli genera el contingut quan el llegeixes. Són la manera més directa de
preguntar al nucli.

```bash
$ cat /proc/cpuinfo | grep 'model name' | uniq
$ cat /proc/meminfo | head -3
$ cat /proc/loadavg                     # càrrega 1, 5 i 15 min, processos en execució/total, últim PID
$ cat /proc/sys/net/ipv4/ip_forward     # paràmetre del nucli (també: sysctl net.ipv4.ip_forward)
$ ls /sys/class/net                     # interfícies de xarxa
$ cat /sys/class/net/ens18/address      # MAC d'una interfície
```

A l'[A2](a2-processos.md) farem servir `/proc/<PID>` per identificar processos.

## 6. Comprovació

```bash
$ ipmitool -I lanplus -H 10.0.99.10 -U ADMIN -P '********' chassis status     # l'IPMI respon des de la xarxa de gestió
# qm list                                                                     # les tres VM existeixen i funcionen
$ ssh admin@10.10.10.21 'cat /etc/os-release; /lib64/ld-linux-x86-64.so.2 --help | grep supported'
$ systemd-analyze critical-chain                                              # arrencada analitzada
PS> Get-ComputerInfo -Property CsName,OsName,OsVersion                         # fitxa de dc01
```

**D1 (fitxa de servidor):** nom, VM ID, sistema i versió, CPU/RAM/disc virtuals, tipus de CPU, pont i VLAN,
adreça IP, accessos (SSH, RDP, web) i instantànies.

## Autoavaluació

??? question "Per què l'IPMI ha d'estar en una xarxa separada de la de l'aula?"
    Perquè dona control total del servidor (alimentació, consola, suports virtuals) sense passar pel sistema
    operatiu, i el protocol IPMI té vulnerabilitats conegudes. Separat, només el pot atacar qui ja és a la xarxa de gestió.

??? question "Per què la ISO estàndard d'AlmaLinux 10 no arrenca als Opteron 6200/6300?"
    Perquè està compilada per a x86-64-v3, que exigeix AVX2 i BMI2, i aquests processadors només arriben a
    x86-64-v2. La variant `x86_64_v2` sí que hi funciona de manera nativa.

??? question "Quin és el primer procés en mode usuari a Linux i a Windows?"
    A Linux, `systemd` (PID 1), que llança la resta d'unitats. A Windows, `smss.exe`, que crea les sessions i
    llança `wininit.exe` i `csrss.exe`.

??? question "Què diferencia `/proc` d'un directori normal?"
    No és al disc: el nucli en genera el contingut en el moment de llegir-lo i mostra l'estat actual dels
    processos i dels paràmetres del sistema.

??? question "Per què cal generalitzar una plantilla abans de clonar-la?"
    Perquè els clons heretarien el mateix `machine-id` (Linux) o SID de màquina (Windows), i això provoca
    conflictes de DHCP, de registre i d'unió al domini.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 2e* Utilitza el sistema de fitxers com a mitjà lògic per al registre i identificació dels processos del sistema (`/proc/<PID>`). | 5.3 |
| 2g* Comprova la seqüència d'arrencada del sistema, els processos implicats i la relació entre ells. | 4, 6 |
| 2i Documenta els processos habituals del sistema, la seva funció i la relació entre ells. | 4.2, 6 |
| Continguts 3.1–3.3 (estructura de directoris, informació del sistema, sistema de fitxers virtual). | 5 |
