"""DeciCore v2 — maquettes au style « logiciel de bureau d'ingénieur »."""
import json, datetime, pathlib

ROOT = pathlib.Path("/home/claude/decicore_ui/project")

SCREENS = [("Main.dc.html", "Projet", "projet"), ("Alternatives.dc.html", "Alternatives", "alt"),
           ("Criteres.dc.html", "Critères", "crit"), ("Matrice.dc.html", "Matrice de décision", "mat"),
           ("Ponderation.dc.html", "Pondération", "pond"), ("Resultats.dc.html", "Résultats", "res"),
           ("Analyse.dc.html", "Analyse", "ana"), ("Rapport.dc.html", "Rapport", "rap")]

def ic(p, s=16, c="currentColor", w=1.5):
    return f'<svg width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{p}</svg>'

P = dict(
    new='<path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z"/><path d="M14 3v5h5M12 11v6M9 14h6"/>',
    open='<path d="M3 7a1 1 0 0 1 1-1h5l2 2h8a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z"/>',
    save='<path d="M5 4h11l3 3v12a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1z"/><path d="M8 4v5h7V4M8 20v-6h8v6"/>',
    undo='<path d="M9 14L4 9l5-5"/><path d="M4 9h11a5 5 0 0 1 0 10h-3"/>',
    redo='<path d="M15 14l5-5-5-5"/><path d="M20 9H9a5 5 0 0 0 0 10h3"/>',
    check='<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    play='<path d="M7 5v14l11-7z"/>',
    exp='<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
    imp='<path d="M12 15V4M7 9l5-5 5 5M5 20h14"/>',
    files='<path d="M8 3h7l4 4v11a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z"/><path d="M4 7v13a1 1 0 0 0 1 1h10"/>',
    search='<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>',
    chart='<path d="M4 20V4M4 20h16M8 16l4-5 3 3 5-7"/>',
    db='<ellipse cx="12" cy="6" rx="7" ry="2.5"/><path d="M5 6v12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5V6M5 12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5"/>',
    gear='<circle cx="12" cy="12" r="3"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4L7 17M17 7l1.4-1.4"/>',
    chev='<path d="M9 6l6 6-6 6"/>', chevd='<path d="M6 9l6 6 6-6"/>',
    plus='<path d="M12 5v14M5 12h14"/>', minus='<path d="M5 12h14"/>',
    trash='<path d="M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12"/>',
    folder='<path d="M3 7a1 1 0 0 1 1-1h5l2 2h8a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z"/>',
    table='<rect x="4" y="5" width="16" height="14" rx="1"/><path d="M4 10h16M4 14.5h16M10 5v14"/>',
    list='<path d="M9 7h11M9 12h11M9 17h11M4.5 7h.01M4.5 12h.01M4.5 17h.01"/>',
    scale='<path d="M12 4v16M7 20h10M5 8h14M5 8l-2.5 6a2.5 2.5 0 0 0 5 0zM19 8l-2.5 6a2.5 2.5 0 0 0 5 0z"/>',
    run='<circle cx="12" cy="12" r="8"/><path d="M10 9v6l5-3z"/>',
    doc='<path d="M14 3H7a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h10a1 1 0 0 0 1-1V7z"/><path d="M14 3v4h4M9 12h6M9 16h4"/>',
    warn='<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17h.01"/>',
    err='<circle cx="12" cy="12" r="8"/><path d="M9.5 9.5l5 5M14.5 9.5l-5 5"/>',
    info='<circle cx="12" cy="12" r="8"/><path d="M12 11v5M12 8h.01"/>',
    x='<path d="M7 7l10 10M17 7L7 17"/>',
    branch='<circle cx="6" cy="6" r="2"/><circle cx="6" cy="18" r="2"/><circle cx="18" cy="12" r="2"/><path d="M6 8v8M8 6c6 0 8 2 8 4"/>',
)

CSS = """
body{margin:0}
*{box-sizing:border-box}
a{color:#1f4e9e}a:hover{color:#212d74}
.w{font-family:'IBM Plex Sans',system-ui,sans-serif;font-size:13px;color:#1d2129;background:#e9e9e4;min-height:900px;display:flex;flex-direction:column}
.mono{font-family:'IBM Plex Mono',ui-monospace,monospace;font-variant-numeric:tabular-nums}
.title{height:32px;background:#f4f4f1;border-bottom:1px solid #d6d6cf;display:flex;align-items:center;gap:2px;padding:0 8px}
.title .menu{font:inherit;font-size:13px;background:none;border:0;padding:4px 9px;border-radius:3px;color:#1d2129;cursor:pointer}
.title .menu:hover{background:#e3e3dc}
.title .doc{flex:1;text-align:center;color:#5d6270;font-size:12px}
.tb{height:40px;background:#fbfbf9;border-bottom:1px solid #d6d6cf;display:flex;align-items:center;gap:2px;padding:0 8px}
.tbtn{font:inherit;font-size:13px;height:30px;min-width:30px;padding:0 8px;border:1px solid transparent;border-radius:3px;background:none;color:#2b303b;display:inline-flex;align-items:center;gap:6px;cursor:pointer}
.tbtn:hover{background:#ecece6;border-color:#d6d6cf}
.tbtn.prim{background:#212d74;color:#fff;border-color:#1a2460}
.tbtn.prim:hover{background:#1a2460}
.sep{width:1px;height:20px;background:#d6d6cf;margin:0 6px}
.body{flex:1;display:grid;grid-template-columns:44px 232px 1fr 288px;min-height:0}
.act{background:#2a2f3a;display:flex;flex-direction:column;align-items:center;padding-top:6px;gap:2px}
.act button{width:44px;height:42px;border:0;background:none;color:#9aa1b0;display:grid;place-items:center;cursor:pointer;border-left:2px solid transparent}
.act button.on{color:#fff;border-left-color:#8fa3e8}
.act button:hover{color:#fff}
.exp{background:#f4f4f1;border-right:1px solid #d6d6cf;overflow:hidden}
.ph{height:30px;display:flex;align-items:center;padding:0 10px;font-size:11px;font-weight:600;letter-spacing:.5px;color:#5d6270;text-transform:uppercase;border-bottom:1px solid #e0e0d9}
.tree{padding:4px 0;font-size:13px}
.tr{display:flex;align-items:center;gap:6px;height:24px;padding-right:8px;color:#2b303b;white-space:nowrap}
.tr .n{margin-left:auto;color:#7a7f8c;font-size:11px}
.tr.sel{background:#dfe4f4;color:#141a45;box-shadow:inset 2px 0 0 #212d74}
.tr svg{flex:none;color:#6b7080}
.center{display:flex;flex-direction:column;min-width:0;background:#fff}
.tabs{height:34px;background:#ecece6;border-bottom:1px solid #d6d6cf;display:flex;align-items:flex-end;padding-left:0}
.tab{height:34px;display:flex;align-items:center;gap:8px;padding:0 14px;border-right:1px solid #d6d6cf;color:#5d6270;font-size:13px}
.tab.on{background:#fff;color:#1d2129;height:35px;margin-bottom:-1px;box-shadow:inset 0 2px 0 #212d74}
.tab .dot{width:7px;height:7px;border-radius:50%;background:#7a7f8c}
.doc{flex:1;overflow:auto;padding:18px 22px;display:flex;flex-direction:column;gap:16px}
.h{font-size:17px;font-weight:600;margin:0;color:#11151c}
.sub{color:#5d6270;margin:2px 0 0;font-size:13px}
.box{border:1px solid #dcdcd5;border-radius:3px;background:#fff}
.boxh{height:32px;display:flex;align-items:center;gap:8px;padding:0 10px;border-bottom:1px solid #e6e6e0;background:#fafaf8;font-weight:600;font-size:12px;color:#2b303b}
.boxh .r{margin-left:auto;font-weight:400;color:#5d6270}
table.g{border-collapse:collapse;width:100%;font-size:13px}
.g th{font-weight:600;font-size:12px;color:#4a4f5c;text-align:left;background:#f4f4f1;border:1px solid #e0e0d9;padding:6px 8px;white-space:nowrap}
.g td{border:1px solid #ebebe6;padding:6px 8px;height:30px}
.g td.rn,.g th.rn{background:#f4f4f1;color:#7a7f8c;text-align:center;width:34px;font-size:11px}
.g tr.selr td{background:#eef1fa}
.num{text-align:right}
.ctr{text-align:center}
.inp{font:inherit;font-size:13px;height:30px;padding:0 8px;border:1px solid #c9c9c1;border-radius:2px;background:#fff;color:#1d2129;width:100%}
.inp:focus{outline:2px solid #3b5bdb;outline-offset:-1px}
textarea.inp{height:76px;padding:6px 8px;resize:vertical;line-height:1.45}
.props{display:grid;grid-template-columns:150px 1fr;gap:10px 14px;align-items:center}
.props label{color:#4a4f5c;font-size:13px}
.insp{background:#f4f4f1;border-left:1px solid #d6d6cf;display:flex;flex-direction:column;overflow:hidden}
.sec{border-bottom:1px solid #e0e0d9;padding:10px 12px;display:flex;flex-direction:column;gap:8px}
.sec h3{margin:0;font-size:11px;font-weight:600;letter-spacing:.5px;text-transform:uppercase;color:#5d6270}
.kv{display:flex;justify-content:space-between;gap:8px;font-size:13px}
.kv span:first-child{color:#5d6270}
.status{height:24px;background:#212d74;color:#e8ebf7;display:flex;align-items:center;gap:16px;padding:0 10px;font-size:12px}
.status .s{display:flex;align-items:center;gap:5px}
.status .grow{flex:1}
.seg{display:inline-flex;border:1px solid #c9c9c1;border-radius:3px;overflow:hidden}
.seg button{font:inherit;font-size:12px;height:26px;padding:0 10px;border:0;border-right:1px solid #c9c9c1;background:#fff;color:#2b303b;cursor:pointer}
.seg button:last-child{border-right:0}
.seg button.on{background:#212d74;color:#fff}
.utabs{display:flex;gap:18px;border-bottom:1px solid #e0e0d9}
.utabs button{font:inherit;font-size:13px;background:none;border:0;padding:8px 0;color:#5d6270;cursor:pointer;border-bottom:2px solid transparent;margin-bottom:-1px}
.utabs button.on{color:#11151c;border-bottom-color:#212d74;font-weight:600}
.msg{display:flex;gap:8px;align-items:flex-start;font-size:13px;padding:5px 10px;border-bottom:1px solid #f0f0eb}
.msg .loc{margin-left:auto;color:#7a7f8c}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;vertical-align:-1px;margin-right:6px}
.b{font:inherit;font-size:13px;height:30px;padding:0 12px;border:1px solid #c9c9c1;border-radius:3px;background:#fff;color:#1d2129;cursor:pointer;display:inline-flex;align-items:center;gap:6px}
.b:hover{border-color:#8e93a0}
.b.p{background:#212d74;border-color:#1a2460;color:#fff}
.dim{color:#7a7f8c}
.err-t{color:#b42318}.ok-t{color:#1e6b3a}.warn-t{color:#8a5a00}
"""

FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&amp;family=IBM+Plex+Sans:wght@400;500;600&amp;family=Noto+Naskh+Arabic:wght@400;600&amp;display=swap" rel="stylesheet">'

ALTS = [("A", "Fournisseur A", "Usinage CNC, région centre"), ("B", "Fournisseur B", "Fonderie et usinage, export"),
        ("C", "Fournisseur C", "Pièces de précision, ISO 9001"), ("D", "Fournisseur D", "Sous-traitant à bas coût"),
        ("E", "Fournisseur E", "Usinage, démarche RSE avancée")]
CRITS = [("C1", "Prix unitaire", "DA/pièce", "min", "Quantitatif", .25), ("C2", "Qualité", "note /10", "max", "Quantitatif", .20),
         ("C3", "Délai de livraison", "jours", "min", "Quantitatif", .15), ("C4", "Fiabilité", "%", "max", "Quantitatif", .15),
         ("C5", "Service après-vente", "1–5", "max", "Qualitatif", .10), ("C6", "Engagement RSE", "1–5", "max", "Qualitatif", .15)]
X = [[4200, 8.5, 12, 96, 4, 3], [3800, 7.2, 18, 91, 3, 4], [4500, 9.1, 10, 98, 5, 3], [3600, 6.8, None, 88, 3, 2], [4000, 8.0, 14, 94, 4, 5]]
SER = {"E": "#212d74", "C": "#c2410c", "A": "#5b7bd5", "B": "#8b8f9c", "D": "#c7c9cf"}

def fmt(v):
    if v is None: return ""
    if isinstance(v, int) and v >= 1000: return f"{v:,}".replace(",", " ")
    return str(v).replace(".", ",")

def tree(sel):
    def row(lvl, icon, label, key=None, n="", open_=None):
        car = ic(P["chevd"] if open_ else P["chev"], 12) if open_ is not None else '<span style="width:12px"></span>'
        cls = " sel" if key == sel else ""
        return f'<div class="tr{cls}" style="padding-left:{8+lvl*14}px">{car}{ic(P[icon],15)}<span>{label}</span><span class="n mono">{n}</span></div>'
    return "".join([
        row(0, "folder", "fournisseurs.dcp", open_=True),
        row(1, "doc", "Problème", "projet"),
        row(1, "list", "Alternatives", "alt", "5", False),
        row(1, "list", "Critères", "crit", "6", False),
        row(1, "table", "Matrice", "mat", "5×6"),
        row(1, "scale", "Pondération · AHP", "pond"),
        row(1, "folder", "Exécutions", None, "3", True),
        row(2, "run", "#12  5 méthodes", "res"),
        row(3, "branch", "ELECTRE II · PROMETHEE II", "elec"),
        row(2, "run", "#11  TOPSIS", None),
        row(2, "run", "#10  SAW", None),
        row(1, "chart", "Sensibilité", "ana"),
        row(1, "table", "Incertitude", "inc"),
        row(1, "branch", "Arbre de décision", "arb"),
        row(1, "doc", "Rapport", "rap"),
        '<div style="height:8px"></div>',
        row(0, "folder", "laptop.dcp", open_=False),
        row(0, "folder", "projet-invest.dcp", open_=False),
        row(0, "folder", "strategie-incertitude.dcp", open_=False),
    ])

TABS = {"projet": "Problème", "alt": "Alternatives", "crit": "Critères", "mat": "Matrice", "pond": "Pondération",
        "res": "Exécution #12", "ana": "Sensibilité", "rap": "Rapport", "home": "Accueil", "elec": "Surclassement", "inc": "Incertitude", "arb": "Arbre de décision"}

def page(fn, key, title, doc, insp, status_extra=""):
    tabs = "".join(
        f'<div class="tab{" on" if k == key else ""}">{TABS[k]}{"<span class=dot></span>" if k == "mat" else ""}</div>'
        for k in ([key] + [k for k in ("mat", "res") if k != key])[:3])
    act = "".join(f'<button class="{ "on" if i == 0 else "" }" aria-label="{l}">{ic(P[p],20)}</button>' for i, (p, l) in enumerate(
        [("files", "Explorateur"), ("search", "Rechercher"), ("run", "Exécutions"), ("db", "Base de données"), ("gear", "Paramètres")]))
    menus = "".join(f'<button class="menu">{m}</button>' for m in ["Fichier", "Édition", "Problème", "Méthodes", "Analyse", "Affichage", "Aide"])
    logo = '''<svg width="20" height="20" viewBox="0 0 100 100" aria-hidden="true">
<path d="M30 90V73C18 67 11 55 11 42C11 21 28 7 48 7C68 7 83 21 83 39L91 54L83 57V67C83 73 78 76 72 76H63V90Z" fill="#212d74"/>
<path d="M27 43H43M43 43L60 27M43 43H62M43 43L60 59" fill="none" stroke="#fff" stroke-width="4.5" stroke-linecap="round"/>
<circle cx="27" cy="43" r="5" fill="#fff"/>
<circle cx="61" cy="27" r="5" fill="none" stroke="#fff" stroke-width="3.5"/>
<circle cx="64" cy="43" r="6.5" fill="#c2410c" stroke="#fff" stroke-width="2.5"/>
<circle cx="61" cy="59" r="5" fill="none" stroke="#fff" stroke-width="3.5"/></svg>'''
    html = f'''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>DeciCore — {title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
{FONTS}
<style>{CSS}</style>
</helmet>
<div class="w">
<div class="title">{logo}{menus}<span class="doc">fournisseurs.dcp — DeciCore 1.0</span></div>
<div class="tb">
<button class="tbtn" aria-label="Nouveau problème">{ic(P["new"])}</button>
<button class="tbtn" aria-label="Ouvrir">{ic(P["open"])}</button>
<button class="tbtn" aria-label="Enregistrer">{ic(P["save"])}</button>
<span class="sep"></span>
<button class="tbtn" aria-label="Annuler">{ic(P["undo"])}</button>
<button class="tbtn" aria-label="Rétablir">{ic(P["redo"])}</button>
<span class="sep"></span>
<button class="tbtn">{ic(P["imp"])}Importer</button>
<button class="tbtn">{ic(P["check"])}Valider</button>
<button class="tbtn prim">{ic(P["play"],14,"#fff")}Lancer les méthodes</button>
<span class="sep"></span>
<button class="tbtn">{ic(P["exp"])}Exporter</button>
</div>
<div class="body">
<nav class="act" aria-label="Panneaux">{act}</nav>
<aside class="exp"><div class="ph">Explorateur</div><div class="tree">{tree(key)}</div></aside>
<main class="center"><div class="tabs">{tabs}</div><div class="doc">{doc}</div></main>
<aside class="insp">{insp}</aside>
</div>
<footer class="status">
<span class="s">{ic(P["db"],13,"#e8ebf7")}decicore.db</span>
<span class="s">5 alternatives × 6 critères</span>
<span class="s">{ic(P["err"],13,"#ffb4ab")}1 erreur</span>
<span class="s">{ic(P["warn"],13,"#ffd98a")}1 avertissement</span>
{status_extra}
<span class="grow"></span>
<span class="s">Normalisation : min-max</span><span class="s">Python 3.12 · NumPy 2.1</span><span class="s">FR</span>
</footer>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1440,"height":900}}}}'>
class Component extends DCLogic {{
renderVals() {{ return {{}}; }}
}}
</script>
</body>
</html>
'''
    (ROOT / fn).write_text(html, encoding="utf-8")

def sec(t, inner): return f'<div class="sec"><h3>{t}</h3>{inner}</div>'
def kv(k, v): return f'<div class="kv"><span>{k}</span><span>{v}</span></div>'

# ---- 1. Projet
log = "".join(f'<div class="kv mono" style="font-size:12px"><span>{t}</span><span style="font-family:IBM Plex Sans">{m}</span></div>' for t, m in
              [("14:52", "Matrice importée (Excel)"), ("14:49", "Critère C6 ajouté"), ("14:41", "Exécution #12 terminée"), ("14:30", "Poids AHP calculés"), ("14:12", "Problème créé")])
doc1 = f'''<div><h1 class="h">Problème</h1><p class="sub">Description générale. Ces champs apparaissent en tête du rapport.</p></div>
<div class="props" style="max-width:760px">
<label for="n">Nom</label><input id="n" class="inp" value="Sélection d'un fournisseur de pièces usinées">
<label for="d" style="align-self:start;padding-top:6px">Description</label><textarea id="d" class="inp">Choisir le fournisseur principal de pièces usinées pour la ligne d'assemblage, en tenant compte du coût, de la qualité, des délais, de la fiabilité, du service et de l'engagement RSE.</textarea>
<label for="dt">Date</label><input id="dt" class="inp mono" value="2026-10-30" style="width:160px">
<label for="dm">Décideur</label><input id="dm" class="inp" value="EOC Halimi Mohamed Salah Eddine">
<span style="align-self:start;padding-top:4px;color:#4a4f5c">Type</span>
<div style="display:flex;flex-direction:column;gap:8px">
<label style="display:flex;gap:8px;align-items:flex-start"><input type="radio" name="k" checked style="margin-top:3px;accent-color:#212d74"><span><b style="font-weight:600">Multicritère</b><br><span class="dim">Classer des alternatives selon plusieurs critères pondérés (SAW, TOPSIS, AHP, ELECTRE II, PROMETHEE II).</span></span></label>
<label style="display:flex;gap:8px;align-items:flex-start"><input type="radio" name="k" style="margin-top:3px"><span><b style="font-weight:600">Décision dans l'incertitude</b><br><span class="dim">Matrice des gains sans probabilités (Wald, Maximax, Laplace, Hurwicz, Savage).</span></span></label>
<label style="display:flex;gap:8px;align-items:flex-start"><input type="radio" name="k" style="margin-top:3px"><span><b style="font-weight:600">Décision dans le risque</b><br><span class="dim">Probabilités connues : espérance mathématique, arbre de décision.</span></span></label>
</div></div>
<div class="box" style="max-width:760px"><div class="boxh">Contenu du problème<span class="r">mis à jour il y a 2 min</span></div>
<table class="g"><tbody>
<tr><td style="width:200px">Alternatives</td><td class="mono">5</td><td class="dim">A, B, C, D, E</td></tr>
<tr><td>Critères</td><td class="mono">6</td><td class="dim">4 à maximiser, 2 à minimiser</td></tr>
<tr><td>Valeurs renseignées</td><td class="mono">29 / 30</td><td class="err-t">Manque : D × Délai de livraison</td></tr>
<tr><td>Pondération</td><td class="mono">AHP</td><td class="dim">CR = 0,03</td></tr>
<tr><td>Dernière exécution</td><td class="mono">#12</td><td class="dim">30/10/2026 14:41, 5 méthodes</td></tr>
</tbody></table></div>'''
insp1 = sec("Fichier", kv("Emplacement", '<span class="mono">~/DeciCore/</span>') + kv("Format", "SQLite") + kv("Taille", '<span class="mono">84 Ko</span>')) + sec("Historique", log)
page("Main.dc.html", "projet", "Problème", doc1, insp1)

# ---- 2. Alternatives
r2 = "".join(f'<tr class="{"selr" if c == "C" else ""}"><td class="rn mono">{i}</td><td class="mono">{c}</td><td>{n}</td><td class="dim">{d}</td><td class="num mono {"err-t" if c=="D" else ""}">{"5 / 6" if c=="D" else "6 / 6"}</td></tr>'
             for i, (c, n, d) in enumerate(ALTS, 1))
doc2 = f'''<div style="display:flex;align-items:flex-end;gap:12px"><div><h1 class="h">Alternatives</h1><p class="sub">Les options comparées. Glissez une ligne pour changer l'ordre d'affichage.</p></div>
<span style="flex:1"></span><button class="b">{ic(P["imp"])}Importer</button><button class="b p">{ic(P["plus"],14,"#fff")}Ajouter</button></div>
<div class="box"><div class="boxh"><div style="position:relative;width:260px"><span style="position:absolute;left:7px;top:6px">{ic(P["search"],14,"#7a7f8c")}</span><input class="inp" style="height:24px;padding-left:26px;font-size:12px" placeholder="Filtrer" aria-label="Filtrer les alternatives"></div><span class="r">5 lignes · 1 sélectionnée</span></div>
<table class="g"><thead><tr><th class="rn"></th><th style="width:80px">Code</th><th style="width:220px">Nom</th><th>Description</th><th class="num" style="width:110px">Valeurs</th></tr></thead><tbody>{r2}</tbody></table></div>'''
insp2 = sec("Alternative sélectionnée", f'''<div class="props" style="grid-template-columns:80px 1fr;gap:8px">
<label for="ac">Code</label><input id="ac" class="inp mono" value="C">
<label for="an">Nom</label><input id="an" class="inp" value="Fournisseur C">
<label for="ad" style="align-self:start;padding-top:6px">Description</label><textarea id="ad" class="inp">Pièces de précision, ISO 9001.</textarea></div>
<div style="display:flex;gap:6px;justify-content:flex-end"><button class="b">{ic(P["trash"],14)}Supprimer</button><button class="b p">Appliquer</button></div>''') + \
    sec("Performances de C", "".join(kv(n, f'<span class="mono">{fmt(v)}</span>') for (_, n, *_), v in zip(CRITS, X[2])))
page("Alternatives.dc.html", "alt", "Alternatives", doc2, insp2)

# ---- 3. Critères
r3 = "".join(f'<tr class="{"selr" if i=="C5" else ""}"><td class="rn mono">{k}</td><td class="mono">{i}</td><td>{n}</td><td class="dim">{u}</td><td>{"↑ Maximiser" if d=="max" else "↓ Minimiser"}</td><td>{t}</td><td class="num mono">{fmt(w)}</td></tr>'
             for k, (i, n, u, d, t, w) in enumerate(CRITS, 1))
doc3 = f'''<div style="display:flex;align-items:flex-end;gap:12px"><div><h1 class="h">Critères</h1><p class="sub">Points de vue d'évaluation, sens d'optimisation et unité.</p></div><span style="flex:1"></span><button class="b p">{ic(P["plus"],14,"#fff")}Ajouter</button></div>
<div class="box"><table class="g"><thead><tr><th class="rn"></th><th style="width:60px">ID</th><th>Critère</th><th>Unité</th><th>Sens</th><th>Type</th><th class="num">Poids</th></tr></thead><tbody>{r3}
<tr><td class="rn"></td><td colspan="5" class="dim">Somme des poids</td><td class="num mono"><b>1,00</b></td></tr></tbody></table></div>'''
insp3 = sec("C5 · Service après-vente", f'''<div class="props" style="grid-template-columns:70px 1fr;gap:8px">
<span style="color:#4a4f5c">Sens</span><div class="seg"><button class="on">Maximiser</button><button>Minimiser</button></div>
<span style="color:#4a4f5c">Type</span><div class="seg"><button>Quantitatif</button><button class="on">Qualitatif</button></div>
<label for="u5">Unité</label><input id="u5" class="inp" value="1–5"></div>''') + \
    sec("Échelle qualitative", '<table class="g" style="font-size:12px"><tbody>' + "".join(f'<tr><td>{l}</td><td class="num mono" style="width:50px">{v}</td></tr>' for v, l in enumerate(["Très faible", "Faible", "Moyen", "Bon", "Excellent"], 1)) + '</tbody></table>') + \
    sec("PROMETHEE II", kv("Fonction", "Type V · linéaire") + kv("q (indifférence)", '<span class="mono">0</span>') + kv("p (préférence)", '<span class="mono">2</span>'))
page("Criteres.dc.html", "crit", "Critères", doc3, insp3)

# ---- 4. Matrice (tableur)
letters = "ABCDEFG"
hd = '<th class="rn"></th><th class="ctr dim" style="font-weight:400">A</th>' + "".join(f'<th class="ctr dim" style="font-weight:400">{letters[j+1]}</th>' for j in range(6))
hd2 = '<th class="rn mono">1</th><th>Alternative</th>' + "".join(f'<th class="num">{n}<div class="dim" style="font-weight:400;font-size:11px">{"↑" if d=="max" else "↓"} {u}</div></th>' for _, n, u, d, _, _ in CRITS)
rows4 = ""
for i, ((c, n, _), xr) in enumerate(zip(ALTS, X), 2):
    cells = ""
    for j, v in enumerate(xr):
        if v is None:
            cells += '<td class="num" style="outline:2px solid #212d74;outline-offset:-2px;background:linear-gradient(225deg,#b42318 6px,transparent 6px)"></td>'
        else:
            lab = ["Très faible", "Faible", "Moyen", "Bon", "Excellent"][v - 1] if j >= 4 else fmt(v)
            cells += f'<td class="num mono">{lab}</td>'
    rows4 += f'<tr><td class="rn mono">{i}</td><td>{n}</td>{cells}</tr>'
probs = [("err", "#b42318", "V-03", "Valeur manquante : Fournisseur D, Délai de livraison", "D5"),
         ("warn", "#8a5a00", "V-14", "Valeur éloignée de la médiane : Fournisseur C, Prix (4 500)", "B4"),
         ("info", "#1f4e9e", "V-13", "Aucune alternative dominée", "")]
pr = "".join(f'<div class="msg">{ic(P[k],15,col)}<span class="mono dim">{code}</span><span>{t}</span><span class="loc mono">{loc}</span></div>' for k, col, code, t, loc in probs)
doc4 = f'''<div style="display:flex;align-items:center;gap:8px;border:1px solid #dcdcd5;height:30px;padding:0 8px;border-radius:2px">
<span class="mono" style="width:56px;border-right:1px solid #e0e0d9">D5</span><span class="dim" style="font-style:italic">fx</span><span class="mono dim">Délai de livraison · Fournisseur D · vide</span></div>
<div class="box" style="overflow:auto"><table class="g"><thead><tr>{hd}</tr><tr>{hd2}</tr></thead><tbody>{rows4}</tbody></table></div>
<div class="box"><div class="boxh">Problèmes<span class="r">1 erreur · 1 avertissement · 1 information</span></div>{pr}</div>
<p class="dim" style="margin:0;font-size:12px">Données d'exemple pour la maquette. Le jeu réel viendra de la littérature (A1) et d'offres relevées en ligne (A2).</p>'''
insp4 = sec("Cellule D5", kv("Alternative", "Fournisseur D") + kv("Critère", "C3 · Délai") + kv("Sens", "↓ Minimiser") +
            f'<label for="v" style="color:#4a4f5c">Valeur (jours)</label><input id="v" class="inp mono" placeholder="Saisir une valeur" aria-invalid="true" style="border-color:#b42318">' +
            '<span class="err-t" style="font-size:12px">Obligatoire : le calcul est bloqué.</span>') + \
    sec("Colonne C3 · Délai", kv("Min", '<span class="mono">10</span>') + kv("Max", '<span class="mono">18</span>') + kv("Médiane", '<span class="mono">13</span>') +
        '<svg viewBox="0 0 240 40" width="100%" role="img" aria-label="Distribution des délais"><line x1="0" y1="34" x2="240" y2="34" stroke="#d6d6cf"/>' +
        "".join(f'<rect x="{20+i*48}" y="{34-h}" width="30" height="{h}" fill="#7890cd"/>' for i, h in enumerate([18, 26, 10, 0, 6])) + '</svg>')
page("Matrice.dc.html", "mat", "Matrice", doc4, insp4)

# ---- 5. Pondération
ahp = [["1", "2", "2", "2", "3", "2"], ["½", "1", "1", "2", "2", "1"], ["½", "1", "1", "1", "2", "1"],
       ["½", "½", "1", "1", "2", "1"], ["⅓", "½", "½", "½", "1", "½"], ["½", "1", "1", "1", "2", "1"]]
ah = "".join(f'<tr><th class="mono">{CRITS[i][0]}</th>' + "".join(
    f'<td class="ctr mono" style="background:{"#f4f4f1" if i==j else "#fff"};color:{"#9a9ea8" if j<i else "#1d2129"}{";outline:2px solid #212d74;outline-offset:-2px" if (i,j)==(0,4) else ""}">{v}</td>' for j, v in enumerate(r)) + '</tr>'
    for i, r in enumerate(ahp))
wl = "".join(f'<tr><td class="mono">{i}</td><td>{n}</td><td style="width:45%"><div style="height:8px;background:#ecece6"><div style="height:8px;width:{w*400:.0f}%;background:#3949ab"></div></div></td><td class="num mono">{fmt(w)}</td></tr>' for i, n, _, _, _, w in CRITS)
doc5 = f'''<div><h1 class="h">Pondération</h1><p class="sub">Méthode utilisée pour fixer l'importance relative des critères.</p></div>
<div class="utabs"><button>Saisie directe</button><button class="on">AHP</button><button>Entropie</button></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px">
<div class="box"><div class="boxh">Comparaisons par paires<span class="r">échelle de Saaty 1–9</span></div>
<table class="g"><thead><tr><th></th>{"".join(f'<th class="ctr mono">{c[0]}</th>' for c in CRITS)}</tr></thead><tbody>{ah}</tbody></table>
<div class="dim" style="padding:8px 10px;font-size:12px">Saisir le triangle supérieur ; le triangle inférieur est l'inverse. Sélection : C1 contre C5 = 3 (importance modérée).</div></div>
<div class="box"><div class="boxh">Poids obtenus<span class="r">vecteur propre</span></div><table class="g"><tbody>{wl}
<tr><td></td><td class="dim">Somme</td><td></td><td class="num mono"><b>1,00</b></td></tr></tbody></table></div>
</div>'''
insp5 = sec("Cohérence", kv("λ max", '<span class="mono">6,187</span>') + kv("IC", '<span class="mono">0,037</span>') + kv("IA (n = 6)", '<span class="mono">1,24</span>') +
            kv("RC", '<span class="mono ok-t"><b>0,030</b></span>') +
            '<svg viewBox="0 0 240 34" width="100%" role="img" aria-label="RC 0,03 sur une échelle jusqu\'à 0,20, seuil 0,10"><rect x="0" y="12" width="240" height="8" fill="#ecece6"/><rect x="0" y="12" width="36" height="8" fill="#1e6b3a"/><line x1="120" y1="6" x2="120" y2="26" stroke="#b42318" stroke-width="1.5"/><text x="122" y="33" font-size="10" font-family="IBM Plex Mono" fill="#5d6270">0,10</text><text x="0" y="33" font-size="10" font-family="IBM Plex Mono" fill="#5d6270">0</text></svg>' +
            '<span class="ok-t" style="font-size:12px">Cohérent (RC &lt; 0,10). Poids utilisables.</span>') + \
    sec("Échelle de Saaty", "".join(kv(f'<span class="mono">{v}</span>', l) for v, l in [(1, "Égale importance"), (3, "Modérée"), (5, "Forte"), (7, "Très forte"), (9, "Extrême")]))
page("Ponderation.dc.html", "pond", "Pondération", doc5, insp5)

# ---- 6. Résultats
methods = ["SAW", "TOPSIS", "AHP", "ELECTRE II", "PROMETHEE II"]
ranks = {"E": [2, 1, 1, 2, 2], "C": [1, 2, 2, 1, 1], "A": [3, 3, 3, 3, 3], "B": [4, 4, 4, 4, 4], "D": [5, 5, 5, 5, 5]}
shade = {1: "#212d74", 2: "#5566b0", 3: "#9aa6d6", 4: "#d3d9ee", 5: "#f0f2f9"}
r6 = "".join(f'<tr><td><span class="sw" style="background:{SER[a]}"></span>Fournisseur {a}</td>' + "".join(
    f'<td class="ctr mono" style="background:{shade[x]};color:{"#fff" if x<=2 else "#1d2129"}">{x}</td>' for x in ranks[a]) +
    f'<td class="num mono">{sum(ranks[a])/5:.1f}</td><td class="num mono">{sum(5-x for x in ranks[a])}</td></tr>'.replace(".", ",", 1) for a in ["C", "E", "A", "B", "D"])
tp = {"E": .718, "C": .579, "A": .529, "B": .467, "D": .233}
X0, W = 120, 400
axis = "".join(f'<line x1="{X0+W*t}" y1="8" x2="{X0+W*t}" y2="214" stroke="#ecece6"/><text x="{X0+W*t}" y="230" text-anchor="middle" font-size="11" font-family="IBM Plex Mono" fill="#5d6270">{str(t).replace(".", ",")}</text>' for t in [0, .2, .4, .6, .8, 1.0])
bars = "".join(f'<text x="{X0-8}" y="{30+i*40}" text-anchor="end" font-size="12" font-family="IBM Plex Sans" fill="#1d2129">Fournisseur {a}</text><rect x="{X0}" y="{16+i*40}" width="{W*tp[a]:.0f}" height="20" fill="{SER[a]}"/><text x="{X0+W*tp[a]+6:.0f}" y="{30+i*40}" font-size="11" font-family="IBM Plex Mono" fill="#1d2129">{str(tp[a]).replace(".", ",")}</text>' for i, a in enumerate(["E", "C", "A", "B", "D"]))
console = "".join(f'<div class="mono" style="font-size:12px;padding:2px 10px;color:{c}">{t}</div>' for t, c in [
    ("[14:41:02] Validation : 0 erreur bloquante (valeur D5 imputée par la médiane, à confirmer)", "#8a5a00"),
    ("[14:41:02] SAW ........... 0,8 ms", "#2b303b"), ("[14:41:02] TOPSIS ........ 1,1 ms", "#2b303b"), ("[14:41:02] AHP ........... 2,4 ms", "#2b303b"),
    ("[14:41:02] ELECTRE II .... 3,9 ms  c⁻=0,50 c⁰=0,60 c⁺=0,70", "#2b303b"), ("[14:41:02] PROMETHEE II .. 2,2 ms", "#2b303b"),
    ("[14:41:02] Agrégation (rang moyen, Borda, Copeland) : C en tête, consensus 3/5", "#1e6b3a")])
doc6 = f'''<div style="display:flex;align-items:flex-end;gap:12px"><div><h1 class="h">Exécution #12</h1><p class="sub">30/10/2026 14:41 · poids AHP · normalisation min-max</p></div><span style="flex:1"></span>
{"".join(f'<label style="display:inline-flex;gap:5px;align-items:center;margin-left:10px"><input type="checkbox" checked style="accent-color:#212d74">{m}</label>' for m in methods)}</div>
<div style="display:grid;grid-template-columns:1.1fr 1fr;gap:16px">
<div class="box"><div class="boxh">Rangs par méthode<span class="r">1 = meilleur</span></div>
<table class="g"><thead><tr><th>Alternative</th>{"".join(f'<th class="ctr">{m}</th>' for m in methods)}<th class="num">Rang moy.</th><th class="num">Borda</th></tr></thead><tbody>{r6}</tbody></table></div>
<div class="box"><div class="boxh">TOPSIS · coefficient de proximité C<sub>i</sub></div>
<svg viewBox="0 0 560 240" width="100%" role="img" aria-label="TOPSIS : E 0,718 ; C 0,579 ; A 0,529 ; B 0,467 ; D 0,233">{axis}{bars}</svg></div>
</div>
<div class="box"><div class="boxh">Sortie<span class="r">7 lignes</span></div><div style="padding:6px 0">{console}</div></div>'''
insp6 = sec("Classement agrégé", "".join(f'<div class="kv"><span><span class="mono" style="color:#1d2129;margin-right:8px">{i}</span><span class="sw" style="background:{SER[a]}"></span>Fournisseur {a}</span><span class="mono">{m}</span></div>' for i, (a, m) in enumerate([("C", "1,4"), ("E", "1,6"), ("A", "3,0"), ("B", "4,0"), ("D", "5,0")], 1))) + \
    sec("Accord entre méthodes", kv("Spearman ρ moyen", '<span class="mono">0,94</span>') + kv("Kendall τ moyen", '<span class="mono">0,88</span>') + kv("1er identique", '<span class="mono">3 / 5</span>')) + \
    sec("Paramètres", kv("ELECTRE II", '<span class="mono">c⁻ 0,50 · c⁰ 0,60 · c⁺ 0,70</span>') + kv("PROMETHEE II", "Type V"))
page("Resultats.dc.html", "res", "Exécution #12", doc6, insp6)

# ---- 7. Analyse
xs = [.05, .10, .15, .20, .25, .30, .35, .40, .45]
cur = {"E": [1, 1, 2, 2, 2, 2, 2, 2, 2], "C": [2, 2, 1, 1, 1, 1, 1, 1, 1], "A": [3] * 9, "B": [4] * 9, "D": [5] * 9}
L, R, T, B = 50, 560, 20, 220
px = lambda x: L + (x - .05) / .4 * (R - L)
py = lambda r: T + (r - 1) / 4 * (B - T)
g = "".join(f'<line x1="{L}" x2="{R}" y1="{py(r)}" y2="{py(r)}" stroke="#ecece6"/><text x="{L-10}" y="{py(r)+4}" text-anchor="end" font-size="11" font-family="IBM Plex Mono" fill="#5d6270">{r}</text>' for r in range(1, 6))
g += "".join(f'<text x="{px(x):.0f}" y="{B+18}" text-anchor="middle" font-size="11" font-family="IBM Plex Mono" fill="#5d6270">{x:.2f}</text>'.replace("0.", "0,") for x in xs[::2])
pl = "".join(f'<polyline points="{" ".join(f"{px(x):.0f},{py(y):.0f}" for x, y in zip(xs, ys))}" fill="none" stroke="{SER[a]}" stroke-width="{2.2 if a in "EC" else 1.4}"/><text x="{R+8}" y="{py(ys[-1])+4:.0f}" font-size="11" font-family="IBM Plex Sans" fill="#1d2129">{a}</text>' for a, ys in cur.items())
cx = px(.13)
sens = f'''<svg viewBox="0 0 600 250" width="100%" role="img" aria-label="Rang selon le poids de la qualité ; E passe devant C en dessous de 0,13">
<rect x="{L}" y="{T-8}" width="{cx-L:.0f}" height="{B-T+16}" fill="#fbf3e6"/>{g}
<line x1="{px(.2):.0f}" x2="{px(.2):.0f}" y1="{T-8}" y2="{B+4}" stroke="#212d74" stroke-dasharray="3 3"/>
<line x1="{cx:.0f}" x2="{cx:.0f}" y1="{T-8}" y2="{B+4}" stroke="#c2410c"/>{pl}
<text x="{(L+R)/2}" y="{B+34}" text-anchor="middle" font-size="11" font-family="IBM Plex Sans" fill="#5d6270">Poids de C2 · Qualité (autres poids redistribués proportionnellement)</text></svg>'''
hist = [("C", 5412), ("E", 4093), ("A", 495), ("B", 0), ("D", 0)]
hb = "".join(f'<tr><td><span class="sw" style="background:{SER[a]}"></span>{a}</td><td style="width:60%"><div style="height:10px;background:#ecece6"><div style="height:10px;width:{n/100:.1f}%;background:{SER[a]}"></div></div></td><td class="num mono">{n:,}</td><td class="num mono">{n/100:.1f} %</td></tr>'.replace(",", " ").replace(".", ",") for a, n in hist)
doc7 = f'''<div><h1 class="h">Sensibilité et robustesse</h1><p class="sub">Effet des poids sur le classement de l'exécution #12.</p></div>
<div class="utabs"><button class="on">Sensibilité</button><button>Monte-Carlo</button><button>Incertitude</button><button>Risque</button><button>Arbre de décision</button></div>
<div class="box"><div class="boxh">Rang en fonction du poids de C2<span class="r"><span style="color:#212d74">┆</span> poids actuel 0,20 · <span style="color:#c2410c">│</span> poids critique 0,13</span></div><div style="padding:8px 12px">{sens}</div></div>
<div class="box"><div class="boxh">Monte-Carlo · 1re place sur 10 000 tirages<span class="r">Dirichlet centrée sur les poids AHP, α = 50</span></div>
<table class="g"><thead><tr><th>Alt.</th><th>Fréquence</th><th class="num">Tirages</th><th class="num">Part</th></tr></thead><tbody>{hb}</tbody></table></div>'''
insp7 = sec("Paramètres", '<div class="props" style="grid-template-columns:90px 1fr;gap:8px"><label for="c">Critère</label><select id="c" class="inp"><option>C2 · Qualité</option></select><label for="p">Plage</label><select id="p" class="inp"><option>± 50 %</option></select><label for="s">Pas</label><input id="s" class="inp mono" value="0,05"><label for="m">Méthode</label><select id="m" class="inp"><option>Agrégée (rang moyen)</option></select></div><button class="b p" style="justify-content:center">' + ic(P["play"], 13, "#fff") + 'Recalculer</button>') + \
    sec("Poids critiques", "".join(kv(f'{i} · {n}', f'<span class="mono">{v}</span>') for i, n, v in [("C1", "Prix", "> 0,40"), ("C2", "Qualité", "< 0,13"), ("C3", "Délai", "aucun"), ("C4", "Fiabilité", "0,31"), ("C5", "Service", "aucun"), ("C6", "RSE", "> 0,24")])) + \
    sec("Stabilité", kv("Indice", '<span class="mono">0,54</span>') + '<span style="font-size:12px;color:#4a4f5c">C reste 1er dans 54 % des tirages. La décision dépend surtout du poids de la Qualité.</span>')
page("Analyse.dc.html", "ana", "Sensibilité", doc7, insp7)

# ---- 8. Rapport : aperçu de page A4
doc8 = f'''<div style="display:flex;align-items:center;gap:8px"><h1 class="h">Rapport</h1><span style="flex:1"></span>
<span class="dim">Page 1 / 7</span><button class="tbtn" aria-label="Page précédente">{ic('<path d="M15 6l-6 6 6 6"/>')}</button><button class="tbtn" aria-label="Page suivante">{ic(P["chev"])}</button><span class="sep"></span><span class="mono dim">100 %</span></div>
<div style="background:#d9d9d3;padding:24px;display:flex;justify-content:center;flex:1">
<article style="width:560px;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.18);padding:44px 48px;font-family:'IBM Plex Sans';font-size:11px;line-height:1.55;color:#1d2129">
<header style="text-align:center;color:#11151c">
<div lang="ar" dir="rtl" style="font-family:'Noto Naskh Arabic',serif;font-size:12px;font-weight:600">الجمهورية الجزائرية الديمقراطية الشعبية</div>
<div style="font-size:9.5px;font-weight:600;letter-spacing:.3px">RÉPUBLIQUE ALGÉRIENNE DÉMOCRATIQUE ET POPULAIRE</div>
<div style="display:grid;grid-template-columns:1fr 72px 1fr;align-items:center;gap:10px;margin-top:10px">
<div style="text-align:left;font-size:8.5px;font-weight:600;line-height:1.35">MINISTÈRE DE LA DÉFENSE NATIONALE<br><span style="font-weight:400">——</span><br>ÉTAT-MAJOR DE L'ARMÉE NATIONALE POPULAIRE<br><span style="font-weight:400">——</span><br>ÉCOLE MILITAIRE POLYTECHNIQUE<br>CHAHID ABDERRAHMANE TALEB</div>
<img src="/_blob/cecb2cbad5d1e06ef7111d540dda208e" alt="Emblème de l'École Militaire Polytechnique" style="width:62px;height:auto;justify-self:center">
<div lang="ar" dir="rtl" style="text-align:right;font-family:'Noto Naskh Arabic',serif;font-size:10.5px;font-weight:600;line-height:1.45">وزارة الدفاع الوطني<br><span style="font-weight:400">——</span><br>أركان الجيش الوطني الشعبي<br><span style="font-weight:400">——</span><br>المدرسة العسكرية متعددة التقنيات<br>الشهيد عبد الرحمن طالب</div>
</div>
<div style="display:flex;justify-content:space-between;color:#5d6270;font-size:9.5px;border-top:1.5px solid #212d74;border-bottom:.5px solid #212d74;padding:4px 0;margin-top:12px"><span></span><span class="mono">Alger, le 30/10/2026</span></div>
</header>
<div style="text-align:center;margin-top:24px">
<div style="font-size:15px;font-weight:700;color:#212d74">Rapport d'aide à la décision du problème de</div>
<h2 style="font-size:18px;margin:4px 0 8px;color:#11151c;font-weight:600">« Sélection d'un fournisseur de pièces usinées »</h2>
<div><span style="color:#5d6270">Décideur :</span> <b style="font-weight:600">EOC Halimi Mohamed Salah Eddine</b></div></div>
<h3 style="font-size:12px;margin:20px 0 6px;color:#212d74">1. Recommandation</h3>
<p style="margin:0">Le <b>Fournisseur C</b> est recommandé. Il est classé premier par SAW, ELECTRE II et PROMETHEE II, et premier du classement agrégé (rang moyen 1,4 ; Borda 18). Le Fournisseur E, premier pour TOPSIS et AHP (quasi ex aequo avec C pour AHP), est son seul concurrent sérieux.</p>
<h3 style="font-size:12px;margin:18px 0 6px;color:#212d74">2. Classement agrégé</h3>
<table style="border-collapse:collapse;width:100%;font-size:10.5px"><thead><tr style="border-bottom:1px solid #1d2129"><th style="text-align:left;padding:3px 0">Rang</th><th style="text-align:left">Alternative</th><th style="text-align:right">Rang moyen</th><th style="text-align:right">Borda</th></tr></thead><tbody>
{"".join(f'<tr style="border-bottom:1px solid #e6e6e0"><td style="padding:3px 0" class="mono">{i}</td><td>Fournisseur {a}</td><td style="text-align:right" class="mono">{m}</td><td style="text-align:right" class="mono">{b}</td></tr>' for i, (a, m, b) in enumerate([("C", "1,4", 18), ("E", "1,6", 17), ("A", "3,0", 10), ("B", "4,0", 5), ("D", "5,0", 0)], 1))}
</tbody></table>
<h3 style="font-size:12px;margin:18px 0 6px;color:#212d74">3. Réserves</h3>
<p style="margin:0">La décision est modérément robuste (indice 0,54). Si le poids de la Qualité descend sous 0,13, ou si celui de l'engagement RSE dépasse 0,24, le Fournisseur E passe en tête. La valeur manquante du Fournisseur D a été imputée par la médiane ; D reste dernier dans tous les scénarios.</p>
<div style="margin-top:28px;color:#7a7f8c;font-size:9.5px;text-align:center" class="mono">— 1 —</div>
</article></div>'''
insp8 = sec("Export", '<div class="seg"><button class="on">PDF</button><button>Excel</button><button>JSON</button></div>' +
            f'<button class="b p" style="justify-content:center">{ic(P["exp"],14,"#fff")}Exporter le rapport</button>') + \
    sec("Sections", "".join(f'<label style="display:flex;gap:8px;align-items:center"><input type="checkbox" {"" if s=="Étapes de calcul détaillées" else "checked"} style="accent-color:#212d74">{s}</label>' for s in
        ["Description du problème", "Matrice de décision", "Pondération et cohérence", "Résultats par méthode", "Comparaison et agrégation", "Sensibilité et robustesse", "Étapes de calcul détaillées", "Recommandation et réserves"])) + \
    sec("Mise en page", kv("Format", "A4 portrait") + kv("Langue", "Français") + kv("En-tête", "Logo EMP"))
page("Rapport.dc.html", "rap", "Rapport", doc8, insp8)
print("ok")
