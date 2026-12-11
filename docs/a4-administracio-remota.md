# A4 · Administració remota segura

> **RA4.** Administra de forma remota el sistema operatiu en xarxa valorant-ne la seva importància i aplicant-hi criteris de seguretat.

!!! abstract "A4 · Administració remota segura (9 h, setmanes 13–15)"
    - **Pt4.1** OpenSSH amb claus Ed25519, `sshd_config`, `scp`, `sftp`, túnels i salts.
    - **Pt4.2** Windows: Escriptori remot amb NLA, WinRM i PowerShell Remoting.
    - **Pt4.3** Consoles web i fora de banda: Cockpit, Windows Admin Center, Proxmox i IPMI.
    - **D4** Matriu d'accessos.

## 1. Mètodes d'accés i administració remota

Al laboratori, cap servidor té teclat ni pantalla: tot s'administra a distància. Els mètodes es classifiquen en
dues famílies:

| | **Orientats a sessió** | **No orientats a sessió** |
| --- | --- | --- |
| Com funcionen | S'obre una sessió interactiva que manté l'estat (directori actual, variables, finestres) fins que es tanca | Cada petició és independent: s'envia una ordre o una crida i es rep la resposta |
| Exemples | SSH (terminal), RDP, VNC/SPICE (escriptori), consola KVM de l'IPMI | WinRM amb `Invoke-Command`, API REST de Proxmox, consultes IPMI/Redfish, SNMP |
| Avantatge | Natural per a tasques interactives i diagnosi | Fàcil d'automatitzar i d'executar sobre molts equips alhora |
| Ús típic | Investigar un problema en un servidor | Aplicar el mateix canvi a 20 servidors, monitoratge |

> SSH també pot executar una ordre sense sessió interactiva (`ssh alma01 uptime`), i WinRM pot obrir una sessió
> persistent (`Enter-PSSession`). La classificació depèn de **com fas servir** el protocol.

| Servei | Port | Xifratge | Sistemes |
| --- | --- | --- | --- |
| SSH (OpenSSH) | 22 TCP | SSHv2 | Linux, Windows Server 2025, equips de xarxa (0370) |
| RDP | 3389 TCP/UDP | TLS + NLA (CredSSP) | Windows; xrdp a Linux |
| WinRM / PowerShell Remoting | 5985 TCP (HTTP), 5986 TCP (HTTPS) | Kerberos/NTLM xifra el contingut a 5985; TLS a 5986 | Windows; PowerShell 7 també sobre SSH |
| VNC | 5900+ TCP | Cap per defecte (cal túnel) | Multiplataforma |
| SPICE | 3128 TCP (proxy de Proxmox) | TLS | Consoles de VM a Proxmox |
| Cockpit | 9090 TCP | TLS | AlmaLinux, Ubuntu |
| Windows Admin Center | 443 TCP | TLS | Windows Server |
| Proxmox VE (web i API) | 8006 TCP | TLS | Proxmox |
| IPMI | 623 UDP | RMCP+ (feble) | BMC del SuperMicro |
| Telnet | 23 TCP | **Cap**: contrasenyes en clar | Només en equips antics i aïllats (C038 l'audita) |

## 2. OpenSSH

### 2.1 Com protegeix el canal SSHv2

1. **Negociació** d'algorismes (intercanvi de claus, xifratge, MAC).
2. **Intercanvi de claus** Diffie-Hellman (a OpenSSH 10, per defecte l'híbrid postquàntic `mlkem768x25519-sha256`): client i servidor acorden una clau de sessió sense enviar-la mai.
3. **Autenticació del servidor** amb la seva clau d'amfitrió: la primera vegada el client en mostra l'empremta
   i la guarda a `~/.ssh/known_hosts`. Si canvia, avisa (possible atac d'home al mig).
4. **Autenticació de l'usuari**: contrasenya, **clau pública**, Kerberos (GSSAPI) o certificats.
5. Tot el trànsit posterior va xifrat i amb integritat (per exemple, `chacha20-poly1305` o AES-GCM).

### 2.2 Autenticació amb parell de claus

```bash
$ ssh-keygen -t ed25519 -C "alumne@asix2"          # ~/.ssh/id_ed25519 (privada) i id_ed25519.pub (pública)
$ ssh-copy-id -i ~/.ssh/id_ed25519.pub admin@10.10.10.21   # afegeix la pública a ~/.ssh/authorized_keys del servidor
$ ssh admin@10.10.10.21                            # ja no demana contrasenya (sí la frase de pas de la clau)
$ eval "$(ssh-agent)"; ssh-add                     # l'agent recorda la clau durant la sessió
```

La clau privada **no surt mai** del client i s'ha de protegir amb una frase de pas. Ed25519 és ràpida, curta i
segura; RSA només si un equip antic no admet Ed25519 (i llavors amb 3072 bits o més).

Permisos que OpenSSH exigeix (si no, ignora les claus): `~/.ssh` 700, `authorized_keys` 600, clau privada 600.

### 2.3 Configuració del servidor

Fitxer principal `/etc/ssh/sshd_config`; les distribucions actuals llegeixen primer
`/etc/ssh/sshd_config.d/*.conf`, on és millor posar els canvis propis (la primera aparició d'una opció guanya).

```text
# /etc/ssh/sshd_config.d/10-asix.conf
PermitRootLogin no                 # cap accés directe de root
PasswordAuthentication no          # només claus (prova-ho abans des d'una altra sessió!)
KbdInteractiveAuthentication no
PubkeyAuthentication yes
AllowGroups ssh-admins "domain admins@empresa.lab"   # només aquests grups (locals o del domini, A5)
MaxAuthTries 3
LoginGraceTime 30
ClientAliveInterval 300
ClientAliveCountMax 2
X11Forwarding no
Banner /etc/issue.net
```

```bash
# groupadd ssh-admins && usermod -aG ssh-admins admin
# sshd -t                                # comprova la sintaxi abans de reiniciar
# systemctl reload sshd                  # a Ubuntu, el servei es diu ssh
$ sudo sshd -T | grep -E 'permitrootlogin|passwordauthentication|allowgroups'   # configuració efectiva
```

!!! danger "No et tanquis fora"
    Abans de desactivar les contrasenyes, comprova en **una altra finestra** que entres amb la clau. Si et quedes
    fora, la consola de Proxmox (noVNC) és la porta del darrere.

A AlmaLinux, si canvies el port, SELinux i firewalld també ho han de saber:
`semanage port -a -t ssh_port_t -p tcp 2222` i `firewall-cmd --add-port=2222/tcp --permanent`.

### 2.4 Configuració del client i salts

```text
# ~/.ssh/config
Host pve
    HostName 192.168.150.10
    User root
Host alma01
    HostName 10.10.10.21
    User admin
    IdentityFile ~/.ssh/id_ed25519
Host ubu01
    HostName 10.10.10.22
    User admin
    ProxyJump pve                  # salta a través de Proxmox si la VLAN 10 no és accessible des de l'aula
```

### 2.5 Transferència de fitxers

```bash
$ scp informe.pdf alma01:/tmp/                    # còpia simple
$ scp -r alma01:/etc/samba ./copia-samba/
$ sftp alma01                                      # sessió interactiva: ls, cd, get, put, mkdir
$ rsync -avz -e ssh ./web/ ubu01:/srv/web/         # sincronització incremental sobre SSH (A7)
```

Clients gràfics: **WinSCP** i **FileZilla** (SFTP) a Windows; el gestor de fitxers d'Ubuntu entén `sftp://alma01`.

### 2.6 Túnels

| Tipus | Ordre | Què fa |
| --- | --- | --- |
| Local `-L` | `ssh -L 8443:10.0.99.10:443 pve` | El port 8443 del teu portàtil arriba a la web de l'IPMI a través de Proxmox |
| Remot `-R` | `ssh -R 9000:localhost:3000 ubu01` | El port 9000 d'`ubu01` arriba a un servei del teu portàtil |
| Dinàmic `-D` | `ssh -D 1080 pve` | Servidor intermediari SOCKS per navegar a través del servidor |

Un túnel xifra un protocol que no ho fa (VNC, una web HTTP de gestió) i travessa tallafocs. Per la mateixa raó,
C037 en limita l'ús (`AllowTcpForwarding`) i C038 en busca d'inesperats.

### 2.7 OpenSSH a Windows Server 2025

Windows Server 2025 porta el servidor OpenSSH instal·lat (cal activar-lo):

```powershell
PS> Get-WindowsCapability -Online | Where-Object Name -like 'OpenSSH*'
PS> Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0     # si no hi és
PS> Set-Service sshd -StartupType Automatic; Start-Service sshd
PS> Get-NetFirewallRule -Name *OpenSSH* | Select-Object Name,Enabled
```

La configuració és a `C:\ProgramData\ssh\sshd_config`. Les claus dels administradors van a
`C:\ProgramData\ssh\administrators_authorized_keys` (amb permisos només per a *Administrators* i *SYSTEM*), no
al perfil de l'usuari.

## 3. Escriptori remot (RDP)

```powershell
PS> Set-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server' -Name fDenyTSConnections -Value 0
PS> Set-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp' -Name UserAuthentication -Value 1   # NLA
PS> Enable-NetFirewallRule -DisplayGroup "Remote Desktop"
PS> Add-LocalGroupMember -Group "Remote Desktop Users" -Member "EMPRESA\GG_Suport"
```

**NLA** (*Network Level Authentication*) obliga a autenticar-se (amb CredSSP, sobre TLS) **abans** que el
servidor creï la sessió gràfica: un atacant no pot arribar a la pantalla d'inici de sessió ni consumir recursos
sense credencials. Per defecte, Windows Server admet dues sessions d'administració simultànies; més sessions
requereixen el rol de Serveis d'Escriptori remot i llicències (CAL).

Clients: `mstsc` (Windows), **Remmina** (Ubuntu Desktop), `xfreerdp`. Per centralitzar l'accés, la millor
pràctica és passar per una passarel·la (RD Gateway) o una VPN, no publicar el 3389.

## 4. WinRM i PowerShell Remoting

**WinRM** és la implementació de Microsoft de WS-Management (SOAP sobre HTTP). PowerShell Remoting el fa servir
per executar ordres en equips remots. En un domini, l'autenticació és Kerberos i el contingut va xifrat fins i
tot pel port 5985.

```powershell
PS> Enable-PSRemoting -Force                       # activat per defecte a Windows Server
PS> Test-WSMan dc01
PS> Enter-PSSession -ComputerName dc01             # sessió interactiva
[dc01]: PS> Get-Service Spooler
[dc01]: PS> Exit-PSSession
PS> Invoke-Command -ComputerName dc01,srv02 -ScriptBlock { Get-HotFix | Select-Object -Last 3 }   # en paral·lel
PS> $s = New-PSSession -ComputerName dc01; Invoke-Command -Session $s -FilePath .\informe.ps1
```

**HTTPS (5986)** és imprescindible fora del domini o amb autenticació bàsica:

```powershell
PS> $cert = Get-ChildItem Cert:\LocalMachine\My | Where-Object Subject -eq 'CN=dc01.empresa.lab'
PS> New-Item -Path WSMan:\localhost\Listener -Transport HTTPS -Address * -CertificateThumbPrint $cert.Thumbprint -Force
PS> New-NetFirewallRule -DisplayName "WinRM HTTPS" -Direction Inbound -Protocol TCP -LocalPort 5986 -Action Allow
PS> Enter-PSSession -ComputerName dc01.empresa.lab -UseSSL
```

**PowerShell 7 sobre SSH** permet administrar Linux i Windows amb el mateix mecanisme:
`Enter-PSSession -HostName alma01 -UserName admin` (cal el subsistema `powershell` a `sshd_config` del servidor).

## 5. Gestió web

### 5.1 Cockpit (AlmaLinux i Ubuntu)

```bash
# dnf install cockpit cockpit-storaged && systemctl enable --now cockpit.socket     # AlmaLinux
# firewall-cmd --add-service=cockpit --permanent && firewall-cmd --reload
# apt install cockpit && systemctl enable --now cockpit.socket                        # Ubuntu
```

`https://alma01:9090`: registres, serveis, emmagatzematge, xarxa, comptes, terminal i (amb complements)
màquines virtuals i contenidors. S'activa per sòcol: el servei només corre mentre algú hi és connectat. Usa
els comptes del sistema (i del domini, després de l'A5); el certificat es posa a `/etc/cockpit/ws-certs.d/`.

### 5.2 Windows Admin Center

Aplicació web per administrar Windows Server (i Windows 11) des del navegador: certificats, serveis,
tallafoc, registre, PowerShell, actualitzacions, Hyper-V i Active Directory. A Windows Server 2025 s'instal·la
com a servei (port 443) en un servidor de gestió i fa servir WinRM per arribar als altres.

### 5.3 Proxmox VE 9

| Accés | Detall |
| --- | --- |
| Web | `https://192.168.150.10:8006`; usuaris `root@pam` o de Proxmox (`@pve`), amb rols i permisos per ruta (`/vms/121`) |
| Consola de VM | **noVNC** (al navegador) o **SPICE** (client `remote-viewer`, millor rendiment i porta-retalls) |
| Línia d'ordres | SSH a `pve01`: `qm`, `pct`, `pvesm`, `pvesh` |
| API REST | `https://pve01:8006/api2/json/...` amb **testimonis d'API** (sense contrasenya i revocables) |

```bash
$ curl -s -H "Authorization: PVEAPIToken=automatitza@pve!lectura=********-****-****" \
    https://192.168.150.10:8006/api2/json/nodes/pve01/qemu | jq '.data[] | {vmid, name, status}'
```

L'API és un servei **no orientat a sessió**: és la base de l'automatització (Ansible, Terraform, guions).

### 5.4 Consola fora de banda: IPMI / KVM sobre IP

Quan el servidor no arrenca o Proxmox no respon, l'únic accés és l'IPMI: consola KVM a la web del BMC i
*Serial over LAN* amb `ipmitool ... sol activate` (vegeu l'[A1](a1-infraestructura-arrencada.md)). Només des
de la xarxa de gestió.

## 6. Comptes per a l'accés remot

- **Un compte nominal per persona**, mai comptes compartits: el registre ha de dir qui ha fet què.
- Grups d'accés: `ssh-admins` (Linux), *Remote Desktop Users* i *Remote Management Users* (WinRM sense ser administrador).
- Sense accés directe de `root` ni `Administrador`: s'entra amb el compte personal i s'eleva amb `sudo` o UAC.
- Comptes del domini a Linux (A5) per no duplicar usuaris; `sudo` delegat a un grup del domini.
- A Proxmox, usuaris `@pve` o `@pam` amb el rol mínim (per exemple, `PVEVMUser` sobre les seves VM).

```bash
# useradd -m -s /bin/bash -G ssh-admins,wheel jordi      # AlmaLinux (wheel = sudo)
# useradd -m -s /bin/bash -G ssh-admins,sudo jordi       # Ubuntu
```

## 7. Comprovació

```bash
$ ssh -v alma01 exit 2>&1 | grep -E 'Authenticated|kex: algorithm|cipher'   # autenticació amb clau i algorismes
$ ssh -o PubkeyAuthentication=no alma01        # ha de fallar: "Permission denied (publickey)"
$ ss -tlnp | grep -E ':22|:9090'
$ sudo journalctl -u sshd -n 20                # Accepted publickey for admin from ...
```

```powershell
PS> Test-NetConnection dc01 -Port 3389; Test-NetConnection dc01 -Port 5986
PS> Get-WSManInstance -ResourceURI winrm/config/listener -Enumerate
PS> Get-WinEvent -LogName 'Microsoft-Windows-TerminalServices-LocalSessionManager/Operational' -MaxEvents 5
```

**D4 (matriu d'accessos):** per a cada servidor i servei, port, protocol, xifratge, mètode d'autenticació, comptes
o grups autoritzats, des d'on es pot accedir i la prova que el canal va xifrat. Inclou les proves creuades:
de Windows 11 cap a Linux (SSH, PuTTY, WinSCP) i d'Ubuntu Desktop cap a Windows (Remmina, `pwsh` sobre SSH).

## Autoavaluació

??? question "Classifica SSH, RDP, `Invoke-Command` i l'API de Proxmox en orientats o no orientats a sessió."
    SSH interactiu i RDP són orientats a sessió; `Invoke-Command` i les crides a l'API REST de Proxmox són
    peticions independents, no orientades a sessió.

??? question "Quina part del parell de claus es copia al servidor?"
    La clau **pública** (`id_ed25519.pub`), que s'afegeix a `~/.ssh/authorized_keys`. La privada no surt mai del client.

??? question "Què aporta NLA a l'Escriptori remot?"
    L'autenticació es fa abans de crear la sessió gràfica: sense credencials vàlides no s'arriba a la pantalla
    d'inici de sessió, i el servidor no gasta recursos ni exposa la interfície.

??? question "Per què WinRM pel port 5985 no envia les dades en clar dins d'un domini?"
    Perquè l'autenticació Kerberos (o NTLM) negocia una clau i WinRM xifra el contingut dels missatges amb ella.
    Les capçaleres HTTP sí que van en clar; per això fora del domini es fa servir HTTPS (5986).

??? question "Com accediries a la web de l'IPMI des del teu portàtil si només Proxmox hi té accés?"
    Amb un túnel local: `ssh -L 8443:10.0.99.10:443 root@pve01` i obrint `https://localhost:8443`.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 4a Descriu mètodes d'accés i administració remota de sistemes. | 1 |
| 4b Diferencia entre els serveis orientats a sessió i els no orientats a sessió. | 1 |
| 4c* Utilitza eines d'administració remota subministrades pel mateix sistema operatiu (OpenSSH, RDP, WinRM). | 2, 3, 4 |
| 4d* Instal·la serveis d'accés i administració remota (OpenSSH, Cockpit, Windows Admin Center). | 2.7, 5 |
| 4e Utilitza comandes i eines gràfiques per gestionar els serveis d'accés i administració remota. | 2–5 |
| 4f* Crea comptes d'usuari per a l'accés remot (grups, claus, sense root ni Administrador). | 2.3, 6 |
| 4g* Realitza proves d'accés i administració remota entre sistemes heterogenis. | 4, 5, 7 |
| 4h* Utilitza mecanismes d'encriptació de la informació transferida (SSHv2, TLS, NLA, túnels). | 2.1, 2.6, 3, 4 |
| 4i Documenta els processos i serveis del sistema administrats de forma remota. | 7 |
