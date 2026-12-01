#!/usr/bin/env python3
"""
Builds every SVG tile in assets/ for the NORUIZ-04 profile README.

Live mode  : PROFILE_TOKEN env var set  -> pulls real stats (private contributions included)
No token   : writes 'sync pending' placeholders. Numbers are never invented.

Only COUNTS are ever written. Repository names never appear in any output.
"""
import base64, datetime as dt, html, json, math, os, random, sys, urllib.request
from fontTools.ttLib import TTFont

# ============================ EDIT ME ============================
CFG = {
    "login": "NORUIZ-04",
    "name": "Bharath Kumar V",
    "badge": "OPEN TO WORK  ·  FRESHER  ·  CHENNAI → ANYWHERE",
    "role": "AI Engineer  ·  Data Analyst",
    "tagline": ["I build LLM apps, RAG pipelines and agentic workflows,",
                "clean messy data until it behaves, and ship with Claude Code & Codex."],
    "stack": [
        ("AI / ML", ["PyTorch", "TensorFlow", "LangChain", "Hugging Face", "LLMs", "RAG", "Transformers", "Scikit-learn", "XGBoost"]),
        ("DATA", ["Python", "Pandas", "NumPy", "SQL", "Jupyter", "Power BI", "Excel"]),
        ("WEB / BACKEND", ["JavaScript", "TypeScript", "React", "Node.js", "FastAPI", "REST APIs", "Rust"]),
        ("GROWTH", ["SEO", "Web Crawling", "Google Analytics", "Web Tracking"]),
        ("TOOLS", ["Git", "Docker", "Claude Code", "Codex", "Antigravity"]),
    ],
    "quotes": [
        "I don't have trust issues. I just validate every column twice.",
        "My model is 98% accurate. The other 2% shows up during the demo.",
        "Fresher by experience. Senior by number of open browser tabs.",
    ],
    "exclude_langs": [],   # e.g. ["Jupyter Notebook", "HTML"] to hide from the languages tile
}
# =================================================================

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")
FONT_DIR = os.path.join(OUT, "fonts")
W = 900

C = dict(bg="#14131c", line="#2a2838", hi="#1d1a33", lime="#d4ff4f", purple="#9d7bff",
         text="#f3f0ff", sub="#b9b4d6", mute="#8a86a6", chip="#211f2e", chipline="#33304a", ink="#111111")

# ---------------------------------------------------------------- fonts
FONTS = {"UB": "unbounded-900", "UB7": "unbounded-700", "SG": "grotesk-400", "SG6": "grotesk-600", "JB": "mono-400"}
_tt = {k: TTFont(os.path.join(FONT_DIR, v + ".woff2")) for k, v in FONTS.items()}

def tw(text, fam, size):
    """exact rendered width of text"""
    f = _tt[fam]; cmap = f.getBestCmap(); hm = f["hmtx"]; upm = f["head"].unitsPerEm
    total = 0
    for ch in text:
        g = cmap.get(ord(ch))
        total += hm[g][0] if g else upm * 0.55
    return total * size / upm

def fontcss(*fams):
    out = []
    for fam in fams:
        b64 = base64.b64encode(open(os.path.join(FONT_DIR, FONTS[fam] + ".woff2"), "rb").read()).decode()
        out.append(f"@font-face{{font-family:'{fam}';src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return "".join(out)

def wrap(text, fam, size, maxw):
    words, lines, cur = text.split(" "), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if tw(t, fam, size) > maxw and cur:
            lines.append(cur); cur = w_
        else:
            cur = t
    if cur: lines.append(cur)
    return lines

def esc(s): return html.escape(s, quote=True)

BASE_CSS = """
.t{font-family:SG,'Segoe UI',Helvetica,Arial,sans-serif}.m{font-family:JB,ui-monospace,Menlo,monospace}.u{font-family:UB,'Arial Black',sans-serif}
.in{opacity:0;animation:in .7s cubic-bezier(.2,.8,.2,1) forwards}
@keyframes in{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;opacity:1!important}}
"""

def svg(h, body, fams=("SG", "JB", "UB"), css=""):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{W}' height='{h}' viewBox='0 0 {W} {h}' fill='none'>"
            f"<style>{fontcss(*fams)}{BASE_CSS}{css}</style>{body}</svg>")

def tile(x, y, w, h, fill=None, stroke=True, delay=0, inner="", grad=None):
    f = f"url(#{grad})" if grad else (fill or C["bg"])
    s = f"stroke='{C['line']}'" if stroke else ""
    return (f"<g class='in' style='animation-delay:{delay}s'><rect x='{x+.5}' y='{y+.5}' width='{w-1}' height='{h-1}' rx='20' fill='{f}' {s}/>"
            f"<g transform='translate({x},{y})'>{inner}</g></g>")

def label(x, y, txt, color=None):
    return f"<text x='{x}' y='{y}' class='m' font-size='11' letter-spacing='2.2' fill='{color or C['mute']}'>{esc(txt.upper())}</text>"

def save(name, content):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as fh:
        fh.write(content)
    print(f"  wrote assets/{name}  ({len(content)//1024} KB)")

# ---------------------------------------------------------------- data
API = "https://api.github.com/graphql"

def gql(token, query, variables):
    req = urllib.request.Request(API, data=json.dumps({"query": query, "variables": variables}).encode(),
                                 headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]

Q_COLL = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){createdAt
contributionsCollection(from:$from,to:$to){totalCommitContributions totalPullRequestContributions
contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

Q_LANG = """query($login:String!,$after:String){user(login:$login){repositories(first:100,after:$after,ownerAffiliations:OWNER,isFork:false){
pageInfo{hasNextPage endCursor} nodes{languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}}}}}"""

def iso(d): return d.strftime("%Y-%m-%dT%H:%M:%SZ")

def fetch_live(token, login):
    now = dt.datetime.now(dt.timezone.utc)
    jan1 = dt.datetime(now.year, 1, 1, tzinfo=dt.timezone.utc)
    year = gql(token, Q_COLL, {"login": login, "from": iso(jan1), "to": iso(now)})["user"]
    cc = year["contributionsCollection"]
    last = gql(token, Q_COLL, {"login": login, "from": iso(now - dt.timedelta(days=364)), "to": iso(now)})["user"]
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in last["contributionsCollection"]["contributionCalendar"]["weeks"]]
    # every day since the account was created, for streaks
    days = {}
    start = dt.datetime.fromisoformat(year["createdAt"].replace("Z", "+00:00"))
    s = start
    while s < now:
        e = min(s + dt.timedelta(days=365), now)
        u = gql(token, Q_COLL, {"login": login, "from": iso(s), "to": iso(e)})["user"]
        for w in u["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
        s = e
    # languages (aggregate only)
    langs, after = {}, None
    while True:
        r = gql(token, Q_LANG, {"login": login, "after": after})["user"]["repositories"]
        for n in r["nodes"]:
            edges = [e for e in n["languages"]["edges"] if e["node"]["name"] not in CFG["exclude_langs"]]
            repo_total = sum(e["size"] for e in edges)
            if not repo_total: continue
            # every repo gets an equal vote: add its language SHARES, not raw bytes,
            # so one repo full of big HTML/data files can't dominate the tile
            for e in edges:
                nm = e["node"]["name"]
                langs.setdefault(nm, [0, e["node"]["color"] or "#8a86a6"])[0] += e["size"] / repo_total
        if not r["pageInfo"]["hasNextPage"]: break
        after = r["pageInfo"]["endCursor"]
    return dict(year=now.year, total=cc["contributionCalendar"]["totalContributions"],
                commits=cc["totalCommitContributions"], prs=cc["totalPullRequestContributions"],
                weeks=weeks, days=days, langs=langs, today=now.date())

def pending_data():
    """No token yet: show honest placeholders, never invented numbers."""
    today = dt.date.today()
    return dict(pending=True, year=today.year, total=None, commits=None, prs=None,
                weeks=[[0] * 7 for _ in range(53)], days={}, langs={}, today=today)

def n(v): return "—" if v is None else f"{v:,}"

def streaks(days, today):
    if not days: return None, None
    cur = 0; d = today
    if days.get(d.isoformat(), 0) == 0:  # today not counted yet -> start from yesterday
        d -= dt.timedelta(days=1)
    while days.get(d.isoformat(), 0) > 0:
        cur += 1; d -= dt.timedelta(days=1)
    best = run = 0
    for k in sorted(days):
        run = run + 1 if days[k] > 0 else 0
        best = max(best, run)
    return cur, best

# ---------------------------------------------------------------- icons
ICONS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons.json")))
# brand colours that are too dark on the dark tiles
ICON_COLOR = {"Pandas": "#E70488", "NumPy": "#4DABCF", "Rust": "#DEA584", "Docker": "#2496ED", "LangChain": "#7FC8FF"}
# simple drawn icons for tools without a logo (24x24, stroked)
GLYPH = {
    "LLMs": ("M12 3l2.2 6.8L21 12l-6.8 2.2L12 21l-2.2-6.8L3 12l6.8-2.2z", "#d4ff4f"),
    "RAG": ("M5 3h9l5 5v13H5z M14 3v5h5 M8 13h8 M8 17h5", "#9d7bff"),
    "XGBoost": ("M12 4v5 M12 9l-6 6 M12 9l6 6 M6 15v4 M18 15v4 M12 4h0", "#40c4aa"),
    "SQL": ("M4 6c0 1.7 3.6 3 8 3s8-1.3 8-3-3.6-3-8-3-8 1.3-8 3v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6 M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3", "#4fa3ff"),
    "Power BI": ("M5 20v-7 M10 20V8 M15 20v-9 M20 20V4", "#F2C811"),
    "Excel": ("M3 4h18v16H3z M3 10h18 M3 15h18 M9 4v16", "#21A366"),
    "REST APIs": ("M8 3C6 3 5 4 5 6v3c0 1.2-.8 2.2-2 3 1.2.8 2 1.8 2 3v3c0 2 1 3 3 3 M16 3c2 0 3 1 3 3v3c0 1.2.8 2.2 2 3-1.2.8-2 1.8-2 3v3c0 2-1 3-3 3", "#ff9d5c"),
    "SEO": ("M10.5 3.5a7 7 0 1 0 0 14 7 7 0 0 0 0-14z M15.5 15.5L21 21 M7 12l2.5-2.5 2 2L14.5 8", "#5fd38d"),
    "Web Crawling": ("M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M3 12h18 M12 3c-2.8 2.5-4 5.5-4 9s1.2 6.5 4 9 M12 3c2.8 2.5 4 5.5 4 9s-1.2 6.5-4 9", "#7aa2ff"),
    "Web Tracking": ("M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9z M12 11v2", "#ff6b8b"),
    "Codex": ("M3 5h18v14H3z M7 10l3 2.5L7 15 M12.5 15H17", "#e6e6e6"),
    "Antigravity": ("M12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5z M2.5 12c0-2 4.3-3.6 9.5-3.6s9.5 1.6 9.5 3.6-4.3 3.6-9.5 3.6S2.5 14 2.5 12z", "#4285F4"),
}

def icon(name, x, y, size=16):
    sc = size / 24
    if name in ICONS:
        col = ICON_COLOR.get(name, ICONS[name]["color"])
        return f"<path transform='translate({x},{y}) scale({sc:.4f})' d='{ICONS[name]['path']}' fill='{col}'/>"
    if name in GLYPH:
        d, col = GLYPH[name]
        return (f"<path transform='translate({x},{y}) scale({sc:.4f})' d='{d}' fill='none' stroke='{col}' "
                f"stroke-width='2' stroke-linecap='round' stroke-linejoin='round'/>")
    return f"<circle cx='{x+size/2}' cy='{y+size/2}' r='{size/4}' fill='#9d7bff'/>"

# ---------------------------------------------------------------- tiles
def hero(data):
    h = 268; lw = 588
    name_size = 42
    while tw(CFG["name"] + ".", "UB", name_size) > lw - 56: name_size -= 1
    nm_w = tw(CFG["name"], "UB", name_size) - 1.5 * (len(CFG["name"]) - 1)
    left = (label(28, 40, "") +
            f"<circle cx='34' cy='36' r='4' fill='{C['lime']}' class='pulse'/>"
            f"<text x='48' y='40' class='m' font-size='11' letter-spacing='2.2' fill='{C['mute']}'>{esc(CFG['badge'])}</text>"
            f"<text x='28' y='{100+name_size*.15}' class='u' font-size='{name_size}' letter-spacing='-1.5' fill='{C['text']}'>{esc(CFG['name'])}</text>"
            f"<circle cx='{28+nm_w+name_size*.2}' cy='{100+name_size*.15-name_size*.1}' r='{name_size*.13}' fill='{C['lime']}' class='pulse'/>"
            f"<text x='28' y='150' class='t' font-size='19' font-weight='600' fill='{C['purple']}'>{esc(CFG['role'])}</text>"
            + "".join(f"<text x='28' y='{186+i*24}' class='t' font-size='15.5' fill='{C['sub']}'>{esc(t)}</text>" for i, t in enumerate(CFG["tagline"])))
    num = n(data["total"])
    ns = 60
    while tw(num, "UB", ns) > 300 - 52: ns -= 2
    right = (label(26, 40, f"contributions · {data['year']}", "#3c4a00") +
             f"<text x='26' y='{150}' class='u num' font-size='{ns}' letter-spacing='-3' fill='{C['ink']}'>{num}</text>"
             f"<text x='26' y='190' class='t' font-size='15' font-weight='600' fill='{C['ink']}'>{'first sync pending…' if data.get('pending') else 'mostly private, all real'}</text>"
             f"<text x='26' y='240' class='m' font-size='11' fill='#3c4a00'>counts only · repo names stay hidden</text>")
    body = (f"<defs><linearGradient id='hg' x1='0' y1='0' x2='1' y2='1'><stop offset='0' stop-color='#1d1a33'/><stop offset='1' stop-color='#14131c'/></linearGradient></defs>"
            + tile(0, 0, lw, h, grad="hg", inner=left) + tile(lw + 12, 0, W - lw - 12, h, fill=C["lime"], stroke=False, delay=.15, inner=right))
    css = ".pulse{animation:p 1.8s ease-in-out infinite}@keyframes p{50%{opacity:.25}}.num{animation:in .9s .35s cubic-bezier(.2,.8,.2,1) both}"
    save("hero.svg", svg(h, body, ("SG", "JB", "UB"), css))

def stats(data):
    cur, best = streaks(data["days"], data["today"])
    days_ = lambda v: "—" if v is None else f"{v} day" + ("" if v == 1 else "s")
    items = [("current streak", days_(cur), True), ("longest streak", days_(best), False),
             (f"commits · {data['year']}", n(data["commits"]), False), (f"pull requests · {data['year']}", n(data["prs"]), False)]
    h = 128; w = (W - 36) / 4; body = ""
    for i, (lab, val, flame) in enumerate(items):
        vs = 34
        while tw(val, "UB", vs) > w - 48: vs -= 1
        inner = label(24, 38, lab) + f"<text x='24' y='92' class='u' font-size='{vs}' letter-spacing='-1' fill='{C['lime'] if flame else C['text']}'>{esc(val)}</text>"
        if flame:
            inner += f"<circle cx='{w-26}' cy='34' r='5' fill='{C['lime']}' class='pulse'/>"
        body += tile(i * (w + 12), 0, w, h, delay=.1 * i, inner=inner)
    css = ".pulse{animation:p 1.4s ease-in-out infinite}@keyframes p{50%{opacity:.2;r:8px}}"
    save("stats.svg", svg(h, body, ("SG", "JB", "UB"), css))

def city_and_langs(data):
    h = 380; lw = 588
    weeks = data["weeks"][-53:]
    nz = sorted(c for wk in weeks for c in wk if c > 0) or [1]
    q = [nz[int(len(nz) * p)] for p in (.25, .5, .75)]
    def lvl(c): return 0 if c == 0 else 1 if c <= q[0] else 2 if c <= q[1] else 3 if c <= q[2] else 4
    top = ["#2a2440", "#3d2f7a", "#6a4cd6", "#9d7bff", "#d4ff4f"]
    sd1 = ["#1c182c", "#2a2058", "#4a35a0", "#7457d9", "#a4cc2a"]
    sd2 = ["#151222", "#211a45", "#3a2a80", "#5d45b8", "#86a91e"]
    s = 9.0; mx = max(nz)
    bars = []
    for wi, wk in enumerate(weeks):
        for di, c in enumerate(wk):
            L = lvl(c); hh = 2 if c == 0 else 6 + 40 * math.sqrt(c / mx)
            x = (wi - di) * s; y = (wi + di) * s * .5
            bars.append(
                f"<g class='bar' style='animation-delay:{.4 + wi*.025:.3f}s'>"
                f"<polygon points='{x:.1f},{y-hh:.1f} {x+s:.1f},{y+s*.5-hh:.1f} {x:.1f},{y+s-hh:.1f} {x-s:.1f},{y+s*.5-hh:.1f}' fill='{top[L]}'/>"
                f"<polygon points='{x-s:.1f},{y+s*.5-hh:.1f} {x:.1f},{y+s-hh:.1f} {x:.1f},{y+s:.1f} {x-s:.1f},{y+s*.5:.1f}' fill='{sd1[L]}'/>"
                f"<polygon points='{x:.1f},{y+s-hh:.1f} {x+s:.1f},{y+s*.5-hh:.1f} {x+s:.1f},{y+s*.5:.1f} {x:.1f},{y+s:.1f}' fill='{sd2[L]}'/></g>")
    # bounds: x in [-6s-s, 53s+s], y in [-46, (53+6)s/2+s]
    minx, maxx = -7 * s, len(weeks) * s + s
    miny, maxy = -48, (len(weeks) + 6) * s * .5 + s
    sc = min((lw - 48) / (maxx - minx), (h - 110) / (maxy - miny))
    ox = 24 + ((lw - 48) - (maxx - minx) * sc) / 2 - minx * sc
    oy = 70 - miny * sc
    legend = "".join(f"<rect x='{lw-150+i*16}' y='{h-36}' width='11' height='11' rx='2' fill='{top[i]}'/>" for i in range(5))
    leftin = (label(24, 38, f"{data['year']} in 3D · last 365 days") +
              f"<g transform='translate({ox:.1f},{oy:.1f}) scale({sc:.3f})'>{''.join(bars)}</g>" +
              f"<text x='{lw-190}' y='{h-26}' class='m' font-size='10' fill='{C['mute']}'>less</text>{legend}"
              f"<text x='{lw-68}' y='{h-26}' class='m' font-size='10' fill='{C['mute']}'>more</text>"
              f"<text x='24' y='{h-26}' class='m' font-size='10' fill='{C['mute']}'>private work = counts only</text>")
    # languages
    tot = sum(v[0] for v in data["langs"].values()) or 1
    top6 = [kv for kv in sorted(data["langs"].items(), key=lambda kv: -kv[1][0]) if kv[1][0] / tot >= .005][:6]
    rw = W - lw - 12
    seg, x0, rows = "", 24, ""
    barw = rw - 48
    for i, (nm, (sz, col)) in enumerate(top6):
        pw = barw * sz / sum(v[1][0] for v in top6)
        seg += f"<rect x='{x0:.1f}' y='62' width='{max(pw-2,1):.1f}' height='10' rx='3' fill='{col}'/>"
        x0 += pw
        y = 112 + i * 40
        rows += (f"<g class='in' style='animation-delay:{.5+i*.08:.2f}s'><circle cx='30' cy='{y-5}' r='5' fill='{col}'/>"
                 f"<text x='44' y='{y}' class='t' font-size='15' fill='{C['text']}'>{esc(nm)}</text>"
                 f"<text x='{rw-24}' y='{y}' text-anchor='end' class='m' font-size='13' fill='{C['mute']}'>{100*sz/tot:.1f}%</text>"
                 f"<rect x='44' y='{y+9}' width='{(rw-68)*sz/top6[0][1][0]:.1f}' height='3' rx='1.5' fill='{col}' opacity='.5' class='grow' style='animation-delay:{.6+i*.08:.2f}s'/></g>")
    if not top6:
        rows = f"<text x='24' y='120' class='t' font-size='15' fill='{C['mute']}'>syncing from your repos…</text>"
    rightin = label(24, 38, "top languages · per repo") + f"<g class='grow' style='animation-delay:.4s'>{seg}</g>" + rows
    if data.get("pending"):
        leftin += f"<text x='{lw/2}' y='{h/2+10}' text-anchor='middle' class='m' font-size='13' fill='{C['sub']}'>first sync pending, real data arrives after the workflow runs</text>"
    body = tile(0, 0, lw, h, inner=leftin, delay=.05) + tile(lw + 12, 0, rw, h, inner=rightin, delay=.15)
    css = (".bar{transform-box:fill-box;transform-origin:50% 100%;animation:rise .8s cubic-bezier(.2,.9,.3,1.2) both}"
           "@keyframes rise{from{transform:scaleY(0)}to{transform:scaleY(1)}}"
           ".grow{transform-box:fill-box;transform-origin:0 50%;animation:g 1s cubic-bezier(.2,.8,.2,1) both}@keyframes g{from{transform:scaleX(0)}}")
    save("city.svg", svg(h, body, ("SG", "JB"), css))

def stack():
    pad = 24; x0 = 160; y = 64; rows = []; k = 0
    for grp, items in CFG["stack"]:
        x = x0; line = [f"<text x='{pad}' y='{y+20}' class='m' font-size='11' letter-spacing='2' fill='{C['purple']}'>{esc(grp)}</text>"]
        for it in items:
            cw = tw(it, "SG", 14) + 24 + 22
            if x + cw > W - pad:
                x = x0; y += 38
            line.append(f"<g class='pop' style='animation-delay:{.3+k*.035:.3f}s'><rect x='{x}' y='{y}' width='{cw:.1f}' height='30' rx='9' fill='{C['chip']}' stroke='{C['chipline']}'/>"
                        + icon(it, x + 11, y + 7) + f"<text x='{x+34}' y='{y+20}' class='t' font-size='14' fill='#ddd8ff'>{esc(it)}</text></g>")
            x += cw + 8; k += 1
        rows.append("".join(line)); y += 46
    h = y + 6
    inner = label(pad, 38, "stack") + "".join(rows)
    css = ".pop{opacity:0;animation:pop .5s cubic-bezier(.2,.9,.3,1.3) forwards}@keyframes pop{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}"
    save("stack.svg", svg(h, tile(0, 0, W, h, inner=inner), ("SG", "JB"), css))

def quotes():
    h = 96; n = len(CFG["quotes"]); T = 6 * n; css = []; body = []
    for i, qt in enumerate(CFG["quotes"]):
        st = i / n * 100; en = (i + 1) / n * 100
        css.append(f"@keyframes q{i}{{0%{{opacity:{1 if i==0 else 0}}}{max(st-.01,0):.2f}%{{opacity:{1 if i==0 else 0}}}{st+3:.2f}%{{opacity:1}}{en-3:.2f}%{{opacity:1}}{en:.2f}%,100%{{opacity:0}}}}"
                   if i else f"@keyframes q0{{0%,{en-3:.2f}%{{opacity:1}}{en:.2f}%,97%{{opacity:0}}100%{{opacity:1}}}}")
        css.append(f".q{i}{{animation:q{i} {T}s linear infinite}}")
        fs = 19
        while tw(qt, "SG", fs) > W - 140: fs -= .5
        body.append(f"<text class='q{i} t' x='{W/2}' y='60' text-anchor='middle' font-size='{fs}' fill='{C['text']}'>{esc(qt)}</text>")
    inner = (f"<text x='30' y='70' class='u' font-size='54' fill='{C['lime']}'>“</text>" + "".join(body))
    save("quote.svg", svg(h, tile(0, 0, W, h, inner=inner), ("SG", "UB"), "".join(css)))

def buttons():
    bw, bh = 168, 48
    spec = [("linkedin", "LinkedIn ↗", C["purple"], "#111"), ("email", "Email ↗", C["chip"], C["text"]),
            ("huggingface", "Hugging Face ↗", C["chip"], C["text"]), ("portfolio", "Portfolio ↗", C["chip"], C["text"]),
            ("resume", "Resume ↗", C["lime"], "#111")]
    for i, (fn, txt, bg, fg) in enumerate(spec):
        fs = 15
        b = (f"<svg xmlns='http://www.w3.org/2000/svg' width='{bw}' height='{bh}' viewBox='0 0 {bw} {bh}'><style>{fontcss('SG6')}"
             f".b{{animation:in .6s {i*.08:.2f}s cubic-bezier(.2,.8,.2,1) both}}@keyframes in{{from{{opacity:0;transform:translateY(8px)}}}}</style>"
             f"<g class='b'><rect x='.5' y='.5' width='{bw-1}' height='{bh-1}' rx='13' fill='{bg}' stroke='{C['chipline'] if bg==C['chip'] else bg}'/>"
             f"<text x='{bw/2}' y='{bh/2+5.5}' text-anchor='middle' font-family=\"SG6,'Segoe UI',Arial,sans-serif\" font-size='{fs}' font-weight='600' fill='{fg}'>{esc(txt)}</text></g></svg>")
        save(f"btn-{fn}.svg", b)

def main():
    token = os.environ.get("PROFILE_TOKEN")
    if token:
        print("live mode: fetching stats for", CFG["login"])
        data = fetch_live(token, CFG["login"])
    else:
        print("no PROFILE_TOKEN: writing 'sync pending' placeholders (no invented numbers)")
        data = pending_data()
    hero(data); stats(data); city_and_langs(data); stack(); quotes(); buttons()

if __name__ == "__main__":
    main()