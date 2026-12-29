# A8 · Guions de Bash i PowerShell

> **RA7.** Utilitza llenguatges de guions en sistemes operatius, descrivint-ne la seva aplicació i administrant serveis del sistema operatiu.
> També treballa el **RA3** (automatització de l'administració de comptes).

!!! abstract "A8 · Guions de Bash i PowerShell (18 h, setmanes 28–33)"
    - **Pt8.1** Bash: estructures, bones pràctiques, depuració i biblioteques.
    - **Pt8.2** PowerShell: canonada d'objectes, control d'errors, depuració i mòduls.
    - **Pt8.3** Altes i baixes de comptes des d'un CSV a Linux i a l'Active Directory.
    - **Pt8.4** Supervisió de serveis, contenidors Docker CE i interpretació de guions del sistema.
    - **D8** README de cada guió. **Q3 i PP3** tanquen el 3r trimestre.

## 1. Dos paradigmes: text o objectes

| | **Bash** | **PowerShell** |
| --- | --- | --- |
| Què circula per la canonada (`|`) | **Text pla**: línies de caràcters | **Objectes .NET** amb propietats i mètodes |
| Com s'extreu un camp | Tallant el text: `cut`, `awk`, `sed`, `grep` | Pel nom de la propietat: `Select-Object`, `.Name` |
| Fragilitat | Si canvia el format de sortida d'una ordre, el guió es trenca | Les propietats no depenen del format en pantalla |
| Ordres | Programes independents (GNU coreutils) amb opcions pròpies | *Cmdlets* amb nom **Verb-Nom** (`Get-Service`) i paràmetres coherents |
| On és | Linux, macOS, WSL | Windows (5.1 integrat, **7** multiplataforma, també a Linux) |

El mateix informe, els 5 processos que més memòria fan servir:

```bash
ps aux --sort=-%mem | awk 'NR>1 && NR<=6 { printf "%-8s %6s %s\n", $2, $4, $11 }'
```

```powershell
Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 5 Id, ProcessName, @{n='MB'; e={[math]::Round($_.WorkingSet64/1MB)}}
```

A Bash hem de saber que la columna 4 és el `%MEM`; a PowerShell demanem la propietat `WorkingSet64`.

## 2. Bash

### 2.1 Fluxos, redireccions i filtres

| Operador | Efecte |
| --- | --- |
| `ordre > fitxer` | Sortida estàndard (1) a un fitxer, sobreescrivint |
| `ordre >> fitxer` | Afegeix al final |
| `ordre 2> errors.log` | Sortida d'error (2) a un fitxer |
| `ordre > tot.log 2>&1` (o `&> tot.log`) | Sortida i errors al mateix fitxer |
| `ordre < fitxer` | Entrada estàndard (0) des d'un fitxer |
| `ordre1 | ordre2` | La sortida d'`ordre1` és l'entrada d'`ordre2` |
| `$(ordre)` | Substitució d'ordre: el resultat com a text |
| `ordre1 && ordre2` / `ordre1 || ordre2` | `ordre2` només si `ordre1` ha anat bé / ha fallat |

| Filtre | Exemple |
| --- | --- |
| `grep` | `grep -E 'Failed password' /var/log/secure` · `-i` sense distingir majúscules, `-v` invertir, `-c` comptar |
| `cut` | `cut -d: -f1,7 /etc/passwd` (camps 1 i 7 separats per `:`) |
| `awk` | `awk -F: '$3 >= 1000 { print $1 }' /etc/passwd` (usuaris normals) |
| `sed` | `sed -i 's/^#Port 22/Port 22/' fitxer` (substitució in situ) · `sed -n '10,20p'` |
| `sort`, `uniq`, `wc`, `tr`, `head`, `tail` | `... | sort | uniq -c | sort -rn | head` (rànquing) |

```bash
# Adreces amb més intents d'accés SSH fallits
journalctl -u sshd --since today | grep 'Failed password' | grep -oE 'from [0-9.]+' | awk '{print $2}' | sort | uniq -c | sort -rn | head
```

### 2.2 Estructura d'un guió

```bash
#!/usr/bin/env bash
# nom: info-servidor.sh — mostra un resum del servidor
# ús:  info-servidor.sh [-v]
set -euo pipefail                # -e: surt si una ordre falla; -u: error si una variable no existeix;
                                 # -o pipefail: una canonada falla si en falla qualsevol part
IFS=$'\n\t'

readonly VERSIO="1.0"
VERBOS=false

[[ "${1:-}" == "-v" ]] && VERBOS=true

echo "Equip: $(hostname -f)  Sistema: $(. /etc/os-release; echo "$PRETTY_NAME")"
echo "Càrrega: $(cut -d' ' -f1-3 /proc/loadavg)"
if $VERBOS; then
    df -hT -x tmpfs
fi
exit 0
```

`#!/usr/bin/env bash` (*shebang*) busca `bash` al `PATH`, i el guió funciona encara que no sigui a `/bin/bash`.
Es fa executable amb `chmod 755` i s'invoca amb la ruta (`./info-servidor.sh`).

### 2.3 Variables i paràmetres

| Element | Significat |
| --- | --- |
| `NOM="valor"` | Assignació (sense espais al voltant de `=`) |
| `"$NOM"` | Expansió; **sempre entre cometes dobles** per no partir valors amb espais |
| `$0`, `$1`…`$9`, `${10}` | Nom del guió i paràmetres posicionals |
| `$#` | Nombre de paràmetres |
| `"$@"` | Tots els paràmetres, cadascun com a element separat |
| `$?` | Codi de sortida de l'última ordre (0 = èxit) |
| `$$` | PID de l'intèrpret actual |
| `${VAR:-defecte}` | Valor per defecte si `VAR` és buida o no existeix |
| `local x=1` | Variable local d'una funció |
| `export VAR` | Passa la variable als processos fills |

### 2.4 Condicionals

```bash
if [[ $# -lt 1 ]]; then
    echo "Ús: $0 <usuari>" >&2
    exit 1
elif ! id "$1" &>/dev/null; then
    echo "L'usuari $1 no existeix" >&2
    exit 2
fi

[[ -f /etc/samba/smb.conf ]] && echo "Samba configurat"
[[ -d "$DIR" && -w "$DIR" ]] || { echo "No es pot escriure a $DIR" >&2; exit 3; }

case "$ACCIO" in
    alta)  crea_usuari "$NOM" ;;
    baixa) esborra_usuari "$NOM" ;;
    *)     echo "Acció desconeguda: $ACCIO" >&2; exit 1 ;;
esac
```

| Prova | Cert si… |
| --- | --- |
| `-f fitxer` / `-d dir` / `-e ruta` | És un fitxer / un directori / existeix |
| `-r`, `-w`, `-x` | Es pot llegir / escriure / executar |
| `-z "$s"` / `-n "$s"` | La cadena és buida / no és buida |
| `"$a" == "$b"`, `!=`, `=~ regex` | Comparació de cadenes i expressió regular |
| `$a -eq $b`, `-ne`, `-lt`, `-le`, `-gt`, `-ge` | Comparació d'enters (o `(( a < b ))`) |

### 2.5 Bucles

```bash
for srv in alma01 ubu01 dc01; do
    ping -c1 -W1 "$srv" &>/dev/null && echo "$srv OK" || echo "$srv NO RESPON"
done

for ((i = 1; i <= 5; i++)); do echo "Intent $i"; done

while IFS=';' read -r usuari nom grup; do
    echo "$usuari → $grup"
done < usuaris.csv

until systemctl is-active --quiet sshd; do sleep 2; done
```

### 2.6 Funcions, taules i biblioteques

```bash
# /usr/local/lib/asix/comu.sh — biblioteca de funcions
log() {                                   # log NIVELL missatge...
    local nivell=$1; shift
    printf '%s [%s] %s\n' "$(date '+%F %T')" "$nivell" "$*" | tee -a "${LOG:-/dev/null}" >&2
}

requereix_root() {
    [[ $EUID -eq 0 ]] || { log ERROR "Cal executar-ho com a root"; exit 1; }
}
```

```bash
#!/usr/bin/env bash
set -euo pipefail
source /usr/local/lib/asix/comu.sh        # carrega les funcions al guió actual (també: ". fitxer")
requereix_root

declare -A PORTS=( [ssh]=22 [samba]=445 [cups]=631 )   # taula associativa (Bash 4+)
for servei in "${!PORTS[@]}"; do
    log INFO "$servei escolta al port ${PORTS[$servei]}"
done

LLISTA=(alma01 ubu01)                     # vector indexat
echo "Hi ha ${#LLISTA[@]} servidors: ${LLISTA[*]}"
```

### 2.7 Control d'errors i depuració

```bash
trap 'log ERROR "Error a la línia $LINENO"; exit 1' ERR      # s'executa quan una ordre falla
trap 'rm -f "$TMP"' EXIT                                      # neteja en sortir, passi el que passi
TMP=$(mktemp)
```

| Eina | Ús |
| --- | --- |
| `bash -n guio.sh` | Comprova la sintaxi sense executar |
| `bash -x guio.sh` (o `set -x` dins del guió) | Mostra cada ordre abans d'executar-la, amb les variables expandides |
| **ShellCheck** | Anàlisi estàtica: cometes oblidades, variables no usades, construccions perilloses (`shellcheck guio.sh`) |
| VS Code | Extensions *ShellCheck* i *Bash IDE* |

## 3. PowerShell

### 3.1 Cmdlets i canonada d'objectes

```powershell
PS> Get-Command -Verb Get -Noun *Service*          # descobrir ordres
PS> Get-Help Get-Service -Examples                 # ajuda (Update-Help la descarrega)
PS> Get-Service | Get-Member                       # quines propietats i mètodes té l'objecte
PS> Get-Service | Where-Object { $_.Status -eq 'Stopped' -and $_.StartType -eq 'Automatic' } | Select-Object Name, DisplayName
PS> Get-ChildItem C:\Logs -Recurse -File | Where-Object Length -gt 10MB | Measure-Object Length -Sum
PS> Get-ADUser -Filter * -Properties Department | Group-Object Department | Sort-Object Count -Descending
PS> 1..5 | ForEach-Object { "Servidor-$_" }
PS> Get-Process | Export-Csv processos.csv -NoTypeInformation; Import-Csv processos.csv | Format-Table
```

| Cmdlet | Funció | Equivalent aproximat a Bash |
| --- | --- | --- |
| `Where-Object` | Filtra objectes | `grep`, `awk` amb condició |
| `Select-Object` | Tria propietats o els primers N | `cut`, `head` |
| `ForEach-Object` | Fa una acció per a cada objecte | `while read` / `xargs` |
| `Sort-Object`, `Group-Object`, `Measure-Object` | Ordena, agrupa, compta i suma | `sort`, `uniq -c`, `wc` |
| `Format-Table`, `Format-List` | Presentació (sempre al final de la canonada) | — |

### 3.2 Variables, tipus i *hashtables*

```powershell
$servidor = "dc01"                                  # cadena
[int]$intents = 3                                   # tipus explícit
$llista = @("alma01", "ubu01", "dc01")              # matriu
$config = @{ Servidor = "dc01"; Port = 5986; SSL = $true }   # hashtable (clau = valor)
$config.Port; $config["Servidor"]
$usuari = [PSCustomObject]@{ Nom = "anna.puig"; Dept = "Vendes" }   # objecte propi
"El servidor $servidor té $($llista.Count) elements"                # interpolació amb cometes dobles
```

**Splatting**: passar els paràmetres d'un cmdlet amb una *hashtable*, molt més llegible:

```powershell
$params = @{
    Name              = "Anna Puig"
    SamAccountName    = "anna.puig"
    Path              = "OU=Vendes,OU=Usuaris,OU=Empresa,DC=empresa,DC=lab"
    Enabled           = $true
}
New-ADUser @params
```

### 3.3 Condicionals i bucles

```powershell
if ($disc.FreeSpace -lt 5GB) { Write-Warning "Poc espai" } elseif ($disc.FreeSpace -lt 20GB) { "Vigila" } else { "OK" }

switch ($accio) {
    'alta'  { Nou-Compte $nom }
    'baixa' { Esborra-Compte $nom }
    default { throw "Acció desconeguda: $accio" }
}

foreach ($srv in $llista) { Test-Connection $srv -Count 1 -Quiet }
for ($i = 1; $i -le 5; $i++) { "Intent $i" }
while (-not (Test-NetConnection dc01 -Port 389).TcpTestSucceeded) { Start-Sleep 5 }
```

Operadors de comparació: `-eq`, `-ne`, `-lt`, `-le`, `-gt`, `-ge`, `-like` (comodins), `-match` (regex),
`-contains`, `-in`; lògics: `-and`, `-or`, `-not`.

### 3.4 Funcions avançades i control d'errors

```powershell
function Test-ServeiCritic {
    <#
    .SYNOPSIS
    Comprova un servei local i el reinicia si està aturat.
    .EXAMPLE
    Test-ServeiCritic -Nom Spooler -Verbose
    .EXAMPLE
    Invoke-Command -ComputerName dc01 -ScriptBlock ${function:Test-ServeiCritic} -ArgumentList Spooler
    #>
    [CmdletBinding(SupportsShouldProcess)]
    param(
        [Parameter(Mandatory)][ValidateNotNullOrEmpty()][string]$Nom
    )
    try {
        $s = Get-Service -Name $Nom -ErrorAction Stop
        if ($s.Status -ne 'Running' -and $PSCmdlet.ShouldProcess($Nom, "Reiniciar")) {
            Start-Service -InputObject $s -ErrorAction Stop
            Write-Verbose "S'ha reiniciat $Nom"
        }
    }
    catch [Microsoft.PowerShell.Commands.ServiceCommandException] {
        Write-Error "No s'ha trobat el servei ${Nom}: $($_.Exception.Message)"
    }
    catch {
        Write-Error "Error inesperat: $_"
    }
    finally {
        Write-Verbose "Comprovació de $Nom finalitzada"
    }
}
```

`-ErrorAction Stop` converteix un error no terminal en terminal, perquè el `catch` el capturi. `$_` dins del
`catch` és l'error. A PowerShell 7, `Get-Service` ja no té `-ComputerName`: per a equips remots es fa
servir `Invoke-Command` (A4). `SupportsShouldProcess` afegeix gratuïtament `-WhatIf` (simula) i `-Confirm`.

### 3.5 Depuració i bones pràctiques

| Eina | Ús |
| --- | --- |
| `Set-StrictMode -Version Latest` | Error si fas servir variables no inicialitzades o propietats inexistents |
| `$ErrorActionPreference = 'Stop'` | Tots els errors aturen el guió (equivalent a `set -e`) |
| `Set-PSDebug -Trace 1` | Mostra cada línia que s'executa (equivalent a `bash -x`) |
| `Write-Verbose`, `Write-Debug` | Missatges que només surten amb `-Verbose` / `-Debug` |
| **PSScriptAnalyzer** | Anàlisi estàtica (`Invoke-ScriptAnalyzer .\guio.ps1`) |
| VS Code + extensió PowerShell | Punts d'interrupció (F9), execució pas a pas (F10/F11), inspecció de variables |

**Política d'execució** (`Get-ExecutionPolicy`): a Windows Server, per defecte `RemoteSigned` (els guions
descarregats han d'estar signats). C037 hi aplica `AllSigned` i el *Constrained Language Mode* (vegeu l'[Annex I](annex-c037.md)).

### 3.6 Mòduls `.psm1`

```text
C:\Program Files\PowerShell\Modules\AsixAdmin\
├── AsixAdmin.psd1          # manifest: versió, autor, funcions exportades (New-ModuleManifest)
└── AsixAdmin.psm1          # funcions
```

```powershell
# AsixAdmin.psm1
function Test-ServeiCritic { ... }
function Get-InformeDisc { ... }
Export-ModuleMember -Function Test-ServeiCritic, Get-InformeDisc
```

```powershell
PS> $env:PSModulePath -split ';'          # on busca mòduls PowerShell
PS> Import-Module AsixAdmin               # (es carrega sol en fer servir una funció seva)
PS> Get-Command -Module AsixAdmin
```

És l'equivalent del `source` d'una biblioteca a Bash, però amb versions, manifest i exportació controlada.
Biblioteques ja fetes: `ActiveDirectory`, `GroupPolicy`, `PrintManagement`, `ScheduledTasks`, i la galeria
**PowerShell Gallery** (`Find-Module`, `Install-Module`).

## 4. Interpretar guions del sistema

Un administrador llegeix més guions dels que escriu. Exemples per practicar:

| Guió | On | Què cal entendre |
| --- | --- | --- |
| Fitxers d'unitat de systemd | `/usr/lib/systemd/system/sshd.service` | `ExecStart`, `ExecReload`, dependències (A2) |
| Inici de sessió | `/etc/profile`, `/etc/profile.d/*.sh`, `~/.bashrc` | Variables d'entorn i àlies que es carreguen en entrar |
| Tasques diàries | `/etc/cron.daily/*`, `/etc/logrotate.d/*` | Què fa el sistema cada nit (A7) |
| Guions d'inici per GPO | `\\empresa.lab\NETLOGON\` i `SYSVOL\...\Scripts` | Unitats i impressores que es connecten en iniciar sessió |
| Hooks de paquets | `/etc/kernel/postinst.d/` | Què passa després d'instal·lar un nucli |

Adaptar-los vol dir **no** editar l'original del paquet (es perdria a la propera actualització), sinó fer
servir el mecanisme previst: `systemctl edit`, un fitxer nou a `/etc/profile.d/`, un fitxer a `/etc/cron.d/`.

## 5. Guions d'altes i baixes des d'un CSV

Fitxer d'entrada comú per a Linux i per a l'AD (`usuaris.csv`, codificació UTF-8):

```text
accio;usuari;nom;cognom;departament
alta;anna.puig;Anna;Puig;Vendes
alta;joan.serra;Joan;Serra;Direccio
baixa;pere.vila;Pere;Vila;Vendes
```

### 5.1 Bash (usuaris locals de Linux)

```bash
#!/usr/bin/env bash
# comptes.sh — altes i baixes d'usuaris locals des d'un CSV
# ús: comptes.sh usuaris.csv
set -euo pipefail
source /usr/local/lib/asix/comu.sh
requereix_root
LOG=/var/log/comptes.log

install -d -m 700 /root/baixes                                  # carpetes arxivades de les baixes
CSV=${1:?Cal indicar el fitxer CSV}
[[ -r "$CSV" ]] || { log ERROR "No es pot llegir $CSV"; exit 1; }

tail -n +2 "$CSV" | while IFS=';' read -r accio usuari nom cognom dept; do
    grup=$(echo "$dept" | tr '[:upper:]' '[:lower:]')
    case "$accio" in
        alta)
            if id "$usuari" &>/dev/null; then
                log AVIS "$usuari ja existeix: no es crea"          # idempotent: es pot executar dues vegades
                continue
            fi
            getent group "$grup" >/dev/null || groupadd "$grup"
            useradd -m -s /bin/bash -c "$nom $cognom" -G "$grup" "$usuari"
            contrasenya=$(openssl rand -base64 12)
            echo "$usuari:$contrasenya" | chpasswd
            chage -d 0 "$usuari"                                    # ha de canviar-la en el primer accés
            echo "$usuari;$contrasenya" >> /root/contrasenyes-inicials.csv
            log INFO "Alta de $usuari ($dept)"
            ;;
        baixa)
            if id "$usuari" &>/dev/null; then
                usermod -L -e 1 "$usuari"                           # bloqueja abans d'esborrar
                tar -czf "/root/baixes/$usuari-$(date +%F).tar.gz" -C /home "$usuari"
                userdel -r "$usuari"
                log INFO "Baixa de $usuari (carpeta arxivada)"
            else
                log AVIS "$usuari no existeix: res a esborrar"
            fi
            ;;
        *) log ERROR "Acció desconeguda per a $usuari: $accio" ;;
    esac
done
[[ ! -f /root/contrasenyes-inicials.csv ]] || chmod 600 /root/contrasenyes-inicials.csv
```

### 5.2 PowerShell (Active Directory)

```powershell
#Requires -Modules ActiveDirectory
<#
.SYNOPSIS
Altes i baixes d'usuaris de l'AD des d'un CSV.
.EXAMPLE
.\Comptes-AD.ps1 -Csv .\usuaris.csv -WhatIf
#>
[CmdletBinding(SupportsShouldProcess)]
param([Parameter(Mandatory)][ValidateScript({ Test-Path $_ })][string]$Csv)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$baseOU = "OU=Usuaris,OU=Empresa,DC=empresa,DC=lab"
$log    = "C:\Logs\comptes-ad.log"

function Write-Log([string]$Nivell, [string]$Missatge) {
    "{0:yyyy-MM-dd HH:mm:ss} [{1}] {2}" -f (Get-Date), $Nivell, $Missatge | Tee-Object -FilePath $log -Append
}

foreach ($fila in Import-Csv -Path $Csv -Delimiter ';' -Encoding UTF8) {
    try {
        $existeix = Get-ADUser -Filter "SamAccountName -eq '$($fila.usuari)'"
        switch ($fila.accio) {
            'alta' {
                if ($existeix) { Write-Log AVIS "$($fila.usuari) ja existeix"; continue }
                $contrasenya = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 14 | ForEach-Object { [char]$_ }) + '!7a'
                $params = @{
                    Name                  = "$($fila.nom) $($fila.cognom)"
                    GivenName             = $fila.nom
                    Surname               = $fila.cognom
                    SamAccountName        = $fila.usuari
                    UserPrincipalName     = "$($fila.usuari)@empresa.lab"
                    Department            = $fila.departament
                    Path                  = "OU=$($fila.departament),$baseOU"
                    AccountPassword       = (ConvertTo-SecureString $contrasenya -AsPlainText -Force)
                    ChangePasswordAtLogon = $true
                    Enabled               = $true
                }
                if ($PSCmdlet.ShouldProcess($fila.usuari, "Crear usuari")) {
                    New-ADUser @params
                    Add-ADGroupMember -Identity "GG_$($fila.departament)" -Members $fila.usuari
                    "$($fila.usuari);$contrasenya" | Out-File C:\Logs\contrasenyes-inicials.csv -Append
                    Write-Log INFO "Alta de $($fila.usuari)"
                }
            }
            'baixa' {
                if (-not $existeix) { Write-Log AVIS "$($fila.usuari) no existeix"; continue }
                if ($PSCmdlet.ShouldProcess($fila.usuari, "Desactivar i moure a Baixes")) {
                    Disable-ADAccount -Identity $existeix
                    Move-ADObject -Identity $existeix -TargetPath "OU=Baixes,OU=Empresa,DC=empresa,DC=lab"
                    Write-Log INFO "Baixa de $($fila.usuari) (desactivat, no esborrat)"
                }
            }
            default { Write-Log ERROR "Acció desconeguda: $($fila.accio)" }
        }
    }
    catch {
        Write-Log ERROR "$($fila.usuari): $($_.Exception.Message)"
    }
}
```

A l'AD, una baixa és millor **desactivar i moure** a una OU de baixes que esborrar: el SID es conserva per a
les auditories i el compte es pot recuperar. El fitxer de contrasenyes inicials s'ha de lliurar per un canal
segur i esborrar.

## 6. Supervisió i reinici de serveis crítics

```bash
#!/usr/bin/env bash
# vigila-serveis.sh — reinicia els serveis crítics aturats i ho registra
set -uo pipefail                       # sense -e: volem continuar amb la resta de serveis
SERVEIS=(sshd smb nfs-server cups)
for s in "${SERVEIS[@]}"; do
    if ! systemctl is-active --quiet "$s"; then
        logger -t vigila -p daemon.warning "$s aturat: es reinicia"
        systemctl restart "$s" && logger -t vigila "$s reiniciat" || logger -t vigila -p daemon.err "$s no arrenca"
    fi
done
```

```powershell
# Vigila-Serveis.ps1
$serveis = 'Spooler', 'DNS', 'NTDS', 'Netlogon'
foreach ($nom in $serveis) {
    $s = Get-Service -Name $nom
    if ($s.Status -ne 'Running') {
        Write-EventLog -LogName Application -Source 'AsixAdmin' -EventId 1001 -EntryType Warning -Message "$nom aturat: es reinicia"
        Start-Service -InputObject $s
    }
}
```

`New-EventLog -LogName Application -Source AsixAdmin` registra la font una vegada (Windows PowerShell 5.1). A
PowerShell 7, `Write-EventLog` no existeix: es fa servir `New-WinEvent` o s'escriu a un fitxer de registre.
Els dos guions es programen amb un temporitzador de systemd o una tasca programada cada 5 minuts
(vegeu l'[A7](a7-automatitzacio.md)). Per a serveis de systemd, sovint n'hi ha prou amb `Restart=on-failure` a la unitat.

## 7. Contenidors Docker CE a Ubuntu Desktop

Docker CE executa **contenidors**: processos aïllats amb el seu propi sistema de fitxers (a partir d'una
**imatge**), xarxa i límits de recursos, que comparteixen el nucli de l'amfitrió.

```bash
# apt install docker-ce docker-ce-cli containerd.io docker-compose-plugin   # des del repositori oficial de Docker
# usermod -aG docker alumne        # el grup docker equival a root a l'amfitrió: només per a qui ho necessiti
$ docker run -d --name web -p 8080:80 --restart unless-stopped nginx:stable
$ docker ps                         # contenidors en marxa (-a: tots)
$ docker logs -f web
$ docker exec -it web sh
$ docker stop web && docker rm web
$ docker images; docker system df; docker image prune
```

```yaml
# compose.yaml — servei lleuger amb dades persistents
services:
  web:
    image: nginx:stable
    ports: ["8080:80"]
    volumes: ["./html:/usr/share/nginx/html:ro"]
    restart: unless-stopped
```

```bash
#!/usr/bin/env bash
# contenidors.sh — informe i neteja de contenidors
set -euo pipefail
echo "== Contenidors que no estan en marxa =="
docker ps -a --filter status=exited --format '{{.Names}}\t{{.Status}}'
echo "== Ús de disc =="
docker system df
if [[ "${1:-}" == "--neteja" ]]; then
    docker container prune -f && docker image prune -f
fi
```

!!! warning "Docker i seguretat"
    Un usuari del grup `docker` pot muntar el sistema de fitxers de l'amfitrió dins d'un contenidor i
    convertir-se en root. C038 practica l'escapament de contenidors i C037 hi aplica AppArmor i el mode
    *rootless* (vegeu els annexos).

## 8. Implantar i documentar guions

- Linux: guions d'administració a `/usr/local/bin` (o `/usr/local/sbin` si són només per a root), biblioteques a
  `/usr/local/lib/<projecte>`, propietat de root i permisos 755.
- Windows: `C:\Scripts` amb permisos de lectura per a qui els executa i escriptura només per als administradors,
  o un mòdul a `C:\Program Files\PowerShell\Modules`.
- Tots els guions en un **repositori Git** amb un README per guió:

```markdown
# comptes.sh
Altes i baixes d'usuaris locals des d'un CSV.
## Ús
sudo comptes.sh usuaris.csv
## Paràmetres
1. Fitxer CSV separat per `;` (accio;usuari;nom;cognom;departament)
## Codis de sortida
0 correcte · 1 fitxer no llegible o no s'executa com a root
## Registre
/var/log/comptes.log
```

!!! tip "Per portar els guions amb Git: Git segur"
    Material opcional. Si no has fet servir mai Git, comença per la [L0](https://diegogonzalez48.github.io/Git-Segur/l00-que-es/) i la [L1](https://diegogonzalez48.github.io/Git-Segur/l01-commits/) de Git segur. Abans de pujar cap guió, mira la
    [L5](https://diegogonzalez48.github.io/Git-Segur/l05-secrets/): una contrasenya que ha entrat al repositori continua a la història encara que l'esborris. El [lab 3](https://diegogonzalez48.github.io/Git-Segur/labs/lab3-forgejo/) munta un servidor de Git propi, en fa la còpia i el recupera.

!!! tip "I si el guió creix? Python segur"
    Material opcional: aquesta activitat es fa amb Bash i PowerShell. Quan calgui analitzar registres o parlar amb una API, [Python segur](https://diegogonzalez48.github.io/Python-Segur/) ensenya a fer-ho. El [lab 2](https://diegogonzalez48.github.io/Python-Segur/labs/lab2/) és un guió heretat amb vuit forats per tancar.

## 9. Comprovació

```bash
$ shellcheck comptes.sh vigila-serveis.sh contenidors.sh      # sense avisos
$ bash -n comptes.sh && sudo bash -x comptes.sh usuaris.csv 2>&1 | head
$ sudo ./comptes.sh usuaris.csv; sudo ./comptes.sh usuaris.csv  # la segona execució no duplica res
$ tail /var/log/comptes.log
```

```powershell
PS> Invoke-ScriptAnalyzer .\Comptes-AD.ps1
PS> .\Comptes-AD.ps1 -Csv .\usuaris.csv -WhatIf -Verbose
PS> Get-ADUser -Filter "Department -eq 'Vendes'" | Select-Object SamAccountName, Enabled
```

**D8:** repositori amb els guions, el README de cadascun i les proves (entrada, sortida esperada i obtinguda).

## Autoavaluació

??? question "Què fa `set -euo pipefail` i per què es recomana?"
    `-e` atura el guió quan una ordre falla, `-u` dona error si es fa servir una variable no definida i
    `pipefail` fa que una canonada falli si en falla qualsevol part. Evita que el guió continuï en un estat inesperat.

??? question "Per què a Bash cal posar les variables entre cometes dobles?"
    Perquè sense cometes, una variable amb espais o comodins es parteix en diverses paraules o s'expandeix a noms
    de fitxers: `rm $FITXER` amb `FITXER="informe final.pdf"` intentaria esborrar dos fitxers.

??? question "Què passa per la canonada a PowerShell que no passa a Bash?"
    Objectes .NET amb propietats tipades. A Bash només hi passa text, i el guió ha de tallar-lo per posició o patró.

??? question "Quina diferència hi ha entre `source biblioteca.sh` i executar `./biblioteca.sh`?"
    `source` llegeix el fitxer dins de l'intèrpret actual, i les funcions i variables queden disponibles al
    guió; executar-lo crea un procés fill i el que defineix desapareix en acabar.

??? question "Per què el guió d'altes ha de ser idempotent?"
    Perquè si s'executa dues vegades (per error o per una tasca programada) no ha de crear duplicats ni fallar:
    comprova si el compte existeix abans de crear-lo o d'esborrar-lo.

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 7a Utilitza i combina les estructures del llenguatge per crear guions. | 2, 3 |
| 7b* Utilitza eines per depurar errors sintàctics i d'execució (`bash -x`, ShellCheck, `Set-StrictMode`, PSScriptAnalyzer). | 2.7, 3.5 |
| 7c Interpreta guions de configuració del sistema operatiu. | 4 |
| 7d Realitza canvis i adaptacions de guions del sistema. | 4 |
| 7e* Crea i prova guions d'administració de serveis. | 6 |
| 7f* Crea i prova guions d'automatització de tasques (comptes, contenidors). | 5, 7 |
| 7g Implanta guions en sistemes lliures i propietaris. | 8 |
| 7h* Consulta i utilitza llibreries de funcions (`source`, mòduls `.psm1`). | 2.6, 3.6 |
| 7i Documenta els guions creats. | 8, 9 |
| 7j* Interpreta documentació professional en llengua anglesa (`Get-Help`, manuals de Bash i Docker). | 3.1, 7 |
| 3e* Automatitza l'administració de comptes (altes i baixes des d'un CSV). | 5 |
