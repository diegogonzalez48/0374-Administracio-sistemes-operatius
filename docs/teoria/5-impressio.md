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

**IPP Everywhere** i **AirPrint** permeten que el client pregunti a la impressora què sap fer i li enviï un format estàndard (PDF o imatge). Els controladors del fabricant estan en retirada. A Windows 11 i Windows Server 2025, des del gener de 2026 no se'n publiquen de nous a Windows Update (només excepcions aprovades cas per cas); des del juliol de 2026 es prefereix el controlador IPP integrat, i des del juliol de 2027 només hi haurà correccions de seguretat. Les impressores que ja funcionen **no deixen de funcionar**. CUPS també ha anunciat que retirarà els controladors clàssics.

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

[![Tres impressores lògiques amb permisos diferents, una cua i una sola impressora física](../assets/images/cami-impressio.svg){ width="800" loading=lazy }](../assets/images/cami-impressio.svg)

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
  Order allow,deny
  Allow 10.10.20.0/24
</Location>
<Location /admin>
  AuthType Default
  Require user @SYSTEM
  Order allow,deny
  Allow 10.10.10.0/24
</Location>
```

La sintaxi s'assembla a la d'Apache, però **no és la mateixa**: CUPS no admet `Require ip`, i amb una directiva desconeguda no arrenca. `cupsd -t` comprova el fitxer abans de reiniciar.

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

## Aprofundiment

### Què passa quan es prem «Imprimir»

1. L'aplicació genera el document (normalment PDF).
2. El client l'envia a la **cua**, amb les opcions: còpies, cares, color, safata.
3. El servidor comprova si l'usuari té permís i assigna un **número de treball**.
4. Els **filtres** el converteixen al llenguatge que la impressora ha dit que entén.
5. El **connector** (*backend*) l'envia pel port: `ipp`, `ipps`, `socket` (9100), `usb`…
6. La impressora respon amb l'estat; el servidor marca el treball com a acabat i en desa el registre.

Cada incidència es localitza preguntant **fins a quin pas** ha arribat el treball: si no té número, és un problema del client o de permisos; si en té i és a la cua, del servidor o del port; si consta com a acabat i no ha sortit, de la impressora.

### Aturada no és el mateix que tancada

Laboratori amb CUPS. S'atura `planta1` per canviar el tòner i es tanca `planta2`, que es retira:

```text
$ cupsdisable -r "Canvi de toner" planta1
$ lp -d planta1 -n 2 -o sides=two-sided-long-edge doc.txt
request id is planta1-11 (1 file(s))              ← accepta el treball
$ lpstat -p planta1
printer planta1 disabled since Thu Dec 24 12:23:19 2026 -
        Canvi de toner
$ lpstat -o
planta1-11    root    1024   Thu Dec 24 12:23:19 2026   ← espera a la cua

$ cupsreject -r "Retirada" planta2
$ lp -d planta2 doc.txt
lp: Destination "planta2" is not accepting jobs.
```

| Situació | Ordre | L'usuari… |
| --- | --- | --- |
| Avaria curta | `cupsdisable` | Envia, i surt quan es repara |
| Retirada o migració | `cupsreject` | Rep un error i en tria una altra |
| Manteniment llarg | Totes dues, amb motiu | Sap què passa |

El text de `-r` arriba a l'usuari: «Canvi de tòner, 10 minuts» evita trucades.

### Què fer si la impressora no respon

La **política d'errors** decideix què passa amb la cua:

| Valor | Efecte | Convé a |
| --- | --- | --- |
| `stop-printer` | S'atura fins que algú la reactiva | Impressores crítiques vigilades |
| `retry-job` | Ho torna a provar més tard | Xarxes inestables |
| `retry-current-job` | Insisteix amb el mateix | Ordre estricte |
| `abort-job` | Descarta el treball i continua | Aules: un treball dolent no bloqueja els altres |

```bash
lpadmin -p planta1 -o printer-error-policy=abort-job
```

La causa típica de «la impressora s'atura sola cada matí» és `stop-printer` amb una impressora en repòs que triga a respondre.

### Moure treballs i classes

```bash
lpmove planta1-11 planta2        # un treball
lpmove planta1 planta2           # tots els de la cua
lpadmin -p planta1 -c sala       # afegir a la classe «sala»
lpadmin -p planta2 -c sala
```

Quan `planta1` s'espatlla, imprimint a la classe `sala` ningú nota res. A Windows, l'equivalent de moure és canviar el **port** de la impressora lògica cap a una altra del **mateix model**.

### Calcular el cost

Una oficina imprimeix 9 000 pàgines al mes, un 25 % en color. Cost per pàgina: 0,008 € en negre i 0,06 € en color.

| | Pàgines | Cost |
| --- | --- | --- |
| Negre | 6 750 | 54 € |
| Color | 2 250 | 135 € |
| **Total** | 9 000 | **189 €/mes** |

El color és una quarta part de les pàgines i el **71 %** del cost. Posant el negre per defecte i passant el color al 10 %: 8 100 × 0,008 + 900 × 0,06 = 64,80 + 54 = **118,80 €/mes**, un estalvi de 842 € l'any sense comprar res. La doble cara estalvia paper, no tòner.

### La impressora com a porta d'entrada

| Què hi ha | Què pot passar | Mesura |
| --- | --- | --- |
| Compte de domini per desar escaneigs | Qui entra al panell web pot **redirigir** la prova de connexió i capturar la contrasenya | Compte exclusiu, només amb escriptura a una carpeta; contrasenya d'administració |
| Llibreta d'adreces | Pesca dirigida | Accés limitat |
| Port 9100 obert a tothom | Imprimir sense registre, llegir la configuració | Només el servidor d'impressió hi arriba |
| SNMP amb comunitat `public` | Es coneix model, versió i xarxa | SNMPv3 o desactivat |
| Microprogramari de fa anys | Vulnerabilitats conegudes | Actualització anual com a mínim |

Regla de tallafoc: a la VLAN d'impressores **només hi entra el servidor** (631 o 9100) i l'administració (443). Les impressores no inicien connexions, excepte cap al servidor de correu o de fitxers per escanejar.

### Desplegar a Windows

| Mètode | Quan |
| --- | --- |
| GPO, impressores desplegades | Una impressora per a tota una unitat |
| **Preferències** de GPO amb destinataris | Segons el grup, la subxarxa o l'equip: l'aula 3 rep la de l'aula 3 |
| Directori: cerca per ubicació | Persones que es mouen |
| Universal Print | Sense servidor propi, amb Entra ID |

Des de les correccions de *PrintNightmare*, instal·lar controladors demana drets d'administrador. La solució no és rebaixar-ho: és fer servir el controlador IPP integrat o desplegar-los abans.

## Exercicis resolts

??? example "1. Dissenyar les impressores lògiques"
    Una multifunció en color per a 40 persones. Direcció ha de poder imprimir en color; la resta, en negre a doble cara; recepció ha de passar al davant.

    `P1-BN` (negre i doble cara per defecte, tothom), `P1-Color` (grup Direcció) i `P1-Recepcio` (prioritat 90, grup Recepció). Totes al mateix port. Els valors per defecte es poden canviar des de l'aplicació: per **impedir** el color cal bloquejar-lo a la configuració de la cua o a la mateixa impressora.

??? example "2. Diagnosticar"
    Els usuaris envien treballs, tots tenen número i `lpstat -p` diu `disabled … Unable to connect`. El `ping` a la impressora funciona. Què comproves?

    El servidor no arriba al **port**: `nc -zv 10.10.40.15 631`. Pot ser que IPP estigui desactivat a la impressora, que hagi canviat el tallafoc o que l'URI sigui incorrecte (`lpstat -v`). Després de corregir-ho, `cupsenable`: no es reactiva sola si la política és `stop-printer`.

??? example "3. La cua de Windows encallada"
    Un treball de 900 MB surt com a «S'està suprimint» i no marxa. Hi ha trenta treballs més al darrere. Què fas?

    Primer, provar de reiniciar només la cua d'impressió (`Restart-Service spooler`), que de vegades l'allibera i **conserva** els altres. Si no, aturar el servei i esborrar **els dos fitxers** d'aquell treball (`.SPL` i `.SHD`, es reconeixen per la mida i l'hora) en lloc de tota la carpeta. Es prevé amb PDF en lloc d'imatges enormes i amb un disc separat per a la cua.

??? example "4. Documents confidencials"
    Recursos Humans imprimeix nòmines en una multifunció del passadís. Tres mesures.

    1. **Impressió retinguda** amb PIN o targeta: el paper surt quan la persona hi és. 2. **IPPS** entre client, servidor i impressora. 3. Disc de la impressora xifrat, amb esborrat automàtic, i esborrat certificat en retornar-la si és de rènting. Les nòmines són dades personals: una safata oblidada pot ser una bretxa.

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
