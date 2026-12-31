#!/usr/bin/env python3
"""NDI Lab website builder (v2 design: "layer by layer").

content/ 폴더의 텍스트를 읽어 docs/ 폴더에 정적 HTML을 만듭니다.
외부 라이브러리가 필요 없습니다:  python3 build.py
"""
import html
import json
import os
import re
import concept
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
C = ROOT / "content"
PREVIEW = os.environ.get("PREVIEW") == "1"   # claude.ai 미리보기용 메타 태그만 추가
OUT = ROOT / ("preview" if PREVIEW else "docs")

LAB = {
    "short": "NDI Lab",
    "full": "Nano Device & Integration Engineering Laboratory",
    "dept_ko": "서울과학기술대학교 지능형반도체공학과",
    "dept_en": "Department of Semiconductor Engineering, SeoulTech",
    "address": "01811 서울특별시 노원구 공릉로 232, 서울과학기술대학교 창조관",
    "rooms": "교수실 214-1호 · 학생연구실 305호, 216호",
    "email": "skhong@seoultech.ac.kr",
    "tel": "02-970-9749",
}

e = html.escape


def read_lines(name):
    for raw in (C / name).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("# "):
            yield line


def parse_sections(name):
    """'## heading' 으로 나뉜 목록 → [(heading, [lines])]"""
    out = []
    for line in read_lines(name):
        if line.startswith("## "):
            out.append((line[3:].strip(), []))
        elif out:
            out[-1][1].append(line)
    return out


QUOTE = re.compile(r'"([^"]+)"')


META_START = re.compile(r"(\d|vol|no\.|pp|p\.|Art|Early|(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b)", re.I)


def parse_citation(line, journal=False):
    line = line.removeprefix("* ")  # 예전 대표 논문 표시는 무시
    status = ""
    m = re.search(r"\((Accept|Accepted|Submitted|In press)\)\s*\.?$", line, re.I)
    if m:
        status = m.group(1).capitalize()
        status = "Accepted" if status.startswith("Accept") else status
        line = line[: m.start()].rstrip(" ,.")
    doi = ""
    m = re.search(r"\s*doi:\s*(10\.\S+?)\.?$", line, re.I)
    if m:
        doi = m.group(1)
        line = line[: m.start()].rstrip()
    invited = False
    if line.startswith("(Invited)"):
        invited = True
        line = line[len("(Invited)"):].strip()
    q = QUOTE.search(line)
    if not q:
        return dict(authors="", title=line, venue="", meta="", status=status, invited=invited, doi=doi)
    authors = line[: q.start()].strip().rstrip(",").strip()
    rest = line[q.end():].strip().lstrip(",").strip().rstrip(".")
    if journal:
        # 학술지명에 쉼표가 들어갈 수 있으므로(예: Components, Packaging and ...) 숫자/월/DOI가 나오는 지점에서 나눔
        parts = [x.strip() for x in rest.split(",")]
        k = next((i for i, x in enumerate(parts) if i and META_START.match(x)), len(parts))
        venue, meta = ", ".join(parts[:k]), ", ".join(parts[k:])
    else:
        venue, _, meta = rest.partition(",")
    return dict(authors=authors, title=q.group(1).strip().rstrip(","), venue=venue.strip(),
                meta=meta.strip(), status=status, invited=invited, doi=doi)


def load_pubs(name):
    secs = parse_sections(name)
    total = sum(len(items) for _, items in secs)
    n = total
    out = []
    for year, items in secs:
        for line in items:
            p = parse_citation(line, journal=(name == "papers.txt"))
            p["year"] = year
            p["no"] = n
            n -= 1
            out.append(p)
    return out


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
HOME_PAPERS = 6


def recent_sci(papers):
    """SCIE 학술지(sci-journals.txt)에 권·호까지 정해져 게재된 논문을 최신순으로. 같은 달은 papers.txt 순서."""
    sci = {j.casefold() for j in read_lines("sci-journals.txt")}

    def when(p):
        year = re.search(r"\b(?:19|20)\d\d$", p["meta"])
        month = re.search(rf"\b({'|'.join(MONTHS)})[a-z]*\.? \d{{4}}$", p["meta"])
        return (int(year.group()) if year else 0, MONTHS.index(month.group(1)) + 1 if month else 0)

    done = [p for p in papers if not p["status"] and "early access" not in p["meta"].lower()
            and p["venue"].casefold() in sci]
    return sorted(done, key=when, reverse=True)[:HOME_PAPERS]


def load_research():
    items = []
    for f in sorted((C / "research").glob("*.txt")):
        head, _, body = f.read_text(encoding="utf-8").partition("\n---\n")
        meta = {"focus": []}
        for line in head.splitlines():
            k, _, v = line.partition(":")
            k, v = k.strip(), v.strip()
            if k == "focus":
                t, _, d = v.partition("|")
                meta["focus"].append((t.strip(), d.strip()))
            else:
                meta[k] = v
        meta["approach"] = [a.strip() for a in meta.get("approach", "").split("|") if a.strip()]
        meta["keywords"] = [k.strip() for k in meta.get("keywords", "").split(";") if k.strip()]
        meta["paras"] = [p.strip() for p in body.strip().split("\n\n") if p.strip()]
        meta["id"] = f.stem.split("-", 1)[1]
        items.append(meta)
    return items


# ---------------------------------------------------------------- html parts


# ---------------------------------------------------------------- posts
ALLOWED = re.compile(r"</?(p|br|b|strong|i|em|u|ul|ol|li|a|img|h3|h4|blockquote|table|tr|td|th|tbody|thead)\b[^>]*>", re.I)


def clean_html(body):
    """게시글 본문: 허용 태그만 남기고 style/class 등 속성 제거 (img src, a href 만 유지)."""
    def keep(mm):
        tag = mm.group(0)
        name = mm.group(1).lower()
        if tag.startswith("</"):
            return f"</{name}>"
        if name == "img":
            src = re.search(r'src="([^"]+)"', tag)
            alt = re.search(r'alt="([^"]*)"', tag)
            return f'<img src="{src.group(1) if src else ""}" alt="{alt.group(1) if alt else ""}" loading="lazy">' if src else ""
        if name == "a":
            href = re.search(r'href="(https?://[^"]+|mailto:[^"]+)"', tag)
            return f'<a href="{href.group(1)}" rel="noopener">' if href else "<a>"
        return f"<{name}>"
    out = []
    pos = 0
    for m in re.finditer(r"<[^>]+>", body):
        out.append(body[pos:m.start()])
        mm = ALLOWED.fullmatch(m.group(0))
        out.append(keep(mm) if mm else "")
        pos = m.end()
    out.append(body[pos:])
    html_ = "".join(out)
    html_ = re.sub(r"<p>\s*(<br>)?\s*</p>", "", html_)
    return html_.strip()


def load_posts():
    """content/posts/*.html — 위쪽 메타(title/date/board/tag) + '---' + 본문 HTML. 파일 하나 = 게시글 하나."""
    posts = []
    for f in sorted((C / "posts").glob("*.html")):
        head_, _, body = f.read_text(encoding="utf-8").partition("\n---\n")
        meta = {}
        for line in head_.splitlines():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
        meta["slug"] = f.stem
        meta["body"] = clean_html(body)
        imgs = re.findall(r'<img src="([^"]+)"', meta["body"])
        meta["cover"] = imgs[0] if imgs else ""
        posts.append(meta)
    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts


# ---------------------------------------------------------------- images
IMG_DIR = ROOT / "assets" / "img"


def local(url):
    """학교 CMS 이미지 주소 → assets/img 에 내려받은 파일이 있으면 그 경로."""
    if not url or not url.startswith("http"):
        return url
    m = re.search(r"usrimgId=(\d+)", url)
    stem = f"cms_{m.group(1)}" if m else os.path.basename(url).split(".")[0][:20]
    for ext in (".jpg", ".png", ".webp"):
        if (IMG_DIR / (stem + ext)).exists():
            return f"assets/img/{stem}{ext}"
    return url


# ---------------------------------------------------------------- graphics
MARK = ('<svg class="mark" viewBox="0 0 40 40" aria-hidden="true"><rect x="2" y="2" width="36" height="36" rx="9" fill="#15171C"/>'
        '<rect x="9" y="27" width="22" height="3" rx="1.5" fill="#E07A3F"/><rect x="11" y="12" width="4" height="13" rx="1" fill="#A99BFF"/>'
        '<rect x="18" y="9" width="4" height="16" rx="1" fill="#fff"/><rect x="25" y="12" width="4" height="13" rx="1" fill="#A99BFF"/></svg>')

PERSON_SVG = ('<svg class="ph-empty" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="8.5" r="4"/>'
              '<path d="M4 21c.9-4.4 4.1-6.6 8-6.6s7.1 2.2 8 6.6z"/></svg>')


def cross_section(cls="xsec"):
    """Hero graphic: a chip cross-section drawn bottom-up (package → bonding → BEOL → device)."""
    fins = "".join(f'<rect x="{x}" y="352" width="14" height="40" rx="2" fill="#A99BFF"/>'
                   f'<rect x="{x - 8}" y="340" width="30" height="14" rx="3" fill="#6C5CE7"/>' for x in range(150, 1100, 70))
    m1 = "".join(f'<rect x="{x}" y="300" width="46" height="12" rx="2" fill="#E07A3F"/>' for x in range(130, 1110, 70))
    v1 = "".join(f'<rect x="{x + 18}" y="312" width="9" height="28" fill="#E07A3F" opacity=".75"/>' for x in range(130, 1110, 140))
    m2 = "".join(f'<rect x="{x}" y="250" width="110" height="14" rx="2" fill="#E07A3F"/>' for x in range(120, 1110, 160))
    v2 = "".join(f'<rect x="{x + 50}" y="264" width="10" height="36" fill="#E07A3F" opacity=".75"/>' for x in range(120, 1110, 160))
    pads = "".join(f'<rect x="{x}" y="196" width="80" height="16" rx="2" fill="#F2A36B"/>' for x in range(150, 1090, 200))
    bumps = "".join(f'<circle cx="{x}" cy="128" r="11" fill="#F2A36B"/>' for x in range(170, 1100, 90))
    return f"""<svg class="{cls}" viewBox="0 0 1200 420" preserveAspectRatio="xMidYMax slice" role="img" aria-label="반도체 칩 단면 도식: 아래 소자층, 그 위 배선층, 본딩 계면, 상부 다이와 패키지">
<rect x="0" y="392" width="1200" height="28" fill="#2A2E38"/>
{fins}
<rect x="0" y="318" width="1200" height="22" fill="#fff" opacity=".04"/>
{m1}{v1}{m2}{v2}
<rect x="0" y="212" width="1200" height="38" fill="#fff" opacity=".035"/>
{pads}
<line x1="0" y1="194" x2="1200" y2="194" stroke="#F2A36B" stroke-width="1.5" stroke-dasharray="6 6"/>
<rect x="80" y="140" width="1040" height="52" rx="4" fill="#2A2E38"/>
{bumps}
<rect x="40" y="96" width="1120" height="20" rx="4" fill="#3A3F4C"/>
<g font-family="Sora, sans-serif" font-size="13" fill="#C9CCD6" stroke="#15171C" stroke-width="6" paint-order="stroke" stroke-linejoin="round">
<text x="1140" y="376" text-anchor="end">Device · FinFET / GAA</text>
<text x="1140" y="243" text-anchor="end">Interconnect · Cu / Ru BEOL</text>
<text x="1140" y="186" text-anchor="end" fill="#F2A36B">Bonding interface · Cu–Cu / hybrid</text>
<text x="1140" y="88" text-anchor="end">Package</text>
</g></svg>"""


# ---------------------------------------------------------------- html parts
NAV = [("research.html", "Research"), ("people.html", "People"), ("publications.html", "Publications"),
       ("news.html", "News"), ("teaching.html", "Teaching")]

SEARCH_META = ('\n<meta name="claude:search" content="Preview of a university semiconductor lab website: home, research, people, '
               'publications, news and teaching pages. Graphite and copper design built around a chip cross-section drawing, '
               'with publication filters and search.">')


def page(fname, title, body, desc=""):
    cur = ' aria-current="page"'
    nav = "".join(f'<a href="{h}"{cur if h == fname else ""}>{t}</a>' for h, t in NAV)
    full_title = f"{title} · {LAB['short']}" if title else f"{LAB['short']} · {LAB['full']}"
    desc = desc or f"{LAB['full']} ({LAB['short']}) — {LAB['dept_ko']} 홍슬기 교수 연구실. 반도체 소자, 집적, 패키징·배선 연구."
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full_title)}</title>{SEARCH_META if PREVIEW else ""}
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(desc)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Sora:wght@400;600;700&family=IBM+Plex+Sans+KR:wght@400;500;600&display=swap">
<link rel="stylesheet" href="assets/style.css">
<link rel="icon" href="assets/logo-icon.png" type="image/png">
</head>
<body class="pg-{fname.split('.')[0]}">
<a class="skip" href="#main">본문 바로가기</a>
<header class="top"><div class="in">
<a class="logo" href="index.html"><img src="assets/logo.png" alt="Nano Device &amp; Integration Engineering Lab (NDI Lab)" width="486" height="108"></a>
<input type="checkbox" id="navt" class="navt" aria-label="메뉴 열기"><label for="navt" class="burger" aria-hidden="true"><i></i><i></i></label>
<nav aria-label="주 메뉴">{nav}<a class="cta" href="index.html#join">Join us</a></nav>
</div></header>
<main id="main">
{body}
</main>
<footer class="foot"><div class="in">
<div class="f1"><img class="flogo" src="assets/logo-white.png" alt="" width="486" height="108"><div><b>{LAB['short']}</b><span>{e(LAB['full'])}</span><span>{e(LAB['dept_ko'])}</span></div></div>
<div class="f2"><span class="lab">Contact</span><span>{e(LAB['address'])}</span><span>{e(LAB['rooms'])}</span>
<span>{LAB['tel']} · <a href="mailto:{LAB['email']}">{LAB['email']}</a></span></div>
<div class="f3"><span class="lab">Links</span><a href="https://www.seoultech.ac.kr/" rel="noopener">SeoulTech</a><a href="publications.html">Publications</a><a href="index.html#join">Join us</a></div>
<p class="copy">© {LAB['short']} · Seoul National University of Science and Technology</p>
</div></footer>
</body>
</html>
"""


def head(kicker, title, sub=""):
    return (f'<section class="phead"><div class="in"><p class="kick">{e(kicker)}</p><h1>{e(title)}</h1>'
            f'{f"<p class=sub>{e(sub)}</p>" if sub else ""}</div><div class="strata" aria-hidden="true"><i></i><i></i><i></i></div></section>')


def badge(p):
    out = ""
    if p.get("invited"):
        out += '<span class="bd inv">Invited</span>'
    if p["status"] == "Accepted":
        out += '<span class="bd acc">Accepted</span>'
    elif p["status"]:
        out += f'<span class="bd sub">{e(p["status"])}</span>'
    return out


def pub_li(p):
    a = f'<p class="au">{e(p["authors"])}</p>' if p["authors"] else ""
    venue = f'<p class="ve">{e(p["venue"])}</p>' if p["venue"] else ""
    meta = f'<span class="me">{e(p["meta"])}</span>' if p["meta"] else ""
    if p.get("doi"):
        meta += f'<a class="doi" href="https://doi.org/{e(p["doi"])}" rel="noopener">DOI</a>'
    hay = e(" ".join([p["authors"], p["title"], p["venue"], p["meta"]]).lower())
    return (f'<li class="it" data-year="{e(p["year"])}" data-q="{hay}">'
            f'<div class="bo">{venue}<h3>{e(p["title"])}{badge(p)}</h3>{a}</div>'
            f'<div class="si"><span class="no">{p["no"]}</span>{meta}</div></li>')


def photo(url, alt, cls=""):
    url = local(url)
    if url:
        return f'<img{f" class={cls}" if cls else ""} src="{e(url)}" alt="{e(alt)}" loading="lazy">'
    return PERSON_SVG


def local_post(src):
    """게시글 이미지: 학교 CMS 경로(/upload/...) → assets/img/posts/ 에 같은 파일명이 있으면 그 경로."""
    if src.startswith("assets/"):
        return src
    name = os.path.basename(src.split("?")[0])
    for cand in (name, os.path.splitext(name)[0] + ".jpg"):
        if (IMG_DIR / "posts" / cand).exists():
            return f"assets/img/posts/{cand}"
    return src if src.startswith("http") else "https://ndi.seoultech.ac.kr" + src


def news_card(p):
    tag = f'<span class="tg t-{e(p["tag"])}">{e(p["tag"])}</span>' if p.get("tag") else ""
    cover = f'<div class="nc">{photo(local_post(p["cover"]), p["title"])}</div>' if p.get("cover") else ""
    return (f'<li><a href="post-{p["slug"]}.html">{cover}<div class="nb"><div class="nm"><time>{e(p["date"])}</time>{tag}</div>'
            f'<p>{e(p["title"])}</p></div></a></li>')


LAYER_CLASS = {"device": "l-dev", "integration": "l-int", "pkg": "l-pkg"}


# ---------------------------------------------------------------- pages
def build():
    papers = load_pubs("papers.txt")
    confs = load_pubs("conferences.txt")
    patents = parse_sections("patents.txt")
    awards = list(read_lines("awards.txt"))
    posts = load_posts()
    news = [p for p in posts if p.get("board") == "news"]
    events = [p for p in posts if p.get("board") == "events"]
    teaching = parse_sections("teaching.txt")
    people = json.loads((C / "people.json").read_text(encoding="utf-8"))
    research = load_research()
    prof = people["professor"]
    groups = people["groups"]

    n_journal = sum(1 for p in papers if p["status"] != "Submitted")
    n_patent = sum(len(i) for _, i in patents)
    n_members = sum(len(g["members"]) for g in groups)

    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / ".nojekyll").write_text("")

    # ---------------- index
    layers = ""
    for r in research:
        layers += (f'<article class="layer {LAYER_CLASS.get(r["id"], "")}" id="{r["id"]}">'
                   f'<div class="lt"><span class="sw"></span><h3>{e(r["title"])}</h3></div>'
                   f'<p class="ld">{e(r["summary"])}</p>'
                   f'<ul class="kw">{"".join(f"<li>{e(k)}</li>" for k in r["keywords"])}</ul>'
                   f'<a class="go" href="research.html#{r["id"]}" aria-label="{e(r["title"])} 자세히">→</a></article>')
    sel = recent_sci(papers)
    sel_html = "".join(
        f'<article class="hl"><p class="ve">{e(p["venue"])}</p><h3>{e(p["title"])}</h3>'
        f'<p class="au">{e(p["authors"])}</p><p class="me">{e(p["meta"])}'
        f'{f" · <a href=https://doi.org/{e(p['doi'])} rel=noopener>DOI</a>" if p.get("doi") else ""}</p></article>' for p in sel)
    news_html = "".join(news_card(p) for p in news[:6])
    ev_html = "".join(f'<li><time>{e(p["date"])}</time><a href="post-{p["slug"]}.html">{e(p["title"])}</a></li>' for p in events[:5])
    faces = ""
    for g in groups:
        for m in g["members"]:
            faces += f'<li title="{e(m["name"])}">{photo(m.get("photo"), m["name"])}<span>{e(m["name"])}</span></li>'
    teach_now = "".join(f'<div><h3>{e(h)}</h3><ul>{"".join(f"<li>{e(c)}</li>" for c in cs)}</ul></div>' for h, cs in teaching[:2])

    index = f"""
<section class="hero">
<div class="in">
<p class="kick">{e(LAB['dept_ko'])} · 홍슬기 교수 연구실</p>
<h1>From transistor<br><em>to package.</em></h1>
<p class="lead">소자 구조에서 배선, 본딩, 패키지까지. 반도체 시스템을 이루는 층을 하나씩 쌓아 올리며, 시뮬레이션과 실제 공정으로 검증합니다.</p>
<div class="btns"><a class="b1" href="research.html">연구 분야</a><a class="b2" href="#join">대학원생·학부연구생 모집</a></div>
</div>
{cross_section()}
</section>

<section class="sec stack-sec" id="research"><div class="in">
<div class="sh"><p class="kick">Research</p><h2>세 개의 층, 하나의 시스템</h2>
<p class="intro">Device 위에 Integration이, 그 위에 Package와 Interconnect가 쌓입니다. 연구실은 이 세 층을 따로 보지 않고 한 시스템으로 다룹니다.</p></div>
<div class="layers">{layers}</div>
</div></section>

<section class="sec tally"><div class="in">
<p class="big">지금까지 학술지 논문 <b>{n_journal}</b>편, 학술대회 발표 <b>{len(confs)}</b>건, 특허 <b>{n_patent}</b>건.
<span>현재 구성원 {n_members}명이 함께 연구하고 있습니다.</span></p>
<a class="more" href="publications.html">전체 연구 실적 보기 →</a>
</div></section>

<section class="sec dark"><div class="in">
<div class="sh row"><div><p class="kick">Recent publications</p><h2>최근 SCI(E) 논문</h2></div>
<div class="arrows"><button type="button" class="pv" aria-label="이전">←</button><button type="button" class="nx" aria-label="다음">→</button></div></div>
<div class="rail" tabindex="0" aria-label="최근 SCI(E) 논문 목록">{sel_html}</div>
</div></section>

<section class="sec" id="news"><div class="in nw">
<div class="nl"><div class="sh row"><div><p class="kick">News</p><h2>연구실 소식</h2></div><a class="more" href="news.html">전체 보기 →</a></div>
<ol class="news">{news_html}</ol></div>
<aside class="ev"><p class="kick">Events</p><h3>최근 참가 학회</h3><ol>{ev_html}</ol></aside>
</div></section>

<section class="sec faces-sec"><div class="in">
<div class="sh row"><div><p class="kick">People</p><h2>함께 연구하는 사람들</h2></div><a class="more" href="people.html">구성원 전체 →</a></div>
<div class="pi">
<div class="pp">{photo(prof['photo'], prof['name_ko'] + ' 교수')}</div>
<div class="pt"><p class="kick">Principal Investigator</p><h3>{e(prof['name_ko'])} <span>{e(prof['name_en'])}</span></h3>
<p>{"<br>".join(e(t) for t in prof['titles'])}</p>
<p class="pc">KAIST 전기및전자공학 학·석·박사 · 삼성전자 반도체연구소 (2015–2022)</p></div>
</div>
<ul class="faces">{faces}</ul>
</div></section>

<section class="sec teach-sec"><div class="in">
<div class="sh row"><div><p class="kick">Teaching</p><h2>이번 학년도 강의</h2></div><a class="more" href="teaching.html">강의 이력 →</a></div>
<div class="tg2">{teach_now}</div>
</div></section>

<section class="join" id="join"><div class="in">
<div class="jt"><p class="kick">Join us</p><h2>대학원생(석사과정)과 학부연구생을 상시 모집합니다</h2>
<p>반도체 소자·공정·패키징 연구에 관심 있다면 간단한 자기소개(학년/전공/관심분야 포함)를 메일로 보내 주세요.</p>
<p class="mail"><a href="mailto:{LAB['email']}?subject=%5BNDI%20Lab%5D%20%EC%A7%80%EC%9B%90%20%EB%AC%B8%EC%9D%98">{LAB['email']}</a></p></div>
<div class="jg">
<div><h3>연구 분야</h3><ul><li>반도체 소자 구조 및 성능 분석</li><li>반도체 공정 및 Integration 기술</li><li>반도체 패키징 및 배선 기술</li></ul></div>
<div><h3>대학원 석사과정</h3><ul><li>소자·공정·패키징 연구에 관심 있는 학생</li><li>전공 무관, 관련 배경지식 보유자 우대</li></ul></div>
<div><h3>학부연구생</h3><ul><li>4학년: 본 연구실 대학원 진학 희망자 우대</li><li>3학년: 최소 1년 이상 활동 가능한 학생</li></ul></div>
</div>
</div></section>
<script src="assets/site.js"></script>
"""
    (OUT / "index.html").write_text(page("index.html", "", index), encoding="utf-8")

    # ---------------- research
    blocks = ""
    for r in research:
        img = local(r["image"])
        art = concept.ART[r["id"]]() if r["id"] in concept.ART else ""
        focus = "".join(f'<li><b>{e(t)}</b><span>{e(d)}</span></li>' for t, d in r["focus"])
        flow = "".join(f'<li>{e(a)}</li>' for a in r["approach"])
        blocks += (f'<article class="rb {LAYER_CLASS.get(r["id"], "")}" id="{r["id"]}">'
                   f'<div class="rh"><span class="sw"></span><div><p class="kick">{e(r["title_full"])}</p><h2>{e(r["title"])}</h2></div></div>'
                   f'<p class="rs">{e(r["summary"])}</p><ul class="kw">{"".join(f"<li>{e(k)}</li>" for k in r["keywords"])}</ul>'
                   + (f'<figure class="cfig">{art}<figcaption>Concept · 개념도 (이해를 돕기 위한 도식이며 실제 치수·데이터가 아닙니다)</figcaption></figure>' if art else "")
                   + (f'<div class="why"><p class="kick">Why</p><p>{e(r["why"])}</p></div>' if r.get("why") else "")
                   + (f'<h3 class="rsub">What we do</h3><ol class="focus">{focus}</ol>' if focus else "")
                   + (f'<div class="flowrow"><span class="kick">How</span><ol class="flow">{flow}</ol></div>' if flow else "")
                   + f'<figure class="rfig"><img src="{e(img)}" alt="{e(r["title_full"])} 연구 결과 그림" loading="lazy"><figcaption>Results · 연구 결과 (시뮬레이션·제작·측정)</figcaption></figure>'
                   f'<details class="orig"><summary>English description</summary><div class="rt">{"".join(f"<p>{e(p)}</p>" for p in r["paras"])}</div></details></article>')
    toc = "".join(f'<a href="#{r["id"]}" class="{LAYER_CLASS.get(r["id"], "")}"><span class="sw"></span>{e(r["title"])}</a>' for r in research)
    body = head("Research", "Research", "소자(Device), 집적(Integration), 패키징·배선(PKG & Interconnect). 세 층을 하나의 시스템으로 연구합니다.") + \
        f'<section class="sec"><div class="in rwrap"><nav class="toc" aria-label="연구 분야">{toc}</nav><div>{blocks}</div></div></section>'
    (OUT / "research.html").write_text(page("research.html", "Research", body), encoding="utf-8")

    # ---------------- people
    cv = "".join(f'<div><h3>{t}</h3><ul>{"".join(f"<li>{e(x)}</li>" for x in prof[k])}</ul></div>'
                 for t, k in [("Education", "education"), ("Career", "career")])
    projects = f'<div class="wide"><h3>Projects</h3><ul>{"".join(f"<li>{e(x)}</li>" for x in prof["projects"])}</ul></div>'
    prof_awards = [a for a in awards if "홍슬기" in a or "Seul Ki Hong" in a or "KAIST" in a]
    cv += projects + f'<div class="wide"><h3>Awards</h3><ul>{"".join(f"<li>{e(a)}</li>" for a in prof_awards)}</ul></div>'

    def card(m):
        note = f'<span class="nt">{e(m["note"])}</span>' if m.get("note") else ""
        return (f'<li class="mc"><div class="ph">{photo(m.get("photo"), m["name"])}</div>'
                f'<div class="mt"><b>{e(m["name"])}</b><span class="rl">{e(m["role"])} · {e(m["since"])} ~</span>{note}'
                f'<span>{e(m["major"])}</span><span>{e(m["office"])}, 창조관</span>'
                f'<a href="mailto:{e(m["email"])}">{e(m["email"])}</a></div></li>')
    grp = "".join(f'<h2 class="gt">{e(g["title"])} <span>{len(g["members"])}</span></h2>'
                  f'<ul class="members">{"".join(card(m) for m in g["members"])}</ul>' for g in groups)
    al = ""
    for a in people["alumni"]:
        now = f'<span class="now">{e(a["now"])}</span>' if a["now"] else ""
        al += (f'<tr><td><div class="an"><span class="aph">{photo(a.get("photo"), a["name"])}</span><b>{e(a["name"])}</b></div></td><td>{e(a["degree"])}</td>'
               f'<td class="hs">{e(a["major"])}</td><td>{now}</td></tr>')
    body = head("People", "People", f"교수 1명, 현재 구성원 {n_members}명, 졸업생 {len(people['alumni'])}명") + f"""
<section class="sec"><div class="in">
<div class="pi big">
<div class="pp">{photo(prof['photo'], prof['name_ko'] + ' 교수')}</div>
<div class="pt"><p class="kick">Principal Investigator</p><h2>{e(prof['name_ko'])} <span>{e(prof['name_en'])}</span></h2>
<p>{"<br>".join(e(t) for t in prof['titles'])}</p>
<dl class="pdl"><div><dt>전공</dt><dd>{e(prof['field'])}</dd></div><div><dt>연구실</dt><dd>{e(prof['office'])}</dd></div>
<div><dt>전화</dt><dd>{e(prof['tel'])}</dd></div><div><dt>메일</dt><dd><a href="mailto:{e(prof['email'])}">{e(prof['email'])}</a></dd></div></dl></div>
</div>
<div class="cv">{cv}</div>
{grp}
<h2 class="gt">Alumni <span>{len(people['alumni'])}</span></h2>
<table class="alumni"><thead><tr><th>Name</th><th>Degree / Period</th><th class="hs">Major</th><th>Now at</th></tr></thead><tbody>{al}</tbody></table>
</div></section>"""
    (OUT / "people.html").write_text(page("people.html", "People", body), encoding="utf-8")

    # ---------------- publications
    def panel(pid, items):
        years = []
        for p in items:
            if p["year"] not in years:
                years.append(p["year"])
        yb = '<button type="button" aria-pressed="true" data-y="">All</button>' + "".join(
            f'<button type="button" aria-pressed="false" data-y="{e(y)}">{e(y)}</button>' for y in years)
        lis = "".join(f'<li class="yr" data-year="{e(y)}"><span>{e(y)}</span></li>' + "".join(pub_li(p) for p in items if p["year"] == y) for y in years)
        return (f'<div class="panel" id="p-{pid}" role="tabpanel"{" hidden" if pid != "journal" else ""}>'
                f'<div class="years" role="group" aria-label="연도">{yb}</div><ol class="plist">{lis}</ol><p class="empty" hidden>검색 결과가 없습니다.</p></div>')
    pat = ""
    for h, items in patents:
        pat += f'<li class="yr"><span>{e(h)}</span></li>'
        for it in items:
            t, _, date = it.rpartition(",")
            title, _, num = t.rpartition(",")
            pat += (f'<li class="it" data-q="{e(it.lower())}"><div class="bo"><h3 class="lt">{e(title.strip())}</h3></div>'
                    f'<div class="si"><span class="me">{e(num.strip())}<br>{e(date.strip())}</span></div></li>')
    aw = "".join(f'<li class="it" data-q="{e(a.lower())}"><div class="bo"><h3 class="lt">{e(a)}</h3></div><div class="si"></div></li>' for a in awards)
    tabs = [("journal", "Journal", len(papers)), ("conf", "Conference", len(confs)), ("patent", "Patent", n_patent), ("award", "Award", len(awards))]
    tab_html = "".join(f'<button type="button" role="tab" aria-selected="{str(i == 0).lower()}" aria-controls="p-{k}" data-t="{k}">{t}<span>{n}</span></button>'
                       for i, (k, t, n) in enumerate(tabs))
    body = head("Publications", "Publications", "학술지 논문, 학술대회 발표, 특허, 수상") + f"""
<section class="sec pubs"><div class="in">
<div class="bar"><div class="tabs" role="tablist">{tab_html}</div>
<input class="search" type="search" placeholder="제목, 저자, 학술지 검색" aria-label="검색"></div>
{panel("journal", papers)}
{panel("conf", confs)}
<div class="panel" id="p-patent" role="tabpanel" hidden><ol class="plist">{pat}</ol><p class="empty" hidden>검색 결과가 없습니다.</p></div>
<div class="panel" id="p-award" role="tabpanel" hidden><ol class="plist">{aw}</ol><p class="empty" hidden>검색 결과가 없습니다.</p></div>
</div></section>
<script src="assets/pubs.js"></script>"""
    (OUT / "publications.html").write_text(page("publications.html", "Publications", body), encoding="utf-8")

    # ---------------- news
    allnews = "".join(news_card(p) for p in news)
    allev = "".join(
        f'<li class="evc"><a href="post-{p["slug"]}.html"><div class="evp">'
        f'{photo(local_post(p["cover"]), p["title"]) if p["cover"] else ""}</div><time>{e(p["date"])}</time><h3>{e(p["title"])}</h3></a></li>' for p in events)
    body = head("News", "News & Events", "연구실 소식과 참가 학회·행사 기록") + f"""
<section class="sec"><div class="in">
<div class="sh"><p class="kick">News</p><h2>연구실 소식</h2></div><ol class="news full">{allnews}</ol>
<div class="sh" style="margin-top:80px"><p class="kick">Events</p><h2>참가 학회·행사</h2></div><ol class="evg">{allev}</ol>
</div></section>"""
    (OUT / "news.html").write_text(page("news.html", "News", body), encoding="utf-8")

    for i, p in enumerate(posts):
        board = "News" if p.get("board") == "news" else "Events"
        same = [q for q in posts if q.get("board") == p.get("board")]
        j = same.index(p)
        newer = same[j - 1] if j > 0 else None
        older = same[j + 1] if j + 1 < len(same) else None
        nav = '<nav class="pn">' + (f'<a href="post-{older["slug"]}.html">← {e(older["title"])}</a>' if older else "<span></span>") + \
              (f'<a class="r" href="post-{newer["slug"]}.html">{e(newer["title"])} →</a>' if newer else "<span></span>") + "</nav>"
        tag = f'<span class="tg t-{e(p["tag"])}">{e(p["tag"])}</span>' if p.get("tag") else ""
        bodyhtml = re.sub(r'<img src="([^"]+)"', lambda m: f'<img src="{e(local_post(m.group(1)))}"', p["body"]) or '<p class="mute">본문이 없는 소식입니다.</p>'
        body = (f'<section class="phead post"><div class="in"><p class="kick"><a href="news.html">{board}</a></p><h1>{e(p["title"])}</h1>'
                f'<p class="sub">{tag}<time>{e(p["date"])}</time></p></div><div class="strata" aria-hidden="true"><i></i><i></i><i></i></div></section>'
                f'<section class="sec"><div class="in"><article class="post-body">{bodyhtml}</article>{nav}</div></section>')
        (OUT / f'post-{p["slug"]}.html').write_text(page("news.html", p["title"], body, desc=p["title"]), encoding="utf-8")

    # ---------------- teaching
    by_year = {}
    for h, cs in teaching:
        y, _, term = h.partition(" ")
        by_year.setdefault(y, []).append((term, cs))
    rows = "".join(
        f'<div class="ty"><h2>{e(y)}</h2><div class="tterms">' +
        "".join(f'<div><h3>{e(term)}</h3><ul>{"".join(f"<li>{e(c)}</li>" for c in cs)}</ul></div>' for term, cs in terms) +
        "</div></div>" for y, terms in by_year.items())
    body = head("Teaching", "Teaching", "서울과학기술대학교 지능형반도체공학과 강의") + f'<section class="sec"><div class="in teach">{rows}</div></section>'
    (OUT / "teaching.html").write_text(page("teaching.html", "Teaching", body), encoding="utf-8")

    remote = sum(1 for g in groups for m in g["members"] if m.get("photo", "").startswith("http") and local(m["photo"]).startswith("http"))
    print(f"built {OUT.name}/: journal {len(papers)} (published/accepted {n_journal}), conf {len(confs)}, patent {n_patent}, "
          f"award {len(awards)}, members {n_members}, alumni {len(people['alumni'])}, member photos still remote: {remote}")


if __name__ == "__main__":
    build()
