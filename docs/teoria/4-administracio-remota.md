# 4. Instal·lació, configuració i ús de serveis d'accés i administració remota

!!! abstract "Resultat d'aprenentatge"
    **RA4.** Administra de forma remota el sistema operatiu en xarxa valorant-ne la seva importància i aplicant-hi criteris de seguretat.

    A la pràctica: [Guia del laboratori · A4](../a4-administracio-remota.md).

## 4.1 Terminals en mode text

Un servidor rarament té pantalla. Administrar en **mode text** gasta poc, funciona amb connexions lentes, es pot **automatitzar** i deixa un registre clar.

| Terme | Significat |
| --- | --- |
| **Terminal** | El dispositiu, avui un programa, que mostra text |
| **Intèrpret** (*shell*) | El programa que entén les ordres: Bash, PowerShell |
| **TTY** | Terminal del sistema |
| **PTY** | Terminal simulat, com el d'una finestra o SSH |

### SSH

**SSH** (*Secure Shell*) substitueix Telnet i `rsh`, que enviaven tot en clar.

```text
1. TCP al port 22
2. Acord d'algorismes i de clau de sessió
3. El servidor demostra qui és (clau de l'equip)
4. L'usuari s'autentica
5. Canals: intèrpret, fitxers, túnels
```

#### La clau de l'equip

La primera vegada, el client pregunta si l'empremta és correcta. Acceptar-la sense mirar és confiar a cegues. Si més endavant **canvia**, o bé s'ha reinstal·lat el servidor, o bé hi ha algú al mig: s'ha d'esbrinar abans de continuar.

#### Autenticació d'usuari

| Mètode | Seguretat |
| --- | --- |
| **Contrasenya** | Baixa: es pot provar per força bruta |
| **Clau pública** (Ed25519) | Alta |
| **Clau amb maquinari** (FIDO2) | Molt alta: no es pot copiar |
| **Certificats SSH** | Alta i amb caducitat; per a molts equips |
| **Kerberos** (GSSAPI) | Integrada al domini |

```bash
ssh-keygen -t ed25519 -C "berta@portatil"
ssh-copy-id berta@srv01.empresa.lab
```

La clau **privada** no surt mai de l'equip i es protegeix amb una frase. Al servidor només hi va la **pública**, a `~/.ssh/authorized_keys`.

### Multiplexor de terminal

`tmux` manté la sessió viva al servidor encara que es talli la connexió. És imprescindible per a operacions llargues, com una actualització.

## 4.2 Escriptori remot

Transmet la pantalla, el teclat i el ratolí. Útil per a eines gràfiques i per ajudar usuaris.

| Protocol | Com funciona | Port | Ús |
| --- | --- | --- | --- |
| **RDP** | Envia ordres de dibuix i imatge | 3389 | Windows, i Linux amb GNOME o xrdp |
| **VNC** (RFB) | Envia la imatge | 5900 | Qualsevol sistema; el protocol base és poc segur |
| **SPICE** | Pensat per a màquines virtuals | — | Consoles de KVM |
| **X11 per SSH** | Una sola finestra | 22 | Aplicacions de Linux |

| Mode | Què passa |
| --- | --- |
| **Sessió pròpia** | L'usuari remot té el seu escriptori |
| **Compartir** | Tots dos veuen el mateix: suport tècnic |

### Assegurar RDP

- **Mai directament a Internet**: és una de les entrades habituals del *ransomware*.
- Darrere d'una VPN o d'una **passarel·la** RD amb HTTPS.
- **NLA**: autenticar abans de crear la sessió.
- Grup limitat i MFA.
- Desactivar la redirecció de discos i del porta-retalls si no cal.

## 4.3 Protocols d'accés remot i ports implicats

| Protocol | Port | Xifrat | Orientat a sessió |
| --- | --- | --- | --- |
| Telnet | 23/TCP | **No** | Sí |
| **SSH**, SFTP | 22/TCP | Sí | Sí |
| **RDP** | 3389/TCP i UDP | Sí | Sí |
| VNC | 5900/TCP | Depèn | Sí |
| **WinRM** | 5985 (HTTP), 5986 (HTTPS) | Sí, dins del domini el missatge va xifrat | No |
| Cockpit | 9090/TCP | Sí | Sí |
| SNMP | 161/UDP | Només v3 | No |
| IPMI | 623/UDP | Feble | No |
| Redfish | 443/TCP | Sí | No |

### Orientats i no orientats a sessió

| | Orientat a sessió | No orientat a sessió |
| --- | --- | --- |
| Connexió | Es manté oberta amb estat | Cada petició és independent |
| Si es talla | Es perd la feina en curs | Es repeteix la petició |
| Escala | Un administrador, un equip | **Molts equips alhora** |
| Exemples | SSH interactiu, RDP | Ordres amb WinRM, API REST |

### Canviar el port

Moure SSH a un altre port redueix el soroll als registres, però **no és una mesura de seguretat**: un escaneig el troba igualment.

## 4.4 Serveis d'accés remot del propi sistema operatiu

=== "Linux"

    ```bash
    sudo apt install openssh-server         # Ubuntu; a AlmaLinux ja hi és
    sudo systemctl enable --now ssh         # el servei es diu sshd a AlmaLinux
    ```

    ```text title="/etc/ssh/sshd_config.d/10-segur.conf"
    PermitRootLogin no
    PasswordAuthentication no
    AllowGroups administradors
    MaxAuthTries 3
    ```

=== "Windows"

    ```powershell
    Enable-PSRemoting                        # WinRM; ja actiu a Windows Server
    Set-Service sshd -StartupType Automatic; Start-Service sshd
    ```

!!! tip "No et quedis fora"
    `sshd -t` comprova la configuració. Recarrega el servei i **prova una segona connexió** abans de tancar la primera.

### Comunicació remota de PowerShell

```powershell
Invoke-Command -ComputerName srv01, srv02 -ScriptBlock { Get-Service spooler }   # molts equips
Enter-PSSession -ComputerName srv01                                              # interactiu
```

L'objecte que torna és una **còpia**: té les dades, però ja no es pot aturar aquell servei amb els seus mètodes.

**El doble salt**: des d'una sessió remota no es pot accedir a un tercer equip amb les teves credencials, perquè no s'han transmès. És una protecció. Se soluciona amb delegació limitada de Kerberos, no enviant contrasenyes.

### Comptes per a l'accés remot

- **Personals**: mai un `admin` compartit.
- **Dos comptes** per persona: el normal i el d'administració.
- Grup concret amb permís d'entrada.
- `sudo` amb les ordres necessàries.
- **JEA** a Windows: un punt d'entrada que només ofereix certes ordres.
- Revisió i baixa.

## 4.5 Eines gràfiques externes per a l'administració remota

| Eina | Administra | Característica |
| --- | --- | --- |
| **Windows Admin Center** | Windows | Web, una passarel·la |
| **RSAT** | Rols de Windows Server | Consoles al PC de l'administrador |
| **Cockpit** | Linux | Web, fa servir systemd directament |
| **Proxmox VE** | Màquines virtuals | Consola per navegador |
| **Remmina, mRemoteNG** | Diversos protocols | Totes les connexions en una finestra |
| **WinSCP, FileZilla** | Fitxers per SFTP | — |
| **RustDesk, TeamViewer, AnyDesk** | Suport a usuaris | Travessen el NAT amb un servidor intermedi |
| **Apache Guacamole** | SSH, RDP i VNC | Des del navegador, sense client |

### Eines amb servidor intermedi

Són còmodes, però **surten de la xarxa sense obrir cap port** i passen per un tercer. També les fan servir els estafadors que truquen fent-se passar per suport tècnic. A l'empresa s'autoritza **una** eina i es bloquegen les altres.

### Triar

| Situació | Eina |
| --- | --- |
| Un servidor Linux | SSH |
| La mateixa ordre a 50 servidors | `Invoke-Command` o Ansible |
| Ajudar un usuari que veu la pantalla | Assistència remota |
| Servidor que no arrenca | **BMC** (IPMI, Redfish) |
| Accés des de fora | VPN, i després el protocol |

## Complements

### Xifratge

| Capa | Protegeix |
| --- | --- |
| SSH, TLS | La sessió |
| VPN | Tot el trànsit i amaga els serveis |
| Kerberos | L'autenticació |

SSH amb algorismes antics pot ser feble. `ssh -Q kex` i la configuració del servidor mostren què s'ofereix.

### Equip de salt

Un únic servidor reforçat des d'on s'administra la resta. Els altres només accepten connexions seves.

```text title="~/.ssh/config"
Host salt
    HostName salt.empresa.lab
    User berta

Host srv*
    ProxyJump salt
```

Amb `ProxyJump`, la clau privada **no** passa per l'equip de salt. Reenviar l'agent (`ForwardAgent`) és menys segur: un administrador d'aquell equip el podria fer servir.

### Entre sistemes heterogenis

| Des de | Cap a | Amb |
| --- | --- | --- |
| Windows | Linux | Client OpenSSH, inclòs |
| Linux | Windows | SSH, PowerShell 7 o `xfreerdp` |
| Qualsevol | Qualsevol | PowerShell 7 **per SSH** |

Problemes típics: codificació de caràcters, finals de línia (CRLF i LF) i cometes que cada intèrpret interpreta diferent.

### Registrar i documentar

Qui, quan, des d'on i què. Els registres d'accés (`journalctl -u ssh`, esdeveniments 4624 i 4625 de Windows) s'envien a un altre servidor. Es documenten els serveis remots actius, qui hi pot entrar i com es recupera l'accés si falla.

## Preguntes de repàs

??? question "El client SSH avisa que la clau de l'equip ha canviat. Què fas?"
    No continuar fins a saber per què: pot ser una reinstal·lació o un atac d'intermediari. Es compara l'empremta per un altre canal.

??? question "Quina clau es copia al servidor, la pública o la privada?"
    La pública. La privada no surt de l'equip de l'usuari.

??? question "Canviar el port 22 pel 2222 fa segur SSH?"
    No. Redueix intents automàtics, però la seguretat la donen les claus i limitar qui hi arriba.

??? question "Per què `Invoke-Command` és millor que entrar equip per equip?"
    Executa el mateix a molts equips alhora, sense errors de repetició i amb el resultat recollit.

??? question "Des d'una sessió remota a `srv01` no pots obrir una carpeta de `srv02`. Per què?"
    Pel doble salt: les teves credencials no s'han enviat a `srv01`, i no les pot fer servir en nom teu.

??? question "Has de fer una actualització de dues hores per SSH amb una Wi-Fi inestable. Què fas servir?"
    `tmux` o `screen`, perquè la sessió continuï al servidor si es talla.
