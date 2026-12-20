#!/usr/bin/env python3
"""Render the animated profile SVGs in assets/ from live GitHub data.

Standard library only. Run from the repo root:

    GITHUB_TOKEN=... python3 tools/build_cards.py

Without a token the script still works, but the contribution calendar
(GraphQL) is skipped and the REST API rate limit is low.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import random
import urllib.request
from pathlib import Path

USER = os.environ.get("PROFILE_USER", "yousefJooX")
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

# ---------------------------------------------------------------- content
ROLE = "IoT & AI Developer @ VoltX"
SCHOOL = "CS · Robotics & AI · Helwan National University"
TAGLINE = "Computer vision that runs in real time · RAG in Arabic and English · ESP32 + ML"
LOCATION = "CAIRO, EG · 30.04°N 31.24°E"

FEATURED = [
    ("finger_frame_filters", "Finger-Frame Portal Filters",
     "A two-hand 'frame' gesture applies 8 live filters. Colour mapping cut from 17.3 ms to 0.5 ms."),
    ("studyhub", "StudyHub · مساحتي",
     "Self-hosted, Arabic-first study workspace used by classmates: PWA, Web Push, MCP server."),
    ("egyptian-personal-status-rag", "Egyptian Personal-Status RAG",
     "Arabic legal Q&A that cites the article number, refuses when unsure, and benchmarks dense, BM25 and hybrid retrieval."),
    ("Telecom_Rag_test", "Telecom RAG API",
     "Production-style RAG backend with switchable LLMs, FAISS retrieval and cost tracking."),
    ("smart-parking-esp32", "Smart Parking System",
     "8 FreeRTOS tasks across both ESP32 cores, a web dashboard and a Telegram bot."),
    ("-Build-an-LLM-from-Scratch-with-Pytorch", "LLM from Scratch",
     "Learning in public: every course section rewritten as notes and re-implemented in PyTorch notebooks."),
]

STACK = [
    ("COMPUTER VISION", "#22D3EE", [("PyTorch", 88), ("OpenCV", 90), ("MediaPipe", 85), ("YOLOv11", 82)]),
    ("NLP · RAG · LLMs", "#A78BFA", [("Transformers", 80), ("LangChain", 78), ("FAISS", 75), ("FastAPI", 84)]),
    ("EMBEDDED · IoT", "#FFB547", [("ESP32", 86), ("FreeRTOS", 80), ("C / C++", 84), ("ROS 2", 62)]),
    ("TOOLING", "#10B981", [("Python", 92), ("Linux", 88), ("n8n", 85), ("Git", 86)]),
]

NOW = [
    ("building", "Arabic dialect → MSA rewriting (NLP course project)"),
    ("learning", "Building an LLM from scratch in PyTorch"),
    ("leading", "Story-captioning research with a YOLOv11 hallucination check"),
    ("open to", "Internships in computer vision, RAG and embedded AI"),
]

# ---------------------------------------------------------------- palette
BG0, BG1 = "#0d1424", "#060a14"
TEXT, MUTED, DIM, LINE = "#F8FAFC", "#94A3B8", "#64748B", "#1e293b"
AMBER, CYAN, VIOLET, GREEN, ROSE = "#FFB547", "#22D3EE", "#A78BFA", "#10B981", "#FB7185"
LANG_COLORS = {
    "Python": "#3572A5", "Jupyter Notebook": "#DA5B0B", "JavaScript": "#f1e05a", "HTML": "#e34c26",
    "C++": "#f34b7d", "C": "#555555", "CSS": "#563d7c", "TypeScript": "#3178c6", "Shell": "#89e051",
}
SANS = "-apple-system,'Segoe UI','Inter','Noto Sans','Noto Sans Arabic',Helvetica,Arial,sans-serif"
MONO = "'JetBrains Mono','SF Mono',Menlo,Consolas,'DejaVu Sans Mono',monospace"


# ---------------------------------------------------------------- github
def api(path: str, method: str = "GET", body: dict | None = None):
    url = path if path.startswith("http") else f"https://api.github.com/{path.lstrip('/')}"
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body else None)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "profile-card-builder")
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch() -> dict:
    data: dict = {"user": api(f"users/{USER}")}
    repos, page = [], 1
    while True:
        chunk = api(f"users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1
    data["repos"] = [r for r in repos if not r["fork"]]
    try:
        data["merged_prs"] = api(f"search/issues?q=author:{USER}+is:pr+is:merged&per_page=1")["total_count"]
    except Exception:
        data["merged_prs"] = 0
    try:
        ev = api(f"users/{USER}/events/public?per_page=60")
        data["events"] = sorted(ev, key=lambda e: e["created_at"], reverse=True)
    except Exception:
        data["events"] = []
    data["calendar"] = None
    if TOKEN:
        q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
               totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
        try:
            res = api("graphql", "POST", {"query": q, "variables": {"u": USER}})
            data["calendar"] = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        except Exception as exc:  # keep going without the calendar
            print("calendar skipped:", exc)
    return data


# ---------------------------------------------------------------- helpers
def esc(s) -> str:
    return html.escape(str(s), quote=True)


def wrap(text: str, width: int) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        if len(cur) + len(word) + (1 if cur else 0) > width:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}" if cur else word
    if cur:
        lines.append(cur)
    return lines


def ago(iso: str) -> str:
    t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    s = (dt.datetime.now(dt.timezone.utc) - t).total_seconds()
    for unit, n in (("d", 86400), ("h", 3600), ("m", 60)):
        if s >= n:
            return f"{int(s // n)}{unit} ago"
    return "just now"


def compact(n: int) -> str:
    return f"{n/1000:.1f}k" if n >= 1000 else str(n)


COMMON_CSS = f"""
  .t {{ font-family:{SANS}; fill:{TEXT}; }}
  .m {{ font-family:{MONO}; }}
  .pulse {{ animation: pulse 3.4s ease-in-out infinite; }}
  @keyframes pulse {{ 0%,100% {{ stroke-opacity:.3; }} 50% {{ stroke-opacity:.95; }} }}
  .tw {{ animation: tw 2.8s ease-in-out infinite; }}
  @keyframes tw {{ 0%,100% {{ opacity:1; }} 50% {{ opacity:.25; }} }}
  .sweep {{ animation: sweep 6s ease-in-out infinite; }}
  @keyframes sweep {{ 0% {{ transform:translateX(-200px); }} 60%,100% {{ transform:translateX(1200px); }} }}
  .flow {{ stroke-dasharray: 10 90; animation: flow 3.6s linear infinite; }}
  @keyframes flow {{ from {{ stroke-dashoffset: 100; }} to {{ stroke-dashoffset: 0; }} }}
  .spin {{ transform-box: fill-box; transform-origin: center; animation: spin 24s linear infinite; }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
"""


def svg(w: int, h: int, body: str, extra_css: str = "", defs: str = "") -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>
  <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{CYAN}"/><stop offset=".5" stop-color="{VIOLET}"/><stop offset="1" stop-color="{AMBER}"/></linearGradient>
  <linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
  {defs}
  <style>{COMMON_CSS}{extra_css}</style>
</defs>
{body}
</svg>
"""


def frame(w: int, h: int, stroke: str = CYAN, rx: int = 14, bar: bool = True) -> str:
    return f"""<clipPath id="clip"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>
<g clip-path="url(#clip)">
  <rect width="{w}" height="{h}" fill="url(#bg)"/>
  {f'<rect width="{w}" height="3" fill="url(#accent)"/>' if bar else ''}
  <rect width="140" height="{h}" fill="url(#sheen)" class="sweep"/>
</g>
<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="{rx-.5}" fill="none" stroke="{stroke}" stroke-width="1.2" class="pulse"/>"""


def stars_field(w: int, h: int, n: int, seed: int) -> str:
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        x, y, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.choice([.6, .8, 1, 1.3])
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#fff" opacity="{rnd.uniform(.15,.6):.2f}" '
                   f'class="tw" style="animation-delay:{rnd.uniform(0,3):.2f}s"/>')
    return "".join(out)


def neural_net(cx: float, cy: float, scale: float = 1.0) -> str:
    """A small animated network: 3 → 5 → 5 → 2 nodes with signals flowing."""
    layers = [3, 5, 5, 2]
    gap_x, gap_y = 78 * scale, 34 * scale
    cols = []
    for li, n in enumerate(layers):
        x = cx + (li - (len(layers) - 1) / 2) * gap_x
        cols.append([(x, cy + (j - (n - 1) / 2) * gap_y) for j in range(n)])
    colors = [CYAN, VIOLET, VIOLET, AMBER]
    edges, flows, nodes = [], [], []
    rnd = random.Random(7)
    for li in range(len(cols) - 1):
        for a in cols[li]:
            for b in cols[li + 1]:
                d = f"M{a[0]:.1f} {a[1]:.1f} L{b[0]:.1f} {b[1]:.1f}"
                edges.append(f'<path d="{d}" stroke="{LINE}" stroke-width="1"/>')
                if rnd.random() < .45:
                    flows.append(f'<path d="{d}" stroke="{colors[li+1]}" stroke-width="1.6" pathLength="100" '
                                 f'class="flow" style="animation-delay:{rnd.uniform(0,3.6):.2f}s" fill="none"/>')
    for li, col in enumerate(cols):
        for (x, y) in col:
            nodes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{9*scale:.1f}" fill="{BG1}" stroke="{colors[li]}" stroke-width="1.4"/>'
                         f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{3*scale:.1f}" fill="{colors[li]}" class="tw" '
                         f'style="animation-delay:{rnd.uniform(0,2.8):.2f}s"/>')
    return "".join(edges + flows + nodes)


def section_title(num: str, title: str) -> str:
    return f'{num} · {title}'


# ---------------------------------------------------------------- cards
def banner(d: dict) -> str:
    W, H = 1000, 280
    name = d["user"].get("name") or USER
    bio = d["user"].get("bio") or ""
    bio = bio.replace(":sparkles:", "").strip()
    body = f"""{frame(W, H, CYAN)}
<g clip-path="url(#clip)">{stars_field(W, H, 70, 3)}
  <circle cx="780" cy="140" r="170" fill="url(#neb)"/>
  <circle cx="780" cy="140" r="128" fill="none" stroke="{CYAN}" stroke-opacity=".22" stroke-dasharray="2 6" class="spin"/>
  {neural_net(780, 140, 1.0)}
</g>
<text x="48" y="70" class="m" font-size="13" fill="{AMBER}" letter-spacing="3">// HELLO, WORLD — I'M</text>
<text x="46" y="122" class="t" font-size="46" font-weight="800" letter-spacing="-1">{esc(name)}</text>
<text x="48" y="156" class="t" font-size="18" font-weight="600" fill="{CYAN}" style="fill:{CYAN}">{esc(ROLE)}</text>
<text x="48" y="182" class="t" font-size="14" fill="{MUTED}" style="fill:{MUTED}">{esc(SCHOOL)}</text>
<rect x="48" y="204" width="420" height="1" fill="url(#accent)" opacity=".7"/>
<text x="48" y="232" class="m" font-size="12" fill="{DIM}">@{esc(USER)} · {esc(LOCATION)}</text>
{f'<text x="468" y="258" class="t" font-size="14" fill="{AMBER}" style="fill:{AMBER}" direction="rtl" text-anchor="end">{esc(bio)}</text>' if bio else ''}
"""
    neb = f"""<radialGradient id="neb"><stop offset="0" stop-color="{VIOLET}" stop-opacity=".22"/>
      <stop offset=".6" stop-color="{CYAN}" stop-opacity=".06"/><stop offset="1" stop-color="{BG1}" stop-opacity="0"/></radialGradient>"""
    return svg(W, H, body, defs=neb)


def telemetry_bar(d: dict) -> str:
    W, H = 1000, 40
    body = f"""{frame(W, H, LINE, rx=8, bar=False)}
<circle cx="24" cy="20" r="3.2" fill="{GREEN}" class="tw"/>
<text x="36" y="24" class="m" font-size="10.5" fill="{MUTED}" letter-spacing="1.4"><tspan fill="{GREEN}" font-weight="700">ONLINE</tspan> · ROBOTICS · COMPUTER VISION · ARABIC NLP · EMBEDDED AI</text>
<circle cx="700" cy="20" r="3" fill="{AMBER}" class="tw" style="animation-delay:1.2s"/>
<text x="712" y="24" class="m" font-size="10.5" fill="{MUTED}" letter-spacing="1.4"><tspan fill="{AMBER}" font-weight="700">{esc(LOCATION)}</tspan></text>"""
    return svg(W, H, body)


def hero_stats(d: dict) -> str:
    W, H = 1000, 150
    cal = d["calendar"]
    stars = sum(r["stargazers_count"] for r in d["repos"])
    items = [
        ("CONTRIBUTIONS", compact(cal["totalContributions"]) if cal else "—", "last 12 months", CYAN),
        ("REPOSITORIES", str(d["user"]["public_repos"]), "public & original", VIOLET),
        ("STARS EARNED", str(stars), "across all repos", AMBER),
        ("MERGED PRs", str(d["merged_prs"]), "pull requests landed", GREEN),
    ]
    cards = []
    for i, (label, value, sub, c) in enumerate(items):
        x = 8 + i * 248
        cards.append(f"""<g transform="translate({x},8)">
  <rect width="236" height="134" rx="14" fill="url(#bg)" stroke="{c}" stroke-opacity=".5" class="pulse" style="animation-delay:{i*.5}s"/>
  <circle cx="206" cy="30" r="14" fill="none" stroke="{c}" stroke-opacity=".35" stroke-dasharray="2 4" class="spin"/>
  <circle cx="206" cy="30" r="3" fill="{c}" class="tw"/>
  <text x="22" y="36" class="m" font-size="11" font-weight="700" letter-spacing="2.5" fill="{c}">{label}</text>
  <text x="20" y="94" class="t" font-size="48" font-weight="800" letter-spacing="-1">{esc(value)}</text>
  <text x="22" y="118" class="m" font-size="10" fill="{DIM}" letter-spacing="1">{esc(sub)}</text>
</g>""")
    return svg(W, H, "".join(cards))


def stack_matrix(d: dict) -> str:
    W, H = 1000, 236
    cols = []
    for i, (title, c, skills) in enumerate(STACK):
        x = 8 + i * 248
        rows = []
        for j, (name, lvl) in enumerate(skills):
            y = 64 + j * 40
            bw = 196 * lvl / 100
            rows.append(f"""<text x="20" y="{y}" class="t" font-size="13" fill="{TEXT}">{esc(name)}</text>
  <rect x="20" y="{y+9}" width="196" height="5" rx="2.5" fill="{LINE}"/>
  <rect x="20" y="{y+9}" width="{bw:.0f}" height="5" rx="2.5" fill="{c}">
    <animate attributeName="width" from="0" to="{bw:.0f}" dur="1.4s" begin="{j*.15:.2f}s" fill="freeze"/></rect>""")
        cols.append(f"""<g transform="translate({x},8)">
  <rect width="236" height="220" rx="14" fill="url(#bg)" stroke="{c}" stroke-opacity=".45" class="pulse" style="animation-delay:{i*.6}s"/>
  <rect x="0" y="0" width="236" height="3" rx="1.5" fill="{c}" opacity=".8"/>
  <text x="20" y="34" class="m" font-size="11" font-weight="700" letter-spacing="2" fill="{c}">{esc(title)}</text>
  {''.join(rows)}
</g>""")
    return svg(W, H, "".join(cols))


def terminal(d: dict) -> str:
    W, H = 1000, 300
    u = d["user"]
    langs: dict[str, int] = {}
    for r in d["repos"]:
        if r["language"]:
            langs[r["language"]] = langs.get(r["language"], 0) + 1
    top = ", ".join(k for k, _ in sorted(langs.items(), key=lambda kv: -kv[1])[:3])
    since = u["created_at"][:4]
    info = [
        ("user", f"{USER}@cachyos"),
        ("role", ROLE),
        ("study", "Robotics & AI · final year (2026)"),
        ("os", "CachyOS · zsh · Neovim"),
        ("gpu", "RTX 4050 · CUDA"),
        ("langs", top or "Python"),
        ("since", f"GitHub member since {since}"),
        ("motto", "من بغى الدح ما يقول أح"),
    ]
    lines = []
    for i, (k, v) in enumerate(info):
        y = 92 + i * 22
        rtl = ' direction="rtl" unicode-bidi="embed"' if k == "motto" else ""
        lines.append(f'<text x="392" y="{y}" class="m" font-size="13"><tspan fill="{AMBER}" font-weight="700">{k:<6}</tspan>'
                     f'<tspan fill="{DIM}">  ›  </tspan><tspan fill="{TEXT}"{rtl}>{esc(v)}</tspan></text>')
    # a small robot face drawn in lines, the "logo" of this neofetch
    robot = f"""<g transform="translate(70,70)" stroke-linecap="round">
  <line x1="120" y1="0" x2="120" y2="22" stroke="{AMBER}" stroke-width="2"/>
  <circle cx="120" cy="0" r="5" fill="{AMBER}" class="tw"/>
  <rect x="40" y="22" width="160" height="120" rx="22" fill="none" stroke="{CYAN}" stroke-width="2"/>
  <rect x="62" y="48" width="116" height="52" rx="12" fill="{BG1}" stroke="{VIOLET}" stroke-width="1.5"/>
  <circle cx="94" cy="74" r="9" fill="{CYAN}"><animate attributeName="r" values="9;9;1;9;9" keyTimes="0;.46;.5;.54;1" dur="4s" repeatCount="indefinite"/></circle>
  <circle cx="146" cy="74" r="9" fill="{CYAN}"><animate attributeName="r" values="9;9;1;9;9" keyTimes="0;.46;.5;.54;1" dur="4s" repeatCount="indefinite"/></circle>
  <path d="M96 118 Q120 130 144 118" fill="none" stroke="{AMBER}" stroke-width="2"/>
  <line x1="28" y1="70" x2="40" y2="70" stroke="{CYAN}" stroke-width="2"/><line x1="200" y1="70" x2="212" y2="70" stroke="{CYAN}" stroke-width="2"/>
  <rect x="20" y="58" width="8" height="24" rx="3" fill="{VIOLET}"/><rect x="212" y="58" width="8" height="24" rx="3" fill="{VIOLET}"/>
  <text x="120" y="176" class="m" font-size="11" fill="{DIM}" text-anchor="middle" letter-spacing="2">BOOTING… OK</text>
</g>"""
    palette = "".join(f'<rect x="{392 + i*26}" y="{272}" width="20" height="10" rx="2" fill="{c}"/>'
                      for i, c in enumerate([CYAN, VIOLET, AMBER, GREEN, ROSE, MUTED, TEXT]))
    body = f"""{frame(W, H, LINE, bar=False)}
<rect width="{W}" height="34" fill="#0b1120" clip-path="url(#clip)"/>
<circle cx="22" cy="17" r="5.5" fill="#ff5f57"/><circle cx="40" cy="17" r="5.5" fill="#febc2e"/><circle cx="58" cy="17" r="5.5" fill="#28c840"/>
<text x="500" y="21" class="m" font-size="11.5" fill="{DIM}" text-anchor="middle">{esc(USER)}@cachyos: ~ — fastfetch</text>
<text x="392" y="62" class="m" font-size="13" fill="{GREEN}">❯ <tspan fill="{TEXT}">fastfetch --profile</tspan><tspan fill="{CYAN}" class="tw"> ▌</tspan></text>
{robot}{''.join(lines)}{palette}"""
    return svg(W, H, body)


def project_card(d: dict, repo_name: str, title: str, desc: str, idx: int) -> str:
    W, H = 490, 170
    repo = next((r for r in d["repos"] if r["name"] == repo_name), {})
    lang = repo.get("language") or "—"
    lc = LANG_COLORS.get(lang, MUTED)
    stars, forks = repo.get("stargazers_count", 0), repo.get("forks_count", 0)
    accent = [CYAN, VIOLET, AMBER, GREEN, ROSE, CYAN][idx % 6]
    desc_lines = wrap(desc, 46)[:3]
    rnd = random.Random(idx * 11 + 5)
    base = rnd.uniform(0, 2 * math.pi)
    pts = []
    for k in range(5):
        a, rad = base + k * 2 * math.pi / 5 + rnd.uniform(-.35, .35), rnd.uniform(20, 36)
        pts.append((rad * math.cos(a), rad * math.sin(a)))
    poly = " ".join(f"{x:.0f},{y:.0f}" for x, y in pts)
    deco = f"""<g transform="translate(418,88)">
  <circle r="48" fill="none" stroke="{accent}" stroke-opacity=".25" stroke-dasharray="2 5" class="spin"/>
  <polygon points="{poly}" fill="none" stroke="{accent}" stroke-opacity=".55" stroke-width="1.2"/>
  <polygon points="{poly}" fill="none" stroke="#fff" stroke-width="1.6" pathLength="100" class="flow"/>
  {''.join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="2.5" fill="{accent}" class="tw" style="animation-delay:{i*.5}s"/>' for i, (x, y) in enumerate(pts))}
</g>"""
    text = "".join(f'<text x="22" y="{70 + i*20}" class="t" font-size="13" fill="{MUTED}" style="fill:{MUTED}">{esc(l)}</text>'
                   for i, l in enumerate(desc_lines))
    body = f"""{frame(W, H, accent)}
<g clip-path="url(#clip)">{deco}</g>
<text x="22" y="42" class="t" font-size="19" font-weight="700">{esc(title)}</text>
{text}
<circle cx="28" cy="146" r="5" fill="{lc}"/>
<text x="40" y="150" class="m" font-size="11.5" fill="{TEXT}">{esc(lang)}</text>
<text x="190" y="150" class="m" font-size="11.5" fill="{AMBER}">★ {stars}</text>
<text x="250" y="150" class="m" font-size="11.5" fill="{MUTED}">⑂ {forks}</text>"""
    return svg(W, H, body)


def languages_activity(d: dict) -> str:
    W, H = 1000, 270
    langs: dict[str, int] = {}
    for r in d["repos"]:
        if r["language"]:
            langs[r["language"]] = langs.get(r["language"], 0) + 1
    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: -kv[1])[:6]
    # stacked bar + legend (left panel)
    bar, x = [], 24.0
    for name, v in top:
        w = 440 * v / total
        bar.append(f'<rect x="{x:.1f}" y="66" width="{max(w-2,1):.1f}" height="10" rx="3" fill="{LANG_COLORS.get(name, MUTED)}"/>')
        x += w
    legend = []
    for i, (name, v) in enumerate(top):
        cx, cy = 24 + (i % 2) * 230, 112 + (i // 2) * 30
        legend.append(f'<circle cx="{cx+5}" cy="{cy-4}" r="5" fill="{LANG_COLORS.get(name, MUTED)}"/>'
                      f'<text x="{cx+18}" y="{cy}" class="t" font-size="13">{esc(name)}</text>'
                      f'<text x="{cx+200}" y="{cy}" class="m" font-size="12" fill="{DIM}" text-anchor="end">{100*v/total:.1f}%</text>')
    # recent activity (right panel)
    acts = []
    for e in d["events"]:
        repo = e["repo"]["name"].split("/")[-1]
        t, p = e["type"], e.get("payload", {})
        if t == "PushEvent":
            n = p.get("size") or len(p.get("commits", [])) or 1
            msg, c = f"pushed {n} commit{'s' if n != 1 else ''} to {repo}", GREEN
        elif t == "PullRequestEvent":
            msg, c = f"{p.get('action', 'opened')} a PR in {repo}", VIOLET
        elif t == "CreateEvent":
            msg, c = f"created {p.get('ref_type', 'repo')} in {repo}", CYAN
        elif t == "WatchEvent":
            msg, c = f"starred {repo}", AMBER
        elif t == "IssuesEvent":
            msg, c = f"{p.get('action', 'opened')} an issue in {repo}", ROSE
        else:
            continue
        if any(a[0] == msg for a in acts):
            continue
        acts.append((msg, c, ago(e["created_at"])))
        if len(acts) == 6:
            break
    rows = []
    for i, (msg, c, when) in enumerate(acts):
        y = 76 + i * 30
        msg = msg if len(msg) <= 44 else msg[:43] + "…"
        rows.append(f'<circle cx="530" cy="{y-4}" r="4" fill="{c}" class="tw" style="animation-delay:{i*.4}s"/>'
                    f'<text x="546" y="{y}" class="t" font-size="13">{esc(msg)}</text>'
                    f'<text x="976" y="{y}" class="m" font-size="11" fill="{DIM}" text-anchor="end">{when}</text>')
    if not rows:
        rows.append(f'<text x="530" y="80" class="m" font-size="12" fill="{DIM}">no public activity in the last 90 days</text>')
    body = f"""{frame(W, H, VIOLET)}
<line x1="500" y1="24" x2="500" y2="{H-24}" stroke="{LINE}"/>
<text x="24" y="42" class="m" font-size="11" font-weight="700" letter-spacing="2.5" fill="{CYAN}">LANGUAGE MATRIX</text>
<text x="530" y="42" class="m" font-size="11" font-weight="700" letter-spacing="2.5" fill="{VIOLET}">RECENT ACTIVITY</text>
{''.join(bar)}{''.join(legend)}{''.join(rows)}
<text x="24" y="{H-20}" class="m" font-size="10" fill="{DIM}">updated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC · share of original repos by main language</text>"""
    return svg(W, H, body)


def contribution_pulse(d: dict) -> str:
    W, H = 1000, 210
    cal = d["calendar"]
    weeks = [sum(day["contributionCount"] for day in w["contributionDays"]) for w in cal["weeks"]] if cal else [0] * 52
    weeks = weeks[-52:]
    mx = max(weeks) or 1
    x0, x1, y0, y1 = 30, 970, 168, 58
    pts = [(x0 + (x1 - x0) * i / (len(weeks) - 1), y0 - (y0 - y1) * v / mx) for i, v in enumerate(weeks)]
    line = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    area = line + f" L{x1} {y0} L{x0} {y0} Z"
    peak_i = max(range(len(weeks)), key=lambda i: weeks[i])
    px, py = pts[peak_i]
    grid = "".join(f'<line x1="{x0}" y1="{y0 - (y0-y1)*k/4:.1f}" x2="{x1}" y2="{y0 - (y0-y1)*k/4:.1f}" stroke="{LINE}" stroke-dasharray="2 4"/>'
                   for k in range(1, 5))
    total = cal["totalContributions"] if cal else 0
    streak = 0
    if cal:
        days = [day["contributionCount"] for w in cal["weeks"] for day in w["contributionDays"]]
        if days and days[-1] == 0:
            days = days[:-1]  # today isn't over yet
        for c in reversed(days):
            if c == 0:
                break
            streak += 1
    defs = f"""<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CYAN}" stop-opacity=".35"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></linearGradient>"""
    body = f"""{frame(W, H, CYAN)}
<text x="30" y="40" class="m" font-size="11" font-weight="700" letter-spacing="2.5" fill="{CYAN}">CONTRIBUTION PULSE · 52 WEEKS</text>
<text x="970" y="40" class="m" font-size="11" fill="{MUTED}" text-anchor="end"><tspan fill="{TEXT}" font-weight="700">{total}</tspan> total · <tspan fill="{AMBER}" font-weight="700">{streak}</tspan>-day streak · peak <tspan fill="{GREEN}" font-weight="700">{weeks[peak_i]}</tspan>/wk</text>
{grid}
<path d="{area}" fill="url(#area)"/>
<path d="{line}" fill="none" stroke="url(#accent)" stroke-width="2" stroke-linejoin="round" pathLength="100" stroke-dasharray="100" stroke-dashoffset="100">
  <animate attributeName="stroke-dashoffset" from="100" to="0" dur="2.4s" fill="freeze"/></path>
<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{AMBER}"/><circle cx="{px:.1f}" cy="{py:.1f}" r="10" fill="none" stroke="{AMBER}" class="pulse"/>
<text x="{x0}" y="{y0+24}" class="m" font-size="10" fill="{DIM}">12 months ago</text>
<text x="{x1}" y="{y0+24}" class="m" font-size="10" fill="{DIM}" text-anchor="end">this week</text>"""
    return svg(W, H, body, defs=defs)


def now_card(d: dict) -> str:
    W, H = 1000, 176
    rows = []
    colors = [GREEN, CYAN, VIOLET, AMBER]
    for i, (k, v) in enumerate(NOW):
        y = 66 + i * 28
        rows.append(f'<text x="30" y="{y}" class="m" font-size="12" font-weight="700" fill="{colors[i]}">{k.upper():<9}</text>'
                    f'<text x="140" y="{y}" class="t" font-size="14">{esc(v)}</text>')
    body = f"""{frame(W, H, AMBER)}
<g clip-path="url(#clip)">{neural_net(860, 92, .55)}</g>
<text x="30" y="38" class="m" font-size="11" font-weight="700" letter-spacing="2.5" fill="{AMBER}">/NOW</text>
{''.join(rows)}"""
    return svg(W, H, body)


def divider(d: dict) -> str:
    W, H = 1000, 24
    body = f"""<line x1="0" y1="12" x2="1000" y2="12" stroke="{LINE}"/>
<line x1="0" y1="12" x2="1000" y2="12" stroke="url(#accent)" stroke-width="1.5" pathLength="100" class="flow"/>
<circle cx="500" cy="12" r="4" fill="{BG1}" stroke="{AMBER}"/><circle cx="500" cy="12" r="1.6" fill="{AMBER}" class="tw"/>"""
    return svg(W, H, body)


def footer(d: dict) -> str:
    W, H = 1000, 110
    body = f"""{frame(W, H, LINE, bar=False)}
<g clip-path="url(#clip)">{stars_field(W, H, 45, 9)}</g>
<text x="500" y="50" class="t" font-size="18" font-weight="700" text-anchor="middle">Thanks for visiting — let's build something that moves.</text>
<text x="500" y="78" class="m" font-size="11" fill="{DIM}" text-anchor="middle" letter-spacing="2">PERCEIVE · REASON · ACT</text>"""
    return svg(W, H, body)


# ---------------------------------------------------------------- main
def main() -> None:
    d = fetch()
    OUT.mkdir(exist_ok=True)
    files = {
        "banner.svg": banner(d),
        "telemetry-bar.svg": telemetry_bar(d),
        "hero-stats.svg": hero_stats(d),
        "stack-matrix.svg": stack_matrix(d),
        "terminal.svg": terminal(d),
        "languages-activity.svg": languages_activity(d),
        "contribution-pulse.svg": contribution_pulse(d),
        "now.svg": now_card(d),
        "divider.svg": divider(d),
        "footer.svg": footer(d),
    }
    for i, (repo, title, desc) in enumerate(FEATURED):
        files[f"card-{repo.strip('-')}.svg"] = project_card(d, repo, title, desc, i)
    for name, content in files.items():
        (OUT / name).write_text(content, encoding="utf-8")
    print(f"wrote {len(files)} SVGs to {OUT}")


if __name__ == "__main__":
    main()
