# 6. Integració de sistemes operatius en xarxa lliures i propietaris

!!! abstract "Resultat d'aprenentatge"
    **RA6.** Integra sistemes operatius lliures i propietaris, justificant i garantint-ne la interoperabilitat.

    A la pràctica: [Guia del laboratori · A5](../a5-integracio.md).

## 6.1 Descripció d'escenaris heterogenis

Un **escenari heterogeni** barreja sistemes diferents. És el cas normal: ordinadors amb Windows, servidors amb Linux, portàtils amb macOS i una cabina d'emmagatzematge.

### Per què passa

Cost de llicències, aplicacions que només van en un sistema, fusions d'empreses, equips heretats o preferències tècniques.

### Escenaris típics

| Escenari | Solució |
| --- | --- |
| Clients Windows, servidor de fitxers Linux | **Samba** |
| Servidors Linux en un domini de Windows | **SSSD** i Kerberos |
| Només Linux | **NFS** i FreeIPA |
| Domini sense Windows Server | **Samba AD** |
| Aplicació de Windows per a clients diversos | Web o escriptori remot |

### Què s'ha de fer coincidir

| Aspecte | Linux | Windows | Pont |
| --- | --- | --- | --- |
| **Identitat** | UID i GID (números) | SID | **Mapatge** d'identificadors |
| **Permisos** | rwx i ACL POSIX | ACL de NTFS | ACL de NFSv4, Samba |
| **Autenticació** | PAM | Kerberos, NTLM | Kerberos |
| **Fitxers** | NFS | SMB | SMB a tots dos |
| **Text** | LF, UTF-8 | CRLF, UTF-16 en alguns casos | UTF-8 |
| **Noms** | Distingeix majúscules | No | Evitar noms que només es diferencien en això |
| **Hora** | NTP | W32Time | La mateixa font |

El problema més difícil no és la xarxa: és la **identitat**. Que la Berta sigui la mateixa persona a tot arreu.

### Comprovar la connectivitat

Per capes i en aquest ordre: adreça → DNS (també l'**invers**) → hora → port → autenticació → permisos.

```bash
getent hosts dc01.empresa.lab
chronyc tracking
nc -zv dc01.empresa.lab 445
kinit berta && klist
```

## 6.2 Instal·lació, configuració i ús de serveis de xarxa per compartir recursos

### SMB

El protocol de Windows, també disponible a Linux amb **Samba**.

| Versió | Notes |
| --- | --- |
| **SMB 1** | Obsoleta i perillosa (WannaCry, 2017): **desactivada** |
| SMB 2 | Més eficient |
| **SMB 3** | Xifratge, diversos canals; **3.1.1** és l'actual |

Port **445/TCP**. **Signar** impedeix modificar missatges i frena els atacs de retransmissió; **xifrar** també n'amaga el contingut.

```ini title="/etc/samba/smb.conf"
[projectes]
    path = /srv/projectes
    valid users = @projectes
    read only = no
    create mask = 0660
    directory mask = 2770
```

`testparm` comprova la configuració.

| Component | Funció |
| --- | --- |
| `smbd` | Fitxers i impressores |
| `nmbd` | Noms NetBIOS, antic; normalment no cal |
| `winbindd` | Usuaris del domini |

### NFS

El protocol natiu entre sistemes Unix.

| | NFSv3 | **NFSv4** |
| --- | --- | --- |
| Ports | 2049 i altres | **Només 2049** |
| Estat | Sense | Amb |
| Seguretat | Confia en l'adreça i l'UID del client | **Kerberos** opcional |
| ACL | No | Sí |

```text title="/etc/exports"
/srv/dades  10.10.10.0/24(rw,sync,no_subtree_check,sec=krb5p)
```

| `sec=` | Protegeix |
| --- | --- |
| `sys` | Res: es creu l'UID que diu el client |
| `krb5` | Autentica l'usuari |
| `krb5i` | A més, integritat |
| `krb5p` | A més, xifratge |

!!! warning "NFS amb `sec=sys`"
    Si algú és administrador del seu equip, pot crear un usuari amb l'UID d'un altre i llegir-ne els fitxers. Només és acceptable en xarxes de servidors controlades. `root_squash`, actiu per defecte, evita que el `root` del client ho sigui al servidor.

### Quin triar

| | SMB | NFS |
| --- | --- | --- |
| Clients | Windows, macOS, Linux | Linux, Unix, hipervisors |
| Autentica | **L'usuari** | L'equip (sys) o l'usuari (Kerberos) |
| Ideal per a | Persones | Servidors i màquines virtuals |

Compartir la **mateixa carpeta** per tots dos alhora és possible, però complica bloquejos i permisos: s'evita si es pot.

### Altres serveis

| Servei | Ús |
| --- | --- |
| **SFTP** | Transferir amb seguretat |
| **WebDAV** | Fitxers per HTTPS |
| **iSCSI** | Un **disc** per xarxa: el munta **un** servidor |
| **Nextcloud** | Sincronitzar amb mòbils |

## 6.3 Configuració de recursos compartits en xarxa

### Dos nivells de permisos

```text
usuari ──► permisos del RECURS ──► permisos del SISTEMA DE FITXERS ──► fitxer
```

S'apliquen **tots dos** i guanya **el més restrictiu**. L'habitual és posar un permís ampli al recurs i afinar al sistema de fitxers.

| Recurs | Fitxers | Resultat |
| --- | --- | --- |
| Lectura | Modificar | **Lectura** |
| Control total | Lectura | **Lectura** |
| Control total | Modificar | Modificar |

### Permisos de Linux per a grups

| Recurs | Efecte |
| --- | --- |
| **setgid** al directori (`2770`) | Els fitxers nous hereten el grup |
| **ACL per defecte** | Els fitxers nous hereten els permisos |
| **Bit enganxós** (`1777`) | Només el propietari esborra els seus fitxers |

```bash
sudo mkdir -p /srv/projectes
sudo chgrp projectes /srv/projectes
sudo chmod 2770 /srv/projectes
sudo setfacl -m g:auditoria:rx -m d:g:auditoria:rx /srv/projectes
```

Sense l'ACL **per defecte** (`d:`), els fitxers nous no tindran el permís del grup d'auditoria.

### Muntar

| Des de | Cap a | Ordre |
| --- | --- | --- |
| Linux | SMB | `mount -t cifs //srv/projectes /mnt -o sec=krb5` |
| Linux | NFS | `mount -t nfs4 srv:/srv/dades /mnt` |
| Windows | SMB | `New-PSDrive -Name P -PSProvider FileSystem -Root \\srv\projectes -Persist` |

De manera permanent, amb `/etc/fstab` i `_netdev`, o amb **automuntatge**: es munta quan s'hi accedeix i no bloqueja l'arrencada si el servidor no hi és. Les credencials van en un fitxer amb permisos `600`, mai a `fstab`.

### Bones pràctiques

- Permisos a **grups**, no a persones.
- Noms sense espais ni accents als recursos.
- **Quotes**.
- Enumeració basada en l'accés: cadascú veu només les carpetes on pot entrar.
- Instantànies perquè els usuaris recuperin versions.
- Auditoria de les carpetes sensibles.

### DFS

Un **espai de noms** (`\\empresa.lab\dades`) amaga quin servidor hi ha al darrere. Es pot canviar de màquina sense tocar els clients.

## 6.4 Utilització de xarxes heterogènies

### Linux dins d'un domini

```bash
sudo realm join --user=administrador empresa.lab
id berta@empresa.lab
```

| Component | Funció |
| --- | --- |
| **realmd** | Descobreix el domini i configura la resta |
| **SSSD** | Pregunta al domini, i **desa credencials** per treballar sense connexió |
| **Kerberos** | Autentica |
| **NSS i PAM** | Fan que el sistema ho faci servir |

| Mapatge | Com obté l'UID |
| --- | --- |
| **Algorísmic** | El calcula a partir del SID: el mateix a tots els equips amb la mateixa configuració |
| **POSIX** | El llegeix d'atributs del directori |

Si dos servidors fan servir mètodes diferents, la Berta tindrà **dos UID** i els permisos de NFS no quadraran.

### Què fer i què no

| Es pot | Costa o no es pot |
| --- | --- |
| Mateix usuari i contrasenya a tot arreu | Aplicar totes les GPO a Linux |
| Entrar amb SSH sense contrasenya (Kerberos) | Barrejar permisos complexos entre sistemes |
| Regles de `sudo` segons grups del domini | Executar programes d'un sistema a l'altre sense més |

SSSD aplica les GPO de **control d'accés**. La resta de configuració de Linux es gestiona amb **Ansible**.

### Treballar en equip

Accedir als mateixos fitxers des de sistemes diferents demana acords: **formats oberts** (ODF, PDF, CSV en UTF-8), noms compatibles (sense `: * ? " < > |`), i saber que el **bloqueig** d'un fitxer pot no veure's des d'un altre protocol.

### Comprovar que funciona

| Prova | Com |
| --- | --- |
| El servei escolta | `ss -tlnp`, `Get-SmbShare` |
| El recurs és visible | `smbclient -L //srv --use-kerberos=required`, `showmount -e srv` |
| Qui hi ha connectat | `smbstatus`, `Get-SmbSession` |
| Es pot escriure amb qui toca | Crear un fitxer amb un usuari **autoritzat** |
| **No** es pot amb qui no toca | El mateix amb un que **no** ho està |
| L'altre sistema el llegeix | Obrir-lo des de l'altre client |

La prova negativa és la que més s'oblida.

## Complements

### Problemes habituals

| Símptoma | Causa probable |
| --- | --- |
| «Accés denegat» amb permisos correctes | SELinux, permís del recurs o grup nou sense tornar a entrar |
| Fitxers de `nobody` | Mapatge d'identitats de NFSv4 |
| Funciona per IP i no per nom | DNS o Kerberos, que **necessita el nom** |
| Funcionava i ha deixat de fer-ho | Hora desajustada, tiquet caducat |
| Noms amb caràcters estranys | Codificació |

A AlmaLinux, SELinux exigeix etiquetar les carpetes compartides (`samba_share_t`). S'etiqueta: **no es desactiva** SELinux.

### Documentar un recurs

Nom, ruta, servidor, protocol, grups i permisos, propietari de les dades, còpies, quota i data de revisió.

## Preguntes de repàs

??? question "Permís de recurs: lectura. NTFS: control total. Què pot fer l'usuari per xarxa?"
    Només llegir: guanya el més restrictiu.

??? question "Per què NFS amb `sec=sys` no és segur en una xarxa d'usuaris?"
    Es creu l'UID que declara el client. Qui sigui administrador del seu equip pot suplantar qualsevol.

??? question "Els fitxers nous d'una carpeta compartida surten amb el grup personal de cada usuari. Què falta?"
    El bit setgid al directori (`chmod 2770`).

??? question "El mateix usuari té UID diferents en dos servidors del domini. Per què?"
    Fan servir mètodes de mapatge diferents. Han de tenir la mateixa configuració.

??? question "Un recurs va bé amb `\\10.10.10.21\dades` però falla amb el nom. On mires?"
    Al DNS i a Kerberos. Per IP es fa servir un altre mètode d'autenticació.

??? question "SMB o iSCSI per a una carpeta de departament?"
    SMB. iSCSI ofereix un disc sencer a un servidor, no fitxers compartits a molts usuaris.

??? question "Has afegit un usuari a un grup i encara no pot entrar. Què li dius?"
    Que tanqui la sessió i torni a entrar, perquè s'actualitzin els seus grups.
