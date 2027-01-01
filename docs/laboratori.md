# Laboratori del mòdul

Tota la teoria i els exemples d'aquests apunts s'apliquen sobre aquest entorn. És el mateix laboratori que
fan servir 0370, 0375, C037 i C038, de manera que el que despleguis aquí és el que després s'assegura i s'audita.

## 1. Mapa del laboratori

[![Proxmox amb dc01, alma01 i ubu01 a la VLAN 10, l'aula a la 201 i la gestió en una xarxa a part](assets/images/laboratori-0374.svg){ width="800" loading=lazy }](assets/images/laboratori-0374.svg)

??? note "El mateix esquema, amb tots els detalls"
    ```text
                             Xarxa de gestió aïllada 10.0.99.0/24 (sense encaminament cap a l'aula)
                                  │
                         ┌────────┴────────┐
                         │  BMC / IPMI      │  10.0.99.10  (port de gestió dedicat, 623/UDP, web 443)
       ┌─────────────────┴─────────────────┴───────────────────────────────────────┐
       │ SuperMicro H8DGT-HF · 2× AMD Opteron 6200/6300 (sòcol G34) · x86-64-v2     │
       │ Proxmox VE 9 (Debian 13 + KVM/QEMU) · pve01 · https://192.168.150.10:8006  │
       │                                                                             │
       │  vmbr0 (VLAN-aware, enllaçat a la NIC de l'aula)                            │
       │    ├─ VLAN 10 servidors 10.10.10.0/24                                       │
       │    │    ├─ dc01   Windows Server 2025 (AD DS, DNS, impressió)   .10        │
       │    │    ├─ alma01 AlmaLinux 10.3 x86_64_v2 (Samba, NFS, CUPS)  .21        │
       │    │    └─ ubu01  Ubuntu 26.04 Server (Cockpit, NFS, scripts)  .22        │
       │    └─ VLAN 201 aula 192.168.150.0/24 (passarel·la .254)                     │
       │  vmbr1 (sense port físic): xarxes internes de proves i VLAN 700/701 de C038 │
       └─────────────────────────────────────────────────────────────────────────────┘
                                  │
                       Xarxa d'aula 192.168.150.0/24
         ┌────────────────────────┼─────────────────────────────┐
         │                        │                             │
     Portàtils de l'alumnat    HP LaserJet Pro M203dn       Commutador sw2profe
     VirtualBox:               IP fixa 192.168.150.40       (0370: VLAN 201, 700, 701)
     · Windows 11 Pro Education
     · Ubuntu 26.04 Desktop + Docker CE
    ```

!!! warning "Adreces d'exemple"
    Les adreces són les de la convenció dels apunts. El teu enunciat pot assignar-te un altre rang o un altre
    número de VLAN: fes servir sempre el del teu enunciat.

## 2. Servidor físic i gestió fora de banda

| Element | Valor | Per què importa |
| --- | --- | --- |
| Placa | SuperMicro H8DGT-HF, multisòcol | Servidor de CPD de dos processadors; és la màquina física de Proxmox |
| Processadors | AMD Opteron sèrie 6000, sòcol G34 | Determinen el nivell d'instruccions (vegeu l'apartat 3) |
| BMC/IPMI | Controlador dedicat amb port de xarxa propi | Engegar, apagar, consola remota i sensors encara que el sistema no arrenqui |
| Primera configuració de l'IPMI | Llapis USB de FreeDOS creat amb Rufus + `IPMICFG.EXE` de SuperMicro | Fixa la IP de l'IPMI sense dependre de cap sistema instal·lat |

La gestió fora de banda (*out-of-band*, OOB) és una segona via d'accés al servidor, independent del sistema
operatiu: si Proxmox es penja o no arrenca, l'IPMI encara respon. Precisament per això és un actiu crític: qui
controla l'IPMI controla el servidor. Per això va en una **xarxa de gestió aïllada** i C037 hi afegeix una VLAN
pròpia i accés per VPN. El detall de la configuració és a l'[A1](a1-infraestructura-arrencada.md#2-gestio-fora-de-banda-ipmi).

## 3. Nivells de microarquitectura x86-64: per què AlmaLinux necessita la ISO `x86_64_v2`

Les distribucions modernes compilen per a un **nivell mínim d'instruccions** de la CPU (*microarchitecture
level*). Un sistema compilat per a un nivell més alt que el de la CPU no arrenca (o falla amb *illegal instruction*).

| Nivell | Instruccions que afegeix | Exemples de CPU |
| --- | --- | --- |
| x86-64 (v1) | Base: SSE, SSE2 | Qualsevol x86-64; Opteron 6100 (Magny-Cours) |
| x86-64-v2 | SSE3, SSSE3, SSE4.1, SSE4.2, POPCNT, CMPXCHG16B | **Opteron 6200/6300** (Bulldozer/Piledriver), Intel des de Nehalem |
| x86-64-v3 | AVX, **AVX2**, **BMI1/BMI2**, FMA, MOVBE | AMD des de Zen/Excavator, Intel des de Haswell |
| x86-64-v4 | AVX-512 | Servidors Intel Xeon Scalable, AMD Zen 4 |

**AlmaLinux 10** (com RHEL 10) es compila per defecte per a **x86-64-v3**. Els Opteron 6200/6300 tenen AVX però
**no AVX2 ni BMI2**, per tant la imatge estàndard no hi arrenca. AlmaLinux publica una variant compilada per a
**`x86_64_v2`**, que és la que fem servir: rendiment natiu sobre el nostre maquinari.

L'alternativa seria que QEMU **emulés per programari** una CPU v3 (model de CPU `qemu64` amb les instruccions
afegides i acceleració TCG en lloc de KVM). Funciona, però és molt més lent: només té sentit per provar alguna cosa
puntual, no per a un servidor.

Comprova el nivell de la CPU des de qualsevol Linux del servidor (Proxmox inclòs):

```bash
$ /lib64/ld-linux-x86-64.so.2 --help | grep -E 'x86-64-v[234]'
  x86-64-v3
  x86-64-v2 (supported, searched)      # ← la CPU arriba fins a v2
$ grep -o -w -E 'sse4_2|popcnt|avx|avx2|bmi2' /proc/cpuinfo | sort | uniq -c
```

!!! danger "Atenció si el servidor té Opteron 6100"
    La placa H8DGT-HF també admet la sèrie 6100 (Magny-Cours), que **no té SSE4.1/SSE4.2 ni POPCNT** i, per tant,
    només és x86-64-v1. Amb aquests processadors no arrencarien ni Windows Server 2025 (exigeix SSE4.2 i POPCNT) ni
    AlmaLinux 10 `x86_64_v2`. Comprova-ho amb l'ordre anterior abans d'instal·lar res.

A Proxmox, el **tipus de CPU** de cada màquina virtual decideix què veu el sistema convidat:

| Tipus de CPU a Proxmox | Què veu la VM | Quan fer-lo servir |
| --- | --- | --- |
| `x86-64-v2-AES` (per defecte a les VM noves) | Nivell v2 + AES-NI | Recomanat: migrable entre nodes i suficient per a AlmaLinux v2, Windows Server 2025 i Ubuntu |
| `host` | Exactament la CPU física | Màxim rendiment; impedeix migrar en calent a nodes amb una altra CPU |
| `x86-64-v3` | Nivell v3 | **No** arrenca sobre Opteron: KVM no pot oferir instruccions que la CPU física no té |

## 4. Màquines virtuals de servidor

| VM | Sistema | vCPU / RAM / disc | Funció al curs |
| --- | --- | --- | --- |
| `dc01` | Windows Server 2025 Standard (amb experiència d'escriptori) | 2 / 4 GB / 60 GB | Controlador de domini, DNS, servidor d'impressió, Windows Admin Center |
| `alma01` | AlmaLinux 10.3 (ISO `x86_64_v2`) | 2 / 2 GB / 32 GB | Membre del domini, Samba, NFS, CUPS, Cockpit |
| `ubu01` | Ubuntu 26.04 LTS Server | 2 / 2 GB / 32 GB | Membre del domini, NFS, Cockpit, guions i temporitzadors |

Controladors recomanats a Proxmox: disc **VirtIO SCSI single**, xarxa **VirtIO**, agent de QEMU activat
(`qemu-guest-agent`). A Windows cal carregar els controladors de la ISO `virtio-win` durant la instal·lació.

## 5. Entorn local de l'alumnat

| Equip | Sistema | Ús |
| --- | --- | --- |
| Portàtil (VirtualBox) | Windows 11 Pro Education | Client del domini, RSAT, PowerShell, RDP, impressió |
| Portàtil (VirtualBox) | Ubuntu 26.04 Desktop + Docker CE | Client SSH/SFTP, Remmina, `ldapsearch`, contenidors de serveis lleugers |

!!! note "Xarxa de VirtualBox"
    Per arribar als servidors de Proxmox, configura l'adaptador de la VM en mode **pont** (*bridged*) sobre la
    targeta del portàtil connectada a la xarxa d'aula. En mode NAT la VM pot sortir, però els servidors no la veuen.

## 6. Perifèrics

| Equip | Adreça | Protocols útils |
| --- | --- | --- |
| HP LaserJet Pro M203dn | IP fixa `192.168.150.40` | IPP/IPPS (631), RAW/JetDirect (9100), LPD (515), servidor web incrustat (80/443), SNMP (161) |

## 7. Normes del laboratori

- Cada VM té un propietari i una descripció a Proxmox (camp *Notes*): qui la fa servir i per a què.
- Abans de cada canvi important, **instantània** (*snapshot*). Esborra les instantànies velles: ocupen disc.
- Cap contrasenya real als apunts ni al repositori de documentació: fes servir `********` a les captures.
- L'IPMI i la consola de Proxmox només s'administren des de la xarxa de gestió o amb el professorat present.
- Les proves d'atac sobre aquests sistemes les fa C038, **només** al laboratori aïllat i amb regles d'abast signades.
