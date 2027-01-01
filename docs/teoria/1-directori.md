# 1. Administració de servei de directori

!!! abstract "Resultat d'aprenentatge"
    **RA1.** Administra el servei de directori interpretant-ne especificacions i integrant-lo en una xarxa.

    A la pràctica: [Guia del laboratori · A3](../a3-directori.md).

## 1.1 Servei de directori. Definició, elements i nomenclatura. LDAP

Un **servei de directori** és una base de dades especialitzada a respondre preguntes sobre els objectes d'una organització: persones, equips, grups, impressores. Es consulta molt i es modifica poc.

| | Directori | Base relacional |
| --- | --- | --- |
| Estructura | **Arbre** | Taules |
| Optimitzat per a | Llegir i cercar | Llegir i escriure |
| Relacions complexes | No | Sí |
| Replicació | Part del disseny | Afegida |
| Llenguatge | LDAP | SQL |

El gran avantatge és tenir **una sola identitat**: un compte per entrar a l'ordinador, al correu, a la Wi-Fi i a les aplicacions. Una baixa es fa en un sol lloc.

### L'arbre

```text
dc=empresa,dc=lab
├── ou=Persones
│   ├── uid=berta
│   └── uid=hugo
├── ou=Grups
│   └── cn=sistemes
└── ou=Equips
    └── cn=pc07
```

| Terme | Significat | Exemple |
| --- | --- | --- |
| **Entrada** | Un objecte | La Berta |
| **Atribut** | Una dada de l'objecte | `mail` |
| **DN** (*Distinguished Name*) | Nom complet i únic | `uid=berta,ou=Persones,dc=empresa,dc=lab` |
| **RDN** | La part pròpia del DN | `uid=berta` |
| **Base** | Des d'on es comença a cercar | `dc=empresa,dc=lab` |
| **DIT** | L'arbre sencer | — |

| Sigla | Vol dir |
| --- | --- |
| **dc** | Component de domini |
| **ou** | Unitat organitzativa |
| **cn** | Nom comú |
| **uid** | Identificador d'usuari |

### El protocol LDAP

**LDAP** (*Lightweight Directory Access Protocol*, RFC 4511) defineix com s'hi parla. No diu com es desen les dades.

| Operació | Fa |
| --- | --- |
| **Bind** | Autenticar-se |
| **Search** | Cercar |
| **Compare** | Comprovar un valor |
| **Add, Modify, Delete** | Canviar |
| **Unbind** | Tancar |

| Port | Ús |
| --- | --- |
| 389 | LDAP, amb StartTLS per xifrar |
| 636 | LDAPS: TLS des del principi |
| 3268, 3269 | Catàleg global d'Active Directory |

!!! warning "Un *bind* simple envia la contrasenya en clar"
    Sense TLS, qualsevol que escolti la xarxa la pot llegir.

### Filtres de cerca

S'escriuen en notació prefixa, amb l'operador al davant:

| Filtre | Troba |
| --- | --- |
| `(uid=berta)` | Un usuari |
| `(cn=B*)` | Que comencen per B |
| `(&(objectClass=person)(l=Terrassa))` | **I** |
| `(|(ou=Vendes)(ou=Compres))` | **O** |
| `(!(mail=*))` | Els que **no** tenen correu |

```bash
ldapsearch -x -H ldap://dc01.empresa.lab -ZZ \
  -D "consulta@empresa.lab" -W \
  -b "ou=Persones,dc=empresa,dc=lab" "(cn=B*)" cn mail
```

L'**àmbit** limita la cerca: només la base (`base`), un nivell (`one`) o tot el subarbre (`sub`).

## 1.2 Esquema del servei de directori

L'**esquema** és el conjunt de regles: quins tipus d'objecte hi pot haver i quins atributs tenen. És equivalent a les definicions de taula.

| Element | Defineix |
| --- | --- |
| **Classe d'objecte** | Quins atributs són obligatoris (`MUST`) i opcionals (`MAY`) |
| **Tipus d'atribut** | Sintaxi, si admet diversos valors i com es compara |
| **OID** | Identificador numèric únic a tot el món |

| Classe | Paper |
| --- | --- |
| **Estructural** | Què és l'objecte: una per entrada |
| **Auxiliar** | Hi afegeix atributs |
| **Abstracta** | Serveix de base per a altres |

```text title="Una entrada en format LDIF"
dn: uid=berta,ou=Persones,dc=empresa,dc=lab
objectClass: inetOrgPerson
objectClass: posixAccount
uid: berta
cn: Berta Coll
sn: Coll
uidNumber: 10001
gidNumber: 10001
homeDirectory: /home/berta
```

`posixAccount` és auxiliar: hi posa els atributs que necessita Linux. **LDIF** és el format de text per importar, exportar i modificar.

### Ampliar-lo

Algunes aplicacions afegeixen classes a l'esquema. A Active Directory, l'ampliació afecta **tot el bosc** i **no es pot desfer**: s'ha de provar abans, fer còpia i coordinar-la.

## 1.3 Controladors de domini

Un **controlador de domini** (DC) és un servidor que desa una còpia del directori i autentica usuaris.

### Els tres serveis

| Servei | Funció |
| --- | --- |
| **LDAP** | Consultar |
| **Kerberos** | Autenticar |
| **DNS** | **Trobar** els controladors |

Sense DNS, res funciona. Els clients busquen registres SRV com `_ldap._tcp.dc._msdcs.empresa.lab`.

### Kerberos

Evita que la contrasenya viatgi. Funciona amb **tiquets**:

```text
1. usuari ──► KDC      «soc la Berta»           ◄── TGT
2. usuari ──► KDC      TGT + «vull el fitxer»   ◄── tiquet de servei
3. usuari ──► servidor tiquet de servei         ◄── accés
```

- El **KDC** és al controlador.
- El **TGT** serveix per demanar altres tiquets, unes hores.
- El servidor comprova el tiquet **sense preguntar** al controlador.
- La diferència d'hora màxima és de **5 minuts** per defecte: l'hora sincronitzada és imprescindible.

**NTLM** és el mètode antic. Microsoft el té en desús i ha anunciat que vindrà **desactivat per defecte** a la propera versió principal de Windows Server. NTLMv1 ja no existeix a Windows Server 2025.

### Replicació i rols

Tots els DC accepten canvis i se'ls envien (**multimestre**). Però cinc feines només les fa un:

| Rol FSMO | Abast | Feina |
| --- | --- | --- |
| Mestre d'esquema | Bosc | Canvis a l'esquema |
| Mestre de noms de domini | Bosc | Afegir o treure dominis |
| Mestre RID | Domini | Repartir identificadors |
| Emulador PDC | Domini | Hora, canvis de contrasenya |
| Mestre d'infraestructura | Domini | Referències entre dominis |

Un domini en producció necessita **almenys dos** DC. Un **RODC** és de només lectura, per a oficines poc segures.

### Estructura lògica i física

| Lògica | Física |
| --- | --- |
| **Domini**, **arbre**, **bosc** | **Lloc** (*site*): una xarxa ràpida |
| **Unitat organitzativa** | Subxarxes |
| **Confiança** entre dominis | Enllaços i horaris de replicació |

El **bosc** és la frontera de seguretat. Un administrador d'un domini del bosc pot arribar a comprometre els altres.

## 1.4 Instal·lació, configuració i personalització del servei de directori

### Planificar

| Decisió | Recomanació |
| --- | --- |
| **Nom del domini** | Subdomini d'un nom propi (`ad.example.com`); canviar-lo després és molt car |
| Nombre de dominis | Un, si no hi ha un motiu fort |
| Unitats organitzatives | Segons **com s'administra**, no segons l'organigrama |
| Controladors | Dos o més |
| DNS i hora | Resolts abans de començar |

### Instal·lar

=== "Active Directory"

    ```powershell
    Install-WindowsFeature AD-Domain-Services -IncludeManagementTools
    Install-ADDSForest -DomainName empresa.lab -InstallDns
    ```

=== "OpenLDAP o 389 Directory Server"

    Instal·lar el paquet, crear l'arrel (`dc=empresa,dc=lab`), carregar l'esquema, posar TLS i importar l'estructura amb LDIF.

=== "Samba AD"

    ```bash
    samba-tool domain provision --use-rfc2307 --interactive
    ```

| Producte | Característica |
| --- | --- |
| **Active Directory** | Windows, integrat amb GPO |
| **Samba AD** | Compatible amb Active Directory, sobre Linux |
| **FreeIPA** | Linux: LDAP, Kerberos, DNS i certificats |
| **OpenLDAP** | Només directori, molt flexible |
| **Entra ID** | Núvol de Microsoft; no és LDAP |

### Configurar

1. Unitats organitzatives.
2. Grups i permisos.
3. Directiva de contrasenyes i de bloqueig.
4. Delegació d'administració.
5. TLS per a LDAP.
6. **Paperera de reciclatge** activada.
7. Còpia de l'estat del sistema i prova de restauració.

## 1.5 Creació de dominis

Crear un domini nou té sentit quan hi ha exigències de separació, països amb normes diferents o una xarxa molt lenta. Per a la resta, n'hi ha prou amb **unitats organitzatives**.

| | Domini nou | Unitat organitzativa |
| --- | --- | --- |
| Controladors propis | Sí, dos més | No |
| Delegar administració | Sí | Sí |
| Directives diferents | Sí | Sí |
| Cost | Alt | Cap |

El **nivell funcional** indica la versió mínima dels controladors i quines funcions estan disponibles. Es pot pujar quan tots són prou nous; baixar-lo no sempre és possible.

### Unir un client

| Sistema | Com |
| --- | --- |
| Windows | `Add-Computer -DomainName empresa.lab` |
| Linux | `realm join empresa.lab` |

Condicions: DNS del domini, hora correcta, nom únic i un compte amb permís. L'equip també té un **compte** amb contrasenya, que canvia sola.

## 1.6 Objectes que administra un domini: usuaris globals, grups i equips, entre d'altres

| Objecte | Representa |
| --- | --- |
| **Usuari** | Una persona |
| **Grup** | Un conjunt per donar permisos |
| **Equip** | Un ordinador |
| **Unitat organitzativa** | Contenidor per delegar i aplicar directives |
| **Compte de servei gestionat** (gMSA) | Un servei; la contrasenya canvia sola |
| **Contacte** | Una persona externa, sense inici de sessió |
| **Directiva** (GPO) | Configuració |

### Grups

| Àmbit | Membres | Es fa servir per a |
| --- | --- | --- |
| **Global** | Del mateix domini | Agrupar persones |
| **Domini local** | De qualsevol domini | Donar permisos |
| **Universal** | De qualsevol domini del bosc | Boscos amb diversos dominis |

L'estratègia **AGDLP** els encadena: comptes → grup global → grup local de domini → permís.

[![Comptes dins d'un grup global, aquest dins d'un grup local de domini, i el permís només per a l'últim](../assets/images/agdlp.svg){ width="800" loading=lazy }](../assets/images/agdlp.svg)

Una **unitat organitzativa no dona permisos** sobre fitxers: per a això hi ha els grups. Un grup no rep directives: per a això hi ha les unitats.

### Identificadors

Cada objecte té un **SID** únic. Els permisos es guarden amb el SID, no amb el nom: canviar el nom no els afecta, però esborrar un compte i tornar-lo a crear **els perd**.

### Cicle de vida

- **Alta** amb plantilla o guió.
- **Canvi** de feina: treure els grups antics, no només afegir-ne.
- **Baixa**: desactivar primer, esborrar més tard.

## Complements

### Integrar altres serveis

| Servei | S'integra amb |
| --- | --- |
| Wi-Fi i VPN | RADIUS que consulta el directori |
| Webs | LDAP, o millor SAML i OpenID Connect |
| Fitxers | Kerberos |
| Linux | SSSD |

Una aplicació consulta el directori amb un **compte propi de només lectura**, mai amb el de l'administrador.

### Eines

| Gràfiques | Ordres |
| --- | --- |
| Usuaris i equips d'Active Directory | `Get-ADUser`, `New-ADUser` |
| Centre d'administració d'AD | `dcdiag`, `repadmin` |
| Apache Directory Studio | `ldapsearch`, `ldapmodify` |

### Documentar-lo

Nom i nivell funcional, esquema d'unitats, grups i criteri de noms, directives i on s'apliquen, controladors i rols, comptes de servei, còpies i data de l'última restauració provada.

## Aprofundiment

Les sortides d'aquest apartat són d'un domini de prova real fet amb **Samba AD**, que parla els mateixos protocols que Active Directory.

### Què passa quan la Berta engega l'ordinador

1. L'equip pregunta al **DNS** on són els controladors:

    ```text
    $ dig +short SRV _ldap._tcp.dc._msdcs.empresa.lab
    0 100 389 dc01.empresa.lab.
    $ dig +short SRV _kerberos._udp.empresa.lab
    0 100 88 dc01.empresa.lab.
    ```

    Els quatre valors són prioritat, pes, port i servidor.

2. L'**equip** s'autentica amb el seu propi compte i descarrega les directives d'equip.
3. La Berta escriu la contrasenya: el client demana el **TGT** al KDC.
4. S'apliquen les directives d'usuari i es munten les unitats. Cada servidor que toca demana un **tiquet de servei**.

Els tiquets es poden veure després d'obrir una carpeta compartida:

```text
$ klist
Default principal: berta@EMPRESA.LAB
Valid starting     Expires            Service principal
12/24/26 12:22:07  12/24/26 22:22:07  krbtgt/EMPRESA.LAB@EMPRESA.LAB
12/24/26 12:22:07  12/24/26 22:22:07  cifs/dc01.empresa.lab@EMPRESA.LAB
```

El primer és el TGT, vàlid deu hores. El segon és per al servei `cifs` (fitxers) d'**aquell nom** de servidor. Això explica per què per adreça IP falla:

```text
$ smbclient -L //10.10.10.10 --use-kerberos=required
Kerberos auth with 'berta@EMPRESA.LAB' to access '10.10.10.10' not possible
session setup failed: NT_STATUS_ACCESS_DENIED
```

No hi ha cap servei registrat amb el nom `10.10.10.10`. Windows, en aquest cas, prova NTLM sense dir res. És un motiu habitual de fer servir NTLM **sense saber-ho**.

### Els missatges de Kerberos

| Missatge | Causa |
| --- | --- |
| `Password incorrect while getting initial credentials` | Contrasenya equivocada |
| `Client 'ningu@…' not found in Kerberos database` | L'usuari no existeix |
| `Clock skew too great` | Més de 5 minuts de diferència d'hora |
| `Server not found in Kerberos database` | Falta el nom de servei (SPN) o s'ha escrit un àlies |
| `Cannot find KDC for realm` | DNS |

Alguns clients corregeixen el desfasament d'hora pel seu compte, i per això el mateix error pot sortir en una aplicació i no en una altra. L'hora sincronitzada no és opcional.

### Cercar bé: grups dins de grups

La Berta és membre de `G_Vendes`, i `G_Vendes`, de `DL_Ofertes_Escriure`. Qui té accés a les ofertes?

| Filtre | Resultat |
| --- | --- |
| `(memberOf=CN=DL_Ofertes_Escriure,OU=Grups,DC=empresa,DC=lab)` | `G_Vendes` |
| `(&(objectClass=user)(memberOf:1.2.840.113556.1.4.1941:=CN=DL_Ofertes_Escriure,OU=Grups,DC=empresa,DC=lab))` | **`Berta Coll`** |

`memberOf` només mostra el nivell directe. La regla `1.2.840.113556.1.4.1941` segueix **tota la cadena**. En una revisió d'accessos, la primera cerca sola amagaria la Berta. En PowerShell, l'equivalent és `Get-ADGroupMember -Recursive`.

El servidor també protegeix les credencials. Un *bind* simple sense TLS és rebutjat:

```text
$ ldapsearch -x -H ldap://dc01.empresa.lab -D berta@empresa.lab -W …
ldap_bind: Strong(er) authentication required (8)
    additional info: BindSimple: Transport encryption required.
```

Afegint-hi `-ZZ` (StartTLS obligatori) funciona. La solució **no** és desactivar l'exigència al servidor, encara que sigui el que recomanen molts fòrums.

### Esborrar i tornar a crear no és el mateix

```text
hugo (original)   S-1-5-21-2538224752-1069111078-3819359494-1104
hugo (recreat)    S-1-5-21-2538224752-1069111078-3819359494-1108
```

La part llarga identifica el **domini**; l'últim número, el **RID**, l'objecte. Mateix nom, RID diferent: per als permisos és **una altra persona**. Per això les baixes es desactiven i s'esperen unes setmanes, i per això cal tenir la paperera de reciclatge activa **abans** de necessitar-la.

### Dissenyar les unitats organitzatives

Un institut amb professorat, alumnat, administració i 200 equips. Dues propostes:

| Segons l'organigrama | Segons l'administració |
| --- | --- |
| Departament d'Informàtica, de Llengua, de Ciències… | `Usuaris/Professorat`, `Usuaris/Alumnat` |
| Cada un amb els seus usuaris i equips | `Equips/Aules/Aula1`, `Equips/Despatxos` |
| 14 unitats amb la mateixa configuració | 6 unitats, cadascuna amb un **motiu** |

La pregunta per a cada unitat és: **hi aplicaré una directiva diferent o hi delegaré algú diferent?** Si la resposta és no, sobra. El departament es posa com a atribut i com a grup.

Ordre d'aplicació de les directives: **local → lloc → domini → unitat** (de fora cap a dins). En cas de conflicte guanya l'última, tret que una de superior estigui marcada com a **exigida**. `gpresult /r` diu quines s'han aplicat i quines no, i per què.

### Còpia i recuperació

| Què s'ha perdut | Com es recupera |
| --- | --- |
| Un usuari | Paperera de reciclatge |
| Un controlador, si n'hi ha més | **No es restaura**: se'n fa un de nou i es replica |
| Tots els controladors | Còpia de l'estat del sistema, mode de restauració (DSRM) i procediment de recuperació del bosc |
| Contrasenya de DSRM | S'ha de desar i provar **abans** |

Una còpia de l'estat del sistema té caducitat: no pot ser més antiga que la vida dels objectes esborrats (180 dies per defecte als boscos actuals).

## Exercicis resolts

??? example "1. Escriure filtres"
    a) Comptes desactivats. b) Usuaris de Vendes o Compres amb correu. c) Usuaris el cognom dels quals comença per «Pu».

    a) `(&(objectClass=user)(userAccountControl:1.2.840.113556.1.4.803:=2))`: comprova el bit 2 de l'atribut. b) `(&(objectClass=user)(|(department=Vendes)(department=Compres))(mail=*))`. c) `(&(objectClass=user)(sn=Pu*))`. Es llegeixen de fora cap a dins: primer l'operador, després les condicions.

??? example "2. Aplicar AGDLP"
    La carpeta `Projectes` l'ha de llegir tothom d'Enginyeria i l'han de modificar només els caps de projecte. Quins grups crees?

    `G_Enginyeria` i `G_CapsProjecte` (globals, amb persones). `DL_Projectes_Llegir` i `DL_Projectes_Modificar` (locals de domini, amb permís a la carpeta). `G_Enginyeria` va dins del primer i `G_CapsProjecte`, dins del segon. Quan entra algú, només es toca un grup global, i la carpeta no es modifica mai més.

??? example "3. Diagnosi d'una unió fallida"
    `realm join` diu que no troba el domini. El `ping` a 10.10.10.10 funciona. Ordena les comprovacions.

    1. `resolvectl status`: el servidor DNS és el controlador? 2. `dig SRV _ldap._tcp.dc._msdcs.empresa.lab`. 3. Hora: `timedatectl`. 4. Ports 88, 389 i 445. 5. Compte amb permís per unir equips. La causa és gairebé sempre la primera: l'equip fa servir el DNS de l'encaminador.

??? example "4. Un domini o tres?"
    Una empresa amb tres seus (80, 40 i 15 persones) i un sol equip d'informàtica demana tres dominis «per ordre».

    Un sol domini, amb **llocs** (*sites*) per a cada seu i unitats per delegar. Tres dominis demanen sis controladors i confiances per mantenir. A la seu petita, segons la línia i la seguretat física, un RODC o cap controlador.

## Preguntes de repàs

??? question "Un equip no troba el domini però té connexió. Què mires primer?"
    El DNS: ha de fer servir els servidors del domini per trobar els registres SRV.

??? question "Què passa si el rellotge d'un client va 20 minuts endavant?"
    Kerberos el rebutja, perquè supera els 5 minuts de diferència permesos.

??? question "Escriu un filtre per a persones de Vendes sense correu."
    `(&(objectClass=person)(ou=Vendes)(!(mail=*)))`

??? question "Has esborrat un compte i l'has tornat a crear amb el mateix nom. Té els mateixos permisos?"
    No: té un SID nou. S'havia de restaurar des de la paperera.

??? question "Grup o unitat organitzativa per donar accés a una carpeta?"
    Grup. La unitat organitzativa serveix per delegar i aplicar directives.

??? question "Què veu el servidor de fitxers de la contrasenya de la Berta amb Kerberos?"
    Res: només rep un tiquet que pot comprovar.

??? question "Per què convé estructurar les unitats segons l'administració i no segons l'organigrama?"
    Perquè serveixen per delegar i aplicar directives; l'organigrama canvia sovint i obligaria a refer-les.
