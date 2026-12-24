# 7. Adaptació de llenguatges de *scripting* en sistemes operatius lliures i propietaris

!!! abstract "Resultats d'aprenentatge"
    **RA7.** Utilitza llenguatges de guions en sistemes operatius, descrivint-ne la seva aplicació i administrant serveis del sistema operatiu.

    **RA3.** Gestiona l'automatització de tasques del sistema, aplicant-hi criteris d'eficiència i utilitzant comandes i eines gràfiques. *(Als complements: el currículum no li dona un bloc propi.)*

    A la pràctica: Guia del laboratori · [A8](../a8-guions.md) i [A7](../a7-automatitzacio.md).

## 7.1 Estructures del llenguatge

Un **guió** (*script*) és un fitxer amb ordres que s'executen en ordre. Serveix per fer sempre igual, de pressa i sense oblits allò que es repeteix.

| | **Bash** | **PowerShell** |
| --- | --- | --- |
| Treballa amb | **Text** | **Objectes** |
| Ordres | Curtes: `ls`, `grep` | Verb i nom: `Get-ChildItem` |
| Sistemes | Linux, macOS | Windows, i també Linux i macOS |
| Extensió | `.sh` | `.ps1` |

```bash title="Bash: cal retallar el text"
ps aux | awk '$3 > 50 {print $2, $11}'
```

```powershell title="PowerShell: es demanen propietats"
Get-Process | Where-Object WorkingSet -gt 500MB | Select-Object Id, Name
```

### Variables

=== "Bash"

    ```bash
    nom="Berta Coll"            # sense espais al voltant de =
    echo "Hola, $nom"
    fitxers=(a.txt b.txt)
    echo "${fitxers[0]} de ${#fitxers[@]}"
    ```

=== "PowerShell"

    ```powershell
    $nom = 'Berta Coll'
    "Hola, $nom"
    $fitxers = @('a.txt', 'b.txt')
    "$($fitxers[0]) de $($fitxers.Count)"
    ```

!!! danger "A Bash, sempre entre cometes"
    `rm $fitxer` amb `fitxer="informe final.txt"` intenta esborrar **dos** fitxers. Escriu `rm -- "$fitxer"`.

### Condicions

=== "Bash"

    ```bash
    if [[ -d "$carpeta" && -w "$carpeta" ]]; then
      echo "Es pot escriure"
    elif [[ -e "$carpeta" ]]; then
      echo "Existeix, però no s'hi pot escriure"
    else
      echo "No existeix" >&2
      exit 1
    fi
    ```

=== "PowerShell"

    ```powershell
    if (Test-Path $carpeta -PathType Container) {
        'És una carpeta'
    } elseif (Test-Path $carpeta) {
        'Existeix, però no és una carpeta'
    } else {
        Write-Error 'No existeix'
        exit 1
    }
    ```

| Comparació | Bash (nombres) | Bash (text) | PowerShell |
| --- | --- | --- | --- |
| Igual | `-eq` | `==` | `-eq` |
| Diferent | `-ne` | `!=` | `-ne` |
| Més gran | `-gt` | — | `-gt` |
| Patró | — | `== *.log` | `-like '*.log'` |
| Expressió regular | — | `=~` | `-match` |

### Bucles

=== "Bash"

    ```bash
    for f in /var/log/*.log; do
      printf '%s: %s línies\n' "$f" "$(wc -l < "$f")"
    done

    while IFS=, read -r usuari grup; do
      echo "$usuari va a $grup"
    done < usuaris.csv
    ```

=== "PowerShell"

    ```powershell
    foreach ($f in Get-ChildItem C:\Logs\*.log) {
        '{0}: {1} línies' -f $f.Name, (Get-Content $f | Measure-Object -Line).Lines
    }

    Import-Csv usuaris.csv | ForEach-Object { "$($_.usuari) va a $($_.grup)" }
    ```

### Funcions i paràmetres

=== "Bash"

    ```bash
    espai_lliure() {
      local punt="${1:?Falta el punt de muntatge}"
      df --output=pcent "$punt" | tail -n 1 | tr -dc '0-9'
    }
    us=$(espai_lliure /)
    ```

=== "PowerShell"

    ```powershell
    function Get-EspaiLliure {
        param(
            [Parameter(Mandatory)][string]$Unitat
        )
        (Get-Volume -DriveLetter $Unitat).SizeRemaining / 1GB
    }
    Get-EspaiLliure -Unitat C
    ```

### Entrada, sortida i canonades

| Símbol | Fa |
| --- | --- |
| `>` | Escriu, **esborrant** el que hi havia |
| `>>` | Afegeix |
| `2>` | Redirigeix els errors |
| `|` | Passa la sortida a l'ordre següent |
| `$?` | Resultat de l'última ordre |

A Bash, el **codi de sortida** 0 és èxit i qualsevol altre, error.

## 7.2 Creació i depuració d'*scripts*

### Esquelet segur

=== "Bash"

    ```bash
    #!/usr/bin/env bash
    # Copia una carpeta i esborra les còpies de fa més de 7 dies.
    # Ús: copia.sh ORIGEN DESTINACIÓ
    set -euo pipefail

    origen="${1:?Falta la carpeta de partida}"
    desti="${2:?Falta la destinació}"

    temporal=$(mktemp -d)
    trap 'rm -rf -- "$temporal"' EXIT

    tar -czf "$temporal/copia.tar.gz" -C "$origen" .
    mv -- "$temporal/copia.tar.gz" "$desti/copia-$(date +%F).tar.gz"
    find "$desti" -maxdepth 1 -name 'copia-*.tar.gz' -mtime +7 -delete
    ```

=== "PowerShell"

    ```powershell
    #Requires -Version 7.4
    [CmdletBinding(SupportsShouldProcess)]
    param(
        [Parameter(Mandatory)][ValidateScript({ Test-Path $_ })][string]$Origen,
        [Parameter(Mandatory)][string]$Desti
    )
    Set-StrictMode -Version Latest
    $ErrorActionPreference = 'Stop'

    $nom = Join-Path $Desti "copia-$(Get-Date -Format yyyy-MM-dd).zip"
    if ($PSCmdlet.ShouldProcess($nom, 'Crear la còpia')) {
        Compress-Archive -Path $Origen -DestinationPath $nom
    }
    ```

| Opció | Evita |
| --- | --- |
| `set -e` | Continuar després d'un error |
| `set -u` | Fer servir variables no definides |
| `pipefail` | Que s'amagui un error enmig d'una canonada |
| `trap … EXIT` | Deixar fitxers temporals |
| `$ErrorActionPreference = 'Stop'` | Continuar després d'un error |
| `SupportsShouldProcess` | Permet `-WhatIf`: assajar sense fer res |

`set -e` té excepcions, per exemple dins d'una condició: no substitueix comprovar les ordres importants.

### Tipus d'errors

| Tipus | Quan es veu | Exemple |
| --- | --- | --- |
| **Sintàctic** | En llegir el guió | Falta `fi` o `}` |
| **D'execució** | En executar-lo | El fitxer no existeix |
| **Lògic** | Quan mires el resultat | Calcula malament |

### Depurar

| Eina | Bash | PowerShell |
| --- | --- | --- |
| Comprovar la sintaxi | `bash -n guio.sh` | L'editor |
| Analitzar | **ShellCheck** | **PSScriptAnalyzer** |
| Veure cada pas | `bash -x guio.sh` | `Set-PSDebug -Trace 1` |
| Punts d'aturada | — | `Set-PSBreakpoint`, VS Code |
| Capturar errors | `trap … ERR`, `if ! ordre` | `try { } catch { }` |
| Proves | Bats | Pester |

```powershell
try {
    Get-Item C:\no-existeix -ErrorAction Stop
} catch {
    Write-Warning "No s'ha trobat: $($_.Exception.Message)"
}
```

### Permís per executar

- **Linux**: `chmod u+x guio.sh`.
- **Windows**: la **directiva d'execució** (`RemoteSigned`). Evita errors, no atacs: no és una barrera de seguretat.

## 7.3 Interpretació d'*scripts* del sistema. Aplicacions

Llegir guions d'altres és tan important com escriure'n.

| On n'hi ha | Per a què |
| --- | --- |
| `/etc/profile`, `~/.bashrc` | Entorn de l'usuari |
| `/etc/cron.daily/` | Tasques |
| `/usr/lib/dpkg`, paquets RPM | Accions en instal·lar |
| `$PROFILE` | Entorn de PowerShell |
| Guions d'inici de sessió per GPO | Unitats, impressores |

### Mètode

1. Llegir la capçalera: què fa i com es fa servir?
2. Buscar **entrades** (paràmetres, fitxers) i **sortides**.
3. Seguir el camí principal i deixar les excepcions per després.
4. Mirar les ordres desconegudes (`man`, `Get-Help`).
5. Provar-lo en una màquina de prova, amb traça.

### Construccions que confonen

| Codi | Significat |
| --- | --- |
| `[ -x /usr/bin/eina ] || exit 0` | Si no hi és, surt sense error |
| `. /etc/default/servei` | Carrega variables d'un altre fitxer |
| `${VAR:-valor}` | Valor per defecte si és buida |
| `ordre >/dev/null 2>&1` | Llença la sortida i els errors |
| `case "$1" in start) …` | Tria segons el paràmetre |
| `$_` a PowerShell | L'element actual |

### Adaptar-los

- **No editar** els del sistema: una actualització els sobreescriu. Es fa servir `/etc/…/*.d/`, `systemctl edit` o una còpia.
- Canviar una cosa cada vegada i apuntar-ho.
- Control de versions.

!!! danger "No executis el que no entens"
    `curl … | sudo bash` executa com a administrador un codi que ningú ha mirat. Es baixa, es llegeix i després s'executa.

## 7.4 Utilització d'extensions de comandes per a tasques d'administració

### Mòduls i biblioteques

| PowerShell | Bash |
| --- | --- |
| **Mòduls**: `ActiveDirectory`, `SmbShare`, `NetTCPIP` | Programes externs i fitxers de funcions |
| `Get-Module -ListAvailable` | `source biblioteca.sh` |
| `Install-PSResource Pester` | `apt install jq` |
| `Get-Command -Module SmbShare` | `compgen -A function` |

Els mòduls de la PowerShell Gallery els publica **qualsevol**: es comprova l'autor i es fixa la versió.

### Eines que amplien Bash

| Eina | Per a |
| --- | --- |
| `awk` | Columnes i càlculs |
| `sed` | Substituir text |
| `jq` | JSON |
| `xargs`, `parallel` | Moltes execucions |
| `curl` | API web |

```bash
curl -fsS https://api.example.com/equips | jq -r '.[] | select(.estat=="caigut") | .nom'
```

### CIM i WMI

A Windows, **CIM** dona accés a gairebé tota la informació de l'equip, també a distància:

```powershell
Get-CimInstance Win32_LogicalDisk -Filter "DriveType=3" -ComputerName srv01 |
  Select-Object DeviceID, @{n='LliureGB'; e={[math]::Round($_.FreeSpace / 1GB, 1)}}
```

### Fer biblioteques pròpies

Quan una funció es copia per tercera vegada, ha d'anar a un fitxer comú: `registre.sh` o un mòdul `.psm1`, amb nom clar, ajuda i proves.

## 7.5 *Scripts* per a l'administració de comptes d'usuari, processos i serveis del sistema operatiu

### Comptes d'usuari

=== "Bash"

    ```bash
    #!/usr/bin/env bash
    # Crea usuaris des d'un CSV (usuari,nom,grup)
    set -euo pipefail

    while IFS=, read -r usuari nom grup; do
      if id "$usuari" &>/dev/null; then
        echo "Ja existeix: $usuari"
        continue
      fi
      getent group "$grup" >/dev/null || groupadd "$grup"
      useradd -m -c "$nom" -G "$grup" -s /bin/bash "$usuari"
      echo "Creat: $usuari"
    done < "${1:?Falta el fitxer CSV}"
    ```

=== "PowerShell"

    ```powershell
    # Crea usuaris del domini des d'un CSV (usuari,nom,grup)
    Import-Csv usuaris.csv | ForEach-Object {
        if (Get-ADUser -Filter "SamAccountName -eq '$($_.usuari)'") {
            "Ja existeix: $($_.usuari)"
            return
        }
        New-ADUser -Name $_.nom -SamAccountName $_.usuari `
            -Path 'OU=Persones,DC=empresa,DC=lab'
        Add-ADGroupMember -Identity $_.grup -Members $_.usuari
        "Creat: $($_.usuari)"
    }
    ```

Comproven si l'usuari ja hi és: es poden executar dues vegades sense problema. Aquesta propietat es diu **idempotència**. Els comptes es creen **sense contrasenya coneguda**; se'n dona una de temporal per un canal segur i s'obliga a canviar-la.

### Processos

```bash title="Avisar si un procés passa de 1 GB de memòria"
ps -eo pid,rss,comm --no-headers |
  awk '$2 > 1048576 {printf "%s (%d) %.1f GB\n", $3, $1, $2/1048576}'
```

```powershell
Get-Process | Where-Object WorkingSet64 -gt 1GB |
  Select-Object Name, Id, @{n='GB'; e={[math]::Round($_.WorkingSet64 / 1GB, 1)}}
```

### Serveis

=== "Bash"

    ```bash
    for servei in ssh nginx cups; do
      if systemctl is-active --quiet "$servei"; then
        echo "$servei: actiu"
      else
        echo "$servei: aturat" >&2
      fi
    done
    ```

=== "PowerShell"

    ```powershell
    Get-Service sshd, spooler, w32time |
      Where-Object Status -ne 'Running' |
      ForEach-Object { Write-Warning "$($_.Name) està aturat" }
    ```

Reiniciar automàticament un servei que cau **amaga** el problema. Millor `Restart=on-failure` a systemd, amb límit de reintents i un avís.

## Complements

### Automatització de tasques

| Avantatge | Risc |
| --- | --- |
| Sempre igual, també a les 3 de la matinada | Repeteix **els errors** a tot arreu i de pressa |
| Allibera temps | Pot fallar en silenci |
| Queda documentat al codi | S'executa amb privilegis |

#### Planificadors

| | **cron** | **Temporitzador de systemd** | **Programador de tasques** |
| --- | --- | --- | --- |
| Sistema | Linux | Linux | Windows |
| Si l'equip era apagat | No s'executa (**anacron**, sí) | `Persistent=true` | Opció «tan aviat com sigui possible» |
| Registre | Correu o fitxer | `journalctl` | Historial |
| Límits de recursos | No | Sí | Limitats |
| Desencadenants | Hora | Hora i esdeveniments | Hora, inici, esdeveniment |

```text title="Format de cron"
┌─ minut   ┌─ hora  ┌─ dia del mes  ┌─ mes  ┌─ dia de la setmana (0 i 7 = diumenge)
30         2        *               *       1-5     /usr/local/bin/copia.sh
```

*De dilluns a divendres, a les 2.30.*

```ini title="copia.timer"
[Timer]
OnCalendar=Mon..Fri 02:30
RandomizedDelaySec=10min
Persistent=true

[Install]
WantedBy=timers.target
```

```powershell title="Windows"
$accio = New-ScheduledTaskAction -Execute 'pwsh.exe' -Argument '-File C:\Guions\copia.ps1'
$quan  = New-ScheduledTaskTrigger -Daily -At 02:30
Register-ScheduledTask -TaskName 'Copia diaria' -Action $accio -Trigger $quan -User 'EMPRESA\gmsa-copia$'
```

Per a **una sola vegada**: `at` o `systemd-run --on-calendar`.

#### Errors típics amb cron

- El `PATH` és mínim: s'escriuen **rutes completes**.
- No es carrega el perfil de l'usuari.
- El caràcter `%` té un significat especial.
- Dues execucions alhora: s'evita amb `flock`.

#### Seguretat

- Un **compte propi** amb el mínim privilegi; a Windows, un gMSA.
- El guió i la seva carpeta, **només modificables per l'administrador**: si un usuari pot editar un guió que executa `root`, és `root`.
- `cron.allow` limita qui en pot programar.
- Sense contrasenyes dins del guió.

#### Saber que ha funcionat

Una tasca silenciosa que fa tres mesos que falla és pitjor que no tenir-la. Ha de deixar **registre**, retornar un **codi de sortida** correcte i **avisar si no s'executa**, no només si dona error.

#### Fitxa d'una tasca

| Camp | Exemple |
| --- | --- |
| Nom i objectiu | Còpia diària de `/srv/projectes` |
| Quan | Dilluns a divendres, 2.30 h |
| Compte | `copies` |
| Guió i versió | `/usr/local/bin/copia.sh`, v1.4 |
| Registre | `journalctl -u copia` |
| Si falla | Avís a sistemes; executar a mà |

### Quan deixar els guions

Per configurar **molts equips**, una eina declarativa com **Ansible** descriu *com ha de quedar* i no *els passos*. Per a programes llargs, un llenguatge com Python. Un guió de 500 línies és un senyal que cal un altre camí.

## Aprofundiment

### Els paranys de `set -e`

`set -euo pipefail` ajuda, però no ho veu tot. Resultats reals:

| Codi | Què passa |
| --- | --- |
| `x=$(false)` | El guió s'atura. Correcte |
| `local x=$(false)` | **Continua**: `local` acaba bé i amaga l'error |
| `if f; then …`, amb un error dins de `f` | **Continua** dins de la funció: en una condició, `set -e` es desactiva |
| `false | true` sense `pipefail` | Codi 0: l'error es perd |
| `false | true` amb `pipefail` | Codi 1 |

Solucions: separar la declaració (`local x; x=$(ordre)`), i comprovar de manera explícita el que importa:

```bash
if ! tar -czf "$desti" "$origen"; then
  echo "La còpia ha fallat" >&2
  exit 1
fi
```

### La variable buida més cara

```bash
rm -r $DESTI/*          # si DESTI és buida, l'ordre passa a ser: rm -r /bin /boot /etc …
```

Tres proteccions, i calen totes:

1. `set -u`: `DESTI: unbound variable`, i s'atura. **No** protegeix si existeix però és buida.
2. `"${DESTI:?}"/*`: s'atura si no existeix **o és buida**.
3. Provar primer amb `echo` o `ls` al lloc de `rm`.

### Deixar que l'eina ho trobi

Un guió curt amb errors habituals:

```bash
#!/bin/bash
for f in $(ls *.txt); do
  cat $f | grep error
done
cd $1
rm -r $DESTI/*
```

ShellCheck el llegeix sense executar-lo:

| Línia | Avís | Correcció |
| --- | --- | --- |
| 2 | SC2045: recórrer la sortida de `ls` és fràgil | `for f in ./*.txt` |
| 3 | SC2086: falten cometes | `"$f"` |
| 5 | SC2164: i si `cd` falla? | `cd -- "$1" || exit 1` |
| 6 | SC2115: es pot convertir en `/*` | `"${DESTI:?}"/*` |

La combinació de les línies 5 i 6 és la perillosa: si `cd` falla, el `rm` s'executa **en un altre directori**.

El primer avís es veu amb un nom amb espais. Hi ha tres fitxers, `informe final.txt`, `informe` i `final.txt`:

```text
$ f="informe final.txt"
$ ls $f              → final.txt   informe          ← dos fitxers que no són el que volies
$ ls -- "$f"         → informe final.txt
```

### Comparar nombres i text

| Expressió | Resultat | Per què |
| --- | --- | --- |
| Bash `[[ 10 > 9 ]]` | **Fals** | Compara **text**: «1» va abans que «9» |
| Bash `(( 10 > 9 ))` | Cert | Compara nombres |
| PowerShell `"10" -gt "9"` | **Fals** | El tipus de l'esquerra és text |
| PowerShell `10 -gt "9"` | Cert | El de l'esquerra és un nombre i converteix l'altre |

Tot el que ve d'un CSV és text. A PowerShell es converteix en llegir-lo: `[int]$_.edat`.

### Errors que PowerShell no captura

```powershell
try { Get-Item /noexisteix; "continua" } catch { "capturat" }
```

```text
Get-Item: Cannot find path '/noexisteix' because it does not exist.
continua
```

L'error es veu però **no** salta al `catch`: és un error **no terminant**. Amb `-ErrorAction Stop`, o `$ErrorActionPreference = 'Stop'` a dalt de tot, sí:

```text
capturat: Cannot find path '/noexisteix' because it does not exist.
```

I els programes externs (`robocopy`, `git`) no generen excepcions: es mira `$LASTEXITCODE`. Compte amb `robocopy`: els codis de 0 a 7 són **èxit**.

### Assajar abans de fer

Amb `SupportsShouldProcess`, el mateix guió es pot provar sense risc:

```text
PS> ./neteja.ps1 -Ruta . -WhatIf
What if: Performing the operation "Esborrar" on target "informe final.txt".
What if: Performing the operation "Esborrar" on target "n.txt".
```

No s'ha esborrat res. A Bash s'aconsegueix amb una funció:

```bash
fes() { if [[ "${ASSAIG:-1}" == 1 ]]; then printf 'faria: %q ' "$@"; echo; else "$@"; fi; }
fes rm -- "$fitxer"          # només mostra; amb ASSAIG=0, ho fa
```

El valor per defecte és **assajar**: cal demanar expressament que actuï.

### Que no es trepitgin

Una còpia que triga més del previst s'encavalca amb la següent. `flock` ho evita:

```bash
exec 9> /run/lock/copia.lock
flock -n 9 || { echo "Ja s'està executant" >&2; exit 1; }
```

El bloqueig el té el **procés**, no el fitxer: si el guió mor, s'allibera sol. Un fitxer `copia.lock` creat amb `touch` quedaria allà per sempre després d'un `kill -9`. Un servei de systemd ja ho fa sense res més: no s'engega dues vegades.

### Comprovar un calendari

```text
$ systemd-analyze calendar --iterations=3 'Mon..Fri 02:30'
Normalized form: Mon..Fri *-*-* 02:30:00
    Next elapse: Fri 2026-12-25 02:30:00 UTC
   Iteration #2: Mon 2026-12-28 02:30:00 UTC
   Iteration #3: Tue 2026-12-29 02:30:00 UTC
```

Dues coses que es descobreixen aquí i no a les tres de la matinada: la zona horària és **UTC**, i també s'executarà el dia de Nadal. A cron, un parany afegit: si s'omplen **alhora** el dia del mes i el de la setmana, s'executa quan es compleix **qualsevol** dels dos.

A l'octubre, a les 02:30 locals hi passem **dues** vegades, i al març, cap. Les tasques delicades es programen fora de la franja de 02:00 a 03:00, o en UTC.

### Un registre que serveixi

```bash
registra() { logger -t copia -p "user.$1" -- "$2"; }
registra info "inici origen=$origen"
registra err  "espai insuficient a $desti"
```

Amb `logger` els missatges van al diari del sistema: `journalctl -t copia -p err`. Un bon missatge diu **què**, **on** i **amb quin resultat**. Per saber que una tasca **no s'ha executat**, el control ha de ser extern: el monitoratge avisa si l'última còpia té més de 26 hores.

## Exercicis resolts

??? example "1. Què fa aquest guió?"
    ```bash
    find /var/spool/app -type f -mmin +60 -print0 | xargs -0 -r mv -t /srv/arxiu --
    ```

    Mou a `/srv/arxiu` els fitxers no modificats en l'última hora. `-print0` i `-0` separen amb un caràcter nul: suporta espais i salts de línia als noms. `-r` evita executar `mv` si no n'hi ha cap. `-t` indica la destinació i `--`, que ja no hi ha més opcions. Risc: dos fitxers amb el mateix nom en subcarpetes diferents es **sobreescriuen**; s'evita amb `mv -n` o conservant l'estructura.

??? example "2. Corregir"
    ```bash
    #!/bin/bash
    LLIURE=`df / | tail -1 | awk '{print $4}'`
    if [ $LLIURE < 1000000 ]; then
      echo "Poc espai" | mail -s Avis admin
    fi
    ```

    L'error greu és `<`: dins de `[ ]` és una **redirecció**, i intenta llegir un fitxer que es diu `1000000`. Cal `-lt`, o `(( lliure < 1000000 ))`. A més: cometes, `$( )` i una unitat explícita.

    ```bash
    #!/usr/bin/env bash
    set -euo pipefail
    lliure=$(df --output=avail -k / | tail -n 1 | tr -d ' ')
    if (( lliure < 1000000 )); then
      logger -p user.warning -t espai "queden ${lliure} KB a /"
    fi
    ```

??? example "3. Els tres registres més grans"
    Fes-ho en Bash i en PowerShell.

    ```bash
    find /var/log -xdev -type f -printf '%s\t%p\n' | sort -rn | head -n 3
    ```

    ```powershell
    Get-ChildItem C:\Logs -File -Recurse | Sort-Object Length -Descending |
      Select-Object -First 3 FullName, @{n='MB'; e={[math]::Round($_.Length / 1MB, 1)}}
    ```

    Bash necessita que la mida vagi **davant** per ordenar-la; PowerShell ordena per una propietat i no cal retallar text.

??? example "4. A mà funciona, a cron no"
    `*/10 * * * * cd dades && python3 informe.py > sortida-$(date +%H%M).txt` no fa res. Troba tres causes possibles.

    1. `%` a cron vol dir **salt de línia**: s'escapa (`\%`) o, millor, es posa tot dins d'un guió. 2. `cd dades` és relatiu a la carpeta personal: cal la ruta completa. 3. El `PATH` mínim o variables que falten. Per veure l'error: `>> /var/log/informe.log 2>&1`. Un guió amb rutes absolutes cridat des d'un temporitzador evita les tres.

## Preguntes de repàs

??? question "Quina diferència hi ha entre una canonada de Bash i una de PowerShell?"
    Bash passa text, que s'ha d'interpretar; PowerShell passa objectes amb propietats.

??? question "`rm $f` funciona amb tots els fitxers menys un. Per què?"
    Té un espai al nom i, sense cometes, s'entén com dos arguments. Cal `rm -- "$f"`.

??? question "Què és un guió idempotent?"
    El que es pot executar diverses vegades i deixa el mateix resultat.

??? question "Un guió funciona a mà però no des de cron. Què mires?"
    El `PATH`, les rutes relatives i les variables d'entorn que a cron no hi són.

??? question "Un guió que executa `root` és en una carpeta on tothom pot escriure. Quin risc hi ha?"
    Qualsevol usuari pot canviar-lo i executar ordres com a administrador.

??? question "Què fa `-WhatIf`?"
    Mostra què faria l'ordre sense fer-ho.

??? question "Un portàtil és apagat a l'hora de la tasca. Com fas que s'executi en engegar-lo?"
    Amb anacron, un temporitzador amb `Persistent=true` o l'opció equivalent del Programador de tasques.

??? question "Per què no s'han d'editar els guions que porta un paquet?"
    Perquè la propera actualització sobreescriu els canvis.
