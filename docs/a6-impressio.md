# A6 · Servidors d'impressió

> **RA5.** Administra servidors d'impressió descrivint-ne les funcions i integrant-los en una xarxa.

!!! abstract "A6 · Servidors d'impressió (12 h, setmanes 20–23)"
    - **Pt6.1** La HP LaserJet Pro M203dn a la xarxa: IP fixa, servidor web incrustat, ports i protocols.
    - **Pt6.2** CUPS: configuració, administració web, impressores lògiques, classes i ordres.
    - **Pt6.3** Servidor d'impressió de Windows Server 2025: impressores lògiques, agrupacions i desplegament per GPO.
    - **Pt6.4** Compartició entre sistemes. **D6** Configuració. **Q2 i PP2** tanquen el 2n trimestre.

## 1. Sistemes i servidors d'impressió

| Concepte | Definició |
| --- | --- |
| **Dispositiu d'impressió** | La impressora física (la HP M203dn) |
| **Impressora lògica** | L'objecte de programari al qual els usuaris envien treballs: un nom, un controlador, un port i unes opcions. Diverses impressores lògiques poden apuntar al mateix dispositiu, i una impressora lògica pot repartir treballs entre diversos dispositius |
| **Cua** | Llista ordenada de treballs pendents d'una impressora lògica |
| **Spooler** | Servei que rep els treballs, els desa al disc (*spool*) i els envia al dispositiu quan està lliure: `cupsd` a Linux, `spoolsv.exe` (servei *Spooler*) a Windows |
| **Controlador** (*driver*) | Converteix el document al llenguatge que entén la impressora: **PCL 6**, **PostScript** o **PWG Raster / PDF** (IPP Everywhere) |
| **Servidor d'impressió** | Equip que centralitza les cues, els controladors i els permisos per a tota la xarxa |

Avantatges del servidor d'impressió: un sol lloc per instal·lar controladors i actualitzar-los, control de qui
pot imprimir i quan, prioritats, registre d'ús, i clients que no necessiten conèixer l'adreça de la impressora.

```text
 Client ── IPP/SMB ──▶ Servidor (cua + spooler + controlador) ── IPP/9100 ──▶ HP LaserJet Pro M203dn
```

## 2. Ports i protocols

| Protocol | Port | Ús | Seguretat |
| --- | --- | --- | --- |
| **IPP** | 631 TCP | Protocol estàndard d'Internet (RFC 8011): enviar treballs, consultar l'estat, cancel·lar. El fa servir CUPS i, des de Windows 10, també Windows | Admet autenticació |
| **IPPS** | 631 TCP (o 443) | IPP sobre TLS | Xifrat |
| **RAW / HP JetDirect / AppSocket** | 9100 TCP | Envia les dades directament a la impressora sense protocol de control | **Sense autenticació ni xifratge**: qualsevol que hi arribi pot imprimir o enviar ordres PJL (C038 ho audita amb PRET) |
| **LPD / LPR** | 515 TCP | Protocol Unix antic (RFC 1179) | Sense xifratge; obsolet |
| **SMB** | 445 TCP | Impressores compartides per Windows (`\\dc01\HP-M203`) | Autenticació del domini; xifratge SMB 3 |
| **mDNS / DNS-SD** | 5353 UDP | Descobriment automàtic (Bonjour, AirPrint, IPP Everywhere) | Només a la xarxa local |
| **SNMP** | 161 UDP | Estat i consumibles | v1/v2c sense xifratge; v3 amb autenticació |
| **WSD** | 3702 UDP, 5357 TCP | Descobriment i impressió de Windows (*Web Services for Devices*) | — |

## 3. La impressora del laboratori: HP LaserJet Pro M203dn

Impressora làser monocrom amb dúplex i targeta de xarxa Ethernet. Llenguatges: **PCL 5e, PCL 6, PostScript 3
(emulació) i PCLm/PWG Raster**; admet **IPP Everywhere** i AirPrint, de manera que es pot fer servir sense
controlador específic.

**IP fixa**: es configura al tauler (*Configuració → Xarxa → TCP/IP → Manual*) o al servidor web incrustat
(EWS) `http://<IP>` → *Xarxa → Configuració IPv4*. Al laboratori: `192.168.150.40`. Una alternativa és una
reserva DHCP, però una IP fixa no depèn del servidor DHCP.

```bash
$ nmap -sV -p 80,443,515,631,9100,161 -sU -sT 192.168.150.40     # quins serveis té oberts per defecte
$ ipptool -tv ipp://192.168.150.40/ipp/print get-printer-attributes.test | grep -E 'printer-make|document-format-supported'
$ snmpget -v2c -c public 192.168.150.40 1.3.6.1.2.1.25.3.2.1.3.1 # model (si SNMPv2c és actiu)
```

Molts d'aquests serveis (Telnet, HTTP sense TLS, SNMPv1/v2c, LPD, Wi-Fi Direct si el model en té) venen actius
de fàbrica. A 0374 els identifiquem i documentem; C037 desactiva el que no calgui i imposa HTTPS i IPPS
(vegeu l'[Annex I](annex-c037.md)).

## 4. CUPS a Ubuntu 26.04 i AlmaLinux 10.3

**CUPS** (*Common UNIX Printing System*) és el sistema d'impressió de Linux i macOS, basat en IPP.

```bash
# apt install cups cups-browsed printer-driver-hpcups      # Ubuntu
# dnf install cups hplip                                     # AlmaLinux
# systemctl enable --now cups
# usermod -aG lpadmin admin        # Ubuntu: grup que pot administrar CUPS (a AlmaLinux: grup sys o wheel)
```

### 4.1 Fitxers i directoris

| Ruta | Contingut |
| --- | --- |
| `/etc/cups/cupsd.conf` | Configuració del servidor: on escolta, qui pot accedir a què |
| `/etc/cups/printers.conf` | Impressores definides (no s'edita a mà amb el servei en marxa) |
| `/etc/cups/classes.conf` | Classes (grups d'impressores) |
| `/etc/cups/ppd/` | Descripcions PPD de cada impressora |
| `/var/spool/cups/` | Treballs a la cua |
| `/var/log/cups/` | `access_log`, `error_log`, `page_log` |

### 4.2 `cupsd.conf`: administració web i accés per xarxa

Per defecte CUPS només escolta a `localhost:631`. Per fer-lo servidor de la xarxa:

```apache
# /etc/cups/cupsd.conf (fragment)
Port 631                          # en lloc de "Listen localhost:631"
ServerAlias *
DefaultEncryption IfRequested
Browsing On
BrowseLocalProtocols dnssd
WebInterface Yes

<Location />
  Order allow,deny
  Allow from 10.10.0.0/16
  Allow from 192.168.150.0/24
</Location>

<Location /admin>
  AuthType Default
  Require user @SYSTEM            # usuaris dels grups d'administració (SystemGroup)
  Order allow,deny
  Allow from 10.10.10.0/24
</Location>
```

```bash
# cupsctl --share-printers --remote-admin                   # equivalent ràpid per a les opcions habituals
# cupsd -t                                                   # comprova la sintaxi
# systemctl restart cups
# firewall-cmd --add-service=ipp --permanent && firewall-cmd --reload     # AlmaLinux
# ufw allow 631/tcp                                                        # Ubuntu
```

La interfície web és a `https://alma01:631` (*Administració → Afegeix una impressora*). CUPS genera un
certificat autosignat; es pot substituir per un de la CA del curs.

### 4.3 Impressores lògiques amb `lpadmin`

```bash
# lpinfo -v                                                 # dispositius i protocols detectats
# lpinfo --make-and-model 'M203' -m                         # controladors disponibles

# Impressora sense controlador (IPP Everywhere): la manera recomanada
# lpadmin -p HP-M203 -E -v ipp://192.168.150.40/ipp/print -m everywhere \
      -D "HP LaserJet Pro M203dn" -L "Aula 2.03"

# Segona impressora lògica sobre el mateix dispositiu: dúplex per defecte i només per a un grup
# lpadmin -p HP-M203-duplex -E -v ipp://192.168.150.40/ipp/print -m everywhere \
      -o sides-default=two-sided-long-edge -u allow:@GG_Direccio

# Amb el port RAW 9100 i un controlador concret (si la impressora no admetés IPP)
# lpadmin -p HP-M203-raw -E -v socket://192.168.150.40:9100 -m '<controlador triat de lpinfo -m>'

# lpadmin -d HP-M203                                        # impressora per defecte
# lpoptions -p HP-M203 -l                                   # opcions disponibles
```

Els controladors clàssics amb fitxers **PPD** estan en desús a CUPS: el camí actual és **IPP Everywhere**
(sense controlador) per a les impressores modernes, com la M203dn.

### 4.4 Classes (grups d'impressió)

Una **classe** és una cua que reparteix els treballs entre diverses impressores: el treball va a la primera que
estigui lliure.

```bash
# lpadmin -p HP-M203 -c PlantaBaixa
# lpadmin -p HP-M203-duplex -c PlantaBaixa
$ lpstat -c PlantaBaixa
$ lp -d PlantaBaixa informe.pdf
# lpadmin -x PlantaBaixa                                   # esborra la classe (no les impressores)
```

### 4.5 Gestió de cues i treballs

| Ordre | Funció |
| --- | --- |
| `lp -d HP-M203 -n 2 -o sides=two-sided-long-edge fitxer.pdf` | Imprimeix 2 còpies a doble cara (`lpr -P` és l'equivalent BSD) |
| `lpstat -t` | Tot l'estat: planificador, impressores, classes i treballs |
| `lpstat -o` / `lpq -P HP-M203` | Treballs pendents |
| `cancel HP-M203-17` / `cancel -a HP-M203` | Cancel·la un treball / tots |
| `lpmove HP-M203-18 HP-M203-duplex` | Mou un treball a una altra cua |
| `cupsdisable HP-M203` / `cupsenable HP-M203` | Atura / reprèn la impressió (la cua continua acceptant treballs) |
| `cupsreject HP-M203` / `cupsaccept HP-M203` | Deixa d'acceptar / torna a acceptar treballs |
| `lpadmin -x HP-M203` | Esborra la impressora |

## 5. Serveis d'impressió i documents a Windows Server 2025

```powershell
PS> Install-WindowsFeature Print-Services, Print-Server -IncludeManagementTools
PS> printmanagement.msc                         # consola d'administració d'impressió
```

### 5.1 Ports, controladors i impressores

```powershell
PS> Add-PrinterPort -Name "IP_192.168.150.40" -PrinterHostAddress 192.168.150.40     # port TCP/IP estàndard (RAW 9100 per defecte)
PS> Add-PrinterDriver -Name "HP LaserJet Pro M203-M206 PCL-6 (V3)"                   # controlador prèviament afegit al magatzem
PS> Add-Printer -Name "HP-M203" -DriverName "HP LaserJet Pro M203-M206 PCL-6 (V3)" -PortName "IP_192.168.150.40" `
      -Shared -ShareName "HP-M203" -Location "Aula 2.03" -Published      # -Published: la publica a l'AD
PS> Get-Printer | Select-Object Name,DriverName,PortName,Shared,Published
```

Windows Server 2025 també admet **impressores IPP sense controlador** (*Microsoft IPP Class Driver*), el mateix
model que IPP Everywhere a CUPS: és la direcció que segueix Microsoft (*Windows protected print mode*).

### 5.2 Impressores lògiques, prioritats i horaris

Dues impressores lògiques sobre el mateix port, amb permisos i prioritats diferents:

| Impressora lògica | Prioritat | Horari | Permís d'impressió |
| --- | --- | --- | --- |
| `HP-M203-Direccio` | 99 (màxima) | Sempre | `DL_Impressio_Direccio` |
| `HP-M203` | 1 | 08:00–20:00 | `DL_Impressio_General` |

```powershell
PS> Add-Printer -Name "HP-M203-Direccio" -DriverName "HP LaserJet Pro M203-M206 PCL-6 (V3)" -PortName "IP_192.168.150.40" -Shared -ShareName "HP-M203-Direccio"
PS> Set-Printer -Name "HP-M203-Direccio" -Priority 99
PS> Set-Printer -Name "HP-M203" -Priority 1 -StartTime 480 -UntilTime 1200       # minuts des de mitjanit
```

Els permisos (*Imprimeix*, *Gestiona els documents*, *Gestiona aquesta impressora*) es donen a la pestanya
*Seguretat* de la impressora, seguint AGDLP (A3).

### 5.3 Agrupació d'impressores (*printer pooling*)

Una sola impressora lògica amb **diversos ports** (diversos dispositius idèntics): Windows envia cada treball al
primer dispositiu lliure. Es configura a *Propietats → Ports → Habilita l'agrupació d'impressores* i marcant
els ports. És l'equivalent de les classes de CUPS, amb la condició que tots els dispositius facin servir el mateix controlador.

### 5.4 Desplegament als clients

- **GPO** (`printmanagement.msc` → botó dret sobre la impressora → *Desplega amb una directiva de grup*), o a les
  preferències de GPO: *Configuració de l'usuari → Preferències → Configuració del Panell de control → Impressores*.
- **Publicada a l'AD**: els usuaris la troben a *Afegeix una impressora → Cerca al directori*.
- **Manualment**: `\\dc01\HP-M203` o `Add-Printer -ConnectionName \\dc01\HP-M203`.

### 5.5 Gestió de treballs

```powershell
PS> Get-PrintJob -PrinterName HP-M203
PS> Suspend-PrintJob -PrinterName HP-M203 -ID 12
PS> Resume-PrintJob -PrinterName HP-M203 -ID 12
PS> Remove-PrintJob -PrinterName HP-M203 -ID 12
PS> Restart-Service Spooler                     # cua encallada
```

!!! warning "El Spooler i la seguretat"
    El servei *Spooler* ha tingut vulnerabilitats greus (PrintNightmare, CVE-2021-34527) que permetien executar
    codi com a SYSTEM. Per això el servei es **desactiva** als servidors que no imprimeixen, en especial als
    controladors de domini en producció. Al laboratori, `dc01` fa també de servidor d'impressió per estalviar
    recursos; en una organització real seria un servidor separat. C037 ho té en compte al bastionatge.

## 6. Compartir impressores entre sistemes

| Client | Servidor | Com |
| --- | --- | --- |
| Windows 11 | CUPS (`alma01`) | *Afegeix una impressora → La que vull no és a la llista → Selecciona una impressora compartida per nom*: `http://alma01.empresa.lab:631/printers/HP-M203` (IPP; Windows fa servir el *Microsoft IPP Class Driver*) |
| Ubuntu Desktop | CUPS | Descoberta automàtica per DNS-SD (`cups-browsed`) o `lpadmin -p HP-M203 -E -v ipp://alma01.empresa.lab/printers/HP-M203 -m everywhere` |
| Ubuntu Desktop | Windows (`dc01`) | Per SMB: `lpadmin -p HP-M203-win -E -v smb://EMPRESA/dc01/HP-M203 -m everywhere` (cal `smbclient` i l'autenticació del domini; amb Kerberos, `AuthInfoRequired negotiate`) o per IPP si el servidor Windows té IPP actiu |
| Windows 11 | Windows (`dc01`) | `\\dc01\HP-M203`, GPO o directori |

## 7. Comprovació

```bash
$ lpstat -t
$ lp -d HP-M203 /usr/share/cups/data/testprint && lpstat -o
$ tail -n 5 /var/log/cups/page_log            # qui ha imprès, quan i quantes pàgines
$ ss -tlnp | grep 631
```

```powershell
PS> Get-Printer -ComputerName dc01 | Select-Object Name,Shared,Priority,PortName
PS> Get-PrintJob -ComputerName dc01 -PrinterName HP-M203
PS> Get-WinEvent -LogName Microsoft-Windows-PrintService/Operational -MaxEvents 5   # cal activar-lo abans
```

**D6:** inventari de la impressora (model, IP, protocols oberts), impressores lògiques i classes o agrupacions
(servidor, dispositiu, controlador, prioritat, horari, permisos) i proves de compartició des de cada client.

## Autoavaluació

??? question "Quina diferència hi ha entre una impressora lògica i un dispositiu d'impressió?"
    El dispositiu és la impressora física; la impressora lògica és l'objecte de programari (nom, controlador,
    port, opcions i permisos) al qual s'envien els treballs. Diverses lògiques poden apuntar al mateix dispositiu.

??? question "Per què el port 9100 és un risc a la xarxa d'usuaris?"
    Perquè no té autenticació ni xifratge: qualsevol equip que hi arribi pot imprimir, llegir o enviar ordres
    PJL a la impressora sense passar pel servidor ni pels seus permisos.

??? question "Què fa `cupsdisable` que no fa `cupsreject`?"
    `cupsdisable` atura la impressió però la cua continua acceptant treballs; `cupsreject` fa que la cua rebutgi
    treballs nous.

??? question "Com faries que els treballs de Direcció passin per davant dels de la resta?"
    Amb dues impressores lògiques sobre el mateix port: la de Direcció amb prioritat 99 i permís només per al
    seu grup, i la general amb prioritat 1.

??? question "Què és IPP Everywhere i per què simplifica l'administració?"
    És un estàndard de la PWG per imprimir sense controlador específic: la impressora anuncia les seves
    capacitats per IPP i accepta formats estàndard (PWG Raster, PDF). No cal instal·lar ni actualitzar controladors.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 5a Descriu la funcionalitat dels sistemes i servidors d'impressió. | 1 |
| 5b* Identifica els ports i protocols utilitzats (IPP/IPPS, 9100, LPD, SMB). | 2, 3 |
| 5c Utilitza les eines per a la gestió d'impressores integrades en el sistema operatiu. | 4.5, 5 |
| 5d* Instal·la i configura un servidor d'impressió en entorn web (CUPS al port 631). | 4.2 |
| 5e Crea i classifica impressores lògiques. | 4.3, 5.2 |
| 5f* Crea grups d'impressió (classes de CUPS i agrupacions de Windows). | 4.4, 5.3 |
| 5g Gestiona impressores i cues de treballs mitjançant comandes i eines gràfiques. | 4.5, 5.5 |
| 5h* Comparteix impressores en xarxa entre sistemes operatius diferents. | 5.4, 6 |
| 5i Documenta la configuració del servidor d'impressió i de les impressores creades. | 7 |
