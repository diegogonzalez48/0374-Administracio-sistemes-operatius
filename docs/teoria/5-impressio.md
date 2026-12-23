# 5. Administració de servidors d'impressió

!!! abstract "Resultat d'aprenentatge"
    **RA5.** Administra servidors d'impressió descrivint-ne les funcions i integrant-los en una xarxa.

    A la pràctica: [Guia del laboratori · A6](../a6-impressio.md).

Un **servidor d'impressió** rep els treballs, els posa en cua i els envia a les impressores. Permet:

- Compartir impressores i **repartir** la feina.
- Instal·lar controladors automàticament.
- Controlar **qui** imprimeix, quant i en color.
- Veure i cancel·lar treballs des d'un sol lloc.

## 5.1 Ports i protocols d'impressió

| Protocol | Port | Característica |
| --- | --- | --- |
| **IPP** | 631/TCP | Estàndard actual, sobre HTTP. Estat, opcions i autenticació |
| **IPPS** | 631 o 443/TCP | IPP amb TLS |
| **RAW** (JetDirect) | 9100/TCP | Envia les dades directament: ràpid, sense control ni xifratge |
| **LPR/LPD** | 515/TCP | Antic, de Unix |
| **SMB** | 445/TCP | Impressores compartides per Windows |
| **WSD** | 5357/TCP, 3702/UDP | Descobriment de Windows |
| **mDNS** (Bonjour) | 5353/UDP | Descobriment a la xarxa local |
| **SNMP** | 161/UDP | Estat, tòner i comptadors |

### Imprimir sense controladors

**IPP Everywhere** i **AirPrint** permeten que el client pregunti a la impressora què sap fer i li enviï un format estàndard (PDF o imatge). Els controladors del fabricant estan en retirada: Windows i CUPS els abandonen de manera progressiva.

### Llenguatges

| Llenguatge | Notes |
| --- | --- |
| **PostScript** | D'Adobe; és un llenguatge de programació |
| **PCL** | D'HP |
| **PDF** | Format intern de CUPS |
| **PWG Raster, URF** | Imatge, per a la impressió sense controladors |
| **GDI** o basades en l'amfitrió | L'ordinador fa la feina: depenen del controlador |

Si surten pàgines plenes de símbols estranys, la impressora ha rebut un llenguatge que no entén.

## 5.2 Sistemes d'impressió

### El camí d'un treball

```text
aplicació ──► controlador o filtre ──► cua ──► port ──► impressora
```

| Element | Què és |
| --- | --- |
| **Impressora física** | L'aparell (Windows en diu *dispositiu d'impressió*) |
| **Impressora lògica** | La configuració que veu l'usuari |
| **Cua** (*spool*) | Els treballs que esperen, desats al disc |
| **Port** | On s'envia |
| **Controlador** | Tradueix |

### Una física, diverses lògiques

| Impressora lògica | Configuració | Qui |
| --- | --- | --- |
| `Planta1-BN` | Blanc i negre, doble cara | Tothom |
| `Planta1-Color` | Color | Direcció i Màrqueting |
| `Planta1-Urgent` | Prioritat alta | Recepció |

### Diverses físiques, una lògica

Una **agrupació** (*pool*) a Windows, o una **classe** a CUPS, envia cada treball a la primera que estigui lliure. Han de ser **equivalents** i estar a prop: l'usuari no sap de quina sortirà.

### Sistemes

| | **CUPS** | **Windows** |
| --- | --- | --- |
| Sistemes | Linux, macOS, Unix | Windows |
| Protocol natiu | IPP | SMB, i IPP |
| Administració | Web al port 631, ordres | Consola d'impressió, PowerShell |
| Servei | `cups` | *Spooler* (cua d'impressió) |
| Desplegament | Descobriment, Ansible | GPO |

### Servidor web d'impressió

CUPS porta la seva administració web. Per defecte només escolta al mateix equip; per obrir-la a la xarxa cal limitar-la:

```text title="/etc/cups/cupsd.conf (fragment)"
Listen 0.0.0.0:631
<Location />
  Require ip 10.10.20.0/24
</Location>
<Location /admin>
  AuthType Default
  Require user @SYSTEM
  Require ip 10.10.10.0/24
</Location>
```

A Windows, el rol d'impressió per Internet publica les impressores amb HTTP o HTTPS.

### Permisos

| Permís a Windows | Permet |
| --- | --- |
| **Imprimir** | Enviar i gestionar **els propis** treballs |
| **Administrar documents** | Els de tothom |
| **Administrar la impressora** | Configuració i permisos |

A CUPS es limita per usuaris o grups (`lpadmin -u allow:`) i amb polítiques.

### Directe o amb servidor

| | Directe a la impressora | Amb servidor |
| --- | --- | --- |
| Control i registre | No | Sí |
| Punt únic de fallada | No | Sí |
| Controladors | A cada client | Centralitzats |
| Adequat per a | Oficina petita | A partir d'uns quants equips |

## 5.3 Ordres per la gestió d'impressores i treballs

| Acció | CUPS | PowerShell |
| --- | --- | --- |
| Llistar impressores | `lpstat -p -d` | `Get-Printer` |
| Crear | `lpadmin -p planta1 -E -v ipp://… -m everywhere` | `Add-PrinterPort`, `Add-Printer` |
| Per defecte | `lpadmin -d planta1` | — |
| Imprimir | `lp -d planta1 -n 2 fitxer.pdf` | `Out-Printer` |
| Veure la cua | `lpstat -o` | `Get-PrintJob -PrinterName Planta1` |
| Cancel·lar | `cancel planta1-42` | `Remove-PrintJob` |
| Aturar i reprendre | `cupsdisable`, `cupsenable` | `Suspend-PrintJob`, `Resume-PrintJob` |
| Deixar d'acceptar | `cupsreject`, `cupsaccept` | — |
| Esborrar | `lpadmin -x planta1` | `Remove-Printer` |
| Compartir | `cupsctl --share-printers` | `Set-Printer -Shared $true -ShareName Planta1` |

A CUPS són coses diferents **acceptar** treballs a la cua i **processar-los**: durant un canvi de tòner s'atura el procés, però la cua continua acceptant.

### Opcions

```bash
lp -d planta1 -o sides=two-sided-long-edge -o media=A4 -o ColorModel=Gray informe.pdf
```

### Resoldre incidències

| Símptoma | On mirar |
| --- | --- |
| No surt res | Cua aturada? Impressora en línia? Port? |
| Un treball bloqueja la cua | Cancel·lar-lo; si no marxa, reiniciar el servei |
| Símbols estranys | Controlador o llenguatge equivocat |
| Alguns usuaris no poden | Permisos |
| Va molt lent | Mida del treball, controlador, xarxa |

```powershell title="Buidar una cua encallada a Windows"
Stop-Service spooler -Force
Remove-Item "$env:SystemRoot\System32\spool\PRINTERS\*"
Start-Service spooler
```

Això esborra **tots** els treballs pendents de totes les impressores.

A Linux: `journalctl -u cups` i `/var/log/cups/error_log`.

## Complements

### Seguretat

| Risc | Mesura |
| --- | --- |
| Servei *Spooler* vulnerable (PrintNightmare, 2021) | Desactivar-lo on no s'imprimeix, sobretot als **controladors de domini** |
| Panell web amb contrasenya de fàbrica | Canviar-la i limitar l'accés |
| Documents oblidats a la safata | **Impressió segura**: s'allibera amb PIN o targeta |
| Disc intern amb còpies | Xifrat i esborrat abans de retirar-la |
| Impressora oblidada | Actualitzar-ne el microprogramari, VLAN pròpia |

Una impressora multifunció és un **ordinador**: té sistema, disc, web i, sovint, credencials per enviar correu i desar escaneigs.

### Compartir entre sistemes

| Client | Servidor CUPS | Servidor Windows |
| --- | --- | --- |
| **Linux** | IPP | SMB amb `smbspool`, o IPP |
| **Windows** | IPP, o Samba | SMB |
| **Mòbil** | AirPrint o Mopria | Cal un servei addicional |

IPP és el terme comú que dona menys problemes.

### Reduir el consum

Doble cara i blanc i negre per defecte, quotes o informes d'ús, i esborrat automàtic dels treballs no recollits. El comptador de pàgines, per SNMP, permet preveure tòner i manteniment.

### Documentar

Nom, ubicació, model, número de sèrie, adreça, port i protocol, controlador, impressores lògiques, permisos, consumibles i contacte de manteniment.

## Preguntes de repàs

??? question "Quina diferència hi ha entre impressora lògica i física?"
    La física és l'aparell; la lògica, la configuració que veu l'usuari. Una física en pot tenir diverses.

??? question "Tens tres impressores iguals en una sala i cues desiguals. Què fas?"
    Una agrupació o classe: cada treball va a la primera lliure.

??? question "Per què el port 9100 és poc recomanable per a documents confidencials?"
    Envia les dades sense xifrar ni autenticar. IPPS sí que ho fa.

??? question "Un controlador de domini té el servei *Spooler* engegat. És correcte?"
    No cal i és un risc. S'ha de desactivar.

??? question "Què passa si fas `cupsdisable planta1` però no `cupsreject`?"
    La cua continua acceptant treballs, però no els imprimeix fins que s'activa.

??? question "Surten pàgines amb símbols estranys. Causa probable?"
    El controlador envia un llenguatge que la impressora no entén.
