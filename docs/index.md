# 0374 · Administració de sistemes operatius

Apunts de teoria del mòdul **0374 (MP06) Administració de sistemes operatius** del CFGS
**Administració de Sistemes Informàtics en Xarxa (ASIX)**, perfil professional en ciberseguretat, 2n curs. Curs 2026-27.

!!! info "Què és aquest mòdul"
    A 0374 **despleges i administres els sistemes** de l'organització simulada de 2n: el servidor físic i el
    seu hipervisor, el domini d'Active Directory, la integració de Linux i Windows, l'administració remota,
    la impressió, l'automatització i els guions. Sobre aquesta base, C037 assegura els sistemes i C038 n'audita
    les defenses. Els apunts s'organitzen per resultats d'aprenentatge (RA), sense unitats formatives.

| Camp | Valor |
| --- | --- |
| Durada | 99 h al centre (curs anual, 3 h/setmana × 33 setmanes) + 66 h d'estada a l'empresa |
| Entorn | Servidor SuperMicro H8DGT-HF amb IPMI, Proxmox VE 9, Windows Server 2025, AlmaLinux 10.3, Ubuntu 26.04, Windows 11 Pro Education, Docker CE i una HP LaserJet Pro M203dn |
| Referència | RD 1629/2009 (títol ASIX) i currículum de Catalunya, perfil de ciberseguretat (promocions 2024-2026 i posteriors); LPIC-1, RHCSA i AZ-800/AZ-801 com a nivell tècnic |

## Resultats d'aprenentatge

| RA | Enunciat | Activitats | Pes |
| --- | --- | --- | --- |
| RA1 | Administra el servei de directori interpretant-ne especificacions i integrant-lo en una xarxa. | A3, A5 | 21 % |
| RA2 | Administra processos del sistema descrivint-los i aplicant criteris de seguretat i eficiència. | A1, A2 | 18 % |
| RA3 | Gestiona l'automatització de tasques del sistema, aplicant-hi criteris d'eficiència i utilitzant comandes i eines gràfiques. | A7, A8 | 12 % |
| RA4 | Administra de forma remota el sistema operatiu en xarxa valorant-ne la seva importància i aplicant-hi criteris de seguretat. | A4 | 10 % |
| RA5 | Administra servidors d'impressió descrivint-ne les funcions i integrant-los en una xarxa. | A6 | 12 % |
| RA6 | Integra sistemes operatius lliures i propietaris, justificant i garantint-ne la interoperabilitat. | A5 | 9 % |
| RA7 | Utilitza llenguatges de guions en sistemes operatius, descrivint-ne la seva aplicació i administrant serveis del sistema operatiu. | A8 | 18 % |

## Activitats i calendari

El domini ha d'estar en marxa al final del 1r trimestre (C037 el fa servir com a font d'usuaris de RADIUS a
partir de la setmana 13), i l'automatització arriba just abans de la forense de C038 (setmanes 28–31).

| Trimestre | Setmanes | Activitat | RA | Hores |
| --- | --- | --- | --- | --- |
| 1r | 1–3 | [A1 · Infraestructura del laboratori, arrencada i informació del sistema](a1-infraestructura-arrencada.md) | RA2 | 9 |
| 1r | 4–6 | [A2 · Processos i serveis del sistema](a2-processos.md) | RA2 | 9 |
| 1r | 7–12 | [A3 · Servei de directori: Active Directory i LDAP](a3-directori.md) (PP1 i Q1) | RA1 | 18 |
| 2n | 13–15 | [A4 · Administració remota segura](a4-administracio-remota.md) | RA4 | 9 |
| 2n | 16–19 | [A5 · Integració de sistemes lliures i propietaris](a5-integracio.md) | RA6, RA1 | 12 |
| 2n | 20–23 | [A6 · Servidors d'impressió](a6-impressio.md) (PP2 i Q2) | RA5 | 12 |
| 3r | 24–27 | [A7 · Automatització de tasques](a7-automatitzacio.md) | RA3 | 12 |
| 3r | 28–33 | [A8 · Guions de Bash i PowerShell](a8-guions.md) (PP3 i Q3) | RA7, RA3 | 18 |

Els [annexos](annex-c037.md) expliquen com C037 i C038 aprofiten el que es desplega aquí.

## Com s'avalua

Cada RA es qualifica de 0 a 10 i se supera amb un 5. Amb tots els RA superats:

**QMP = 0,9 · (0,21 · RA1 + 0,18 · RA2 + 0,12 · RA3 + 0,10 · RA4 + 0,12 · RA5 + 0,09 · RA6 + 0,18 · RA7) + 0,1 · Estada**

| Instrument | Pes dins del RA | Quan |
| --- | --- | --- |
| **Pt** · Pràctiques de laboratori amb rúbrica | 50 % | A cada activitat |
| **PP** · Prova pràctica individual | 30 % | PP1 (setm. 12), PP2 (setm. 23), PP3 (setm. 33) |
| **Q** · Qüestionari a Moodle | 10 % | Q1, Q2 i Q3, un per trimestre |
| **D** · Documentació tècnica en Markdown en un repositori Git | 10 % | A cada pràctica |

Una configuració sense la comprovació que demostra que funciona (sortida d'una ordre, captura o registre) val,
com a màxim, «regular».

## Com fer servir aquests apunts

- **[Teoria del currículum](teoria/index.md)**: els continguts oficials del mòdul, amb els mateixos títols i la mateixa numeració, explicats de manera general. És la referència per estudiar i preparar les proves.
- **Guia del laboratori** (les pàgines A1, A2…): com es fa amb els equips de l'aula, activitat per activitat.

Cada pàgina de la guia segueix la mateixa estructura:

1. **Pràctiques de l'activitat**: què es fa al laboratori.
2. **Teoria**: conceptes, amb ordres, rutes de configuració i ports reals.
3. **Configuració de referència**: exemples comentats sobre els sistemes del laboratori.
4. **Comprovació**: com demostres que funciona.
5. **Autoavaluació**: preguntes per preparar els qüestionaris.
6. **Criteris d'avaluació**: el text de cada criteri i l'apartat on es treballa. Els criteris marcats amb
   un asterisc (*) estan contextualitzats o afegits a la programació del mòdul.

!!! tip "Convencions"
    - Domini fictici `empresa.lab`; servidors a `10.10.10.0/24` (VLAN 10 sobre `vmbr0`): `dc01` (Windows Server
      2025, `.10`), `alma01` (AlmaLinux 10.3, `.21`) i `ubu01` (Ubuntu 26.04 Server, `.22`). Proxmox `pve01` és a
      `192.168.150.10` i l'IPMI a la xarxa de gestió `10.0.99.0/24`. Substitueix-ho per les adreces del teu enunciat.
    - El prompt `$` és un usuari normal, `#` és root i `PS>` és PowerShell (elevat quan cal).
    - Abans de cada canvi important, fes una instantània a Proxmox: és la teva xarxa de seguretat.
    - L'ús d'IA generativa es permet per entendre ordres i errors, però s'ha de declarar i cal verificar cada ordre abans d'executar-la.

!!! note "Llicència i autoria"
    Material docent de Diego González (curs 2026-27), amb llicència [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.ca). Les marques són dels seus propietaris. Els textos oficials del currículum (resultats d'aprenentatge, criteris i títols dels continguts) són de la Generalitat de Catalunya.
