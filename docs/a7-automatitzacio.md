# A7 · Automatització de tasques

> **RA3.** Gestiona l'automatització de tasques del sistema, aplicant-hi criteris d'eficiència i utilitzant comandes i eines gràfiques.

!!! abstract "A7 · Automatització de tasques (12 h, setmanes 24–27)"
    - **Pt7.1** Tasques puntuals amb `at` i repetitives amb cron; restriccions d'ús.
    - **Pt7.2** Temporitzadors de systemd i Cockpit.
    - **Pt7.3** Programador de tasques de Windows amb un compte gMSA.
    - **Pt7.4** Casos d'administració: còpies amb `rsync` i `tar`, `logrotate`, informes.
    - **D7** Inventari de tasques automàtiques.

## 1. Per què automatitzar

| Avantatge | Exemple |
| --- | --- |
| **Fiabilitat** | La còpia de seguretat es fa cada nit encara que ningú se'n recordi |
| **Coherència** | La mateixa tasca es fa igual a tots els servidors |
| **Eficiència** | Les tasques pesades es fan fora de l'horari de treball, quan no molesten |
| **Traçabilitat** | Cada execució deixa registre (journal, Visor d'esdeveniments, fitxer de log) |
| **Temps** | L'administrador es dedica al que no es pot automatitzar |

L'altra cara: una tasca automàtica mal feta repeteix l'error cada dia, i una tasca que s'executa amb massa
privilegis és un **mecanisme de persistència** ideal per a un atacant. Per això cal el mínim privilegi, la
documentació (què, quan, qui, on registra) i la revisió periòdica. C038 busca precisament tasques afegides als
llocs que veurem en aquesta pàgina (vegeu l'[Annex II](annex-c038.md)).

| Eina | Tipus | Sistema |
| --- | --- | --- |
| `at` | Puntual (una vegada) | Linux |
| cron | Repetitiva | Linux |
| Temporitzadors de systemd | Repetitiva o puntual, amb dependències i registre | Linux |
| Programador de tasques | Puntual, repetitiva o per esdeveniment | Windows |
| Cockpit | Interfície web per als temporitzadors de systemd | Linux |

## 2. Tasques puntuals: `at`

```bash
# dnf install at && systemctl enable --now atd           # AlmaLinux (a Ubuntu: apt install at)
$ at 22:30
at> /usr/local/bin/actualitza.sh > /tmp/actualitza.log 2>&1
at> <Ctrl+D>
job 7 at Thu Mar 11 22:30:00 2027
$ echo "systemctl reboot" | sudo at now + 10 minutes
$ at 02:00 tomorrow -f /usr/local/bin/copia.sh
$ atq                       # treballs pendents (root els veu tots)
$ at -c 7                   # contingut i entorn del treball 7
$ atrm 7                    # esborra'l
$ batch                     # s'executa quan la càrrega del sistema és baixa
```

Els treballs es desen a `/var/spool/at/` (Alma) o `/var/spool/cron/atjobs/` (Ubuntu).

## 3. Tasques repetitives: cron

### 3.1 Sintaxi

```text
┌───────────── minut (0–59)
│ ┌─────────── hora (0–23)
│ │ ┌───────── dia del mes (1–31)
│ │ │ ┌─────── mes (1–12 o jan–dec)
│ │ │ │ ┌───── dia de la setmana (0–7, 0 i 7 = diumenge, o sun–sat)
│ │ │ │ │
* * * * *  ordre
```

| Expressió | Significat |
| --- | --- |
| `30 2 * * *` | Cada dia a les 02:30 |
| `*/15 * * * *` | Cada 15 minuts |
| `0 8-18 * * 1-5` | A cada hora en punt de 8 a 18, de dilluns a divendres |
| `0 3 1 * *` | El dia 1 de cada mes a les 03:00 |
| `0 23 * * 0` | Diumenges a les 23:00 |
| `@reboot` | En arrencar el sistema |
| `@daily` / `@weekly` / `@monthly` / `@hourly` | Un cop al dia (00:00), setmana, mes o hora |

Si es donen dia del mes i dia de la setmana alhora, n'hi ha prou que se'n compleixi **un** (és un O, no un I).

### 3.2 Crontabs d'usuari i del sistema

```bash
$ crontab -e               # edita el crontab de l'usuari (es desa a /var/spool/cron/<usuari> o /var/spool/cron/crontabs/<usuari>)
$ crontab -l               # llista'l
# crontab -u backup -l     # el d'un altre usuari
$ crontab -r               # l'esborra (compte: sense confirmació)
```

```text
# crontab de l'usuari backup
SHELL=/bin/bash
PATH=/usr/local/bin:/usr/bin:/bin
MAILTO=""
30 2 * * *   /usr/local/bin/copia.sh >> /var/log/copia/copia.log 2>&1
```

Les tasques del **sistema** van a `/etc/crontab` o, millor, a un fitxer a `/etc/cron.d/`, i porten un camp
més: l'**usuari** amb què s'executen.

```text
# /etc/cron.d/informe-disc
# min hora dm mes ds  usuari   ordre
0     7    *  *   1-5 monitor  /usr/local/bin/informe-disc.sh
```

Els directoris `/etc/cron.hourly`, `cron.daily`, `cron.weekly` i `cron.monthly` executen tots els guions que hi
ha (amb `run-parts`); a AlmaLinux els gestiona **anacron**, que executa les tasques perdudes si l'equip estava apagat.

!!! tip "Errors habituals amb cron"
    - Cron té un entorn mínim: fes servir **rutes absolutes** o defineix `PATH`.
    - El `%` és especial a crontab (salt de línia): escapa'l (`date +\%F`).
    - Redirigeix la sortida a un fitxer de log: si no, cron intenta enviar-la per correu.
    - Comprova l'expressió a [crontab.guru](https://crontab.guru/) i mira `journalctl -u crond` (Alma) o `-u cron` (Ubuntu).

## 4. Temporitzadors de systemd

Un **temporitzador** és una unitat `.timer` que activa una unitat `.service` amb el mateix nom. Avantatges
sobre cron: registre al journal, dependències (per exemple, esperar la xarxa), límits de recursos i
confinament de systemd, execució de les tasques perdudes (`Persistent=true`) i retard aleatori per no
saturar un servidor central.

```ini
# /etc/systemd/system/copia.service
[Unit]
Description=Còpia de seguretat de /srv
Wants=network-online.target
After=network-online.target

[Service]
Type=oneshot
User=backup
ExecStart=/usr/local/bin/copia.sh
Nice=10
IOSchedulingClass=idle
```

```ini
# /etc/systemd/system/copia.timer
[Unit]
Description=Còpia de seguretat diària

[Timer]
OnCalendar=Mon..Fri *-*-* 02:30:00
# Si l'equip estava apagat a l'hora prevista, s'executa en arrencar
Persistent=true
RandomizedDelaySec=10min

[Install]
WantedBy=timers.target
```

```bash
# systemd-analyze verify /etc/systemd/system/copia.timer      # ha d'acabar sense avisos
# systemctl daemon-reload
# systemctl enable --now copia.timer
$ systemctl list-timers                     # propera i última execució de tots els temporitzadors
$ systemd-analyze calendar "Mon..Fri *-*-* 02:30:00"   # comprova l'expressió i en mostra la propera execució
# systemctl start copia.service             # prova manual sense esperar
$ journalctl -u copia.service -n 30
```

| Expressió `OnCalendar=` | Significat |
| --- | --- |
| `daily` | Cada dia a les 00:00 |
| `*-*-* 02:30:00` | Cada dia a les 02:30 |
| `Mon..Fri 08..18:00` | Cada hora de 8 a 18, feiners |
| `*:0/15` | Cada 15 minuts |
| `*-*-01 03:00` | El dia 1 de cada mes |

Altres disparadors: `OnBootSec=5min` (5 minuts després d'arrencar), `OnUnitActiveSec=1h` (una hora després de
l'última activació). Una tasca puntual sense fitxers: `systemd-run --on-calendar="2027-03-11 22:30" /usr/local/bin/actualitza.sh`.

### 4.1 Cockpit

Cockpit (instal·lat a l'[A4](a4-administracio-remota.md#51-cockpit-almalinux-i-ubuntu)) mostra els temporitzadors a
*Serveis → Temporitzadors* i permet **crear-ne** amb un formulari (nom, ordre, repetició), que genera les
unitats `.service` i `.timer` a `/etc/systemd/system/`. És l'eina gràfica de planificació a Linux.

## 5. Programador de tasques de Windows

Cada tasca té **desencadenadors** (hora, inici del sistema, inici de sessió, esdeveniment del registre),
**accions** (executar un programa o guió), **condicions** (només amb corrent, només si està inactiu) i
**configuració** (reintents, temps màxim). S'executa amb un **compte** concret.

| Eina | Exemple |
| --- | --- |
| Gràfica | `taskschd.msc`: *Crea una tasca bàsica* o *Crea una tasca* (opcions completes) |
| Clàssica | `schtasks /create /tn "Informe disc" /tr "powershell -File C:\Scripts\informe.ps1" /sc daily /st 07:00 /ru SYSTEM` |
| PowerShell | `Register-ScheduledTask` (vegeu a sota) |

```powershell
PS> $accio = New-ScheduledTaskAction -Execute "pwsh.exe" -Argument "-NoProfile -File C:\Scripts\informe-ad.ps1"
PS> $quan  = New-ScheduledTaskTrigger -Daily -At 7am
PS> $conf  = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 1)
PS> Register-ScheduledTask -TaskName "Informe AD" -TaskPath "\Empresa\" -Action $accio -Trigger $quan -Settings $conf -User "SYSTEM"
PS> Get-ScheduledTask -TaskPath "\Empresa\" | Get-ScheduledTaskInfo      # última i propera execució, resultat
PS> Start-ScheduledTask -TaskName "Informe AD" -TaskPath "\Empresa\"
PS> Disable-ScheduledTask -TaskName "Informe AD" -TaskPath "\Empresa\"
```

Les tasques es desen a `C:\Windows\System32\Tasks\` (XML) i al registre. Crear una tasca genera l'esdeveniment
**4698** al registre de Seguretat (si l'auditoria està activa): és un dels indicadors que mira la forense.

### 5.1 Comptes de servei gestionats de grup (gMSA)

Executar tasques amb un compte d'usuari normal obliga a desar-ne la contrasenya a la tasca i a canviar-la a mà.
Un **gMSA** (*group Managed Service Account*) és un compte del domini la contrasenya del qual (240 caràcters)
la genera i la canvia l'AD automàticament cada 30 dies; només els equips autoritzats la poden obtenir.

```powershell
PS> Add-KdsRootKey -EffectiveTime ((Get-Date).AddHours(-10))      # una vegada per bosc (només al laboratori es força el temps)
PS> New-ADGroup -Name GG_Servidors_Tasques -GroupScope Global -Path "OU=Grups,OU=Empresa,DC=empresa,DC=lab"
PS> Add-ADGroupMember GG_Servidors_Tasques -Members "dc01$"
PS> New-ADServiceAccount -Name gmsaTasques -DNSHostName gmsaTasques.empresa.lab -PrincipalsAllowedToRetrieveManagedPassword GG_Servidors_Tasques
PS> Install-ADServiceAccount gmsaTasques           # a l'equip que l'ha de fer servir (després de reiniciar-lo o purgar tiquets)
PS> Test-ADServiceAccount gmsaTasques              # True

PS> $princ = New-ScheduledTaskPrincipal -UserId "EMPRESA\gmsaTasques$" -LogonType Password
PS> Register-ScheduledTask -TaskName "Informe AD" -TaskPath "\Empresa\" -Action $accio -Trigger $quan -Principal $princ
```

`-LogonType Password` amb un gMSA no demana cap contrasenya: Windows l'obté de l'AD. El compte només ha de
tenir els permisos que la tasca necessita (per exemple, lectura de l'OU), no ser administrador del domini.

## 6. Restriccions de seguretat

| Mecanisme | Funcionament |
| --- | --- |
| `/etc/cron.allow` | Si existeix, **només** els usuaris llistats poden fer servir `crontab` |
| `/etc/cron.deny` | Si no hi ha `cron.allow`, els usuaris llistats no poden fer-lo servir |
| `/etc/at.allow` / `/etc/at.deny` | El mateix per a `at` |
| Usuaris de servei | Comptes sense intèrpret ni contrasenya (`useradd -r -s /usr/sbin/nologin backup`) per a les tasques |
| Permisos dels guions | Propietat de root i no modificables per l'usuari que els executa (`chown root:root; chmod 755`); si no, qui pugui editar el guió executarà codi amb els privilegis de la tasca |
| Confinament de systemd | `User=`, `NoNewPrivileges=`, `ProtectSystem=`, `ReadWritePaths=` a la unitat `.service` |
| Windows | gMSA o compte amb el mínim privilegi; només administradors poden crear tasques que s'executin com a SYSTEM; carpeta de tasques pròpia (`\Empresa\`) |

```bash
# echo root > /etc/cron.allow && echo backup >> /etc/cron.allow
$ crontab -e        # com a alumne1 → "You (alumne1) are not allowed to use this program (crontab)"
```

## 7. Casos d'ús d'administració

### 7.1 Còpia de seguretat amb `rsync` i `tar`

```bash
#!/usr/bin/env bash
# /usr/local/bin/copia.sh — còpia incremental diària i arxiu setmanal
set -euo pipefail
ORIGEN=/srv/samba
DESTI=/copia/actual
ARXIU=/copia/arxiu
DATA=$(date +%F)

# Còpia incremental: només transfereix els canvis; --delete reflecteix els esborrats
rsync -aAX --delete --exclude='*.tmp' "$ORIGEN/" "$DESTI/"

# Diumenge: arxiu comprimit i conservació de 4 setmanes
if [[ $(date +%u) -eq 7 ]]; then
    tar --acls --xattrs -czf "$ARXIU/samba-$DATA.tar.gz" -C "$DESTI" .
    find "$ARXIU" -name 'samba-*.tar.gz' -mtime +28 -delete
fi
logger -t copia "Còpia de $ORIGEN finalitzada ($DATA)"
```

| Opció | Significat |
| --- | --- |
| `rsync -a` | Mode arxiu: recursiu, conserva permisos, propietaris, dates i enllaços |
| `-A` / `-X` | Conserva ACL i atributs estesos (necessari amb Samba, A5) |
| `--delete` | Esborra al destí el que ja no és a l'origen (amb compte: no és una còpia històrica) |
| `-z` / `-e ssh` | Comprimeix i transporta per SSH quan el destí és remot (`backup@ubu01:/copia/`) |
| `tar -czf` | Crea un arxiu comprimit amb gzip; `-tzf` en llista el contingut; `-xzf` l'extreu |

Una còpia que no s'ha restaurat mai no és una còpia: prova la restauració d'un fitxer
(`tar -xzf samba-2027-03-07.tar.gz -C /tmp/prova ./comercial/oferta.odt`).

### 7.2 Rotació de registres amb `logrotate`

`logrotate` s'executa cada dia (temporitzador `logrotate.timer`) i, segons `/etc/logrotate.conf` i els fitxers
de `/etc/logrotate.d/`, rota, comprimeix i esborra els registres perquè no omplin el disc.

```text
# /etc/logrotate.d/copia
/var/log/copia/*.log {
    weekly
    # conserva 8 rotacions
    rotate 8
    compress
    # la rotació més recent queda sense comprimir
    delaycompress
    missingok
    notifempty
    create 0640 backup adm
    dateext
}
```

```bash
# logrotate -d /etc/logrotate.d/copia     # simulació, sense canviar res
# logrotate -f /etc/logrotate.d/copia     # força la rotació
```

!!! warning "Els comentaris, en una línia pròpia"
    Ni systemd ni `logrotate` admeten un comentari darrere d'un valor. systemd ignora l'opció
    (`Failed to parse boolean value, ignoring`) i `logrotate` se salta tota la secció (`bad rotation count`).

`journald` té la seva pròpia retenció: `SystemMaxUse=500M` a `/etc/systemd/journald.conf` i `journalctl --vacuum-time=4weeks`.

### 7.3 Informe d'espai en disc

```bash
#!/usr/bin/env bash
# /usr/local/bin/informe-disc.sh — avisa si algun sistema de fitxers supera el llindar
LLINDAR=${1:-85}
df -hP -x tmpfs -x devtmpfs | awk -v l="$LLINDAR" 'NR>1 { gsub("%","",$5); if ($5+0 >= l) print "AVÍS:", $6, "al", $5"%" }' \
  | logger -t informe-disc
```

L'automatització de **comptes** (altes i baixes massives des d'un CSV) es fa amb guions a l'[A8](a8-guions.md#5-guions-daltes-i-baixes-des-dun-csv).

## 8. Comprovació

```bash
$ atq; crontab -l; ls /etc/cron.d
$ systemctl list-timers --all | grep -E 'copia|logrotate'
$ journalctl -u copia.service --since today
$ ls -l /copia/arxiu; cat /etc/cron.allow
```

```powershell
PS> Get-ScheduledTask -TaskPath "\Empresa\" | Select-Object TaskName,State,@{n='Usuari';e={$_.Principal.UserId}}
PS> Get-ScheduledTaskInfo -TaskName "Informe AD" -TaskPath "\Empresa\" | Select-Object LastRunTime,LastTaskResult,NextRunTime
```

**D7 (inventari de tasques automàtiques):** per a cada tasca, sistema, eina (cron, temporitzador, Programador),
què fa, quan s'executa, amb quin compte, on registra, com es comprova que ha anat bé i com es desactiva.

## Autoavaluació

??? question "Escriu una línia de crontab que executi `/usr/local/bin/neteja.sh` a les 18:45 de dilluns a divendres."
    `45 18 * * 1-5 /usr/local/bin/neteja.sh`

??? question "Què aporta `Persistent=true` a un temporitzador de systemd?"
    Si l'equip estava apagat a l'hora prevista, la tasca s'executa en tornar a arrencar. Cron, sense anacron, simplement se la salta.

??? question "Hi ha `/etc/cron.allow` amb `root` i `/etc/cron.deny` buit. Pot `alumne1` fer servir `crontab`?"
    No: quan existeix `cron.allow`, només hi poden accedir els usuaris que hi apareixen i `cron.deny` s'ignora.

??? question "Per què és millor un gMSA que un usuari normal per executar una tasca programada?"
    Perquè no cal escriure ni desar cap contrasenya: l'AD la genera i la canvia automàticament, només la poden
    obtenir els equips autoritzats i el compte no pot iniciar sessió de manera interactiva.

??? question "Per què un guió programat com a root ha de ser propietat de root i no modificable per altres?"
    Perquè qui el pugui modificar hi pot afegir ordres que s'executaran amb els privilegis de root a la propera
    execució: és una escalada de privilegis i un mecanisme de persistència (*cron hijacking*).

## Criteris d'avaluació treballats

| Criteri | Apartat |
| --- | --- |
| 3a Descriu els avantatges de l'automatització de les tasques repetitives en el sistema. | 1 |
| 3b* Utilitza comandes del sistema per a la planificació de tasques (`at`, `crontab`, temporitzadors, `schtasks`, `Register-ScheduledTask`). | 2, 3, 4, 5 |
| 3c* Estableix restriccions de seguretat (`cron.allow`, `at.allow`, usuaris de servei, gMSA). | 5.1, 6 |
| 3d* Realitza planificacions de tasques repetitives o puntuals relacionades amb l'administració del sistema. | 7 |
| 3f* Instal·la i configura eines gràfiques per a la planificació de tasques (Cockpit). | 4.1 |
| 3g* Utilitza eines gràfiques per a la planificació de tasques (Cockpit i Programador de tasques). | 4.1, 5 |
| 3h Documenta els processos programats com a tasques automàtiques. | 8 |
| Continguts 3.1–3.3 (FHS, informació del sistema, `/proc`) en context: vegeu l'[A1](a1-infraestructura-arrencada.md#5-estructura-de-directoris-i-informacio-del-sistema). | — |
