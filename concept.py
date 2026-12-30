"""Research concept art: isometric SVG drawings, generated in code (no image files).

Each function returns one <svg>. They are conceptual illustrations, not measured data.
Coordinates: x runs right-down, y runs left-down, z runs up (30° isometric).
"""

C30, S30 = 0.8660, 0.5


def _hex(c):
    c = c.lstrip("#")
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def shade(c, f):
    """f > 1 lightens toward white, f < 1 darkens."""
    r = _hex(c)
    if f >= 1:
        r = [round(v + (255 - v) * (f - 1)) for v in r]
    else:
        r = [round(v * f) for v in r]
    return "#" + "".join(f"{max(0, min(255, v)):02x}" for v in r)


class Iso:
    def __init__(self, ox, oy, k=1.0):
        self.ox, self.oy, self.k = ox, oy, k
        self.out = []

    def p(self, x, y, z):
        k = self.k
        return (self.ox + (x - y) * C30 * k, self.oy + (x + y) * S30 * k - z * k)

    def poly(self, pts, fill, extra=""):
        d = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
        self.out.append(f'<polygon points="{d}" fill="{fill}"{extra}/>')

    def box(self, x, y, z, w, d, h, c, op=1.0, edge=True):
        P = self.p
        o = f' opacity="{op}"' if op < 1 else ""
        st = ' stroke="#0D0F13" stroke-opacity=".35" stroke-width=".6" stroke-linejoin="round"' if edge else ""
        # right face (x = x+w), left face (y = y+d), top (z = z+h)
        self.poly([P(x + w, y, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x + w, y, z + h)], shade(c, .62), o + st)
        self.poly([P(x, y + d, z), P(x + w, y + d, z), P(x + w, y + d, z + h), P(x, y + d, z + h)], shade(c, .82), o + st)
        self.poly([P(x, y, z + h), P(x + w, y, z + h), P(x + w, y + d, z + h), P(x, y + d, z + h)], shade(c, 1.12), o + st)

    def raw(self, s):
        self.out.append(s)

    def svg(self):
        return "".join(self.out)


SI, OX, GATE, CH, CU, VI = "#8C93A6", "#C9CEDA", "#E07A3F", "#A99BFF", "#F2A36B", "#6C5CE7"
FONT = 'font-family="Sora, IBM Plex Sans KR, sans-serif"'


def _frame(aria, inner, vb="0 0 960 560"):
    return (f'<svg class="concept" viewBox="{vb}" role="img" aria-label="{aria}">'
            '<defs><radialGradient id="cg" cx="50%" cy="38%" r="70%"><stop offset="0" stop-color="#262A36"/>'
            '<stop offset="1" stop-color="#15171C"/></radialGradient>'
            '<pattern id="cgrid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="#fff" stroke-opacity=".04"/></pattern>'
            '<marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            '<path d="M0 0L10 5L0 10z" fill="#F2A36B"/></marker></defs>'
            f'<rect width="100%" height="100%" fill="url(#cg)"/><rect width="100%" height="100%" fill="url(#cgrid)"/>{inner}</svg>')


def _label(x, y, t, sub="", anchor="middle", col="#E8EAF0"):
    s = f'<text x="{x}" y="{y}" text-anchor="{anchor}" {FONT} font-size="17" font-weight="600" fill="{col}">{t}</text>'
    if sub:
        s += f'<text x="{x}" y="{y + 20}" text-anchor="{anchor}" {FONT} font-size="12.5" fill="#9AA1B2">{sub}</text>'
    return s


# ------------------------------------------------------------------ device
def device():
    """Planar → FinFET → GAA, the same footprint drawn three times."""
    parts = []

    def base(g):
        g.box(0, 0, 0, 120, 90, 22, SI)              # substrate
        g.box(0, 0, 22, 120, 90, 4, OX, op=.9)        # isolation oxide

    # Planar
    g = Iso(148, 175, 1.35)
    base(g)
    g.box(0, 34, 26, 120, 22, 3, CH)                  # surface channel strip
    g.box(48, 22, 29, 24, 46, 22, GATE)               # gate on top
    g.box(6, 34, 29, 26, 22, 8, CU)                   # S contact
    g.box(88, 34, 29, 26, 22, 8, CU)                  # D contact
    parts.append(g.svg())

    # FinFET: fin, gate wraps three sides
    g = Iso(468, 175, 1.35)
    base(g)
    g.box(0, 39, 26, 48, 12, 40, CH)                  # fin, back part
    g.box(48, 22, 26, 24, 46, 50, GATE)               # gate straddles fin
    g.box(72, 39, 26, 48, 12, 40, CH)                 # fin, front part
    g.box(4, 33, 66, 30, 24, 7, CU)
    g.box(86, 33, 66, 30, 24, 7, CU)
    parts.append(g.svg())

    # GAA: stacked nanosheets, gate all around
    g = Iso(788, 175, 1.35)
    base(g)
    for zz in (32, 46, 60):
        g.box(0, 31, zz, 48, 28, 6, CH)
    g.box(48, 22, 26, 24, 46, 52, GATE)
    for zz in (32, 46, 60):
        g.box(72, 31, zz, 48, 28, 6, CH)
    g.box(4, 29, 70, 30, 32, 7, CU)
    g.box(86, 29, 70, 30, 32, 7, CU)
    parts.append(g.svg())

    arrows = "".join(f'<path d="M{x} 262 H{x + 60}" stroke="#F2A36B" stroke-width="2.2" marker-end="url(#ah)"/>' for x in (290, 610))
    labels = (_label(165, 372, "Planar", "게이트 1면 제어") + _label(485, 372, "FinFET", "게이트 3면 제어") +
              _label(805, 372, "GAA", "게이트 4면 · 적층 채널"))
    legend = ('<g transform="translate(250 440)">' + "".join(
        f'<rect x="{i * 150}" y="0" width="14" height="14" rx="3" fill="{c}"/>'
        f'<text x="{i * 150 + 22}" y="12" {FONT} font-size="13" fill="#C9CCD6">{t}</text>'
        for i, (c, t) in enumerate([(GATE, "Gate"), (CH, "Channel"), (CU, "S/D contact"), (SI, "Substrate")])) + "</g>")
    note = f'<text x="480" y="60" text-anchor="middle" {FONT} font-size="14" fill="#9AA1B2" letter-spacing=".04em">SCALING · 같은 면적에서 게이트가 채널을 감싸는 면이 늘어납니다</text>'
    return _frame("소자 구조 진화 개념도: Planar, FinFET, GAA 트랜지스터를 같은 크기로 나란히 그린 그림",
                  note + "".join(parts) + arrows + labels + legend, vb="0 0 960 490")


# ------------------------------------------------------------------ integration
def integration():
    """Monolithic 3D-IC: sensing tier over hybrid logic tier over Si CMOS, linked by inter-tier vias."""
    g = Iso(430, 300, 1.0)
    W, D = 260, 200
    tiers = [(0, SI, "Si CMOS"), (110, "#4B4F5E", "Graphene–Si"), (220, "#2E5E68", "Ga₂O₃")]
    vias = [(40, 40), (40, 160), (220, 40), (220, 160), (130, 100)]
    # bottom tier
    g.box(0, 0, 0, W, D, 26, SI)
    for i in range(5):
        for j in range(4):
            g.box(22 + i * 46, 22 + j * 42, 26, 30, 26, 8, shade(VI, 1.15) if (i + j) % 2 else VI)
    # vias bottom → middle
    for vx, vy in vias:
        g.box(vx, vy, 34, 7, 7, 76, CU)
    # middle tier: hybrid logic, graphene hex hint
    g.box(0, 0, 110, W, D, 18, "#4B4F5E")
    for i in range(4):
        for j in range(3):
            g.box(26 + i * 58, 26 + j * 56, 128, 40, 36, 6, CH if (i + j) % 2 == 0 else "#7FD1C8")
    for vx, vy in vias:
        g.box(vx, vy, 134, 7, 7, 86, CU)
    # top tier: photodetector pixel array
    g.box(0, 0, 220, W, D, 16, "#2E5E68")
    for i in range(8):
        for j in range(6):
            g.box(14 + i * 30, 14 + j * 30, 236, 24, 24, 4, "#7FD1C8" if (i * 3 + j) % 5 else "#BFF0EA")
    art = g.svg()
    # incoming light
    light = "".join(f'<path d="M{x} 40 L{x + 30} 130" stroke="#BFF0EA" stroke-width="2" stroke-opacity=".7" stroke-dasharray="5 5"/>'
                    for x in (360, 420, 480, 540))
    light += f'<text x="300" y="34" {FONT} font-size="13" fill="#BFF0EA">UV light</text>'
    # leader labels on the right
    def lead(y_svg, title, sub):
        return (f'<path d="M672 {y_svg} H760" stroke="#9AA1B2" stroke-width="1"/><circle cx="672" cy="{y_svg}" r="3" fill="#9AA1B2"/>'
                + _label(772, y_svg + 5, title, sub, anchor="start"))
    labels = (lead(190, "Sensing tier", "α-Ga₂O₃ 광검출기 (입력)") + lead(298, "Hybrid logic tier", "그래핀–실리콘 회로 (처리)") +
              lead(400, "Si CMOS tier", "로직 · 메모리 (처리·저장)"))
    via_lbl = (f'<path d="M210 330 L318 330" stroke="#F2A36B" stroke-width="1"/>'
               + _label(200, 326, "Inter-tier via", "층간 수직 배선", anchor="end", col="#F2A36B"))
    return _frame("Monolithic 3D 집적 개념도: 아래부터 실리콘 CMOS층, 그래핀–실리콘 회로층, Ga2O3 광검출층을 쌓고 수직 배선으로 연결한 그림",
                  light + art + labels + via_lbl, vb="0 0 960 580")


# ------------------------------------------------------------------ packaging
def pkg():
    """3D package: substrate → interposer → logic die + stacked memory, heat flowing up; inset of a Cu–Cu bond."""
    g = Iso(330, 175, 1.0)
    g.box(0, 0, 0, 300, 220, 22, "#3B6B4F")           # organic substrate
    g.box(20, 20, 22, 260, 180, 14, "#7A8194")          # Si interposer
    # micro-bump/hybrid bond row under dies (thin copper slab)
    g.box(40, 40, 36, 100, 140, 4, CU)
    g.box(170, 50, 36, 90, 120, 4, CU)
    g.box(40, 40, 40, 100, 140, 22, "#2D3140")          # logic die
    g.box(60, 60, 62, 60, 100, 3, CH, op=.9)            # logic die active area hint
    for k in range(5):                                   # memory stack, Cu bond layer between dies
        zz = 40 + k * 17
        g.box(170, 50, zz, 90, 120, 14, "#3A3F4C")
        if k < 4:
            g.box(170, 50, zz + 14, 90, 120, 3, CU)
    art = g.svg()
    heat = "".join(f'<path d="M{x} {y} V{y - 80}" stroke="#E07A3F" stroke-width="3" stroke-opacity=".7" stroke-linecap="round" marker-end="url(#ah)"/>'
                   for x, y in ((300, 200), (345, 180), (430, 150), (475, 135)))
    heat += _label(390, 36, "Heat flow", "열 관리 · 방열 소재", col="#F2A36B")
    # inset: Cu–Cu hybrid bond cross-section
    ix, iy = 650, 290
    inset = (f'<g transform="translate({ix} {iy})">'
             '<rect x="0" y="0" width="270" height="210" rx="14" fill="#0F1115" stroke="#F2A36B" stroke-opacity=".5"/>'
             '<rect x="20" y="30" width="230" height="58" fill="#3A3F4C"/>'
             '<rect x="20" y="122" width="230" height="58" fill="#2D3140"/>'
             '<rect x="20" y="88" width="230" height="34" fill="#C9CEDA" opacity=".35"/>'
             + "".join(f'<rect x="{x}" y="70" width="38" height="52" fill="#F2A36B"/>' for x in (44, 116, 188))
             + "".join(f'<rect x="{x}" y="105" width="38" height="35" fill="#E07A3F"/>' for x in (44, 116, 188))
             + '<line x1="20" y1="105" x2="250" y2="105" stroke="#fff" stroke-dasharray="4 4" stroke-opacity=".8"/>'
             f'<text x="135" y="22" text-anchor="middle" {FONT} font-size="13" font-weight="600" fill="#E8EAF0">Cu–Cu / Hybrid bonding interface</text>'
             f'<text x="135" y="200" text-anchor="middle" {FONT} font-size="12" fill="#9AA1B2">Cu 패드 + 유전체 동시 접합</text></g>')
    callout = f'<path d="M520 300 C560 300 590 340 {ix} 360" stroke="#F2A36B" stroke-width="1.2" fill="none" stroke-dasharray="4 4"/>'
    labels = (_label(110, 470, "Interposer · Substrate", "배선 · 비아 (Ru / Cu)", anchor="start") +
              _label(540, 200, "Memory stack", "다이 적층 · 본딩", anchor="start") +
              _label(60, 262, "Logic die", "", anchor="start") + '<path d="M142 256 L222 296" stroke="#9AA1B2" stroke-width="1"/>')
    return _frame("3D 패키징 개념도: 기판과 인터포저 위에 로직 다이와 적층 메모리를 올리고 열이 위로 빠져나가는 모습, 오른쪽에 Cu–Cu 하이브리드 본딩 단면 확대",
                  art + heat + callout + inset + labels, vb="0 0 960 540")


ART = {"device": device, "integration": integration, "pkg": pkg}
