# 0374 · Administració de sistemes operatius (ASIX2)

**🌐 Web dels apunts: <https://diegogonzalez48.github.io/0374-Administracio-sistemes-operatius/>**

Apunts de teoria del mòdul **0374 (MP06) Administració de sistemes operatius** del CFGS ASIX, perfil
professional en ciberseguretat, organitzats per resultats d'aprenentatge (RA1–RA7) i activitats (A1–A8), i
aplicats al laboratori real: SuperMicro H8DGT-HF amb IPMI, Proxmox VE 9, Windows Server 2025, AlmaLinux 10.3
(`x86_64_v2`), Ubuntu 26.04, Windows 11 Pro Education, Docker CE i una HP LaserJet Pro M203dn.
Els annexos expliquen com C037 (defensa) i C038 (atac i forense) aprofiten el que es desplega aquí.

| Activitat | Tema | RA |
| --- | --- | --- |
| [Laboratori](docs/laboratori.md) | Arquitectura, nivells x86-64 i convencions | — |
| [A1](docs/a1-infraestructura-arrencada.md) | Infraestructura del laboratori, arrencada i informació del sistema | RA2 |
| [A2](docs/a2-processos.md) | Processos i serveis del sistema | RA2 |
| [A3](docs/a3-directori.md) | Servei de directori: Active Directory i LDAP | RA1 |
| [A4](docs/a4-administracio-remota.md) | Administració remota segura | RA4 |
| [A5](docs/a5-integracio.md) | Integració de sistemes lliures i propietaris | RA6, RA1 |
| [A6](docs/a6-impressio.md) | Servidors d'impressió | RA5 |
| [A7](docs/a7-automatitzacio.md) | Automatització de tasques | RA3 |
| [A8](docs/a8-guions.md) | Guions de Bash i PowerShell | RA7, RA3 |
| [Annex I](docs/annex-c037.md) · [II](docs/annex-c038.md) · [III](docs/annex-matriu.md) | Ampliació cap a C037 i C038, i matriu de coordinació | — |

## Web

El web es genera amb [Zensical](https://zensical.org/) (successor de Material for MkDocs, que llegeix el mateix
`mkdocs.yml`) i es publica a GitHub Pages automàticament amb cada `push` a `main`.

Per activar-ho la primera vegada: **Settings → Pages → Build and deployment → Source: GitHub Actions**.

## Treballar en local

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install --require-hashes -r requirements.txt
zensical serve          # http://127.0.0.1:8000
```

Les pàgines són fitxers Markdown a `docs/`; el menú es defineix a `mkdocs.yml`.

## Manteniment

El web és estàtic: el risc és a la cadena de construcció (Python, Zensical i les actions), no al servidor.
Aquest repositori comparteix la plantilla de manteniment amb MP07, MP08, MP14, C037 i C038.

| Component | Versió fixada | Fi de suport |
| --- | --- | --- |
| Zensical (generador) | 0.1.8 (beta, MIT) | sense data; manté `mkdocs.yml` |
| Python (CI) | 3.14 | 31/10/2030 |
| Runner de GitHub Actions | `ubuntu-26.04` | 29/05/2031 |
| Actions (checkout, setup-python, pages) | fixades per SHA | Node 24: 30/04/2028 |

**Automàtic**

- Dependabot obre cada dilluns una PR agrupada si hi ha versions noves (amb 7 dies d'espera).
- El workflow *Auditoria de seguretat* passa `pip-audit` (PyPI i OSV) a cada *push*, PR i l'1 de cada mes, i revisa els enllaços externs.
- Cal tenir actives les alertes de Dependabot i el *secret scanning* amb *push protection* a *Settings → Advanced Security*.

**Revisions manuals**: cada setembre, fusionar les PR pendents i revisar aquesta taula; abans de l'octubre de
2030, passar a Python 3.15; abans del maig de 2031, canviar el runner a la següent LTS d'Ubuntu.

### Actualitzar les dependències a mà

```bash
pip install pip-tools
pip-compile --generate-hashes --strip-extras --allow-unsafe -o requirements.txt requirements.in
pip-compile --generate-hashes --strip-extras --allow-unsafe -o .github/audit/requirements.txt .github/audit/requirements.in
```

Els dibuixos són a `docs/assets/images/` i es generen amb `python3 eines/dibuixos/genera.py` (només biblioteca estàndard). No es retoquen a mà.

Contingut: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.ca). Els textos oficials del currículum són de la Generalitat de Catalunya.
