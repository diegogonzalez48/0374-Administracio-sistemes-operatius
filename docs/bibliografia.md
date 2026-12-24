# Bibliografia i certificacions

## Materials de teoria

- IOC – Administració de sistemes operatius (0374), materials del CFGS ASIX.
- Linux Professional Institute – [LPIC-1 (101-500 i 102-500)](https://www.lpi.org/our-certifications/lpic-1-overview/) i [Learning Materials](https://learning.lpi.org/).
- Red Hat – RH124 *Red Hat System Administration I* i RH134 *Red Hat System Administration II* (preparació de l'EX200 RHCSA).
- Microsoft Learn – camins d'aprenentatge de la certificació de [Windows Server](https://learn.microsoft.com/credentials/certifications/windows-server-hybrid-administrator/) (examen AZ-802, que el setembre de 2026 va substituir l'AZ-800 i l'AZ-801); AZ-900, AZ-104 i AZ-700 com a ampliació al núvol.

## Documentació tècnica (anglès)

| Tema | Referència |
| --- | --- |
| Virtualització | [Proxmox VE Administration Guide](https://pve.proxmox.com/pve-docs/) i [API](https://pve.proxmox.com/pve-docs/api-viewer/) |
| Servidor i IPMI | Supermicro – manual de la H8DGT-HF i *IPMICFG User's Guide*; [ipmitool](https://github.com/ipmitool/ipmitool) |
| Sistemes | [AlmaLinux Wiki](https://wiki.almalinux.org/) (variant x86_64_v2), [Ubuntu Server documentation](https://documentation.ubuntu.com/server/), [Windows Server](https://learn.microsoft.com/windows-server/) |
| Arrencada i processos | [systemd](https://systemd.io/) i pàgines de manual (`man systemd.unit`, `systemd.timer`, `proc(5)`, `signal(7)`) |
| Directori | [Active Directory Domain Services](https://learn.microsoft.com/windows-server/identity/ad-ds/active-directory-domain-services), RFC 4511 (LDAP), RFC 4515 (filtres), RFC 4120 (Kerberos 5) |
| Accés remot | [OpenSSH](https://www.openssh.com/manual.html), [PowerShell Remoting](https://learn.microsoft.com/powershell/scripting/security/remoting/running-remote-commands), [Cockpit](https://cockpit-project.org/documentation.html) |
| Integració | [SSSD](https://sssd.io/), [Samba Wiki](https://wiki.samba.org/), [Linux NFS](https://linux-nfs.org/), Red Hat *Integrating RHEL systems directly with Windows Active Directory* |
| Impressió | [CUPS](https://www.cups.org/documentation.html), [IPP Everywhere (PWG)](https://www.pwg.org/ipp/everywhere.html), RFC 8011 (IPP), [Print Management](https://learn.microsoft.com/windows-server/administration/windows-commands/print-command-reference) |
| Guions | [GNU Bash Reference Manual](https://www.gnu.org/software/bash/manual/), [ShellCheck](https://www.shellcheck.net/), [PowerShell](https://learn.microsoft.com/powershell/), [PSScriptAnalyzer](https://learn.microsoft.com/powershell/utility-modules/psscriptanalyzer/overview), [Docker Docs](https://docs.docker.com/) |

## Normativa

- Reial decret 1629/2009 (títol de Tècnic Superior en ASIX) i Decret 197/2013, modificat per l'Ordre EDU/186/2021.
- Currículum de Catalunya, perfil professional en ciberseguretat (promocions 2024-2026 i posteriors).

## Certificacions (orientació professional)

| Àmbit | Certificació | Relació amb el mòdul |
| --- | --- | --- |
| Linux | **LPIC-1** (101-500 i 102-500) | A1, A2, A7, A8 (arrencada, processos, cron, Bash) |
| Linux | **RHCSA** (EX200) | A1, A2, A4, A5, A7 (systemd, SSH, NFS, temporitzadors, SELinux) |
| Windows Server | **AZ-802** (Windows Server Administrator Associate); substitueix l'AZ-800 i l'AZ-801, retirats el 30/9/2026 | A3, A4, A6, A8 (AD DS, GPO, WinRM, impressió, PowerShell) |
| Núvol | **AZ-900**, **AZ-104**, **AZ-700** | Ampliació: Microsoft Entra ID, administració i xarxes a Azure |
