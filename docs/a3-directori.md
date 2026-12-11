# A3 · Servei de directori: Active Directory i LDAP

> **RA1.** Administra el servei de directori interpretant-ne especificacions i integrant-lo en una xarxa.

!!! abstract "A3 · Active Directory i LDAP (18 h, setmanes 7–12)"
    - **Pt3.1** Instal·lació d'AD DS i promoció de `dc01`, DNS integrat i reenviament condicional.
    - **Pt3.2** Objectes: OU, usuaris, equips i grups amb AGDLP; unió del Windows 11.
    - **Pt3.3** Directives de grup.
    - **Pt3.4** Consultes LDAP des de Linux, esquema i Kerberos.
    - **D3** Estructura del domini. **Q1 i PP1** tanquen el 1r trimestre.

## 1. Servei de directori

Un **servei de directori** és una base de dades jeràrquica, optimitzada per a moltes lectures i poques
escriptures, que guarda informació sobre els objectes d'una organització (persones, equips, grups, impressores,
recursos) i la fa disponible a la xarxa amb un protocol estàndard. Permet:

- **Identificació centralitzada**: un sol compte per usuari per a tots els equips i serveis.
- **Autenticació i autorització**: qui és cadascú (Kerberos) i a què té accés (grups).
- **Administració centralitzada**: polítiques aplicades a molts equips d'una vegada (GPO).
- **Localització de recursos**: quin servidor ofereix què.

### 1.1 Estructura: el DIT i la nomenclatura X.500

Les entrades formen un arbre, el **DIT** (*Directory Information Tree*). Cada entrada té un nom únic, el **DN**
(*Distinguished Name*), format per la cadena de **RDN** (*Relative Distinguished Name*) des de l'entrada fins a l'arrel.

```text
DC=lab
 └─ DC=empresa                                   ← arrel del domini: DC=empresa,DC=lab
     ├─ CN=Users                                 ← contenidor per defecte (no admet GPO)
     ├─ CN=Computers
     ├─ OU=Domain Controllers
     └─ OU=Empresa
         ├─ OU=Usuaris
         │   ├─ OU=Vendes
         │   │   └─ CN=Anna Puig                 ← DN: CN=Anna Puig,OU=Vendes,OU=Usuaris,OU=Empresa,DC=empresa,DC=lab
         │   └─ OU=Informatica
         ├─ OU=Grups
         ├─ OU=Equips
         │   ├─ OU=Windows
         │   └─ OU=Linux
         └─ OU=Servidors
```

| Atribut | Nom | Ús |
| --- | --- | --- |
| `DC` | *Domain Component* | Cada part del nom DNS del domini |
| `OU` | *Organizational Unit* | Contenidor per organitzar objectes, **delegar** administració i **vincular GPO** |
| `CN` | *Common Name* | Nom d'un objecte (usuari, grup, equip) o d'un contenidor del sistema |
| `O`, `C`, `L` | Organització, país, localitat | Habituals a X.500/OpenLDAP; poc usats a l'AD |

Altres formes de nom a l'AD: **UPN** (`anna.puig@empresa.lab`, per iniciar sessió), **sAMAccountName**
(`anna.puig`, màxim 20 caràcters, forma `EMPRESA\anna.puig`), **objectGUID** (no canvia mai) i **SID**
(identificador de seguretat, el que fan servir els permisos).

### 1.2 LDAP

**LDAP** (*Lightweight Directory Access Protocol*, RFC 4511) és el protocol per consultar i modificar el
directori. Operacions: `bind` (autenticar-se), `search`, `compare`, `add`, `modify`, `delete`, `modrdn`, `unbind`.

| Port | Protocol | Ús |
| --- | --- | --- |
| 389 TCP/UDP | LDAP | Consultes; amb **StartTLS** o signatura/segellat SASL es pot protegir |
| 636 TCP | **LDAPS** | LDAP dins de TLS des del primer byte; necessita certificat al DC |
| 3268 / 3269 TCP | Catàleg global (LDAP / LDAPS) | Cerques a tot el bosc |
| 88 TCP/UDP | Kerberos | Autenticació |
| 464 TCP/UDP | kpasswd | Canvi de contrasenya Kerberos |
| 53 TCP/UDP | DNS | Localització del DC |
| 445 TCP | SMB | `SYSVOL` i `NETLOGON` (GPO i scripts) |
| 135 TCP + 49152–65535 | RPC | Replicació i administració |

### 1.3 L'esquema

L'**esquema** defineix quins tipus d'objecte poden existir i quins atributs tenen. Té dues parts:

- **Classes d'objecte** (`objectClass`): `user`, `group`, `computer`, `organizationalUnit`, `printQueue`…
  Poden ser **estructurals** (es poden instanciar), **abstractes** (només serveixen de base, com `top`) o
  **auxiliars** (afegeixen atributs a una altra classe, com `posixAccount` a OpenLDAP).
- **Atributs**: cada un amb un **OID** únic, una sintaxi (cadena, enter, DN, data…) i si és monovalor o multivalor.

Cada classe indica atributs **obligatoris** (*must*: sense ells l'objecte no es pot crear) i **opcionals** (*may*).
Per exemple, `user` hereta de `top → person → organizationalPerson`:

| Classe | Obligatoris (*must*) | Alguns opcionals (*may*) |
| --- | --- | --- |
| `top` | `objectClass` | `description` |
| `person` | `cn` | `sn`, `telephoneNumber`, `userPassword` |
| `user` (AD) | `sAMAccountName` (l'AD el genera si no el dones) | `givenName`, `mail`, `department`, `memberOf`, `userPrincipalName`, `uidNumber` |

```powershell
PS> Get-ADObject -SearchBase (Get-ADRootDSE).schemaNamingContext -Filter "lDAPDisplayName -eq 'user'" -Properties mustContain,systemMustContain,mayContain
PS> Get-ADObject -SearchBase (Get-ADRootDSE).schemaNamingContext -LDAPFilter "(lDAPDisplayName=department)" -Properties attributeID,attributeSyntax,isSingleValued
```

L'esquema es pot **estendre** (Exchange, LAPS i alguns programes ho fan), però és **irreversible** i afecta tot
el bosc: només el pot modificar un membre de *Schema Admins* contra el DC que té el rol de mestre d'esquema. A
classe el consultem amb `Get-ADObject` i amb **ADSI Edit** (`adsiedit.msc`), i l'estenem només en una VM de proves.

## 2. Active Directory Domain Services

### 2.1 Elements lògics

| Element | Definició |
| --- | --- |
| **Domini** | Límit d'administració i de replicació; té el seu nom DNS (`empresa.lab`) i la seva base de comptes |
| **Arbre** | Dominis amb un espai de noms DNS contigu (`empresa.lab`, `bcn.empresa.lab`) |
| **Bosc** | Un o més arbres que comparteixen esquema, configuració i catàleg global. **És el límit de seguretat real** |
| **Relació de confiança** | Permet que els usuaris d'un domini accedeixin a recursos d'un altre; dins d'un bosc són automàtiques i transitives |
| **OU** | Contenidor dins d'un domini per a delegació i GPO |

### 2.2 Elements físics

| Element | Definició |
| --- | --- |
| **Controlador de domini (DC)** | Servidor que té una còpia de la base de dades (`C:\Windows\NTDS\ntds.dit`) i respon a LDAP i Kerberos. La replicació és multimestre |
| **Lloc** (*site*) | Conjunt de subxarxes ben connectades; controla la replicació i quin DC fan servir els clients (`dssite.msc`) |
| **Catàleg global (GC)** | DC que, a més del seu domini, guarda un subconjunt d'atributs de tots els objectes del bosc |
| **RODC** | DC de només lectura per a seus sense seguretat física |

**Rols FSMO** (operacions de mestre únic): alguns canvis no poden ser multimestre.

| Rol | Àmbit | Funció |
| --- | --- | --- |
| Mestre d'esquema | Bosc | Únic que pot modificar l'esquema |
| Mestre de nomenclatura de dominis | Bosc | Afegeix i treu dominis del bosc |
| **Emulador de PDC** | Domini | Font de temps del domini, canvis de contrasenya urgents, bloquejos de comptes |
| Mestre RID | Domini | Reparteix blocs de RID per crear SID únics |
| Mestre d'infraestructura | Domini | Actualitza les referències a objectes d'altres dominis |

```powershell
PS> netdom query fsmo
PS> Get-ADDomain | Select-Object PDCEmulator,RIDMaster,InfrastructureMaster
PS> Get-ADForest | Select-Object SchemaMaster,DomainNamingMaster,GlobalCatalogs
```

### 2.3 Integració amb DNS

Sense DNS no hi ha domini: els clients troben els DC amb **registres SRV** que el servei *Netlogon* del DC
registra automàticament en una zona DNS integrada a l'AD (replicada amb l'AD, actualitzacions dinàmiques segures).

| Registre SRV | Què localitza |
| --- | --- |
| `_ldap._tcp.empresa.lab` | Servidors LDAP del domini |
| `_ldap._tcp.dc._msdcs.empresa.lab` | Controladors de domini |
| `_kerberos._tcp.empresa.lab` / `_kerberos._udp` | KDC (Kerberos) |
| `_kpasswd._tcp.empresa.lab` | Canvi de contrasenya |
| `_gc._tcp.empresa.lab` | Catàleg global |
| `_ldap._tcp.<lloc>._sites.empresa.lab` | DC d'un lloc concret |

A l'ABP, el DNS principal dels serveis és el **BIND** de 0375. Les dues opcions de convivència:
**reenviament condicional** (el BIND reenvia `empresa.lab` cap a `dc01`, i el DNS de l'AD reenvia la resta
cap al BIND) o **delegació** de la subzona. Fem servir el reenviament condicional.

### 2.4 Kerberos

**Kerberos v5** (RFC 4120, 88 TCP/UDP) és el protocol d'autenticació del domini. Cada DC és un **KDC** (*Key
Distribution Center*) amb dos serveis: l'**AS** (servei d'autenticació) i el **TGS** (servei de tiquets).

```text
 Client                                   KDC (dc01)                         Servidor (alma01, cifs)
   │ 1. AS-REQ (usuari + marca de temps xifrada) ─▶ AS
   │ ◀─ 2. AS-REP: TGT (xifrat amb la clau de krbtgt) + clau de sessió
   │ 3. TGS-REQ (TGT + servei cifs/alma01.empresa.lab) ─▶ TGS
   │ ◀─ 4. TGS-REP: tiquet de servei (xifrat amb la clau del compte del servidor)
   │ 5. AP-REQ (tiquet de servei + autenticador) ──────────────────────────────▶ │
   │ ◀────────────────────────────────────────────────── 6. accés (AP-REP opcional)
```

- El **TGT** (*Ticket Granting Ticket*) dura per defecte 10 hores; permet demanar tiquets sense tornar a escriure la contrasenya (inici de sessió únic).
- El **TGS** o tiquet de servei identifica l'usuari davant d'un servei concret, nomenat per un **SPN** (`cifs/alma01.empresa.lab`, `HTTP/www.empresa.lab`).
- Les marques de temps impedeixen la reutilització: si el rellotge del client i el del KDC difereixen més de **5 minuts**, l'autenticació falla. Per això l'emulador de PDC és la font de temps del domini i els Linux s'hi sincronitzen amb chrony (A5).

```powershell
PS> klist                 # tiquets de la sessió
PS> klist purge
PS> w32tm /query /status  # font de temps
```

## 3. Instal·lació i promoció del controlador de domini

Requisits de `dc01`: IP estàtica (`10.10.10.10/24`), nom definitiu, DNS apuntant a si mateix (`127.0.0.1` o la
seva IP) després de la promoció, actualitzacions aplicades i instantània prèvia a Proxmox.

```powershell
PS> Rename-Computer -NewName dc01 -Restart
PS> New-NetIPAddress -InterfaceAlias Ethernet -IPAddress 10.10.10.10 -PrefixLength 24 -DefaultGateway 10.10.10.1
PS> Set-DnsClientServerAddress -InterfaceAlias Ethernet -ServerAddresses 127.0.0.1

PS> Install-WindowsFeature AD-Domain-Services -IncludeManagementTools
PS> Install-ADDSForest -DomainName empresa.lab -DomainNetbiosName EMPRESA `
      -ForestMode Win2025 -DomainMode Win2025 -InstallDns `
      -SafeModeAdministratorPassword (Read-Host -AsSecureString "Contrasenya DSRM")
```

Els nivells funcionals `Win2025` exigeixen que tots els DC siguin Windows Server 2025; si n'hi ha d'anteriors,
cal un nivell més baix (`WinThreshold` = 2016). La contrasenya **DSRM** serveix per arrencar el DC en mode de
restauració dels serveis de directori: guarda-la.

Després del reinici:

```powershell
PS> Add-DnsServerConditionalForwarderZone -Name "serveis.lab" -MasterServers 10.10.10.11 -ReplicationScope Forest
PS> Set-DnsServerForwarder -IPAddress 10.10.10.11            # la resta de consultes, al BIND de 0375
PS> w32tm /config /manualpeerlist:"ntp.example.org" /syncfromflags:manual /reliable:yes /update
PS> dcdiag /q                                                  # sense sortida = sense errors
PS> repadmin /replsummary
```

Eines gràfiques equivalents: *Administrador del servidor → Afegeix rols → Serveis de domini d'Active Directory*
i l'assistent de promoció; **Windows Admin Center** també permet gestionar el domini des del navegador.

## 4. Objectes del domini

### 4.1 Unitats organitzatives i delegació

```powershell
PS> $base = "DC=empresa,DC=lab"
PS> New-ADOrganizationalUnit -Name Empresa -Path $base -ProtectedFromAccidentalDeletion $true
PS> "Usuaris","Grups","Equips","Servidors" | ForEach-Object { New-ADOrganizationalUnit -Name $_ -Path "OU=Empresa,$base" }
PS> "Vendes","Informatica","Direccio" | ForEach-Object { New-ADOrganizationalUnit -Name $_ -Path "OU=Usuaris,OU=Empresa,$base" }
PS> "Windows","Linux" | ForEach-Object { New-ADOrganizationalUnit -Name $_ -Path "OU=Equips,OU=Empresa,$base" }
PS> redircmp "OU=Windows,OU=Equips,OU=Empresa,$base"     # equips nous aquí, no a CN=Computers
```

La **delegació** (botó dret sobre l'OU → *Delega el control* a `dsa.msc`) permet, per exemple, que el grup
`GG_Suport` restableixi contrasenyes de l'OU Vendes sense ser administrador del domini.

### 4.2 Usuaris

```powershell
PS> New-ADUser -Name "Anna Puig" -GivenName Anna -Surname Puig -SamAccountName anna.puig `
      -UserPrincipalName anna.puig@empresa.lab -Department Vendes `
      -Path "OU=Vendes,OU=Usuaris,OU=Empresa,DC=empresa,DC=lab" `
      -AccountPassword (Read-Host -AsSecureString "Contrasenya inicial") `
      -ChangePasswordAtLogon $true -Enabled $true
PS> Get-ADUser anna.puig -Properties Department,MemberOf,LastLogonDate
PS> Set-ADUser anna.puig -Title "Comercial" -OfficePhone "93 000 00 00"
PS> Unlock-ADAccount anna.puig
PS> Disable-ADAccount anna.puig
```

**Plantilles d'usuari**: un compte desactivat (per exemple `_plantilla_vendes`) amb el departament, els grups i
la carpeta personal (`\\alma01\homes$\%username%`) configurats; es copia a `dsa.msc` per crear usuaris nous
amb les mateixes característiques. Amb PowerShell, el paràmetre `-Instance` fa el mateix. Les altes massives
des de CSV es fan amb guions (A8).

**Perfils mòbils i carpetes personals**: el perfil (`\\servidor\perfils$\%username%`) segueix l'usuari d'un
equip a un altre; la carpeta personal (*Home folder*) es munta com una unitat. Avui es prefereix la
**redirecció de carpetes** per GPO, més lleugera.

### 4.3 Equips

Unir el Windows 11 Pro Education al domini (requereix DNS apuntant a `dc01`):

```powershell
PS> Set-DnsClientServerAddress -InterfaceAlias Ethernet -ServerAddresses 10.10.10.10
PS> Add-Computer -DomainName empresa.lab -OUPath "OU=Windows,OU=Equips,OU=Empresa,DC=empresa,DC=lab" -Credential EMPRESA\Administrador -Restart
```

Un equip unit té un compte a l'AD (`PC-AULA01$`) amb una contrasenya que canvia sol cada 30 dies. Si la relació
es trenca (per exemple, després de restaurar una instantània antiga): `Test-ComputerSecureChannel -Repair`.
Els equips Linux (Ubuntu 26.04 i AlmaLinux 10.3) s'uneixen a l'[A5](a5-integracio.md) amb `realm join`.

### 4.4 Grups i estratègia AGDLP

| Tipus | Ús |
| --- | --- |
| **Seguretat** | Té SID: serveix per donar permisos i aplicar GPO |
| **Distribució** | Només llistes de correu |

| Àmbit | Pot contenir | Es fa servir per |
| --- | --- | --- |
| **Global** (G) | Usuaris i grups globals del mateix domini | Agrupar persones per funció (departament, càrrec) |
| **Local de domini** (DL) | Usuaris i grups globals i universals de qualsevol domini del bosc | Donar permisos sobre un recurs |
| **Universal** (U) | Usuaris i grups de qualsevol domini del bosc | Agrupar globals de diversos dominis (es replica al GC) |

**AGDLP**: els comptes (**A**ccounts) van a grups **G**lobals per funció, els globals van a grups **D**omain
**L**ocal per recurs i permís, i els **P**ermisos es donen només als grups locals de domini. Així, quan algú
canvia de departament, només canvies un grup; i quan canvia un permís, només toques un grup de recurs.

```text
anna.puig ─▶ GG_Vendes ─▶ DL_Comercial_RW ─▶ permís Modificar a \\alma01\comercial
joan.serra ─▶ GG_Direccio ─▶ DL_Comercial_R  ─▶ permís Lectura   a \\alma01\comercial
```

```powershell
PS> New-ADGroup -Name GG_Vendes -GroupScope Global -GroupCategory Security -Path "OU=Grups,OU=Empresa,DC=empresa,DC=lab"
PS> New-ADGroup -Name DL_Comercial_RW -GroupScope DomainLocal -GroupCategory Security -Path "OU=Grups,OU=Empresa,DC=empresa,DC=lab"
PS> Add-ADGroupMember -Identity GG_Vendes -Members anna.puig
PS> Add-ADGroupMember -Identity DL_Comercial_RW -Members GG_Vendes
PS> Get-ADGroupMember DL_Comercial_RW -Recursive | Select-Object SamAccountName
```

Grups predeterminats que cal conèixer: *Domain Admins*, *Enterprise Admins*, *Schema Admins* (tots tres amb
privilegis màxims: com menys membres, millor), *Domain Users*, *Domain Computers*, *Account Operators*,
*Print Operators*, *Remote Desktop Users*, *Protected Users*.

## 5. Directives de grup (GPO)

Una **GPO** és un conjunt de configuracions (registre, seguretat, scripts, programari, preferències) que s'aplica
a usuaris i equips. Té dues parts: **Configuració de l'equip** (s'aplica en arrencar) i **Configuració de
l'usuari** (en iniciar sessió). Es guarda en dos llocs: el contenidor a l'AD i els fitxers a
`\\empresa.lab\SYSVOL\empresa.lab\Policies\{GUID}`.

**Ordre d'aplicació LSDOU**: **L**ocal → **S**ite (lloc) → **D**omini → **OU** (de la més externa a la més interna).
Si dues GPO configuren el mateix, guanya l'última aplicada (la de l'OU més propera). Modificadors:

| Opció | Efecte |
| --- | --- |
| **Exigit** (*Enforced*) | La GPO s'imposa a les de nivells inferiors i no es pot bloquejar |
| **Bloqueja l'herència** | L'OU no rep les GPO dels nivells superiors (excepte les exigides) |
| **Filtratge de seguretat** | Només s'aplica als usuaris o equips d'un grup (per defecte, *Authenticated Users*) |
| **Filtre WMI** | Només si es compleix una condició (per exemple, Windows 11) |
| **Processament de bucle invers** | Aplica la configuració d'usuari segons l'OU de l'equip (aules, quioscos) |

```powershell
PS> New-GPO -Name "GPO_Usuaris_Vendes" | New-GPLink -Target "OU=Vendes,OU=Usuaris,OU=Empresa,DC=empresa,DC=lab"
PS> Set-GPRegistryValue -Name "GPO_Usuaris_Vendes" -Key "HKCU\Software\Policies\Microsoft\Windows\Control Panel\Desktop" -ValueName ScreenSaveTimeOut -Type String -Value 600
PS> Get-GPInheritance -Target "OU=Vendes,OU=Usuaris,OU=Empresa,DC=empresa,DC=lab"
PS> Backup-GPO -All -Path C:\Copies\GPO
```

Al client: `gpupdate /force` (aplica ara), `gpresult /r` (quines GPO s'han aplicat i per què) i
`gpresult /h informe.html`. L'eina gràfica és la **Consola de gestió de directives de grup** (`gpmc.msc`), amb
*Modelatge* i *Resultats* de directives de grup.

Exemples útils a l'organització simulada: unitat `S:` assignada a `\\alma01\comercial` (preferències), fons
d'escriptori corporatiu, bloqueig de pantalla, desplegament de la impressora (A6) i la **directiva de
contrasenyes** del domini (a la *Default Domain Policy*: longitud mínima, historial, bloqueig després d'intents
fallits). Per a polítiques diferents per a un grup concret es fan servir els **objectes de configuració de
contrasenya** (*Fine-Grained Password Policies*).

## 6. Consultes i filtres LDAP

### 6.1 Sintaxi dels filtres (RFC 4515)

| Filtre | Significat |
| --- | --- |
| `(objectClass=user)` | Igualtat |
| `(cn=Anna*)` | Comença per |
| `(&(objectClass=user)(department=Vendes))` | I |
| `(|(department=Vendes)(department=Direccio))` | O |
| `(!(userAccountControl:1.2.840.113556.1.4.803:=2))` | No desactivats (regla de coincidència de bits de l'AD) |
| `(memberOf=CN=GG_Vendes,OU=Grups,OU=Empresa,DC=empresa,DC=lab)` | Membres directes d'un grup |
| `(memberOf:1.2.840.113556.1.4.1941:=CN=DL_Comercial_RW,...)` | Membres recursius (*LDAP_MATCHING_RULE_IN_CHAIN*) |
| `(servicePrincipalName=*)` | Comptes amb SPN (els que C038 buscarà per fer *Kerberoasting*) |

### 6.2 Des de Linux amb `ldapsearch`

```bash
# dnf install openldap-clients krb5-workstation        # AlmaLinux
# apt install ldap-utils krb5-user                      # Ubuntu
$ ldapsearch -x -H ldap://dc01.empresa.lab -b "" -s base namingContexts      # RootDSE, sense autenticar
$ kinit anna.puig@EMPRESA.LAB && klist
$ ldapsearch -H ldap://dc01.empresa.lab -Y GSSAPI -b "DC=empresa,DC=lab" \
    "(&(objectClass=user)(department=Vendes))" cn mail sAMAccountName
$ ldapsearch -H ldaps://dc01.empresa.lab -D "anna.puig@empresa.lab" -W -b "OU=Grups,OU=Empresa,DC=empresa,DC=lab" "(objectClass=group)" cn member
```

`-x` és autenticació simple (contrasenya; només sobre LDAPS o StartTLS `-ZZ`), `-Y GSSAPI` fa servir el tiquet
Kerberos, `-b` és la base de la cerca i `-s` l'abast (`base`, `one`, `sub`).

### 6.3 Des de PowerShell

```powershell
PS> Get-ADUser -Filter "Department -eq 'Vendes' -and Enabled -eq 'True'" -Properties Department | Select-Object Name,SamAccountName
PS> Get-ADUser -LDAPFilter "(&(objectClass=user)(department=Vendes))"
PS> Search-ADAccount -AccountInactive -TimeSpan 90.00:00:00 -UsersOnly
PS> Search-ADAccount -LockedOut
PS> Get-ADComputer -Filter * -SearchBase "OU=Linux,OU=Equips,OU=Empresa,DC=empresa,DC=lab"
```

## 7. Eines d'administració

| Eina | Ordre | Ús |
| --- | --- | --- |
| Usuaris i equips d'Active Directory | `dsa.msc` | Objectes, OU, delegació (amb *Característiques avançades*: atributs i seguretat) |
| Centre d'administració d'AD | `dsac.exe` | Interfície moderna; paperera de reciclatge, FGPP; mostra l'ordre PowerShell equivalent |
| Gestió de directives de grup | `gpmc.msc` | GPO |
| Llocs i serveis d'AD | `dssite.msc` | Llocs, subxarxes, replicació, catàleg global |
| DNS | `dnsmgmt.msc` | Zones i registres SRV |
| ADSI Edit | `adsiedit.msc` | Edició de baix nivell (esquema, configuració). Perillós |
| Windows Admin Center | Navegador | Administració web del servidor i del domini |
| Mòdul ActiveDirectory | `Get-Command -Module ActiveDirectory` | Més de 140 cmdlets |
| Diagnosi | `dcdiag`, `repadmin`, `nltest /dsgetdc:empresa.lab` | Salut del DC i de la replicació |

Al Windows 11, les eines s'instal·len com a característiques opcionals: *RSAT: Active Directory Domain Services and Lightweight Directory Services Tools*.

## 8. Comprovació

```powershell
PS> dcdiag /q
PS> Resolve-DnsName -Type SRV _ldap._tcp.dc._msdcs.empresa.lab
PS> Get-ADOrganizationalUnit -Filter * | Select-Object DistinguishedName
PS> Get-ADGroupMember DL_Comercial_RW -Recursive
PS> gpresult /r                      # al Windows 11, amb un usuari de Vendes
```

```bash
$ dig +short -t SRV _kerberos._tcp.empresa.lab @10.10.10.10
$ ldapsearch -H ldap://dc01.empresa.lab -Y GSSAPI -b "DC=empresa,DC=lab" "(sAMAccountName=anna.puig)" memberOf
```

**D3:** diagrama de l'estructura d'OU, taula de grups (àmbit, membres, recurs, permís), llista de GPO (on es
vinculen, què fan, a qui s'apliquen) i decisions de disseny justificades.

## Autoavaluació

??? question "Per què no es poden vincular GPO al contenidor CN=Users?"
    Perquè és un contenidor (`container`), no una unitat organitzativa: les GPO només es vinculen a llocs,
    dominis i OU. Per això es creen OU pròpies i s'hi mouen els comptes.

??? question "Què passa si el rellotge d'un client difereix 8 minuts del DC?"
    Kerberos rebutja l'autenticació (error de desfasament de rellotge), perquè la tolerància per defecte és de 5 minuts.

??? question "Escriu el filtre LDAP dels usuaris de Vendes o de Direcció que tinguin correu."
    `(&(objectClass=user)(mail=*)(|(department=Vendes)(department=Direccio)))`

??? question "Per què AGDLP dona els permisos als grups locals de domini i no directament als usuaris?"
    Perquè separa qui és cadascú (grups globals per funció) de què es pot fer amb un recurs (grups locals per
    permís). Els canvis de personal o de permisos es fan en un sol lloc i les ACL dels recursos no canvien.

??? question "Quin rol FSMO fa de font de temps del domini?"
    L'emulador de PDC. La resta de DC i els membres del domini s'hi sincronitzen en jerarquia.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 1a Identifica la funció, els elements i les estructures lògiques del servei de directori. | 1, 2 |
| 1b* Determina i crea l'esquema del servei de directori (classes, atributs *must*/*may*, extensió controlada). | 1.3 |
| 1c* Realitza la instal·lació del servei de directori al servidor (AD DS i promoció del DC). | 3 |
| 1d* Realitza la configuració i personalització del servei de directori (OU, llocs, AGDLP, GPO). | 4, 5 |
| 1e* Integra el servei de directori amb altres serveis (DNS, Kerberos, temps). | 2.3, 2.4, 3 |
| 1f* Aplica filtres de cerca en el servei de directori. | 6 |
| 1g* Utilitza el servei de directori com a mecanisme d'acreditació centralitzada (Kerberos). | 2.4, 4.3 |
| 1i* Utilitza eines gràfiques i comandes per a l'administració del servei de directori. | 3–7 |
| 1j Documenta l'estructura i implantació del servei de directori. | 8 |
| 1k* Interpreta documentació professional en llengua anglesa (Microsoft Learn, RFC 4511/4515). | 1.2, 6.1 |
