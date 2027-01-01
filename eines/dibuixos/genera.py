"""Genera els dibuixos del web.

    python3 eines/dibuixos/genera.py    ->  docs/assets/images/*.svg

Els SVG es desen al repositori: el web no carrega cap script ni cap CDN.
Per canviar un dibuix, edita aquest fitxer i torna'l a executar; no retoquis
els SVG a mà. L'estil (estil.py) és el mateix a tots els mòduls.
"""
from estil import *


def laboratori():
    d = Dibuix("laboratori-0374", 470, "El laboratori del mòdul",
        "El servidor Proxmox pve01 té dues xarxes. A la VLAN 10 de servidors hi ha dc01, alma01 i ubu01. A l'aula, VLAN 201, hi ha els portàtils i la impressora. La gestió del servidor va per una xarxa aïllada.")
    d.zona(28, 62, 744, 190, "Proxmox VE 9 · pve01 · 192.168.150.10 · SuperMicro H8DGT-HF", "t"); d.zona(44, 96, 712, 142, "VLAN 10 · servidors · 10.10.10.0/24", "b")
    for x, n, ip, a, b in ((160, "dc01", ".10", "Windows Server 2025", "domini, DNS, impressió"), (400, "alma01", ".21", "AlmaLinux 10.3", "Samba, NFS, CUPS"), (640, "ubu01", ".22", "Ubuntu 26.04", "Cockpit, NFS, guions")): d.servidor(x - 74, 168, BLAU); d.text(x - 42, 156, n + "  " + ip, 15, anc="start", pes=700); d.text(x - 42, 176, a, 13, SUAU, "start"); d.text(x - 42, 194, b, 13, SUAU, "start")
    d.linia([(400, 254), (400, 290)], TINTA, 3, doble=True); d.zona(28, 294, 500, 104, "VLAN 201 · aula · 192.168.150.0/24", "o")
    d.pc(84, 350, TARONJA); d.text(114, 346, "Portàtils amb VirtualBox", 14, anc="start", pes=700); d.text(114, 365, "Windows 11 i Ubuntu 26.04", 13, SUAU, "start"); d.caixa(354, 334, 36, 24, FONS, TARONJA, 4, 2.4); d.caixa(360, 324, 24, 12, FONS, TARONJA, 2, 2); d.text(402, 346, "Impressora HP", 14, anc="start", pes=700); d.text(402, 365, ".40", 13, SUAU, "start")
    d.zona(552, 294, 220, 104, "Gestió · 10.0.99.0/24", "v", "6 4"); d.text(566, 342, "BMC del servidor: .10", 14, anc="start", pes=600); d.text(566, 364, "sense camí cap a l'aula", 13, SUAU, "start"); d.linia([(662, 254), (662, 290)], VERMELL, 2.4, "5 4")
    d.nota(414, "Les adreces són d'exemple: fes servir sempre les del teu enunciat.")
    return d


def agdlp():
    d = Dibuix("agdlp", 404, "De la persona al permís, passant per dos grups",
        "Els comptes entren en un grup global segons la feina. El grup global entra en un grup local de domini segons el permís. El permís es dona només al grup local de domini.")
    for y, n in ((112, "Berta"), (212, "Hugo")): d.persona(76, y, BLAU); d.text(76, y + 38, n, 14, pes=700); d.linia([(104, y), (196, 162 + (y - 162) * .3)], BLAU, 2.6, fletxa=True)
    d.bloc(282, 162, 164, 84, "G_Vendes", "grup global", "«qui són»", c="l"); d.bloc(516, 162, 200, 84, "DL_Ofertes_Escriure", "grup local de domini", "«què poden fer»", c="o", mida=14); d.linia([(366, 162), (412, 162)], LILA, 3, fletxa=True); d.linia([(618, 162), (660, 162)], TARONJA, 3, fletxa=True)
    d.caixa(664, 120, 108, 84, TEAL_C, TEAL, 9, 1.8); d.full(718, 150, TEAL); d.text(718, 194, "Ofertes", 14, TEAL, pes=700)
    for x, t in ((76, "Comptes"), (282, "A → G"), (516, "G → DL"), (718, "Permís")): d.text(x, 82, t, 14, SUAU, pes=700)
    d.nota(272, "Entra una venedora nova: s'afegeix a G_Vendes i ja està. No es toca cap carpeta.", "Un altre departament hi ha d'escriure: el seu grup global entra a DL_Ofertes_Escriure.", "Vols saber qui té accés? Es miren els membres d'un sol grup, no els permisos de mil fitxers.")
    d.text(400, 382, "Una unitat organitzativa no dona permisos: serveix per ordenar i per aplicar directives.", 14, pes=600)
    return d


def estats():
    d = Dibuix("estats-proces", 420, "La vida d'un procés",
        "Un procés nou passa a preparat. El planificador el fa executant. Si se li acaba el torn torna a preparat. Si espera un recurs queda bloquejat i, quan arriba, torna a preparat. En acabar, surt.")
    d.bloc(90, 130, 110, 56, "Nou", c="g"); d.bloc(310, 130, 150, 64, "Preparat", "fa cua", c="b"); d.bloc(560, 130, 150, 64, "Executant", "té la CPU", c="t", ple=True); d.bloc(722, 130, 92, 56, "Acabat", c="g"); d.bloc(435, 272, 170, 64, "Bloquejat", "espera disc o xarxa", c="o")
    d.linia([(147, 130), (232, 130)], TINTA, 2.8, fletxa=True); d.text(189, 120, "admès", 13, SUAU); d.linia([(387, 116), (482, 116)], TEAL, 3, fletxa=True); d.text(434, 104, "li toca", 13, TEAL, pes=600); d.linia([(482, 146), (387, 146)], BLAU, 3, fletxa=True); d.text(434, 166, "s'acaba el torn", 13, BLAU, pes=600); d.linia([(637, 130), (673, 130)], TINTA, 2.8, fletxa=True)
    d.linia([(560, 164), (560, 272), (523, 272)], TARONJA, 3, fletxa=True); d.text(572, 224, "demana una lectura", 13, TARONJA, "start", 600); d.linia([(347, 272), (310, 272), (310, 165)], TARONJA, 3, fletxa=True); d.text(298, 224, "la dada ja hi és", 13, TARONJA, "end", 600)
    d.nota(322, "De bloquejat no es torna mai directament a executar: primer es fa cua.", "A Linux, ps mostra R (executant o preparat), S (bloquejat que es pot interrompre), D (esperant el disc),", "T (aturat) i Z (zombi: ha acabat i el seu pare encara no ho ha recollit).")
    return d


def cron():
    d = Dibuix("cron-camps", 400, "Cinc camps i una ordre",
        "La línia 30 2 asterisc asterisc 1-5 executa l'ordre a les 2.30 de dilluns a divendres. Els camps són minut, hora, dia del mes, mes i dia de la setmana.")
    camps = (("30", "minut", "0–59", "b"), ("2", "hora", "0–23", "b"), ("*", "dia del mes", "1–31", "l"), ("*", "mes", "1–12", "l"), ("1-5", "dia setmana", "0–7", "o"))
    for i, (v, n, r, c) in enumerate(camps): x = 78 + i * 104; d.caixa(x - 48, 66, 96, 58, C[c][1], C[c][0], 8, 2); d.text(x, 104, v, 24, C[c][0], pes=700, mono=True); d.text(x, 146, n, 14, pes=600); d.text(x, 165, r, 13, SUAU)
    d.caixa(546, 66, 226, 58, GRIS_C, SUAU, 8, 2); d.text(659, 100, "/usr/local/bin/copia.sh", 13.5, mono=True); d.text(659, 146, "ordre, amb el camí sencer", 14, pes=600)
    d.caixa(28, 182, 744, 40, TEAL_C, TEAL, 8); d.text(400, 207, "Cada dia feiner, a les 2.30 de la matinada", 16, TEAL, pes=700)
    for i, (e, t) in enumerate((("*/15 * * * *", "cada quart d'hora"), ("0 6 1 * *", "el dia 1 de cada mes, a les 6"), ("0 22 * * 0", "els diumenges, a les 22"))): x = 28 + i * 252; d.caixa(x, 236, 240, 56, FONS, VORA, 8); d.text(x + 120, 259, e, 15, BLAU, pes=700, mono=True); d.text(x + 120, 280, t, 13)
    d.nota(308, "Cron no té el teu PATH ni el teu directori: escriu camins sencers i desa la sortida en un registre.", "Si omples alhora el dia del mes i el dia de la setmana, s'executa quan es compleix qualsevol dels dos.", "El 0 i el 7 són diumenge.")
    return d


def tunels():
    d = Dibuix("tunels-ssh", 470, "Tres túnels: on s'escolta i cap a on va",
        "Amb l'opció L s'escolta al meu equip i s'arriba a un servei intern. Amb R escolta el servidor i arriba al meu equip. Amb D el meu equip fa de proxy SOCKS per arribar a diversos llocs.")
    for i, (o, t, ex, c, esq, cap) in enumerate((("-L", "Porto cap aquí un servei d'allà", "ssh -L 8443:web-intern:443 salt", "t", "escolto al 8443", "web-intern:443"), ("-R", "Ensenyo allà un servei meu", "ssh -R 9000:localhost:3000 salt", "v", "el meu 3000", "escolta al 9000"), ("-D", "Surto a la xarxa des d'allà", "ssh -D 1080 salt", "b", "SOCKS al 1080", "qualsevol destí"))):
        y = 62 + i * 112; col = C[c][0]; d.zona(28, y, 744, 102, o + " · " + t, c); d.text(758, y + 22, ex, 13, SUAU, "end", mono=True)
        d.pc(80, y + 54, col); d.text(112, y + 92, esq, 13, pes=600); d.servidor(400, y + 58, col); d.text(434, y + 64, "salt", 14, anc="start", pes=700)
        d.caixa(140, y + 44, 222, 22, FONS, col, 11, 1.8); d.text(251, y + 60, "xifrat, pel port 22", 13, col, pes=600)
        if o == "-R": d.linia([(600, y + 56), (480, y + 56)], col, 3, fletxa=True); d.pc(630, y + 50, SUAU); d.text(630, y + 92, cap + " del salt", 13, pes=600)
        else: d.linia([(480, y + 56), (598, y + 56)], col, 3, fletxa=True); d.servidor(630, y + 54, SUAU); d.text(630, y + 92, cap, 13, pes=600)
    d.nota(404, "-R travessa el tallafocs des de dins: als servidors on no cal, AllowTcpForwarding no.", "L'últim tram, del salt al destí, ja no va dins de SSH: si el servei no és xifrat, allà es veu.")
    return d


def impressio():
    d = Dibuix("cami-impressio", 400, "Una impressora física, tres de lògiques",
        "El document passa per una impressora lògica, amb la seva configuració i permisos, pel controlador, per la cua del servidor i pel port de xarxa fins a l'aparell.")
    for y, n, a, b, c in ((92, "Planta1-BN", "blanc i negre, doble cara", "tothom", "g"), (172, "Planta1-Color", "color", "Direcció i Màrqueting", "o"), (252, "Planta1-Urgent", "prioritat alta", "Recepció", "v")):
        d.persona(56, y + 2, C[c][0]); d.linia([(80, y), (112, y)], C[c][0], 2.6, fletxa=True); d.caixa(116, y - 32, 232, 64, C[c][1], C[c][0], 9, 1.8); d.text(232, y - 10, n, 15, C[c][0], pes=700); d.text(232, y + 9, a, 13); d.text(232, y + 26, b, 13, SUAU); d.linia([(350, y), (402, 172 + (y - 172) * .35)], C[c][0], 2.6, fletxa=True)
    d.bloc(468, 172, 124, 96, "Cua", "esperen", "al disc", c="b"); d.linia([(532, 172), (596, 172)], BLAU, 3, fletxa=True); d.text(564, 160, "9100", 13, SUAU, mono=True); d.text(564, 194, "o 631", 13, SUAU, mono=True)
    d.caixa(604, 156, 152, 62, FONS, TEAL, 8, 2.4); d.caixa(628, 130, 104, 28, FONS, TEAL, 4, 2); d.caixa(634, 196, 92, 34, FONS, TEAL, 3, 2); d.text(680, 182, "HP · .40", 15, TEAL, pes=700); d.text(680, 254, "Impressora física", 15, pes=700)
    d.nota(308, "Si no surt paper, es mira en ordre: ha arribat a la cua? La cua està aturada? Respon l'aparell?", "Port 9100: dades en cru, sense identificació. Port 631 (IPP): admet usuari, xifratge i estat.")
    return d


desa(laboratori, agdlp, estats, cron, tunels, impressio)
