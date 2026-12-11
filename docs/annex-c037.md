# Annex I · Ampliació cap a C037 (MP21) Seguretat en sistemes, xarxes i serveis

C037 és la part **defensiva** del perfil: assegura (bastiona) la infraestructura que despleguen 0374, 0370 i
0375. Aquest annex explica com el professorat de C037 aprofita cada element desplegat a 0374 per treballar els
seus quatre RA, i què n'ha de tenir preparat 0374. Les activitats de C037 citades són les de la seva
programació del curs 2026-27 ([apunts de C037](https://diegogonzalez48.github.io/C037-Seguretat-sistemes-xarxes-serveis/)).

!!! info "Límit entre mòduls"
    0374 **instal·la, configura i administra** amb criteris de seguretat bàsics (claus SSH, NLA, mínim privilegi,
    gMSA). El **bastionatge sistemàtic** (línies de base CIS, LAPS, signatura SMB, NFS amb Kerberos, JEA) és de
    C037, i cada mesura es registra al seu *registre de bastionatge* (mesura, amenaça, referència, canvi,
    comprovació i reversió).

| RA de C037 | Pes | Activitats de C037 | Actius de 0374 que fa servir |
| --- | --- | --- | --- |
| RA1. Mòbils i IoT | 15 % | A2 (setm. 4–7) | HP LaserJet Pro M203dn (A6), Docker CE (A8), directori (A3) |
| RA2. Serveis de xarxa | 35 % | A1, A3, A7, A8 | Tots els servidors (A1), AD i DNS (A3), Samba i NFS (A5), tasques (A7) |
| RA3. Seguretat web | 20 % | A5 (setm. 18–23) | Docker CE (A8), SELinux i AppArmor dels servidors (A1) |
| RA4. Canals i encaminament | 30 % | A1, A4, A6 | Proxmox i IPMI (A1), accés remot (A4), PowerShell (A8), directori com a font de RADIUS (A3) |

## 1. RA1 · Funcionament segur de dispositius mòbils i IoT

### 1.1 La HP LaserJet Pro M203dn com a dispositiu encastat

Una impressora de xarxa és un ordinador amb sistema operatiu propi, servidor web, pila de protocols i
microprogramari que gairebé ningú actualitza. A 0374 (A6) se n'inventarien els serveis; a C037 s'asseguren:

| Mesura | On es fa | Comprovació |
| --- | --- | --- |
| Contrasenya d'administrador del servidor web incrustat (EWS) | EWS → *Seguretat → Seguretat general* | Accés a l'EWS sense credencials denegat |
| Desactivar **Telnet**, **FTP** d'impressió, **LPD** i protocols que no es facin servir | EWS → *Xarxa → Configuració avançada* | `nmap -p 21,23,515 192.168.150.40` → tancats |
| Desactivar **HTTP** en clar i forçar **HTTPS** amb un certificat de la CA interna del curs | EWS → *Xarxa → Certificats* i *Forçar HTTPS* | `curl -I http://...` redirigeix; `testssl.sh` sobre el 443 |
| **IPPS** en lloc d'IPP en clar, i el port 9100 limitat al servidor d'impressió | EWS (protocols) + tallafoc / ACL de 0370 | Des d'un client, `nc -vz 192.168.150.40 9100` falla; des del servidor funciona |
| **SNMPv1/v2c** desactivat (comunitat `public`) i SNMPv3 amb autenticació i xifratge si cal monitoratge | EWS → *Xarxa → SNMP* | `snmpget -v2c -c public` no respon; Zabbix (0370) amb SNMPv3 |
| **Wi-Fi Direct**, AirPrint i Bonjour desactivats si el model els ofereix i no es fan servir | EWS | Cap anunci mDNS (`avahi-browse -a`) |
| **Microprogramari** a l'última versió (HP en publica per a vulnerabilitats PJL i de l'EWS) | EWS → *Actualització del microprogramari* | Versió documentada al registre |

### 1.2 Servei IoT en Docker CE: broker MQTT Eclipse Mosquitto

C037 A2 desplega un broker MQTT amb TLS i autenticació en contenidors sobre l'Ubuntu Desktop amb Docker CE (A8):

```yaml
# compose.yaml
services:
  mosquitto:
    image: eclipse-mosquitto:2
    ports: ["8883:8883"]                       # MQTT sobre TLS; el 1883 en clar no es publica
    volumes:
      - ./config:/mosquitto/config:ro
      - ./certs:/mosquitto/certs:ro            # certificats emesos per la CA interna (C037 A1)
      - dades:/mosquitto/data
    restart: unless-stopped
volumes:
  dades:
```

```text
# config/mosquitto.conf
listener 8883
cafile   /mosquitto/certs/ca.crt
certfile /mosquitto/certs/broker.crt
keyfile  /mosquitto/certs/broker.key
tls_version tlsv1.3
allow_anonymous false
password_file /mosquitto/config/passwd        # mosquitto_passwd -c passwd sensor01
acl_file      /mosquitto/config/acl           # cada client només pot publicar/llegir els seus temes
```

### 1.3 Mòbils integrats amb el directori

Els dispositius mòbils de l'organització s'inscriuen en un **MDM** (gestió de dispositius mòbils) que fa
servir els comptes i grups de l'AD (A3) per assignar polítiques: bloqueig amb PIN, xifratge, perfil de treball
d'Android Enterprise, esborrat remot i recuperació. Al laboratori es treballa amb l'emulador d'Android de C037 A2.

## 2. RA2 · Assegurament dels serveis de xarxa

### 2.1 Actualitzacions automàtiques

| Sistema | Mecanisme | Configuració |
| --- | --- | --- |
| Ubuntu 26.04 | `unattended-upgrades` | `/etc/apt/apt.conf.d/50unattended-upgrades` (orígens de seguretat), `20auto-upgrades`; registre a `/var/log/unattended-upgrades/` |
| AlmaLinux 10.3 | `dnf-automatic` | `/etc/dnf/automatic.conf` (`upgrade_type = security`, `apply_updates = yes`) i `systemctl enable --now dnf-automatic.timer` |
| Windows Server 2025 i Windows 11 | **WSUS** o Windows Update per a empreses, controlat per **GPO** | *Configuració de l'equip → Plantilles administratives → Windows Update*; aprovació per grups d'equips |

Són temporitzadors de systemd i tasques programades: el mateix que es treballa a l'[A7](a7-automatitzacio.md).

### 2.2 DNS

Sobre el DNS integrat a l'AD (A3) i el BIND de 0375: **restricció de transferències de zona** (AXFR només als
secundaris autoritzats; a les zones de l'AD, *Transferències de zona → Només als servidors de la pestanya
Servidors de noms*), **DNSSEC** (signatura de la zona i validació) i **detecció de túnels DNS** (consultes
llargues o molt freqüents cap a un mateix domini, registrades amb el registre analític del DNS de Windows o
amb Suricata).

### 2.3 Web, FTP, correu i VoIP

| Servei | Mesures de C037 |
| --- | --- |
| Web | TLS 1.3 (i 1.2 com a mínim), certificats de la CA interna, capçaleres de seguretat (HSTS, CSP), versió oculta |
| Transferència de fitxers | SFTP (OpenSSH de l'A4) o FTPS; sense FTP anònim ni en clar; engabiament (`ChrootDirectory`) |
| Correu | STARTTLS i SMTPS, autenticació SMTP, **SPF**, **DKIM** i **DMARC** |
| VoIP | SIP sobre TLS i **SRTP**, VLAN de veu, fail2ban |

### 2.4 Bastionatge de l'Active Directory

| Mesura | Què resol |
| --- | --- |
| **Windows LAPS** (integrat a Windows Server 2025) | Contrasenya de l'administrador local única per equip, rotada automàticament i desada a l'AD: evita el moviment lateral amb la mateixa contrasenya a tots els equips |
| Grup **Protected Users** | Els comptes privilegiats no poden fer servir NTLM, DES ni RC4, ni deixar credencials en memòria cau |
| **LDAPS** i signatura LDAP obligatòria | Les consultes de l'A3 i l'A5 no viatgen en clar ni es poden retransmetre |
| Model de **nivells** (*tiering*) | Comptes d'administració separats per nivell (DC / servidors / estacions): un administrador de domini no inicia sessió mai en una estació |
| Comptes de servei amb **gMSA** (A7) i contrasenyes llargues als comptes amb SPN | Dificulta el *Kerberoasting* que fa C038 |
| Spooler desactivat als DC | Elimina la superfície de PrintNightmare (A6) |

### 2.5 Compartició de fitxers

| Mesura | Configuració |
| --- | --- |
| **Signatura SMB** obligatòria | GPO *Microsoft network server: Digitally sign communications (always)*; a Samba, `server signing = mandatory` |
| **Xifratge SMB 3** | `Set-SmbServerConfiguration -EncryptData $true`; a Samba, `server smb encrypt = required` |
| SMBv1 desactivat | `Set-SmbServerConfiguration -EnableSMB1Protocol $false`; a Samba, `server min protocol = SMB3` |
| **NFSv4 amb Kerberos** | `/etc/exports` amb `sec=krb5p` (autenticació, integritat i xifratge) |
| Cap `no_root_squash` | Revisió de `/etc/exports` (`exportfs -v`) |

## 3. RA3 · Seguretat web

C037 A5 munta un **laboratori d'amenaces OWASP Top 10** amb aplicacions vulnerables en contenidors Docker CE
(DVWA, OWASP Juice Shop) sobre l'Ubuntu Desktop de l'A8: injecció SQL, injecció d'ordres, recorregut de camins
(*path traversal*), gestió insegura de sessions i referències directes insegures (IDOR). La mitigació en
producció combina:

- **SELinux** (AlmaLinux) o **AppArmor** (Ubuntu) en mode *enforcing*: el procés web només pot llegir el que la
  política permet, encara que l'aplicació tingui una vulnerabilitat (`getenforce`, `aa-status`).
- Un **WAF** (ModSecurity o Coraza amb l'OWASP Core Rule Set) davant de l'aplicació.
- Correccions al codi (consultes parametritzades, validació, codificació de la sortida).

## 4. RA4 · Fiabilitat dels canals de comunicació i de l'encaminament

| Mesura | Relació amb 0374 |
| --- | --- |
| **Segmentació VLAN** a Proxmox: `vmbr0` *VLAN-aware* amb una VLAN de gestió per a l'**IPMI del SuperMicro** i la consola de Proxmox, separada de servidors i usuaris | Ponts i etiquetes de l'A1 |
| **VPN** (WireGuard o OpenVPN) com a única via d'administració remota des de fora | Serveis de l'A4 publicats només dins del túnel |
| **Fail2ban** o **CrowdSec** contra la força bruta a SSH i a les consoles web | `sshd` i Cockpit de l'A4 |
| Enduriment del nucli amb `sysctl` contra la denegació de servei (`net.ipv4.tcp_syncookies = 1`, `rp_filter`, límits ICMP) | `/proc/sys` de l'A1 |
| **JEA** (*Just Enough Administration*): punts de connexió de PowerShell Remoting que només permeten uns cmdlets concrets a uns usuaris concrets | WinRM de l'A4 |
| Execució de guions de PowerShell amb política **`AllSigned`** (guions signats amb un certificat de la CA interna) i **Constrained Language Mode** per als usuaris no administradors | Guions i mòduls de l'A8 |
| **Sysmon** i reenviament de registres per detectar l'explotació de C038 A6 | Processos i serveis de l'A2 |

## 5. Calendari de coordinació

| Setmanes | 0374 té llest… | …perquè C037 hi faci |
| --- | --- | --- |
| 1–3 | Servidors instal·lats (A1) | A1: línia de base CIS i actualitzacions |
| 4–7 | Impressora inventariada (A6 l'integra més tard, però la IP i l'inventari són del 1r trimestre); Docker a Ubuntu Desktop | A2: bastionatge de la impressora i Mosquitto |
| 12 | Domini, DNS i GPO (A3) | A3–A4: LDAPS, DNSSEC i FreeRADIUS contra l'AD |
| 15 | Accés remot (A4) | A6: VPN, Fail2ban, JEA |
| 19 | Samba i NFS (A5) | A7–A8: signatura i xifratge SMB, NFS `krb5p` |
| 27 | Tasques automàtiques (A7) | A8: actualitzacions i comprovació final del pla de bastionatge |
