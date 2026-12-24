# A5 · Integració de sistemes lliures i propietaris

> **RA6.** Integra sistemes operatius lliures i propietaris, justificant i garantint-ne la interoperabilitat.
> També treballa el **RA1** (integració dels clients Linux al servei de directori).

!!! abstract "A5 · Integració heterogènia (12 h, setmanes 16–19)"
    - **Pt5.1** Requisits: DNS, temps i tallafocs en un escenari heterogeni.
    - **Pt5.2** Unió d'Ubuntu 26.04 i AlmaLinux 10.3 al domini amb realmd i SSSD.
    - **Pt5.3** Compartició amb Samba i NFSv4; permisos NTFS i ACL POSIX.
    - **Treball en grup:** accés creuat a fitxers i impressores. **D5** Configuració dels serveis.

## 1. Escenaris heterogenis

Una organització real gairebé mai és d'un sol sistema: controladors de domini Windows, servidors de fitxers i
web Linux, portàtils Windows 11 i alguns escriptoris Ubuntu, impressores i contenidors. L'objectiu de la
integració és que **un usuari sigui el mateix a tot arreu** (un sol compte i una sola contrasenya) i que pugui
**accedir als recursos compartits** des de qualsevol sistema amb el nivell d'accés que li correspon.

| Necessitat | Solució al laboratori |
| --- | --- |
| Identitat única | Active Directory (A3) com a font d'usuaris i grups per a Windows i Linux |
| Autenticació única | Kerberos: el tiquet obtingut en iniciar sessió obre els recursos sense tornar a escriure la contrasenya |
| Fitxers compartits per a Windows i Linux | **SMB/CIFS** amb Samba al Linux o amb Windows Server |
| Fitxers entre servidors Linux | **NFSv4** |
| Impressió per a tots | IPP (CUPS) i SMB (Windows), A6 |

## 2. Requisits previs d'interoperabilitat

La majoria de problemes d'integració no són dels serveis, sinó d'aquests tres requisits.

### 2.1 Resolució DNS unificada

Tots els equips han de resoldre `empresa.lab` i trobar els registres SRV del domini, és a dir, han de fer
servir `dc01` (o un DNS que li reenviï les consultes) com a servidor DNS.

```bash
# nmcli con mod "System eth0" ipv4.dns 10.10.10.10 ipv4.dns-search empresa.lab && nmcli con up "System eth0"   # AlmaLinux
$ resolvectl status                                                    # Ubuntu (systemd-resolved; configura-ho a netplan)
$ dig +short -t SRV _ldap._tcp.empresa.lab
$ host dc01.empresa.lab
```

```yaml
# /etc/netplan/50-cloud-init.yaml (Ubuntu 26.04)
network:
  version: 2
  ethernets:
    ens18:
      addresses: [10.10.10.22/24]
      routes: [{to: default, via: 10.10.10.1}]
      nameservers:
        addresses: [10.10.10.10]
        search: [empresa.lab]
```

Aplica amb `netplan try` (torna enrere sol si et quedes sense connexió) i `netplan apply`.

### 2.2 Sincronització horària estricta

Kerberos rebutja l'autenticació si el rellotge difereix més de **5 minuts** del KDC. Els Linux es sincronitzen
amb l'emulador de PDC amb **chrony**:

```text
# /etc/chrony.conf (AlmaLinux)  ·  /etc/chrony/chrony.conf (Ubuntu)
server dc01.empresa.lab iburst
```

```bash
# systemctl restart chronyd          # a Ubuntu: chrony
$ chronyc sources -v
$ chronyc tracking | grep -E 'Reference|System time'
$ timedatectl
```

### 2.3 Tallafocs locals

| Sistema | Eina | Exemple |
| --- | --- | --- |
| AlmaLinux 10.3 | **firewalld** (zones i serveis) | `firewall-cmd --add-service={samba,nfs,cockpit} --permanent && firewall-cmd --reload` |
| Ubuntu 26.04 | **ufw** (sobre nftables) | `ufw allow from 10.10.0.0/16 to any port 445 proto tcp` · `ufw allow 2049/tcp` · `ufw enable` |
| Windows | **Windows Defender Firewall** | `Enable-NetFirewallRule -DisplayGroup "File and Printer Sharing"` |

Ports del domini que un client ha de poder fer servir cap al DC: 53, 88, 123 (UDP), 135, 389, 445, 464, 636, 3268 i el rang RPC dinàmic.

## 3. Unió de Linux a l'Active Directory

### 3.1 Components

| Component | Funció |
| --- | --- |
| **realmd** | Descobreix el domini i configura la resta de components amb una sola ordre (`realm join`) |
| **adcli** | Crea el compte d'equip a l'AD i el fitxer de claus `/etc/krb5.keytab` |
| **SSSD** | Dimoni que consulta l'AD (LDAP) i autentica (Kerberos), amb memòria cau per treballar sense connexió |
| **krb5** | Biblioteques i eines Kerberos (`kinit`, `klist`), configuració a `/etc/krb5.conf` |
| **NSS i PAM** | Fan que el sistema vegi els usuaris del domini (`getent passwd`) i que puguin iniciar sessió |
| **pam_mkhomedir** / oddjob | Crea la carpeta personal en el primer inici de sessió |

### 3.2 Unió

```bash
# dnf install realmd sssd adcli krb5-workstation oddjob oddjob-mkhomedir samba-common-tools   # AlmaLinux 10.3
# apt install realmd sssd sssd-tools adcli krb5-user libnss-sss libpam-sss packagekit         # Ubuntu 26.04

$ realm discover empresa.lab
# realm join --user=Administrador --computer-ou="OU=Linux,OU=Equips,OU=Empresa,DC=empresa,DC=lab" empresa.lab
$ realm list
$ id anna.puig@empresa.lab
$ getent passwd anna.puig@empresa.lab
```

A Ubuntu, activa la creació de la carpeta personal amb `pam-auth-update --enable mkhomedir`; a AlmaLinux,
`authselect select sssd with-mkhomedir --force` i `systemctl enable --now oddjobd`.

### 3.3 `sssd.conf`

`realm join` genera `/etc/sssd/sssd.conf` (permisos 600). Ajustos habituals:

```ini
[sssd]
domains = empresa.lab
services = nss, pam

[domain/empresa.lab]
id_provider = ad
access_provider = ad
ad_domain = empresa.lab
krb5_realm = EMPRESA.LAB
# permet iniciar sessió sense connexió amb el DC
cache_credentials = True
# "anna.puig" en lloc de "anna.puig@empresa.lab"
use_fully_qualified_names = False
# /home/empresa.lab/anna.puig
fallback_homedir = /home/%d/%u
default_shell = /bin/bash
# UID/GID calculats a partir del SID (mateix valor als Linux amb SSSD)
ldap_id_mapping = True
```

Els comentaris van en una línia pròpia: al final d'una opció passarien a formar part del valor.

Després de canviar-lo: `systemctl restart sssd` i, si cal buidar la memòria cau, `sss_cache -E`.

### 3.4 Control d'accés i `sudo` per a grups del domini

```bash
# realm deny --all
# realm permit -g GG_Informatica GG_Suport            # només aquests grups poden iniciar sessió
# echo '%GG_Informatica ALL=(ALL) ALL' > /etc/sudoers.d/10-gg-informatica    # amb use_fully_qualified_names = False
# chmod 440 /etc/sudoers.d/10-gg-informatica && visudo -cf /etc/sudoers.d/10-gg-informatica
```

Si el nom del grup porta espais (com *Domain Admins*), s'escapen: `%domain\ admins ALL=(ALL) ALL`.

### 3.5 Inici de sessió únic

```bash
$ ssh anna.puig@alma01                  # primera vegada: contrasenya del domini → crea /home/empresa.lab/anna.puig
$ klist                                 # ja té TGT de EMPRESA.LAB
$ ssh -K ubu01                          # amb GSSAPI, entra a un altre membre sense contrasenya
```

Per a l'SSH amb Kerberos, al servidor: `GSSAPIAuthentication yes` a `sshd_config`.

## 4. Compartició de recursos

### 4.1 SMB/CIFS amb Samba

**SMB** (*Server Message Block*, 445 TCP) és el protocol de compartició de fitxers i impressores de Windows. La
versió actual és **SMB 3.1.1** (xifratge AES i integritat prèvia a l'autenticació). **SMBv1 està obsolet i
desactivat** (WannaCry el va explotar). **Samba** és la implementació lliure: fa de servidor de fitxers per a
Windows, de membre del domini i, fins i tot, de controlador de domini.

Servidor de fitxers membre del domini a `alma01`. Per a un servidor Samba, l'equip de Samba recomana fer servir
**winbind** en lloc de SSSD; amb realmd s'indica en unir-se:
`realm join --membership-software=samba --client-software=winbind empresa.lab`. A `ubu01` (client) es manté SSSD.

```ini
# /etc/samba/smb.conf
[global]
    workgroup = EMPRESA
    realm = EMPRESA.LAB
    security = ads
    idmap config * : backend = tdb
    idmap config * : range = 3000-7999
    idmap config EMPRESA : backend = rid
    idmap config EMPRESA : range = 10000-999999
    winbind use default domain = yes
    vfs objects = acl_xattr
    map acl inherit = yes
    server min protocol = SMB2_10
    log file = /var/log/samba/log.%m

[comercial]
    path = /srv/samba/comercial
    read only = no
    valid users = @DL_Comercial_RW @DL_Comercial_R
    write list = @DL_Comercial_RW
    create mask = 0660
    directory mask = 2770

[homes$]
    path = /srv/samba/homes
    read only = no
    browseable = no
```

```bash
# dnf install samba samba-winbind samba-winbind-clients
# testparm                                              # valida smb.conf i mostra la configuració efectiva
# net ads testjoin                                      # comprova la unió al domini
# mkdir -p /srv/samba/comercial && chgrp "DL_Comercial_RW" /srv/samba/comercial && chmod 2770 /srv/samba/comercial
# semanage fcontext -a -t samba_share_t "/srv/samba(/.*)?" && restorecon -Rv /srv/samba   # SELinux a AlmaLinux
# systemctl enable --now smb winbind
$ smbclient -L //alma01 -k                              # llista recursos amb el tiquet Kerberos
$ smbstatus                                              # connexions actives
```

Client Linux (muntatge CIFS):

```bash
# dnf install cifs-utils           # apt install cifs-utils
# mount -t cifs //alma01.empresa.lab/comercial /mnt/comercial -o sec=krb5,cruid=anna.puig,multiuser
# /etc/fstab:
//alma01.empresa.lab/comercial  /mnt/comercial  cifs  sec=krb5,multiuser,_netdev,nofail  0 0
```

Client Windows: `\\alma01\comercial` a l'Explorador, `net use S: \\alma01\comercial` o la GPO de l'A3.

### 4.2 NFSv4

**NFS** (*Network File System*) és el protocol de compartició nadiu d'Unix/Linux. **NFSv4** fa servir un sol
port (**2049 TCP**), no necessita `rpcbind` cap als clients, té un espai de noms únic i admet Kerberos
(`sec=krb5`, `krb5i` amb integritat, `krb5p` amb xifratge).

```text
# /etc/exports (alma01)
/srv/nfs/projectes   10.10.10.0/24(rw,sync,root_squash,no_subtree_check)
/srv/nfs/publica     10.10.0.0/16(ro,sync,root_squash,no_subtree_check)
```

| Opció | Significat |
| --- | --- |
| `rw` / `ro` | Lectura i escriptura / només lectura |
| `sync` | Confirma les escriptures quan són al disc (més segur que `async`) |
| `root_squash` | **Per defecte**: el root del client es tracta com `nobody`. `no_root_squash` és un forat de seguretat (C038 l'explota) |
| `all_squash` | Tots els usuaris remots com a anònims |
| `sec=krb5p` | Autenticació Kerberos i xifratge (bastionatge de C037) |

```bash
# dnf install nfs-utils && systemctl enable --now nfs-server
# exportfs -ra                         # rellegeix /etc/exports
# exportfs -v                          # exportacions actives amb opcions
# firewall-cmd --add-service=nfs --permanent && firewall-cmd --reload

# client (ubu01)
# apt install nfs-common
$ showmount -e alma01                  # només NFSv3 (necessita rpcbind al servidor)
# mount -t nfs4 alma01:/srv/nfs/projectes /mnt/projectes
# /etc/fstab:
alma01.empresa.lab:/srv/nfs/projectes  /mnt/projectes  nfs4  defaults,_netdev,nofail  0 0
```

Amb `sec=sys` (per defecte), NFS es refia de l'UID que diu el client: per això els usuaris han de tenir el
**mateix UID a tots els equips**, cosa que SSSD amb `ldap_id_mapping` garanteix per als usuaris del domini, però **només entre equips amb SSSD**.
Al nostre laboratori, `alma01` fa servir winbind, que calcula els UID d'una altra manera: el mateix usuari hi té un UID diferent
que a `ubu01`. Solucions: el mateix mètode a tots els equips, l'atribut `uidNumber` a l'AD o NFS amb Kerberos.

### 4.3 SMB o NFS?

| | SMB (Samba) | NFSv4 |
| --- | --- | --- |
| Clients naturals | Windows, macOS, Linux | Linux, Unix |
| Autenticació | Per usuari (Kerberos/NTLM) en cada connexió | Per equip i UID (`sec=sys`) o per usuari (Kerberos) |
| Permisos | ACL NTFS (Samba les desa en atributs estesos) | Permisos POSIX i ACL NFSv4 |
| Ús típic al laboratori | Carpetes de departament i personals | Directoris de projectes i dades entre servidors |

## 5. Permisos: NTFS i ACL POSIX

### 5.1 Dos nivells a Windows

L'accés a una carpeta compartida es decideix amb **dos** conjunts de permisos: els del **recurs compartit**
(*Share*: Lectura, Canvi, Control total) i els del **sistema de fitxers NTFS**. El permís efectiu és el **més
restrictiu** dels dos. La pràctica habitual: recurs compartit amb *Control total* per a *Authenticated Users* i
tot el control real a NTFS.

| Permís NTFS | Permet |
| --- | --- |
| Lectura | Veure fitxers i atributs |
| Lectura i execució | + executar programes |
| Mostra el contingut de la carpeta | Llistar (només carpetes) |
| Escriptura | Crear fitxers i escriure |
| Modificació | + esborrar |
| Control total | + canviar permisos i prendre'n la propietat |

Característiques: **herència** de la carpeta pare, entrades **Denega** (tenen prioritat sobre les de Permet
explícites del mateix nivell) i **permisos efectius** (pestanya *Accés efectiu*).

```powershell
PS> New-SmbShare -Name comercial -Path D:\Comercial -FullAccess "Authenticated Users"
PS> icacls D:\Comercial /grant "EMPRESA\DL_Comercial_RW:(OI)(CI)M" "EMPRESA\DL_Comercial_R:(OI)(CI)RX"
PS> icacls D:\Comercial /inheritance:r             # trenca l'herència (abans, copia les entrades necessàries)
PS> Get-Acl D:\Comercial | Format-List
```

### 5.2 ACL POSIX a Linux

Els permisos clàssics (`rwx` per a propietari, grup i altres) no permeten donar permisos a dos grups diferents.
Les **ACL POSIX** sí:

```bash
$ getfacl /srv/nfs/projectes
# setfacl -m g:GG_Informatica:rwx /srv/nfs/projectes          # entrada per a un grup
# setfacl -m u:anna.puig:rx /srv/nfs/projectes                 # entrada per a un usuari
# setfacl -d -m g:GG_Informatica:rwx /srv/nfs/projectes        # ACL per defecte: l'hereten els fitxers nous
# setfacl -x u:anna.puig /srv/nfs/projectes                    # treu una entrada
# setfacl -b /srv/nfs/projectes                                # treu totes les entrades
$ ls -l                                                        # un "+" després dels permisos indica que hi ha ACL
```

La **màscara** (`mask::`) limita els permisos màxims de totes les entrades de grup i d'usuaris amb nom.

### 5.3 Equivalències

| Concepte | NTFS | POSIX |
| --- | --- | --- |
| Granularitat | 14 permisos especials agrupats en 6 de bàsics | `r`, `w`, `x` |
| Herència | Automàtica, configurable per entrada (`OI`, `CI`) | Només amb ACL per defecte (`-d`) en directoris |
| Denegació explícita | Sí | No (només absència de permís) |
| Eines | Pestanya Seguretat, `icacls`, `Get-Acl` | `chmod`, `chown`, `getfacl`, `setfacl` |

Samba amb `vfs objects = acl_xattr` guarda les ACL de Windows en atributs estesos del fitxer: des d'un Windows
s'administren els permisos del recurs `comercial` amb la pestanya Seguretat habitual, encara que el servidor sigui Linux.

## 6. Treball en grup: accés creuat

Cada equip prova l'accés de tots els clients a tots els recursos i omple una taula com aquesta:

| Client | Usuari | Recurs | Esperat | Obtingut | Evidència |
| --- | --- | --- | --- | --- | --- |
| Windows 11 | `anna.puig` (GG_Vendes) | `\\alma01\comercial` | Llegir i escriure | | Captura |
| Ubuntu Desktop | `joan.serra` (GG_Direccio) | `//alma01/comercial` (CIFS) | Només llegir | | `touch` falla |
| `ubu01` | `root` | `alma01:/srv/nfs/projectes` | Sense permís (root_squash) | | `ls -ln` |
| Windows 11 | `anna.puig` | Impressora HP (A6) | Imprimir | | Cua de treballs |

## 7. Comprovació

```bash
$ realm list && id anna.puig
$ chronyc tracking | grep 'System time'
$ testparm -s 2>/dev/null | head -20
$ smbclient //alma01/comercial -k -c 'ls'
# exportfs -v
$ findmnt -t cifs,nfs4
$ getfacl /srv/nfs/projectes
```

**D5:** esquema de l'escenari heterogeni, requisits comprovats (DNS, temps, tallafocs), configuració de SSSD,
Samba i NFS comentada, taula de permisos i resultats del treball en grup.

## Autoavaluació

??? question "Un Ubuntu no es pot unir al domini i `realm discover` no troba res. Què comproves primer?"
    La resolució DNS: que el servidor DNS del client sigui `dc01` (o un que li reenviï `empresa.lab`) i que
    `dig -t SRV _ldap._tcp.empresa.lab` retorni el DC.

??? question "Per què és perillós `no_root_squash`?"
    Perquè el root de qualsevol client que pugui muntar l'exportació és també root als fitxers del servidor:
    pot crear un executable SUID de root a la carpeta compartida i escalar privilegis.

??? question "Un usuari té Control total al recurs compartit i Lectura a NTFS. Què pot fer per la xarxa?"
    Només llegir: el permís efectiu és el més restrictiu dels dos nivells.

??? question "Què aporta `ldap_id_mapping = True` a SSSD en un entorn amb NFS?"
    Calcula l'UID i el GID a partir del SID de l'AD amb el mateix algorisme a tots els equips, de manera que un
    usuari té el mateix UID a tots els Linux **que fan servir SSSD** i els permisos NFS són coherents. Un equip amb winbind
    en calcularia un altre.

??? question "Com dones permís de lectura a un segon grup en un directori Linux sense canviar-ne el grup propietari?"
    Amb una ACL POSIX: `setfacl -m g:NomGrup:rx directori`, i `setfacl -d -m ...` perquè l'heretin els fitxers nous.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 6a Identifica la necessitat de compartir recursos en xarxa entre diferents sistemes operatius. | 1 |
| 6b* Estableix nivells de seguretat per controlar l'accés del client als recursos compartits (NTFS, ACL POSIX, Kerberos). | 3.4, 4, 5 |
| 6c* Comprova la connectivitat de la xarxa en un escenari heterogeni (DNS, temps, tallafocs). | 2 |
| 6d Descriu la funcionalitat dels serveis que permeten compartir recursos en xarxa. | 4 |
| 6e* Instal·la i configura serveis per compartir recursos en xarxa (Samba, NFSv4, unió al domini). | 3, 4 |
| 6f Comprova el funcionament dels serveis instal·lats. | 7 |
| 6g Treballa en grup per accedir a sistemes de fitxers i impressores en xarxa des d'equips amb diferents sistemes operatius. | 6 |
| 6h Documenta la configuració dels serveis instal·lats. | 7 |
| 1e* Integra el servei de directori amb altres serveis (compartició de fitxers). | 4.1 |
| 1g* Utilitza el servei de directori com a mecanisme d'acreditació centralitzada (Kerberos a Linux). | 3.5 |
| 1h* Realitza la configuració del client per a la seva integració en el servei de directori (Ubuntu i AlmaLinux). | 3 |
