#!/usr/bin/env python3
"""Genera las tarjetas SVG del README del perfil (estilo cuadros de contribuciones).

Solo usa la biblioteca estándar. Con GH_TOKEN descarga los números reales de GitHub
(GraphQL) y los guarda en assets/data.json; sin token reutiliza ese archivo.
Cada tarjeta se construye, se mantiene, se borra y se vuelve a construir, animando
solo la opacidad de ~120 grupos en total, para que el perfil no se ponga pesado.
"""
import json, os, sys, random, datetime, textwrap, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
CFG = json.load(open(os.path.join(ROOT, "profile.config.json"), encoding="utf-8"))
ICONS = {i["n"]: i for i in json.load(open(os.path.join(ROOT, "scripts", "icons.json")))}
random.seed(11)

CSS = """<style>
.pn{fill:#101013;stroke:#2a2a30}.fg{fill:#ececee}.mu{fill:#8b8b95}.dim{fill:#55555e}
.rd{fill:#e5202b}.rdt{fill:#ff4752}.ln{stroke:#2a2a30}.rl{stroke:#e5202b}.ic{fill:#ececee}
.l0{fill:#e5202b}.l1{fill:#d8d8de}.l2{fill:#e8837f}.l3{fill:#9c1119}.l4{fill:#5a0d12}.l5{fill:#3a3a42}
text{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace}
@media (prefers-color-scheme: light){.pn{fill:#fffdfc;stroke:#e2dcd8}.fg{fill:#1b1b1f}.mu{fill:#6b6b74}.dim{fill:#a5a0a0}
.rd{fill:#c8101c}.rdt{fill:#c8101c}.ln{stroke:#e2dcd8}.rl{stroke:#c8101c}.ic{fill:#1b1b1f}
.l0{fill:#c8101c}.l1{fill:#b9b4b4}.l2{fill:#e9a2a6}.l3{fill:#8a0d16}.l4{fill:#4a0a10}.l5{fill:#d6d0d0}}
@keyframes k{0%{opacity:0}7%,84%{opacity:1}93%,100%{opacity:0}}
.k{animation:k 12s ease-in-out infinite both}
@keyframes c{0%,49%{opacity:1}50%,100%{opacity:0}}.cur{animation:c 1s steps(1) infinite}
@media (prefers-reduced-motion: reduce){.k,.cur{animation:none}}
</style>"""

def esc(t): return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def fmt(n): return f"{int(n):,}".replace(",", ".")
def save(n, s): open(os.path.join(A, n), "w", encoding="utf-8").write(s)

def svg(w, h, body, label, panel=True):
    p = f'<rect class="pn" x=".5" y=".5" width="{w-1}" height="{h-1}" rx="10"/>' if panel else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{esc(label)}">{CSS}{p}{body}</svg>')

def head(x, y, name, cmd):
    return (f'<rect class="rd" x="{x}" y="{y-9}" width="9" height="9"/>'
            f'<text class="rdt" x="{x+17}" y="{y}" font-size="14" font-weight="700">{esc(name)}</text>'
            f'<text class="dim" x="{x+17+len(name)*8.6+12}" y="{y}" font-size="12">{esc(cmd)}</text>')

def group(idx, total, inner):
    """Grupo que se construye con un retraso proporcional a su posición (efecto de barrido)."""
    return f'<g class="k" style="animation-delay:{idx*0.045:.2f}s">{inner}</g>'

# ------------------------------------------------------------------ datos
QUERY = """query($login:String!){user(login:$login){
 repositories(ownerAffiliations:OWNER,isFork:false,first:100){totalCount nodes{stargazerCount
  languages(first:8,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
 pullRequests{totalCount} issues{totalCount}
 contributionsCollection{totalCommitContributions contributionCalendar{totalContributions
  weeks{contributionDays{contributionCount date}}}}}}"""

def fetch(token):
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": CFG["login"]}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-builder"})
    u = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]
    repos = u["repositories"]["nodes"]
    langs = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    cc = u["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    return {"commits": cc["totalCommitContributions"], "prs": u["pullRequests"]["totalCount"],
            "issues": u["issues"]["totalCount"], "stars": sum(r["stargazerCount"] for r in repos),
            "repos": u["repositories"]["totalCount"], "langs": langs,
            "total": cc["contributionCalendar"]["totalContributions"],
            "weeks": [[d["contributionCount"] for d in w["contributionDays"]] for w in cc["contributionCalendar"]["weeks"]],
            "dates": [d["date"] for d in days], "updated": datetime.date.today().isoformat()}

def load_data():
    cache = os.path.join(A, "data.json")
    tok = os.environ.get("GH_TOKEN")
    if tok:
        try:
            d = fetch(tok); json.dump(d, open(cache, "w")); return d
        except Exception as e:
            print("aviso: no se pudo consultar GitHub:", e, file=sys.stderr)
    if os.path.exists(cache): return json.load(open(cache))
    return None

# ------------------------------------------------------------------ fuente de píxeles
FONT = {
"F":["11111","10000","11110","10000","10000","10000","10000"], "R":["11110","10001","10001","11110","10100","10010","10001"],
"A":["01110","10001","10001","11111","10001","10001","10001"], "N":["10001","11001","10101","10011","10001","10001","10001"],
"K":["10001","10010","10100","11000","10100","10010","10001"], "X":["10001","10001","01010","00100","01010","10001","10001"],
"T":["11111","00100","00100","00100","00100","00100","00100"], "I":["01110","00100","00100","00100","00100","00100","01110"],
"Z":["11111","00001","00010","00100","01000","10000","11111"], "E":["11111","10000","11110","10000","10000","10000","11111"],
"L":["10000","10000","10000","10000","10000","10000","11111"], "O":["01110","10001","10001","10001","10001","10001","01110"],
"S":["01111","10000","10000","01110","00001","00001","11110"], "M":["10001","11011","10101","10101","10001","10001","10001"],
"C":["01111","10000","10000","10000","10000","10000","01111"], "D":["11110","10001","10001","10001","10001","10001","11110"],
"P":["11110","10001","10001","11110","10000","10000","10000"], "U":["10001","10001","10001","10001","10001","10001","01110"],
"V":["10001","10001","10001","10001","10001","01010","00100"], "B":["11110","10001","10001","11110","10001","10001","11110"],
"G":["01111","10000","10000","10011","10001","10001","01111"], "H":["10001","10001","10001","11111","10001","10001","10001"],
"J":["00111","00010","00010","00010","00010","10010","01100"], "Y":["10001","10001","01010","00100","00100","00100","00100"],
"W":["10001","10001","10001","10101","10101","11011","10001"], "Q":["01110","10001","10001","10001","10101","10010","01101"],
}

# ------------------------------------------------------------------ hero
def hero():
    W, H = 1000, 300
    b = ['<rect class="pn" x=".5" y=".5" width="318" height="299" rx="10"/>',
         '<rect class="pn" x="334.5" y=".5" width="665" height="299" rx="10"/>']
    av = os.path.join(A, "avatar.json")
    if os.path.exists(av):
        g = json.load(open(av)); n = g["n"]; cell, gap = 9, 2; p = cell + gap
        ox, oy = (318 - n * p) // 2, (300 - n * p) // 2
        for r, row in enumerate(g["rows"]):
            s = "".join(f'<rect class="rd" x="{ox+c*p}" y="{oy+r*p}" width="{cell}" height="{cell}" opacity="{v:.2f}"/>'
                        for c, v in enumerate(row) if v > .07)
            b.append(group(r, n, s))
    else:  # marcador hasta tener la foto: una "X" de cuadros
        n, cell, gap = 13, 14, 3; p = cell + gap; ox, oy = (318 - n * p) // 2, (300 - n * p) // 2
        for r in range(n):
            s = ""
            for c in range(n):
                on = abs(r - c) <= 1 or abs(r + c - (n - 1)) <= 1
                if on or random.random() < .08:
                    s += f'<rect class="rd" x="{ox+c*p}" y="{oy+r*p}" width="{cell}" height="{cell}" opacity="{random.choice([1,.85,.6]) if on else .25}"/>'
            b.append(group(r, n, s))
    word = CFG["name"].upper(); cell, gap = 17, 3; p = cell + gap
    cols = {}
    for li, ch in enumerate(word):
        for r, row in enumerate(FONT[ch]):
            for c, v in enumerate(row):
                if v == "1":
                    gc = li * 6 + c
                    cols.setdefault(gc, []).append(
                        f'<rect class="rd" x="{364+gc*p}" y="{40+r*p}" width="{cell}" height="{cell}" opacity="{random.choice([1,1,1,.85,.7])}"/>')
    for i, gc in enumerate(sorted(cols)): b.append(group(i, len(cols), "".join(cols[gc])))
    ty = 224
    for ln in textwrap.wrap(CFG["tagline"], 52):
        b.append(f'<text class="fg" x="364" y="{ty}" font-size="15" font-weight="700">{esc(ln)}</text>'); ty += 21
    b.append(f'<rect class="rd" x="364" y="{ty+6}" width="9" height="9"/><text class="mu" x="380" y="{ty+15}" font-size="12">{esc(CFG["location"])}</text>'
             f'<rect class="rd cur" x="{380+len(CFG["location"])*7.3+10:.0f}" y="{ty+4}" width="7" height="13"/>')
    save("hero.svg", svg(W, H, "".join(b), f'{CFG["name"].title()}, {CFG["tagline"]}', panel=False))

# ------------------------------------------------------------------ about
def about():
    W = 1000; rows = CFG["about"]; step = 36; H = 66 + step * (len(rows) - 1) + 34
    b = [head(28, 34, "about", "git log --graph")]
    y0 = 66
    b.append(f'<line class="rl" x1="38" y1="{y0}" x2="38" y2="{y0+step*(len(rows)-1)}" stroke-width="3"/>')
    hashes = ["e4a91c2", "b73d05f", "9c0e1a8", "5f2b7d3", "0a1c4e9", "3d8f6b1", "71ce0a4"]
    for i, (ref, msg, tag) in enumerate(rows):
        y = y0 + i * step
        b.append(f'<rect class="rd" x="32" y="{y-6}" width="12" height="12" rx="2"/>')
        b.append(f'<text class="rdt" x="62" y="{y+4}" font-size="13">{hashes[i%len(hashes)]}</text>')
        x = 140
        if ref:
            b.append(f'<text class="rd" x="{x}" y="{y+4}" font-size="13" font-weight="700">({esc(ref)})</text>'); x += 125
        b.append(f'<text class="fg" x="{x}" y="{y+4}" font-size="13">{esc(msg)}</text>')
        if tag: b.append(f'<text class="dim" x="{W-28}" y="{y+4}" font-size="12" text-anchor="end">{tag}</text>')
    save("about.svg", svg(W, H, "".join(b), "Resumen en forma de historial de git"))

# ------------------------------------------------------------------ stack
def stack():
    names = CFG["stack"]; W, H = 1000, 170
    b = [head(28, 34, "stack", f"ls ~/stack | wc -l   {len(names)}")]
    pitch = 78; sx = (W - pitch * len(names)) / 2 + (pitch - 44) / 2
    for i, n in enumerate(names):
        it = ICONS[n]; x = sx + i * pitch
        dark = n in ("Expo",)
        col = {"SQLite": "0F80CC"}.get(n, it["hex"])
        fill = 'class="ic"' if dark else f'fill="#{col}"'
        b.append(f'<svg x="{x:.0f}" y="64" width="44" height="44" viewBox="0 0 24 24"><path {fill} d="{it["path"]}"/></svg>')
        b.append(f'<text class="mu" x="{x+22:.0f}" y="136" font-size="11" text-anchor="middle">{esc(n)}</text>')
    save("stack.svg", svg(W, H, "".join(b), "Tecnologías: " + ", ".join(names)))

# ------------------------------------------------------------------ stats
def stats(d):
    W, H = 1000, 320
    b = [head(28, 34, "stats", "git shortlog --summary")]
    vals = [("commits", d and d["commits"]), ("PRs", d and d["prs"]), ("issues", d and d["issues"]),
            ("estrellas", d and d["stars"]), ("repos", d and d["repos"])]
    mx = max([v for _, v in vals if v] or [1])
    import math
    x = 60
    for i, (lab, v) in enumerate(vals):
        v = v or 0
        h = 24 + (math.log10(v + 1) / math.log10(mx + 1)) * 150 if v else 12
        n = max(1, int(h // 10)); s = ""
        for r in range(n):
            yy = 262 - (r + 1) * 10
            op = 1 - .45 * (r / max(1, n - 1)) if False else .55 + .45 * (r / max(1, n - 1))
            s += f'<rect class="rd" x="{x}" y="{yy}" width="52" height="8" opacity="{op:.2f}"/>'
        s += f'<text class="fg" x="{x+26}" y="{262-n*10-8}" font-size="15" font-weight="700" text-anchor="middle">{fmt(v) if d else "—"}</text>'
        b.append(group(i * 2, 5, s))
        b.append(f'<text class="mu" x="{x+26}" y="284" font-size="11" text-anchor="middle">{lab}</text>')
        x += 86
    # lenguajes: cuadrícula 10 x 10
    b.append('<rect class="rd" x="520" y="58" width="9" height="9"/><text class="rdt" x="537" y="67" font-size="13" font-weight="700">languages</text>')
    langs = sorted((d["langs"] if d else {}).items(), key=lambda kv: -kv[1]); tot = sum(v for _, v in langs) or 1
    top = langs[:5]; other = tot - sum(v for _, v in top)
    if other > 0: top.append(("Otros", other))
    cells, ci = [], 0
    for k, (n, v) in enumerate(top):
        cells += [min(k, 5)] * round(100 * v / tot)
    cells = (cells + [5] * 100)[:100]
    for c in range(10):
        s = "".join(f'<rect class="l{cells[r*10+c]}" x="{520+c*20}" y="{84+r*20}" width="16" height="16" rx="1"/>' for r in range(10))
        b.append(group(c, 10, s))
    ly = 92
    for k, (n, v) in enumerate(top):
        b.append(f'<rect class="l{min(k,5)}" x="742" y="{ly-9}" width="10" height="10" rx="1"/>')
        b.append(f'<text class="fg" x="760" y="{ly}" font-size="12">{esc(n)}</text>')
        b.append(f'<text class="mu" x="972" y="{ly}" font-size="11" text-anchor="end">{100*v/tot:.1f}%</text>'); ly += 24
    if not d: b.append('<text class="dim" x="742" y="92" font-size="11">se completa con la primera ejecución</text>')
    save("stats.svg", svg(W, H, "".join(b), "Estadísticas de GitHub: commits, PRs, issues, estrellas, repositorios y lenguajes"))

# ------------------------------------------------------------------ streak
MES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
def streaks(d):
    days = [c for w in d["weeks"] for c in w]; dates = d["dates"]
    cur = 0; i = len(days) - 1
    if days[i] == 0: i -= 1
    while i >= 0 and days[i] > 0: cur += 1; i -= 1
    best, run, bs, be = 0, 0, 0, 0
    for i, c in enumerate(days):
        if c > 0:
            run += 1
            if run > best: best, bs, be = run, i - run + 1, i
        else: run = 0
    def f(i): y, m, dd = dates[i].split("-"); return f"{int(dd)} {MES[int(m)-1]}"
    return cur, best, (f"{f(bs)} – {f(be)}" if best else "")

def streak(d):
    W, H = 1000, 250
    b = [head(28, 34, "streak", "gh api contributions")]
    weeks = d["weeks"] if d else [[0]*7 for _ in range(53)]
    flat = sorted(c for w in weeks for c in w if c > 0)
    q = [flat[int(len(flat)*p)] for p in (.25, .5, .75)] if flat else [1, 2, 3]
    def op(c): return .07 if c == 0 else .3 if c <= q[0] else .5 if c <= q[1] else .75 if c <= q[2] else 1
    cell, gap = 11, 3; p = cell + gap; ox, oy = 62, 78
    for r, lab in ((0, "Lun"), (2, "Mié"), (4, "Vie")):
        b.append(f'<text class="dim" x="26" y="{oy+r*p+10}" font-size="10">{lab}</text>')
    last_m = -1
    for ci, w in enumerate(weeks):
        s = "".join(f'<rect class="rd" x="{ox+ci*p}" y="{oy+r*p}" width="{cell}" height="{cell}" rx="1" opacity="{op(c)}"/>' for r, c in enumerate(w))
        b.append(group(ci * 0.4, len(weeks), s))
        if d:
            m = int(d["dates"][ci * 7].split("-")[1]) - 1
            if m != last_m: b.append(f'<text class="dim" x="{ox+ci*p}" y="68" font-size="10">{MES[m]}</text>'); last_m = m
    if d:
        cur, best, rng = streaks(d)
        b.append(f'<text class="rdt" x="838" y="92" font-size="22" font-weight="700">{fmt(d["total"])}</text>'
                 '<text class="dim" x="838" y="110" font-size="10">contribuciones este año</text>'
                 f'<text class="fg" x="838" y="148" font-size="18" font-weight="700">{cur} días</text>'
                 '<text class="dim" x="838" y="165" font-size="10">racha actual</text>'
                 f'<text class="fg" x="838" y="200" font-size="18" font-weight="700">{best} días</text>'
                 f'<text class="dim" x="838" y="217" font-size="10">racha más larga</text>'
                 f'<text class="dim" x="838" y="231" font-size="10">{rng}</text>')
    else:
        b.append('<text class="dim" x="838" y="100" font-size="11">se completa con la</text><text class="dim" x="838" y="116" font-size="11">primera ejecución</text>')
    save("streak.svg", svg(W, H, "".join(b), "Calendario de contribuciones y rachas"))


# ------------------------------------------------------------------ resumen y cierre
def summary(d):
    W, H = 1000, 110
    items = [("contribuciones", fmt(d["total"]) if d else "—"), ("estrellas", fmt(d["stars"]) if d else "—"),
             ("repositorios", fmt(d["repos"]) if d else "—"),
             ("racha más larga", f"{streaks(d)[1]} días" if d else "—")]
    b = []
    for i, (lab, val) in enumerate(items):
        x = 40 + i * 240
        b.append(f'<rect class="rd" x="{x}" y="30" width="9" height="9"/>')
        b.append(f'<text class="fg" x="{x+20}" y="40" font-size="26" font-weight="700">{esc(val)}</text>')
        b.append(f'<text class="mu" x="{x+20}" y="66" font-size="12">{lab}</text>')
        if i: b.append(f'<line class="ln" x1="{x-24}" y1="26" x2="{x-24}" y2="84"/>')
    save("summary.svg", svg(W, H, "".join(b), "Resumen: contribuciones, estrellas, repositorios y racha más larga"))

def bye():
    W, H = 1000, 150
    word, cell, gap = "GRACIAS", 9, 2; p = cell + gap
    b = []
    for li, ch in enumerate(word):
        for r, row in enumerate(FONT[ch]):
            for c, v in enumerate(row):
                if v == "1":
                    b.append(f'<rect class="rd" x="{40+(li*6+c)*p}" y="{26+r*p}" width="{cell}" height="{cell}" opacity="{random.choice([1,1,.85,.7])}"/>')
    b.append(f'<text class="fg" x="40" y="128" font-size="13">Gracias por visitar mi perfil. {esc(CFG["name"].title())} · Xtrixzit</text>')
    for i, o in enumerate((.3, .55, 1)):
        b.append(f'<rect class="rd" x="{940+i*17}" y="24" width="11" height="11" opacity="{o}"/>')
    save("bye.svg", svg(W, H, "".join(b), "Gracias por visitar mi perfil"))

# ------------------------------------------------------------------ proyectos y enlaces
def cards():
    for pr in CFG["projects"]:
        W, H = 490, 176
        b = ['<rect class="ic" x="24" y="24" width="11" height="13" rx="2" opacity=".85"/>',
             f'<text class="rdt" x="44" y="36" font-size="16" font-weight="700">{esc(pr["name"])}</text>',
             f'<text class="dim" x="{44+len(pr["name"])*9.8+10:.0f}" y="36" font-size="11">{pr["visibility"]}</text>',
             '<rect class="rd" x="426" y="28" width="9" height="9" opacity=".35"/><rect class="rd" x="439" y="28" width="9" height="9" opacity=".65"/><rect class="rd" x="452" y="28" width="9" height="9"/>',
             f'<text class="fg" x="24" y="76" font-size="12.5">{esc(pr["desc"][0])}</text>',
             f'<text class="fg" x="24" y="96" font-size="12.5">{esc(pr["desc"][1])}</text>',
             f'<circle cx="31" cy="138" r="6" fill="{pr["color"]}"/>',
             f'<text class="fg" x="44" y="142" font-size="12" font-weight="700">{esc(pr["tags"][0])}</text>']
        x = 44 + len(pr["tags"][0]) * 8 + 22
        for t in pr["tags"][1:]:
            b.append(f'<text class="mu" x="{x:.0f}" y="142" font-size="11" font-weight="700">{esc(t)}</text>'); x += len(t) * 7.2 + 18
        save(pr["file"], svg(W, H, "".join(b), f'{pr["name"]}: {" ".join(pr["desc"])}'))

def links():
    for l in CFG["links"]:
        W, H = 490, 56
        if l["icon"]:
            it = ICONS[l["icon"]]
            ic = f'<svg x="24" y="15" width="26" height="26" viewBox="0 0 24 24"><path class="ic" d="{it["path"]}"/></svg>'
        else:
            ic = '<rect class="rd" x="26" y="19" width="10" height="10"/><rect class="rd" x="39" y="19" width="10" height="10" opacity=".6"/><rect class="rd" x="26" y="32" width="10" height="10" opacity=".6"/><rect class="rd" x="39" y="32" width="10" height="10" opacity=".3"/>'
        b = [ic, f'<text class="fg" x="64" y="34" font-size="15" font-weight="700">{esc(l["label"])}</text>',
             f'<text class="rdt" x="{W-28}" y="34" font-size="16" font-weight="700" text-anchor="end">→</text>']
        save(l["file"], svg(W, H, "".join(b), l["label"]))

if __name__ == "__main__":
    d = load_data()
    hero(); summary(d); about(); stack(); stats(d); streak(d); cards(); links(); bye()
    print("ok", "con datos reales" if d else "sin datos (marcador)")
