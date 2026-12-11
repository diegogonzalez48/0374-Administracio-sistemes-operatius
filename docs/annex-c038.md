# Annex II · Ampliació cap a C038 (MP22) Ciberseguretat i hacking ètic

C038 audita la infraestructura de l'organització simulada: busca vulnerabilitats, les explota de manera
controlada i fa la forense dels incidents. Aquest annex explica com el professorat de C038 aprofita les màquines
virtuals i els serveis desplegats a 0374 per treballar els seus dos RA. Les activitats de C038 citades són les
de la seva programació del curs 2026-27 ([apunts de C038](https://diegogonzalez48.github.io/C038-Ciberseguretat-hacking-etic/)).

!!! danger "Només al laboratori aïllat i amb autorització"
    Totes les proves es fan sobre **còpies** dels sistemes de 0374 (clons o instantànies de Proxmox) a la
    **VLAN 700**, sense encaminament cap a la xarxa del centre, i després de signar el compromís ètic i les
    regles d'abast. Fer-les contra sistemes reals sense autorització és delicte (Codi Penal, arts. 197 bis,
    197 ter i 264). Aquest annex descriu **què** s'audita i **per què** és vulnerable; el procediment detallat
    és als enunciats de C038.

| RA de C038 | Pes | Activitats | Actius de 0374 que fa servir |
| --- | --- | --- | --- |
| RA1. Solucions a ciberatacs, forense i ciberintel·ligència | 35 % | A2 (OSINT), A7 (forense), A8 (informe i contingència) | Proxmox (instantànies i memòria), processos (A2), tasques (A7), registres de tots els servidors |
| RA2. Anàlisi de seguretat i hacking ètic | 65 % | A1 (ètica), A3 (vulnerabilitats), A4 (xarxa), A5 (web), A6 (explotació) | AD (A3), SMB i NFS (A5), accés remot (A4), impressora (A6), IPMI (A1), Docker (A8) |

## 1. RA1 · Proposta de solucions a ciberatacs, anàlisi forense i ciberintel·ligència

### 1.1 Adquisició d'evidències volàtils

L'ordre de volatilitat (RFC 3227) diu que primer es recull el que desapareix abans: memòria, connexions i
processos, i després el disc.

| Evidència | Com s'obté al laboratori | Relació amb 0374 |
| --- | --- | --- |
| **Memòria RAM** | Instantània de Proxmox **amb memòria** (`qm snapshot <vmid> forense --vmstate 1`) o eines dins del convidat: **LiME** (mòdul del nucli Linux) i **DumpIt** / WinPmem (Windows) | Proxmox (A1) |
| Connexions de xarxa | `ss -tunap`, `Get-NetTCPConnection` | A2, A4 |
| Processos, inclosos els ocults o amb l'executable esborrat | `ps`, `/proc/<PID>/exe` marcat `(deleted)`, comparació amb l'anàlisi de memòria (Volatility) | A2 (apartat 6 i 8) |
| Disc | Instantània o còpia del disc virtual de Proxmox (`qm disk`, fitxers de `local-lvm`), amb hash | A1 |

Treballar sobre una còpia de la VM i no sobre la màquina en marxa és un dels avantatges de la virtualització:
l'evidència original queda intacta.

### 1.2 Mecanismes de persistència

Un atacant que ha entrat vol tornar. Els llocs on mira la forense són els que 0374 ensenya a administrar:

| Mecanisme | On es busca | Activitat de 0374 |
| --- | --- | --- |
| Tasques de **cron** i `at` | `crontab -l -u <cada usuari>`, `/var/spool/cron/`, `/etc/cron.d/`, `/etc/crontab` | A7 |
| **Temporitzadors i serveis de systemd** | `systemctl list-timers --all`, unitats noves a `/etc/systemd/system/` i `~/.config/systemd/user/` | A2, A7 |
| **`~/.ssh/authorized_keys`** | Claus que no figuren a l'inventari d'accessos (D4) | A4 |
| **Tasques programades** de Windows | Esdeveniment **4698** (*A scheduled task was created*) al registre de Seguretat; `C:\Windows\System32\Tasks\` | A7 |
| Serveis i claus d'execució automàtica | Autoruns; esdeveniment 7045 (servei nou) | A2 |
| Guions de PowerShell | **Script Block Logging**: esdeveniment **4104** al registre `Microsoft-Windows-PowerShell/Operational` | A8 |
| Activitat de processos | **Sysmon** (esdeveniments 1 creació de procés, 3 connexió, 11 fitxer creat) i el **journal** de systemd | A2 |

Per això la documentació D2, D4 i D7 de 0374 (processos habituals, matriu d'accessos i inventari de tasques)
és la **línia de base** amb què la forense compara: tot el que no hi és, és sospitós.

### 1.3 IoC, ciberintel·ligència i web no indexada

Dels artefactes trobats s'extreuen **indicadors de compromís** (IoC): hashes d'executables, adreces IP i
dominis de comandament i control, noms de tasques, claus SSH. Es contrasten amb fonts de **ciberintel·ligència**
(CTI): **VirusTotal** (reputació de hashes i dominis) i plataformes d'intercanvi com **MISP**. C038 també treballa
l'OSINT i els riscos de la **web no indexada** (fòrums i mercats on es venen credencials filtrades).

### 1.4 Plans de contingència i resiliència

- **Còpies immutables** o fora de línia (que el ransomware no pugui xifrar): les còpies de l'A7 en un destí on
  l'usuari de còpia no pugui esborrar, i còpies de Proxmox (`vzdump`) en un emmagatzematge separat.
- **Restauració autoritativa de l'AD**: recuperar objectes esborrats o un domini compromès a partir d'una còpia
  d'estat del sistema del DC, arrencant en mode DSRM (la contrasenya que es defineix a l'A3) i marcant els
  objectes com a autoritatius (`ntdsutil`). La paperera de reciclatge de l'AD evita molts d'aquests casos.
- Restabliment doble de la contrasenya del compte **krbtgt** després d'un compromís del domini.

## 2. RA2 · Anàlisi de seguretat i hacking ètic

### 2.1 Marc legal

| Norma | Rellevància |
| --- | --- |
| **Codi Penal**, arts. 197 bis i 197 ter | Accés il·lícit a sistemes i interceptació; producció o distribució d'eines per cometre'ls |
| **Codi Penal**, art. 264 | Danys informàtics (esborrar, deteriorar o fer inaccessibles dades o sistemes) |
| **RGPD** i **LOPDGDD** | Les dades personals que es trobin en una auditoria s'han de tractar amb confidencialitat i minimització |
| **LSSI** | Serveis de la societat de la informació i comerç electrònic |
| ***Rules of Engagement*** (regles d'abast) | Document signat que defineix què, quan, com i fins on es pot provar |

### 2.2 Reconeixement i escaneig de vulnerabilitats

| Eina | Què obté de l'entorn de 0374 |
| --- | --- |
| **nmap** | Serveis i versions oberts a cada servidor: 22, 88, 389, 445, 631, 2049, 3389, 5985, 8006, 9100 |
| **NetExec** | Enumeració d'SMB, LDAP i WinRM: recursos compartits, política de contrasenyes, signatura SMB activa o no |
| **enum4linux-ng** | Usuaris, grups i recursos d'un servidor SMB/Samba |
| **OpenVAS** (Greenbone) | Escaneig de vulnerabilitats conegudes amb puntuació |

Comparar el resultat **abans i després** del bastionatge de C037 és el model porpra del curs.

### 2.3 Vectors d'explotació sobre l'entorn de 0374

| Vector | Per què hi és vulnerable un entorn per defecte | Defensa (C037 / 0374) |
| --- | --- | --- |
| Enverinament **LLMNR/NBT-NS** (Responder) + **retransmissió SMB** | Windows pregunta per difusió els noms que el DNS no resol; si la signatura SMB no és obligatòria, les credencials capturades es poden retransmetre | Desactivar LLMNR i NetBIOS per GPO; signatura SMB obligatòria |
| **BloodHound** | Qualsevol usuari del domini pot llegir l'AD i dibuixar els camins cap a *Domain Admins* | Revisar grups i delegacions (AGDLP ben fet, A3); *tiering* |
| **Kerberoasting** | Qualsevol usuari pot demanar un tiquet de servei d'un compte amb SPN i intentar trencar-ne la contrasenya fora de línia | gMSA (A7) o contrasenyes de més de 25 caràcters als comptes de servei; AES en lloc de RC4 |
| **AS-REP Roasting** | Comptes amb *No requereix preautenticació Kerberos* | No activar mai aquesta opció; auditar-la amb un filtre LDAP (A3) |
| Moviment lateral amb **Evil-WinRM** i **Impacket** | WinRM i SMB oberts i credencials reutilitzades | LAPS, JEA, Protected Users, segmentació |
| Escalada de privilegis a Linux amb **SUID** / **GTFOBins** | Binaris amb el bit SUID o regles `sudo` massa àmplies | Revisar `find / -perm -4000` i `/etc/sudoers.d/` (A5) |
| ***Cron hijacking*** | Un guió executat per root des de cron que un usuari pot modificar | Guions propietat de root i no escrivibles (A7, apartat 6) |
| NFS amb **`no_root_squash`** | El root del client és root a l'exportació | `root_squash` i `sec=krb5p` (A5) |
| **Escapament de contenidors** Docker CE | Contenidors privilegiats, sòcol de Docker muntat o usuaris al grup `docker` | Sense `--privileged`, mode *rootless*, AppArmor (A8) |
| Impressora **HP M203dn** auditada amb **PRET** pel port 9100 | El port RAW accepta ordres PJL/PostScript sense autenticació | Port 9100 només des del servidor d'impressió; microprogramari actualitzat (A6, Annex I) |
| **IPMI**: *cipher 0* i **RAKP** | El protocol IPMI 2.0 permet, en BMC antics, autenticar-se sense contrasenya (*cipher suite* 0) o obtenir el hash de la contrasenya d'un usuari vàlid (RAKP) | Xarxa de gestió aïllada (A1), contrasenya robusta, *cipher 0* desactivat, firmware actualitzat |

### 2.4 Informe tècnic

Cada troballa es documenta amb: descripció, actiu afectat, evidència, puntuació **CVSS** (v3.1 o v4.0:
vector d'atac, complexitat, privilegis, interacció, impacte en confidencialitat, integritat i disponibilitat),
risc per a l'organització i **pla de millora** amb la contramesura (que sovint és una tasca de C037 o una
configuració de 0374).

## 3. Calendari de coordinació

| Setmanes | C038 | Fa servir de 0374 |
| --- | --- | --- |
| 1–3 | A1 ètica i marc legal | — |
| 9–12 | A3 vulnerabilitats i protocols | Domini acabat de desplegar (A3), IPMI (A1), impressora |
| 13–17 | A4 xarxa i Wi-Fi | Clients Windows i Linux al domini |
| 24–27 | A6 explotació i pentest | AD, SMB/NFS (A5), WinRM (A4), Docker (A8) |
| 28–31 | A7 forense | Processos (A2), tasques (A7), instantànies de Proxmox |
| 32–33 | A8 informe i contingència | Còpies (A7) i restauració de l'AD |
