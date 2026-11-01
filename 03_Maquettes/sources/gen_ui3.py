"""Nouveaux écrans : Accueil, Surclassement (ELECTRE II / PROMETHEE II), Incertitude, Arbre de décision."""
import json, pathlib
import gen_ui2 as g
from gen_ui2 import ic, P, sec, kv, page, SER, ALTS

M, CU = "#212d74", "#c2410c"
def f2(v): return f"{v:.2f}".replace(".", ",")

# ---------- Accueil ----------
logo = (pathlib.Path("/home/claude/small_logo.svg").read_text().replace('width="20" height="20"', 'width="56" height="56"'))
recent = [("fournisseurs.dcp", "Multicritère · 5 × 6", "aujourd'hui 14:52"), ("laptop.dcp", "Multicritère · 8 × 7", "28/10/2026"),
          ("projet-invest.dcp", "Multicritère · 5 × 5", "26/10/2026"), ("strategie-incertitude.dcp", "Incertitude · 4 × 3", "25/10/2026"),
          ("lancement-produit.dcp", "Risque · arbre", "22/10/2026")]
rec = "".join(f'<tr><td>{ic(P["folder"],15,"#6b7080")} <span style="margin-left:6px">{n}</span></td><td class="dim">{t}</td><td class="num mono dim">{d}</td></tr>' for n, t, d in recent)
ex = [("A", "Choix d'un fournisseur", "5 fournisseurs × 6 critères · littérature + offres réelles"),
      ("B", "Choix d'un ordinateur portable", "8 modèles × 7 critères · fiches constructeurs"),
      ("C", "Choix d'un projet", "5 projets × 5 critères : coût, rentabilité, risque, délai, emplois")]
exs = "".join(f'<button class="b" style="height:auto;padding:12px;justify-content:flex-start;text-align:left;align-items:flex-start;gap:12px"><span class="mono" style="font-weight:600;color:{M};font-size:15px">{l}</span><span><b style="font-weight:600">{t}</b><br><span class="dim" style="font-size:12px">{d}</span></span></button>' for l, t, d in ex)
doc0 = f'''<div style="display:flex;align-items:center;gap:16px;padding:12px 0 4px">{logo}<div><div style="font-size:26px;font-weight:600;color:{M};letter-spacing:-.3px">DeciCore</div><div class="dim">Aide à la décision multicritère · version 1.0</div></div></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:24px">
<div style="display:flex;flex-direction:column;gap:14px">
<h2 class="h" style="font-size:14px">Démarrer</h2>
<div style="display:flex;flex-direction:column;gap:8px">
<button class="b p" style="justify-content:flex-start;height:36px">{ic(P["new"],15,"#fff")}Nouveau problème multicritère</button>
<button class="b" style="justify-content:flex-start;height:36px">{ic(P["table"],15)}Nouveau problème dans l'incertitude</button>
<button class="b" style="justify-content:flex-start;height:36px">{ic(P["branch"],15)}Nouveau problème dans le risque (arbre)</button>
<button class="b" style="justify-content:flex-start;height:36px">{ic(P["open"],15)}Ouvrir un fichier .dcp</button>
<button class="b" style="justify-content:flex-start;height:36px">{ic(P["imp"],15)}Importer depuis Excel ou CSV</button></div>
<h2 class="h" style="font-size:14px;margin-top:8px">Jeux de tests intégrés</h2>
<div style="display:flex;flex-direction:column;gap:8px">{exs}</div></div>
<div style="display:flex;flex-direction:column;gap:14px">
<h2 class="h" style="font-size:14px">Récents</h2>
<div class="box"><table class="g"><tbody>{rec}</tbody></table></div>
<h2 class="h" style="font-size:14px;margin-top:8px">Méthodes disponibles</h2>
<div class="box"><table class="g"><tbody>
<tr><td style="width:150px">Multicritère</td><td>SAW · TOPSIS · AHP · ELECTRE II · PROMETHEE II</td></tr>
<tr><td>Incertitude</td><td>Wald · Maximax · Laplace · Hurwicz · Savage</td></tr>
<tr><td>Risque</td><td>Espérance mathématique · Arbre de décision</td></tr>
<tr><td>Agrégation</td><td>Rang moyen · Borda · Copeland</td></tr></tbody></table></div>
</div></div>'''
insp0 = sec("Astuces", '<span style="font-size:12px;line-height:1.5;color:#3b404c">Ctrl+N : nouveau problème<br>Ctrl+R : lancer les méthodes<br>F5 : valider les données<br>Ctrl+E : exporter le rapport</span>') + \
    sec("Base de données", kv("Fichier", '<span class="mono">decicore.db</span>') + kv("Problèmes", '<span class="mono">5</span>') + kv("Exécutions", '<span class="mono">31</span>'))
page("Accueil.dc.html", "home", "Accueil", doc0, insp0)

# ---------- Surclassement ----------
C = [[0, .6, .4, .75, .6], [.4, 0, .4, .6, .25], [.75, .6, 0, .75, .6], [.25, .5, .25, 0, .4], [.5, .75, .4, .6, 0]]
D = [[0, .44, .5, .67, .67], [.75, 0, 1, .62, .5], [.33, .78, 0, 1, .67], [.8, .67, 1, 0, 1], [.25, .22, .5, .44, 0]]
codes = "ABCDE"
def heat(Mx, rev=False):
    out = '<table class="g"><thead><tr><th></th>' + "".join(f'<th class="ctr mono">{c}</th>' for c in codes) + "</tr></thead><tbody>"
    for i, r in enumerate(Mx):
        out += f'<tr><th class="mono">{codes[i]}</th>'
        for j, v in enumerate(r):
            if i == j: out += '<td class="ctr dim" style="background:#f4f4f1">—</td>'; continue
            t = v if not rev else v
            a = .08 + .72 * t
            col = f"rgba(33,45,116,{a:.2f})" if not rev else f"rgba(194,65,12,{a:.2f})"
            out += f'<td class="ctr mono" style="background:{col};color:{"#fff" if a > .45 else "#1d2129"}">{f2(v)}</td>'
        out += "</tr>"
    return out + "</tbody></table>"
# graphe de surclassement : positions
pos = {"C": (90, 60), "E": (250, 60), "A": (170, 150), "B": (90, 240), "D": (250, 240)}
strong = [("A", "B"), ("A", "D"), ("C", "A"), ("E", "B"), ("E", "D")]
weak = [("A", "E"), ("B", "D"), ("C", "B"), ("C", "E")]
def arrow(a, b, dash):
    (x1, y1), (x2, y2) = pos[a], pos[b]
    import math
    dx, dy = x2 - x1, y2 - y1; d = math.hypot(dx, dy); ux, uy = dx / d, dy / d
    return (f'<line x1="{x1+ux*22:.0f}" y1="{y1+uy*22:.0f}" x2="{x2-ux*26:.0f}" y2="{y2-uy*26:.0f}" stroke="{M if not dash else "#8b8f9c"}" '
            f'stroke-width="{2 if not dash else 1.5}" {"stroke-dasharray=\"5 4\"" if dash else ""} marker-end="url(#{"ah" if not dash else "aw"})"/>')
graph = (f'<svg viewBox="0 0 340 290" width="100%" role="img" aria-label="Graphe de surclassement ELECTRE II : C surclasse A, B et E ; E surclasse B et D ; A surclasse B, D et E ; B surclasse D">'
         f'<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="{M}"/></marker>'
         f'<marker id="aw" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#8b8f9c"/></marker></defs>'
         + "".join(arrow(a, b, False) for a, b in strong) + "".join(arrow(a, b, True) for a, b in weak)
         + "".join(f'<circle cx="{x}" cy="{y}" r="20" fill="#fff" stroke="{SER[k]}" stroke-width="3"/><text x="{x}" y="{y+5}" text-anchor="middle" font-family="IBM Plex Sans" font-weight="600" font-size="14" fill="#1d2129">{k}</text>' for k, (x, y) in pos.items())
         + '</svg>')
phi = [("C", .64, .33, .31), ("A", .53, .41, .11), ("E", .54, .44, .10), ("B", .39, .59, -.20), ("D", .33, .65, -.33)]
X0 = 170
pb = "".join(f'<text x="8" y="{24+i*34}" font-family="IBM Plex Sans" font-size="12" fill="#1d2129">Fournisseur {a}</text>'
             f'<rect x="{X0 if v>=0 else X0+v*300:.0f}" y="{12+i*34}" width="{abs(v)*300:.0f}" height="18" fill="{SER[a] if v>=0 else "#c7c9cf"}"/>'
             f'<text x="{X0+v*300+(6 if v>=0 else -6):.0f}" y="{25+i*34}" text-anchor="{"start" if v>=0 else "end"}" font-family="IBM Plex Mono" font-size="11" fill="#1d2129">{f2(v)}</text>'
             for i, (a, _, _, v) in enumerate(phi))
pbar = f'<svg viewBox="0 0 300 180" width="100%" role="img" aria-label="Flux nets PROMETHEE II : C 0,31 ; A 0,11 ; E 0,10 ; B −0,20 ; D −0,33"><line x1="{X0}" y1="4" x2="{X0}" y2="176" stroke="#8b8f9c"/>{pb}</svg>'
ptab = "".join(f'<tr><td>{a}</td><td class="num mono">{f2(p)}</td><td class="num mono">{f2(m)}</td><td class="num mono"><b>{f2(v)}</b></td><td class="ctr mono">{i}</td></tr>' for i, (a, p, m, v) in enumerate(phi, 1))
doc_e = f'''<div><h1 class="h">ELECTRE II et PROMETHEE II · détail du calcul</h1><p class="sub">Exécution #12 · données de la matrice (D5 imputée = 13 jours) · poids AHP</p></div>
<div class="utabs"><button class="on">ELECTRE II</button><button>PROMETHEE II</button></div>
<div style="display:grid;grid-template-columns:1fr 1fr 0.9fr;gap:16px">
<div class="box"><div class="boxh">Concordance C(a, b)<span class="r">somme des poids favorables à a</span></div>{heat(C)}</div>
<div class="box"><div class="boxh">Discordance D(a, b)<span class="r">plus fort écart contre a</span></div>{heat(D, True)}</div>
<div class="box"><div class="boxh">Graphe de surclassement</div><div style="padding:6px 10px">{graph}
<div style="display:flex;gap:16px;font-size:12px" class="dim"><span><span style="display:inline-block;width:18px;border-top:2px solid {M};vertical-align:middle"></span> fort</span><span><span style="display:inline-block;width:18px;border-top:1.5px dashed #8b8f9c;vertical-align:middle"></span> faible</span></div></div></div>
</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
<div class="box"><div class="boxh">Préordres ELECTRE II</div><table class="g"><thead><tr><th>Rang</th><th>Descendant</th><th>Ascendant</th><th>Final (moyenne)</th></tr></thead><tbody>
<tr><td class="mono">1</td><td>C</td><td>C</td><td><b>C</b></td></tr><tr><td class="mono">2</td><td>E</td><td>E</td><td>E</td></tr><tr><td class="mono">3</td><td>A</td><td>A</td><td>A</td></tr><tr><td class="mono">4</td><td>B</td><td>B</td><td>B</td></tr><tr><td class="mono">5</td><td>D</td><td>D</td><td>D</td></tr></tbody></table></div>
<div class="box"><div class="boxh">PROMETHEE II · flux nets φ<span class="r">critère usuel (type I)</span></div><div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:8px">{pbar}
<table class="g" style="font-size:12px"><thead><tr><th>Alt.</th><th class="num">φ⁺</th><th class="num">φ⁻</th><th class="num">φ</th><th class="ctr">Rang</th></tr></thead><tbody>{ptab}</tbody></table></div></div>
</div>'''
insp_e = sec("Seuils ELECTRE II", '<div class="props" style="grid-template-columns:110px 1fr;gap:8px">' + "".join(f'<label for="{i}">{l}</label><input id="{i}" class="inp mono" value="{v}">' for i, l, v in [("cp", "c⁺ (fort)", "0,70"), ("c0", "c⁰ (moyen)", "0,60"), ("cm", "c⁻ (faible)", "0,50"), ("d1", "d¹", "0,80"), ("d2", "d²", "0,60")]) + '</div><span class="dim" style="font-size:12px">Contrainte : c⁻ &lt; c⁰ &lt; c⁺ et d² &lt; d¹ (règle V-11).</span>') + \
    sec("Règle de surclassement fort", '<span class="mono" style="font-size:12px;line-height:1.6">[C ≥ c⁺ et D ≤ d¹]<br>ou [C ≥ c⁰ et D ≤ d²]<br>et C(a,b) ≥ C(b,a)</span>') + \
    sec("Lecture", '<span style="font-size:12px;line-height:1.5;color:#3b404c">C n\'est surclassé fortement par personne : il ouvre les deux préordres. E et C sont liés seulement par un surclassement faible de C sur E.</span>')
page("Surclassement.dc.html", "elec", "ELECTRE II · PROMETHEE II", doc_e, insp_e)

# ---------- Incertitude ----------
S = [("S1", "Contrat long avec E", [40, 70, 95]), ("S2", "Contrat long avec C", [30, 75, 110]),
     ("S3", "Double source E + C", [45, 68, 90]), ("S4", "Reporter la décision", [50, 55, 60])]
states = ["Demande faible", "Demande moyenne", "Demande forte"]
colmax = [max(s[2][j] for s in S) for j in range(3)]
def crit(v):  # Wald, Maximax, Laplace, Hurwicz(0,6), Savage
    return [min(v), max(v), sum(v) / 3, .6 * max(v) + .4 * min(v), max(colmax[j] - v[j] for j in range(3))]
vals = [crit(s[2]) for s in S]
best = [max(range(4), key=lambda i: vals[i][k]) if k < 4 else min(range(4), key=lambda i: vals[i][4]) for k in range(5)]
pm = "".join(f'<tr><td class="mono">{c}</td><td>{n}</td>' + "".join(f'<td class="num mono">{x}</td>' for x in v) + "</tr>" for c, n, v in S)
ct = ""
for i, (c, n, _) in enumerate(S):
    ct += f'<tr><td class="mono">{c}</td>' + "".join(
        f'<td class="num mono" style="{"background:#212d74;color:#fff;font-weight:600" if best[k]==i else ""}">{f2(vals[i][k]).replace(",00","")}</td>' for k in range(5)) + "</tr>"
reg = "".join(f'<tr><td class="mono">{c}</td>' + "".join(f'<td class="num mono">{colmax[j]-v[j]}</td>' for j in range(3)) + f'<td class="num mono"><b>{max(colmax[j]-v[j] for j in range(3))}</b></td></tr>' for c, n, v in S)
# graphe Hurwicz
L, R, T, B = 50, 520, 16, 200
lo, hi = 25, 115
px = lambda a: L + a * (R - L)
py = lambda y: B - (y - lo) / (hi - lo) * (B - T)
cols = {"S1": "#5b7bd5", "S2": CU, "S3": M, "S4": "#8b8f9c"}
lines = "".join(f'<line x1="{px(0)}" y1="{py(min(v)):.0f}" x2="{px(1)}" y2="{py(max(v)):.0f}" stroke="{cols[c]}" stroke-width="2"/><text x="{R+6}" y="{py(max(v))+4:.0f}" font-size="11" font-family="IBM Plex Mono" fill="#1d2129">{c}</text>' for c, _, v in S)
zones = "".join(f'<rect x="{px(a):.0f}" y="{T}" width="{px(b)-px(a):.0f}" height="6" fill="{cols[c]}"/><text x="{(px(a)+px(b))/2:.0f}" y="{T-4}" text-anchor="middle" font-size="10" font-family="IBM Plex Mono" fill="#5d6270">{c}</text>' for a, b, c in [(0, .143, "S4"), (.143, .429, "S3"), (.429, 1, "S2")])
ticks = "".join(f'<text x="{px(a):.0f}" y="{B+16}" text-anchor="middle" font-size="11" font-family="IBM Plex Mono" fill="#5d6270">{f2(a).replace(",00","")}</text>' for a in [0, .2, .4, .6, .8, 1])
hur = f'''<svg viewBox="0 0 560 236" width="100%" role="img" aria-label="Valeur de Hurwicz selon alpha : S4 meilleure jusqu'à 0,14, S3 jusqu'à 0,43, puis S2">
<line x1="{L}" y1="{B}" x2="{R}" y2="{B}" stroke="#8b8f9c"/>{zones}{lines}{ticks}
<line x1="{px(.6)}" y1="{T+8}" x2="{px(.6)}" y2="{B}" stroke="{M}" stroke-dasharray="3 3"/>
<text x="{(L+R)/2}" y="{B+32}" text-anchor="middle" font-size="11" font-family="IBM Plex Sans" fill="#5d6270">Coefficient d'optimisme α · bande du haut : stratégie choisie</text></svg>'''
doc_i = f'''<div><h1 class="h">Décision dans l'incertitude</h1><p class="sub">Stratégie d'approvisionnement : gains en millions de DA selon l'état de la demande, probabilités inconnues.</p></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
<div class="box"><div class="boxh">Matrice des gains<span class="r">4 stratégies × 3 états</span></div>
<table class="g"><thead><tr><th></th><th>Stratégie</th>{"".join(f'<th class="num">{s}</th>' for s in states)}</tr></thead><tbody>{pm}</tbody></table></div>
<div class="box"><div class="boxh">Critères de décision<span class="r">case foncée = stratégie retenue</span></div>
<table class="g"><thead><tr><th></th><th class="num">Wald</th><th class="num">Maximax</th><th class="num">Laplace</th><th class="num">Hurwicz α=0,6</th><th class="num">Savage</th></tr></thead><tbody>{ct}
<tr><td class="dim">Choix</td>{"".join(f'<td class="num mono"><b>{S[b][0]}</b></td>' for b in best)}</tr></tbody></table></div>
</div>
<div style="display:grid;grid-template-columns:1.4fr 1fr;gap:16px">
<div class="box"><div class="boxh">Hurwicz · sensibilité à α</div><div style="padding:8px 12px">{hur}</div></div>
<div class="box"><div class="boxh">Savage · matrice des regrets</div><table class="g"><thead><tr><th></th>{"".join(f'<th class="num">{s.split()[1]}</th>' for s in states)}<th class="num">Regret max</th></tr></thead><tbody>{reg}</tbody></table>
<div class="dim" style="padding:8px 10px;font-size:12px">Regret = meilleur gain de la colonne − gain obtenu. Savage retient le plus petit regret maximal : S1.</div></div>
</div>'''
insp_i = sec("Paramètres", '<div class="props" style="grid-template-columns:110px 1fr;gap:8px"><label for="al">α (Hurwicz)</label><input id="al" class="inp mono" value="0,60"><span style="color:#4a4f5c">Nature</span><div class="seg"><button class="on">Gains</button><button>Coûts</button></div></div>') + \
    sec("Synthèse", "".join(kv(k, f'<b class="mono">{S[b][0]}</b>') for k, b in zip(["Wald (pessimiste)", "Maximax (optimiste)", "Laplace (équiprobable)", "Hurwicz (α = 0,6)", "Savage (regret)"], best)) +
        '<span style="font-size:12px;color:#3b404c;line-height:1.5">S2 l\'emporte pour 3 critères sur 5. Un décideur prudent choisira S4 (Wald) ou S1 (Savage).</span>') + \
    sec("Passer au risque", '<span style="font-size:12px;color:#3b404c">Si les probabilités des états sont connues, convertissez le problème : espérance et arbre de décision.</span><button class="b">' + ic(P["branch"], 14) + 'Convertir en problème de risque</button>')
page("Incertitude.dc.html", "inc", "Incertitude", doc_i, insp_i)

# ---------- Arbre de décision ----------
p = [.3, .5, .2]
ev = {k: sum(a * b for a, b in zip(p, v)) for k, _, v in S}
def sq(x, y): return f'<rect x="{x-12}" y="{y-12}" width="24" height="24" fill="{M}"/>'
def ci(x, y, lab): return f'<circle cx="{x}" cy="{y}" r="13" fill="#fff" stroke="{M}" stroke-width="2"/><text x="{x}" y="{y-20}" text-anchor="middle" font-size="11" font-family="IBM Plex Mono" fill="{M}" font-weight="600">{lab}</text>'
def tri(x, y): return f'<path d="M{x-9} {y-9}L{x+9} {y}L{x-9} {y+9}z" fill="#8b8f9c"/>'
tree = ""
root = (40, 250)
branches = [("S1 · Contrat long E", 70, S[0][2]), ("S2 · Contrat long C", 250, S[1][2]), ("S4 · Reporter", 430, S[3][2])]
for lab, y, v in branches:
    chosen = lab.startswith("S2")
    k = lab[:2]
    tree += f'<path d="M{root[0]+12} {root[1]}C150 {root[1]} 150 {y} 250 {y}" fill="none" stroke="{CU if chosen else "#b9bcc5"}" stroke-width="{3 if chosen else 1.5}"/>'
    tree += f'<text x="140" y="{y-8 if y<250 else y+16 if y>250 else y-8}" font-size="12" font-family="IBM Plex Sans" fill="#1d2129">{lab}</text>'
    tree += ci(263, y, f"E = {f2(ev[k]).replace(',00','')}")
    for j, (st, pr) in enumerate(zip(["faible", "moyenne", "forte"], p)):
        yy = y - 50 + j * 50
        tree += f'<line x1="276" y1="{y}" x2="470" y2="{yy}" stroke="{CU if chosen else "#b9bcc5"}" stroke-width="{2 if chosen else 1.2}"/>'
        tree += f'<text x="360" y="{(y+yy)/2-6:.0f}" font-size="11" font-family="IBM Plex Sans" fill="#5d6270">{st} · {f2(pr)}</text>'
        tree += tri(480, yy) + f'<text x="496" y="{yy+4}" font-size="12" font-family="IBM Plex Mono" fill="#1d2129">{v[j]} M DA</text>'
tree = f'''<svg viewBox="0 0 600 500" width="100%" role="img" aria-label="Arbre de décision : S2 a l'espérance la plus élevée, 68,5 M DA">
{tree}{sq(*root)}<text x="{root[0]}" y="{root[1]+34}" text-anchor="middle" font-size="11" font-family="IBM Plex Sans" fill="#1d2129">Choix</text></svg>'''
evt = "".join(f'<tr style="{"background:#eef1fa" if k=="S2" else ""}"><td class="mono">{k}</td><td>{n}</td>' + "".join(f'<td class="num mono">{f2(pp*x).replace(",00","")}</td>' for pp, x in zip(p, v)) + f'<td class="num mono"><b>{f2(ev[k])}</b></td></tr>' for k, n, v in S)
doc_a = f'''<div style="display:flex;align-items:flex-end;gap:12px"><div><h1 class="h">Décision dans le risque</h1><p class="sub">Probabilités de la demande : faible 0,30 · moyenne 0,50 · forte 0,20 (Σ = 1)</p></div><span style="flex:1"></span>
<div class="seg"><button>{ic(P["new"],13)} Décision</button><button>Hasard</button><button>Résultat</button></div><button class="b">Évaluer (roll-back)</button></div>
<div style="display:grid;grid-template-columns:1.25fr 1fr;gap:16px">
<div class="box"><div class="boxh">Arbre de décision<span class="r">▪ décision · ○ hasard · ▸ résultat · chemin optimal en cuivre</span></div><div style="padding:8px 12px">{tree}</div></div>
<div class="box"><div class="boxh">Espérance mathématique<span class="r">E = Σ pᵢ · gᵢ</span></div>
<table class="g"><thead><tr><th></th><th>Stratégie</th><th class="num">faible</th><th class="num">moy.</th><th class="num">forte</th><th class="num">E</th></tr></thead><tbody>{evt}</tbody></table>
<div class="dim" style="padding:8px 10px;font-size:12px">S3 (double source) n'est pas dessinée dans l'arbre : E = 65,5, dominée par S2.</div></div>
</div>'''
insp_a = sec("Nœud sélectionné", kv("Type", "Hasard ○") + kv("Branche", "S2 · Contrat long C") +
             '<table class="g" style="font-size:12px"><thead><tr><th>Issue</th><th class="num">p</th><th class="num">Gain</th></tr></thead><tbody>' +
             "".join(f'<tr><td>{st}</td><td class="num"><input class="inp mono" style="height:24px;width:56px;text-align:right" value="{f2(pr)}" aria-label="Probabilité {st}"></td><td class="num mono">{g_}</td></tr>' for st, pr, g_ in zip(["faible", "moyenne", "forte"], p, S[1][2])) +
             '</tbody></table><span class="ok-t" style="font-size:12px">Σ p = 1,00</span>') + \
    sec("Résultat", kv("Meilleure stratégie", '<b>S2</b>') + kv("Espérance", '<b class="mono">68,50 M DA</b>') + kv("Écart avec S1", '<span class="mono">+2,50</span>'))
page("Arbre.dc.html", "arb", "Arbre de décision", doc_a, insp_a)

# ---------- index ----------
pth = pathlib.Path("/home/claude/decicore_ui/project/canvas.json")
c = json.loads(pth.read_text())
for i, (fn, t) in enumerate([("Accueil.dc.html", "0 · Accueil"), ("Surclassement.dc.html", "6b · ELECTRE II / PROMETHEE II"),
                             ("Incertitude.dc.html", "7b · Incertitude"), ("Arbre.dc.html", "7c · Arbre de décision")]):
    c["boards"][fn] = {"x": 3040 + (i % 2) * 1520, "y": 1320 + (i // 2) * 1020, "w": 1440, "h": 900, "title": t}
    if fn not in c["order"]: c["order"].append(fn)
c["boards"]["Logos.dc.html"].update({"x": 3040, "y": 300})
pth.write_text(json.dumps(c, ensure_ascii=False, indent=1))
print("best", [S[b][0] for b in best], {k: round(v, 2) for k, v in ev.items()})
