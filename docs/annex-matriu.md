# Annex III · Matriu de coordinació curricular

Cada actiu del laboratori es desplega a 0374, s'assegura a C037 i s'audita a C038. La matriu creua els quatre
grups d'actius amb el treball de cada mòdul. Les activitats (A1–A8) són les de la programació de cada mòdul.

| Actiu | 0374 (MP06): desplega i administra | C037 (MP21): assegura | C038 (MP22): audita |
| --- | --- | --- | --- |
| **SuperMicro H8DGT-HF + IPMI + Proxmox VE 9** | **A1**: IPMI configurat amb FreeDOS i `IPMICFG`, xarxa de gestió, Proxmox amb `vmbr0` (VLAN-aware) i `vmbr1`, VM amb CPU `x86-64-v2-AES`, plantilles i instantànies. **A4**: consoles web (8006, noVNC, SPICE), API amb testimonis, SOL de l'IPMI | **A6** (RA4): VLAN de gestió per a IPMI i Proxmox, accés només per VPN, Fail2ban a la web de Proxmox, usuaris amb rols mínims. **A1** (RA2): actualitzacions de Proxmox | **A3** (RA2): vulnerabilitats IPMI (*cipher 0*, RAKP). **A7** (RA1): instantànies amb memòria i còpies de disc com a evidència. **A8** (RA1): `vzdump` en emmagatzematge separat per a la resiliència |
| **Windows Server 2025 + HP LaserJet Pro M203dn** | **A3**: AD DS, DNS integrat, Kerberos, OU, AGDLP, GPO, LDAP. **A6**: servidor d'impressió (`printmanagement.msc`), impressores lògiques, agrupació, desplegament per GPO; CUPS. **A7**: tasques amb gMSA | **A1/A8** (RA2): Windows LAPS, Protected Users, LDAPS, *tiering*, WSUS per GPO, Spooler desactivat als DC. **A2** (RA1): bastionatge de la impressora (sense Telnet, HTTP ni SNMPv1/v2c; HTTPS, IPPS i microprogramari). **A4** (RA4): FreeRADIUS contra l'AD | **A3** (RA2): escaneig amb NetExec i OpenVAS; PRET contra el 9100. **A6** (RA2): Responder i retransmissió SMB, BloodHound, Kerberoasting, AS-REP Roasting, Evil-WinRM. **A7** (RA1): esdeveniments 4698 i 4104, restauració autoritativa de l'AD |
| **Ubuntu 26.04 + AlmaLinux 10.3** | **A1**: instal·lació (Alma amb ISO `x86_64_v2`), arrencada, FHS. **A2**: processos, systemd. **A4**: OpenSSH amb claus, Cockpit. **A5**: unió al domini (realmd, SSSD), Samba, NFSv4, ACL POSIX. **A7**: cron, `at`, temporitzadors, `logrotate`, còpies | **A1** (RA2): línia de base CIS, `unattended-upgrades` i `dnf-automatic`, SSH amb segon factor. **A5** (RA3): SELinux/AppArmor en mode *enforcing*. **A7–A8** (RA2): signatura i xifratge SMB 3, NFS `sec=krb5p` sense `no_root_squash`. **A6** (RA4): `sysctl` contra DoS, Fail2ban o CrowdSec | **A3** (RA2): enum4linux-ng, versions de serveis. **A6** (RA2): SUID i GTFOBins, *cron hijacking*, NFS `no_root_squash`. **A7** (RA1): LiME, `/proc/<PID>/exe`, persistència a cron, temporitzadors i `authorized_keys` |
| **Windows 11 Pro Edu + Docker CE** | **A3**: client del domini, RSAT. **A4**: clients RDP, SSH, WinRM, Remmina. **A8**: guions de Bash i PowerShell, mòduls, contenidors Docker CE a Ubuntu Desktop | **A2** (RA1): Mosquitto amb TLS en Docker. **A5** (RA3): laboratori OWASP (DVWA, Juice Shop) en contenidors, WAF. **A6** (RA4): JEA, `AllSigned` i Constrained Language Mode, Sysmon | **A5** (RA2): auditoria web de les aplicacions en contenidors. **A6** (RA2): escapament de contenidors, moviment lateral des de l'estació. **A7** (RA1): Sysmon i registres de PowerShell |

## Calendari conjunt (fites per trimestre)

| Trimestre | 0374 | C037 | C038 |
| --- | --- | --- | --- |
| 1r (setm. 1–12) | A1 laboratori, A2 processos, A3 domini | A1 fonaments i PKI, A2 mòbils i IoT, A3 DNS i web | A1 ètica, A2 OSINT, A3 vulnerabilitats |
| 2n (setm. 13–23) | A4 accés remot, A5 integració, A6 impressió | A4 commutador, 802.1X i Wi-Fi, A5 aplicacions web | A4 xarxa i Wi-Fi, A5 web |
| 3r (setm. 24–33) | A7 automatització, A8 guions | A6 perímetre i VPN, A7 FTP i correu, A8 VoIP i pla de bastionatge | A6 explotació, A7 forense, A8 informe |

## Evidències compartides

Cada mòdul avalua els seus criteris, però moltes evidències són les mateixes:

| Evidència | Produïda a | Reutilitzada a |
| --- | --- | --- |
| Fitxa de servidors i inventari (D1) | 0374 A1 | C037 (abast del bastionatge), C038 (abast de l'auditoria) |
| Processos i serveis habituals (D2) | 0374 A2 | C038 A7 (línia de base forense) |
| Estructura del domini (D3) | 0374 A3 | C037 A4 (RADIUS), C038 A6 (BloodHound) |
| Matriu d'accessos (D4) | 0374 A4 | C037 A6 (VPN i JEA), C038 A7 (claus no autoritzades) |
| Inventari de tasques automàtiques (D7) | 0374 A7 | C038 A7 (persistència) |
| Registre de bastionatge | C037 | C038 (proves abans i després) |
| Informe amb CVSS | C038 A8 | C037 A8 (pla de bastionatge), 0379 (projecte) |
