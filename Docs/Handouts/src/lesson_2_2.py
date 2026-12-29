"""Lesson 2-2 -- the first triangle (second lesson of Part 2, mission-style handout).

Self-contained: the lesson starts from the code printed in chapter 15 (the
finished code of lesson 2-1) and ends at the code printed in chapter 16. It
never refers to the state of the real engine folder, and it names library
headers without line numbers. Both states live in src/code/2-2/{start,final}
and are printed with listing().

Part 2 writes gl* calls directly and wraps nothing, so this handout shows no
helper classes. Shader sources are string literals in the code; reading them
from files, uniforms and GLSL beyond the two smallest shaders belong to lesson
2-4.

The two shaders of 5.1 are printed in full: GLSL is a language the reader has
not seen yet, and the pair is the smallest program the pipeline accepts. In
chapters 1 to 14 all C++ stays within the mentor rule (declarations, call
syntax, anti-patterns); the finished code is in chapter 16 only.

Version 1 (2026-12-27): written ahead of time, before the reader reached this
lesson. GL behaviour is stated from the OpenGL 4.6 core specification and the
declarations in glad.h; nothing here was checked by building the project.
Driver messages are marked as examples.

Version 2 (2026-12-29): wording only. No phrase speaks to one reader or tells
one person's story; missions, numbers and code are unchanged.

Version 3 (2026-12-29): self-contained. File:line references are gone, and new
chapters 15 "시작 코드" and 16 "완성 코드" were added. Chapters 1 to 14 and the ten
missions keep their numbers. The code was compiled with MinGW-w64 GCC 13 and
run under Wine with Mesa llvmpipe.

Version 4 (2026-12-29): only the printed code changed, to match the start and
final code now given in lessons 1-1 to 1-6: EngineCore.h forward-declares
MInputManager, the key queries are const, Run() reads the clock once before the
loop, and Init() logs one Info line when it succeeds.

Run:  python -I src/lesson_2_2.py      (from Docs/Handouts, with the handout venv)
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "_engine"))
sys.path.insert(0, str(ROOT / "src"))

from common import *          # noqa: E402,F403
from curriculum import *      # noqa: E402,F403
from render import render     # noqa: E402

ME = lesson("2-2")
OUT_PDF = ROOT / handout_name(ME["id"])
OUT_HTML = ROOT / "_build" / "lesson_2_2.html"

CHECK_HEADER = ["확인할 것", "볼 자리", "왜 보는가"]

ACCENT = "#B5452F"
INK = "#1F2430"

COVER = cover(
    f"CLAUDGL ENGINE · PART {ME['part']} · {ME['id']} · v{ME['ver']}",
    Raw('gl<span class="ac">Draw</span>Arrays'),
    ME["title"],
    "숫자 아홉 개가 화면의 삼각형이 되기까지, 파이프라인 전체를 한 번 끝까지 지나간다",
    [
        ("목표 결과물", "창 가운데에 삼각형 하나가 그려진다. 마지막에는 꼭짓점마다 색이 달라 안쪽에서 섞인다"),
        ("핵심 개념", "파이프라인 · NDC · VBO · 정점 속성 · VAO · 셰이더 컴파일과 링크 · 드로우 콜 · 뷰포트 변환"),
        ("선수 지식", "1-1 〜 2-1강. 특히 2-1강 3 〜 4장과 디버그 콜백. 출발하는 코드는 15장에 있다"),
        ("예상 시간", f"읽기 2시간 + 구현 3시간 (계획서 기준 {ME['hours']}시간)"),
        ("건드릴 파일", "`Client/main.cpp`. 엔진 쪽 파일은 고치지 않는다"),
        ("코드 기준", "자료 안의 코드만 쓴다. 15장의 시작 코드에서 출발해 16장의 완성 코드로 끝난다"),
    ],
    note=("읽는 법",
          "2장에서 전체 길을 한 번 보고, 3 〜 6장에서 칸을 하나씩 채운다. 7장에서 결정할 것을 적은 뒤 8장의 미션을 "
          "순서대로 한다. 무엇을 하라는 것인지 분명하지 않으면 14장의 할 일 목록을 본다. 삼각형이 나오기 전까지는 "
          "화면이 그대로이므로 단계마다 “통과”로 확인하며 간다. 완성 코드는 16장에 있으니 미션을 해 본 뒤에 본다."),
    toc=["왜 필요한가", "파이프라인: 숫자에서 픽셀까지", "정점 데이터와 버퍼", "정점 속성과 VAO",
         "셰이더: 컴파일과 링크", "드로우 콜", "설계", "구현 미션", "흔한 함정", "완료 기준",
         "생각해 볼 질문", "해설", "용어집", "할 일 목록", "시작 코드", "완성 코드"],
)

# --------------------------------------------------------------------------
# figures
# --------------------------------------------------------------------------

def _label_box(fig, x, y, w, h, title, sub=None, kind="", title_size=9.6, sub_size=8.2, mono=False):
    """Box with a smaller title than Fig.box() uses, for rows of narrow boxes."""
    fig.box(x, y, w, h, kind=kind)
    light = " light" if kind == "dark" else ""
    cx = x + w / 2
    title_kind = ("mono" if mono else "t") + light
    if sub:
        fig.text(cx, y + h / 2 - 2, title, kind=title_kind, size=title_size)
        fig.text(cx, y + h / 2 + 10.5, sub, kind="s" + light, size=sub_size)
    else:
        fig.text(cx, y + h / 2 + 3.5, title, kind=title_kind, size=title_size)
    return fig


def _tri(cx, top):
    """Corner points of the small triangle drawn under a pipeline stage."""
    return [(cx - 27, top + 46), (cx + 27, top + 46), (cx, top + 2)]


def _inside(px, py, tri):
    """True when the point is inside the triangle (same sign on all three edges)."""
    (ax, ay), (bx, by), (cx, cy) = tri
    d1 = (px - bx) * (ay - by) - (ax - bx) * (py - by)
    d2 = (px - cx) * (by - cy) - (bx - cx) * (py - cy)
    d3 = (px - ax) * (cy - ay) - (cx - ax) * (py - ay)
    neg = d1 < 0 or d2 < 0 or d3 < 0
    pos = d1 > 0 or d2 > 0 or d3 > 0
    return not (neg and pos)


def _cells(tri, filled):
    """Grid squares whose centers lie inside the triangle: what the rasterizer produces."""
    xs = [p[0] for p in tri]
    ys = [p[1] for p in tri]
    out = []
    step = 6
    y = min(ys)
    while y < max(ys):
        x = min(xs)
        while x < max(xs):
            if _inside(x + step / 2, y + step / 2, tri):
                style = f'fill="{ACCENT}"' if filled else f'fill="#fff" stroke="{ACCENT}" stroke-width="0.8"'
                out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{step - 1}" height="{step - 1}" {style}/>')
            x += step
        y += step
    return "".join(out)


def _poly(points, fill, stroke, width=1.2):
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>'


# 2 -- the whole road: what is prepared once and what the GPU does on every draw call.
_STAGES = [
    ("정점 데이터", "CPU 메모리의 숫자", ""),
    ("VBO", "GPU로 올린 사본", ""),
    ("VAO", "숫자를 읽는 법", ""),
    ("Vertex Shader", "정점마다 한 번", "accent"),
    ("조립 · 래스터화", "삼각형을 픽셀로", ""),
    ("Fragment Shader", "프래그먼트마다", "accent"),
    ("프레임버퍼", "back buffer", "dark"),
]
FIG_PIPE = Fig(184)
for _i, (_t, _s, _k) in enumerate(_STAGES):
    _x = 8 + _i * 93
    _label_box(FIG_PIPE, _x, 8, 82, 42, _t, _s, kind=_k, title_size=8.8 if "Shader" in _t else 9.6)
    if _i:
        FIG_PIPE.arrow((_x - 11, 29), (_x, 29), kind="accent")
FIG_PIPE.line((8, 58), (8, 63), (276, 63), (276, 58), kind="muted")
FIG_PIPE.text(142, 77, "프로그램이 한 번 준비한다 (3 〜 4장)", kind="s", size=9)
FIG_PIPE.line((287, 58), (287, 63), (648, 63), (648, 58), kind="muted")
FIG_PIPE.text(467, 77, "드로우 콜마다 GPU가 한다 (5 〜 6장)", kind="s", size=9)
for _j, _row in enumerate(("-0.5 -0.5  0.0", " 0.5 -0.5  0.0", " 0.0  0.5  0.0")):
    FIG_PIPE.text(96, 108 + _j * 14, _row, kind="mono", size=8.8)
_T1, _T2, _T3, _T4 = _tri(328, 92), _tri(421, 92), _tri(514, 92), _tri(607, 92)
for _px, _py in _T1:
    FIG_PIPE.dot(_px, _py, r=3, kind="accent")
FIG_PIPE.raw(_cells(_T2, filled=False) + _poly(_T2, "none", INK))
FIG_PIPE.raw(_cells(_T3, filled=True))
FIG_PIPE.raw(_poly(_T4, ACCENT, ACCENT))
for _cx, _cap in ((96, "float 아홉 개"), (328, "자리가 정해진 점 셋"), (421, "덮인 칸마다 프래그먼트"),
                  (514, "색이 정해진다"), (607, "화면에 남는다")):
    FIG_PIPE.text(_cx, 160 if _cx == 96 else 156, _cap, kind="s", size=8.6)
FIG_PIPE.text(330, 178, "아래 줄은 그 칸을 지난 뒤의 모습이다.", kind="s", size=8.6)

# 2.3 -- NDC on the left, window pixels on the right, the viewport transform between them.
FIG_NDC = Fig(222)
FIG_NDC.text(140, 14, "NDC: 정점 셰이더가 내놓는 좌표", kind="t", size=10)
FIG_NDC.box(50, 26, 180, 180, kind="plain", r=0)
FIG_NDC.line((50, 116), (230, 116), kind="muted dash")
FIG_NDC.line((140, 26), (140, 206), kind="muted dash")
FIG_NDC.raw(_poly([(95, 161), (185, 161), (140, 71)], "#F8E7E2", ACCENT))
for _px, _py in ((95, 161), (185, 161), (140, 71)):
    FIG_NDC.dot(_px, _py, r=2.6, kind="accent")
FIG_NDC.text(95, 176, "(-0.5, -0.5)", kind="mono", size=8.6)
FIG_NDC.text(185, 176, "(0.5, -0.5)", kind="mono", size=8.6)
FIG_NDC.text(140, 63, "(0.0, 0.5)", kind="mono", size=8.6)
FIG_NDC.text(54, 201, "(-1, -1)", kind="s", anchor="start", size=8.4)
FIG_NDC.text(226, 38, "(1, 1)", kind="s", anchor="end", size=8.4)
FIG_NDC.text(112, 112, "(0, 0)", kind="s", anchor="end", size=8.4)
FIG_NDC.arrow((246, 116), (384, 116), kind="accent")
FIG_NDC.text(315, 106, "뷰포트 변환", kind="accent", size=9.5)
FIG_NDC.text(315, 132, "glViewport( 0, 0, 800, 600 )", kind="mono", size=8.4)
FIG_NDC.text(520, 14, "창의 픽셀 (프레임버퍼 800 × 600)", kind="t", size=10)
FIG_NDC.box(400, 26, 240, 180, kind="soft", r=0)
FIG_NDC.raw(_poly([(460, 161), (580, 161), (520, 71)], "#F8E7E2", ACCENT))
for _px, _py in ((460, 161), (580, 161), (520, 71)):
    FIG_NDC.dot(_px, _py, r=2.6, kind="accent")
FIG_NDC.text(460, 176, "(200, 150)", kind="mono", size=8.6)
FIG_NDC.text(580, 176, "(600, 150)", kind="mono", size=8.6)
FIG_NDC.text(520, 63, "(400, 450)", kind="mono", size=8.6)
FIG_NDC.text(404, 201, "(0, 0)", kind="s", anchor="start", size=8.4)
FIG_NDC.text(636, 38, "(800, 600)", kind="s", anchor="end", size=8.4)
FIG_NDC.text(330, 219, "두 그림 모두 왼쪽 아래가 작은 값이고 y는 위로 자란다.", kind="s", size=8.8)

# 4.1 -- the bytes of the buffer: positions only, then positions and colors interleaved.
FIG_BYTES = Fig(206)
FIG_BYTES.text(8, 43, "위치만", kind="t", anchor="start", size=9.6)
FIG_BYTES.text(8, 57, "float 9개", kind="s", anchor="start", size=8.6)
for _i, _name in enumerate("x0 y0 z0 x1 y1 z1 x2 y2 z2".split()):
    FIG_BYTES.box(92 + _i * 62, 30, 62, 30, kind="soft" if (_i // 3) % 2 == 0 else "", r=0)
    FIG_BYTES.text(123 + _i * 62, 49, _name, kind="mono", size=9.4)
for _v in range(3):
    FIG_BYTES.text(185 + _v * 186, 22, f"정점 {_v}", kind="s", size=8.8)
for _x, _b in ((92, "0"), (278, "12"), (464, "24"), (650, "36")):
    FIG_BYTES.text(_x, 73, _b, kind="mono", anchor="end" if _b == "36" else "start" if _b == "0" else "middle",
                   size=8.6)
FIG_BYTES.line((92, 79), (92, 84), (278, 84), (278, 79), kind="accent")
FIG_BYTES.text(185, 97, "stride 12: 다음 정점까지의 바이트 수", kind="accent", size=8.8)
FIG_BYTES.text(464, 97, "속성 0 (위치): offset 0에서 float 3개", kind="s", size=8.8)

FIG_BYTES.text(8, 143, "위치 + 색", kind="t", anchor="start", size=9.6)
FIG_BYTES.text(8, 157, "float 18개", kind="s", anchor="start", size=8.6)
for _i in range(18):
    _is_color = _i % 6 >= 3
    FIG_BYTES.box(92 + _i * 31, 130, 31, 30, kind="accent" if _is_color else "soft", r=0)
    FIG_BYTES.text(107.5 + _i * 31, 149, "xyzrgb"[_i % 6], kind="mono", size=9.4)
for _v in range(3):
    FIG_BYTES.text(185 + _v * 186, 122, f"정점 {_v}", kind="s", size=8.8)
for _x, _b in ((92, "0"), (185, "12"), (278, "24"), (464, "48"), (650, "72")):
    FIG_BYTES.text(_x, 173, _b, kind="mono", anchor="end" if _b == "72" else "start" if _b == "0" else "middle",
                   size=8.6)
FIG_BYTES.line((92, 179), (92, 184), (278, 184), (278, 179), kind="accent")
FIG_BYTES.text(185, 198, "stride 24", kind="accent", size=8.8)
FIG_BYTES.text(464, 198, "속성 0 (위치): offset 0 · 속성 1 (색): offset 12", kind="s", size=8.8)

# 4.3 -- what a vertex array object records, and what it does not.
FIG_VAO = Fig(200)
FIG_VAO.box(8, 40, 160, 38, kind="ghost")
FIG_VAO.text(18, 63, "GL_ARRAY_BUFFER", kind="mono", anchor="start", size=9.2)
FIG_VAO.box(134, 47, 26, 24, kind="plain", r=3)
FIG_VAO.text(147, 64, "1", kind="mono", size=10)
FIG_VAO.text(8, 93, "컨텍스트의 슬롯 (2-1강 4.3절)", kind="s", anchor="start", size=8.6)
FIG_VAO.text(8, 107, "VAO 안에 있지 않다", kind="accent", anchor="start", size=9)
FIG_VAO.arrow((168, 52), (196, 52), kind="muted dash")
FIG_VAO.box(8, 132, 160, 38, kind="accent")
FIG_VAO.text(18, 155, "꽂힌 VAO", kind="t", anchor="start", size=9.6)
FIG_VAO.box(134, 139, 26, 24, kind="plain", r=3)
FIG_VAO.text(147, 156, "1", kind="mono", size=10)
FIG_VAO.text(8, 185, "glBindVertexArray가 바꾼다", kind="s", anchor="start", size=8.6)
FIG_VAO.arrow((168, 151), (196, 151), kind="accent")
FIG_VAO.box(196, 8, 286, 184, kind="soft", r=8)
FIG_VAO.text(208, 27, "정점 배열 객체 1 (VAO)", kind="t", anchor="start", size=10.5)
for _x, _h, _a in ((208, "속성", "start"), (258, "켜짐", "start"), (304, "읽는 법", "start"), (470, "버퍼", "end")):
    FIG_VAO.text(_x, 46, _h, kind="s", anchor=_a, size=8.6)
FIG_VAO.line((206, 52), (472, 52), kind="muted")
for _r, (_idx, _on, _how, _buf) in enumerate((
        ("0", "켜짐", "FLOAT × 3 · stride 24 · offset 0", "1"),
        ("1", "켜짐", "FLOAT × 3 · stride 24 · offset 12", "1"),
        ("2 〜 15", "꺼짐", "아직 서술하지 않았다", "0"))):
    _y = 70 + _r * 22
    FIG_VAO.text(208, _y, _idx, kind="mono", anchor="start", size=8.8)
    FIG_VAO.text(258, _y, _on, kind="s", anchor="start", size=8.8)
    FIG_VAO.text(304, _y, _how, kind="mono" if _r < 2 else "s", anchor="start", size=8.6)
    FIG_VAO.text(466, _y, _buf, kind="mono", anchor="end", size=8.8)
FIG_VAO.line((206, 126), (472, 126), kind="muted")
FIG_VAO.text(208, 144, "인덱스 버퍼 슬롯", kind="s", anchor="start", size=8.8)
FIG_VAO.text(466, 144, "0 (2-3강)", kind="s", anchor="end", size=8.8)
FIG_VAO.text(339, 176, "이 표 전체가 호출 한 번으로 갈아 끼워진다", kind="s", size=8.8)
FIG_VAO.box(530, 54, 120, 46, "버퍼 1", "정점 데이터 72바이트", kind="accent")
FIG_VAO.arrow((472, 66), (530, 66), kind="accent")
FIG_VAO.arrow((472, 88), (530, 88), kind="accent")

# 5.2 -- two sources become one program.
FIG_SHADER = Fig(146)
for _y, _stage in ((10, "정점 셰이더"), (94, "프래그먼트 셰이더")):
    _label_box(FIG_SHADER, 8, _y, 124, 40, "GLSL 소스", _stage + "의 글자")
    FIG_SHADER.arrow((132, _y + 20), (160, _y + 20), kind="accent")
    _label_box(FIG_SHADER, 160, _y, 134, 40, "셰이더 객체", "glCreateShader · glShaderSource")
    FIG_SHADER.arrow((294, _y + 20), (322, _y + 20), kind="accent")
    _label_box(FIG_SHADER, 322, _y, 124, 40, "컴파일", "glCompileShader", kind="accent")
FIG_SHADER.text(227, 76, "단계마다 따로 컴파일하고, 끝나면 GL_COMPILE_STATUS를 묻는다", kind="s", size=8.8)
FIG_SHADER.arrow((446, 30), (468, 30), (468, 60), (492, 60), kind="accent")
FIG_SHADER.arrow((446, 114), (468, 114), (468, 84), (492, 84), kind="accent")
_label_box(FIG_SHADER, 492, 44, 158, 56, "프로그램 객체", "glAttachShader 둘 · glLinkProgram", kind="dark",
           title_size=10.4)
FIG_SHADER.text(571, 116, "끝나면 GL_LINK_STATUS를 묻는다", kind="s", size=8.8)
FIG_SHADER.text(571, 131, "성공한 프로그램만 glUseProgram으로 쓴다", kind="s", size=8.8)

# 6.1 -- the draw call takes almost nothing as arguments; everything else is read from state.
FIG_DRAW = Fig(160)
_label_box(FIG_DRAW, 8, 10, 200, 36, "현재 프로그램", "glUseProgram이 정해 두었다", kind="soft")
_label_box(FIG_DRAW, 8, 56, 200, 36, "꽂힌 VAO", "glBindVertexArray가 정해 두었다", kind="soft")
_label_box(FIG_DRAW, 8, 102, 200, 36, "뷰포트와 스위치들", "2-1강 3장의 상태", kind="soft")
FIG_DRAW.arrow((208, 28), (240, 28), (240, 62), (270, 62), kind="muted")
FIG_DRAW.arrow((208, 74), (270, 74), kind="muted")
FIG_DRAW.arrow((208, 120), (240, 120), (240, 86), (270, 86), kind="muted")
_label_box(FIG_DRAW, 270, 46, 196, 56, "glDrawArrays( GL_TRIANGLES, 0, 3 )", "도형의 종류, 첫 정점, 정점 수",
           kind="dark", title_size=9.2, mono=True)
FIG_DRAW.arrow((466, 74), (520, 74), kind="accent")
_label_box(FIG_DRAW, 520, 46, 130, 56, "back buffer", "삼각형이 그려진다", kind="accent", title_size=10)
FIG_DRAW.text(330, 154, "인자 어디에도 버퍼나 셰이더가 없다. 전부 그 순간의 상태에서 읽는다.", kind="s", size=9.2)

# 6.2 -- the same six vertices under five primitive modes.
_PTS = [(14, 58), (34, 18), (54, 58), (74, 18), (94, 58), (114, 18)]
FIG_MODES = Fig(124)
for _i, (_mode, _what) in enumerate((("GL_POINTS", "점 6개"), ("GL_LINES", "선 3개"), ("GL_LINE_LOOP", "닫힌 선 하나"),
                                     ("GL_TRIANGLES", "삼각형 2개"), ("GL_TRIANGLE_STRIP", "삼각형 4개"))):
    _ox, _oy = 8 + _i * 130, 22
    _p = [(_ox + x, _oy + y) for x, y in _PTS]
    FIG_MODES.text(_ox + 64, 12, _mode, kind="mono", size=8.8)
    FIG_MODES.box(_ox, _oy, 124, 76, kind="plain", r=4)
    if _mode == "GL_LINES":
        for _a in (0, 2, 4):
            FIG_MODES.line(_p[_a], _p[_a + 1], kind="accent")
    elif _mode == "GL_LINE_LOOP":
        FIG_MODES.line(*_p, _p[0], kind="accent")
    elif _mode == "GL_TRIANGLES":
        FIG_MODES.raw(_poly(_p[0:3], "#F8E7E2", ACCENT) + _poly(_p[3:6], "#F8E7E2", ACCENT))
    elif _mode == "GL_TRIANGLE_STRIP":
        FIG_MODES.raw("".join(_poly(_p[k:k + 3], "#F8E7E2", ACCENT) for k in range(4)))
    for _n, (_px, _py) in enumerate(_p):
        FIG_MODES.dot(_px, _py, r=2.4)
        if _i == 0:
            FIG_MODES.text(_px, _py + (13 if _n % 2 == 0 else -6), str(_n), kind="s", size=7.6)
    FIG_MODES.text(_ox + 62, 114, _what, kind="s", size=8.8)

# --------------------------------------------------------------------------

ch1 = chapter(1, "왜 필요한가", [
    h3("1.1", "지금 화면에 있는 것"),
    p("2-1강까지의 프로그램은 창을 띄우고 프레임마다 배경색으로 지운다. 화면에 무언가를 “그린” 적은 아직 없다. "
      "`glClear`는 버퍼를 한 색으로 채울 뿐이고, 도형을 그리는 호출은 따로 있다. 그 호출 하나가 일하려면 "
      "먼저 갖춰져 있어야 하는 것이 많다."),
    flow([
        ("버퍼", "데이터 올리기"),
        ("속성", "배치 알리기"),
        ("셰이더", "컴파일"),
        ("프로그램", "링크"),
        ("꽂기", "쓸 것을 고른다"),
        ("드로우", "그려라", "accent"),
        ("화면", "삼각형", "dark"),
    ], "2-1강 1.2절의 그림과 같은 줄이다. 그때는 마지막 칸이 “검다”였다. 이 강에서 일곱 칸을 전부 채운다."),
    p("OpenGL에는 “삼각형을 그려라”라는 함수 하나가 없다. 대신 정해진 길이 있다. 숫자를 GPU에 올리고, 그 숫자를 "
      "읽는 법을 알리고, 숫자를 화면의 자리와 색으로 바꾸는 작은 프로그램 둘을 GPU에 넣은 뒤, 그리라고 한다. "
      "이 길을 그래픽스 파이프라인이라고 부른다. 삼각형 하나든 장면 전체든 같은 길을 지난다. 그래서 이 강이 "
      "Part 2에서 가장 길고, 여기서 한 번 끝까지 가 보면 2-3 〜 2-6강은 칸 하나씩을 깊게 보는 일이 된다."),

    h3("1.2", "만드는 객체는 다섯이다"),
    table([20, 8, 36, 36], ["객체", "개수", "담는 것", "언제까지 필요한가"], [
        ["버퍼 (VBO)", "1", "정점 데이터의 사본. 바이트 덩어리다", "그리는 동안 내내"],
        ["정점 배열 (VAO)", "1", "버퍼의 바이트를 어떻게 잘라 읽을지에 대한 기록", "그리는 동안 내내"],
        ["셰이더", "2", "단계 하나의 GLSL 소스와 그것을 컴파일한 결과", "프로그램을 링크할 때까지"],
        ["프로그램", "1", "셰이더 둘을 이어 붙여 GPU가 실행할 수 있게 만든 것", "그리는 동안 내내"],
    ], cell_cls=["lab", "c", "", ""], compact=True),
    p("다섯 모두 2-1강 4장의 규칙을 따른다. 숫자로 된 이름을 받고, 꽂아 놓고 고치고, 다 쓰면 지운다. 새로 배우는 "
      "것은 객체마다 안에 무엇이 들어가는가다. `gl*` 호출은 스무 개쯤 된다. 하나가 틀려도 화면은 똑같이 "
      "배경색이므로, 2-1강에서 만든 디버그 콜백이 여기서 처음으로 제 몫을 한다."),

    keep(h3("1.3", "시작 코드에서 확인할 것"),
    p("미션의 첫 단계에서 아래 자리를 시작 코드에서 찾아 둔다. `GEngine::Run`만 1-7강 14.6절에 있고 나머지는 15장의 `main.cpp`에 있다."),
    table([32, 30, 38], CHECK_HEADER, [
        ["디버그 콜백이 살아 있는가", "`glDebugMessageCallback`을 부르는 줄, 시작할 때의 로그",
         "이 강의 확인은 절반이 “콜백이 조용한가”다. 콜백이 죽어 있으면 조용한 것이 아무 뜻도 없다 (2-1강 9장)"],
        ["한 번 할 일과 프레임마다 할 일을 적는 자리", "`main`에서 `Init`과 `Run()` 사이, 그리고 `cbUpdate`",
         "객체를 만드는 호출은 앞자리에, 드로우 콜은 뒷자리에 쓴다"],
        ["`Run()`이 돌아온 뒤, 엔진을 끄기 전의 자리", "`main`의 `engine.Run()` 다음 줄",
         "만든 객체를 지우는 자리다. 컨텍스트가 살아 있어야 지울 수 있다 (2-1강 2.1절)"],
        ["엔진의 지우기와 `cbUpdate`의 순서", "`GEngine::Run`의 루프 (1-2강 5장)",
         "지우기가 먼저여야 한다. 거꾸로면 그린 삼각형이 바로 지워진다"],
        ["창 크기가 바뀔 때 불리는 함수", "`cbFramebufferSize`와 그 등록 (1-2강 6장)",
         "1-2강에서 만들어 두고 효과를 보지 못한 통로다. 이 강에서 처음으로 눈에 보인다 (6.3절)"],
    ], cell_cls=["lab", "", ""], compact=True)),
], lead="2-1강까지 화면에는 배경색뿐이었다. 이 강에서 처음으로 도형 하나를 그린다. 삼각형 하나에 필요한 것은 "
        "객체 다섯 개와 호출 스무 개쯤이고, 그 전부가 맞아야 화면에 무언가가 나온다.")

ch2 = chapter(2, "파이프라인: 숫자에서 픽셀까지", [
    FIG_PIPE.render("삼각형 하나가 지나는 길. 앞의 세 칸은 프로그램이 한 번 준비해 두는 것이고, 뒤의 네 칸은 드로우 콜을 "
                    "부를 때마다 GPU가 하는 일이다. 색이 든 두 칸만 프로그램이 내용을 정한다."),

    h3("2.1", "칸마다 하는 일"),
    table([18, 27, 30, 25], ["칸", "받는 것", "내놓는 것", "내용을 정하는 쪽"], [
        ["정점 데이터", "—", "정점마다의 숫자 묶음 (위치, 색 등)", "프로그램 (3.1절)"],
        ["VBO", "CPU 메모리의 바이트", "GPU 쪽에 있는 같은 바이트", "프로그램 (3.2절)"],
        ["VAO", "바이트 덩어리", "속성별로 잘라 낸 값", "프로그램 (4장)"],
        ["정점 셰이더", "정점 하나의 속성들", "그 정점의 화면상 자리 (`gl_Position`)", "프로그램이 GLSL로 쓴다 (5장)"],
        ["조립 · 래스터화", "자리가 정해진 정점 셋", "삼각형이 덮는 픽셀마다 프래그먼트 하나", "GL. 정해진 기능이다"],
        ["프래그먼트 셰이더", "프래그먼트 하나", "그 프래그먼트의 색", "프로그램이 GLSL로 쓴다 (5장)"],
        ["프레임버퍼", "색이 정해진 프래그먼트", "back buffer의 픽셀", "GL. 스위치들이 끼어든다 (2-1강 3.2절)"],
    ], cell_cls=["lab", "", "", ""], compact=True),
    p("정점 셰이더는 정점마다 한 번, 프래그먼트 셰이더는 프래그먼트마다 한 번 실행된다. 삼각형 하나라면 앞의 "
      "것은 세 번이고, 뒤의 것은 삼각형이 덮은 픽셀 수만큼이다. 창의 4분의 1을 덮는 삼각형이면 수십만 번이다. "
      "이 일을 한꺼번에 하도록 만든 장치가 GPU다."),
    table([20, 40, 40], ["낱말", "뜻", "헷갈리기 쉬운 것"], [
        ["정점 (vertex)", "도형의 꼭짓점 하나에 딸린 숫자 묶음. 위치 말고도 색, 텍스처 좌표 등이 들어간다",
         "점(point)이 아니다. 위치는 정점이 가진 속성 가운데 하나다"],
        ["프래그먼트 (fragment)", "삼각형이 덮은 픽셀 하나에 대해 만들어지는 “픽셀 후보”",
         "픽셀이 아니다. 뒤의 검사에서 버려질 수 있고, 한 픽셀에 여러 삼각형의 프래그먼트가 생길 수 있다"],
        ["셰이더 (shader)", "파이프라인의 한 칸에서 GPU가 실행하는 작은 프로그램",
         "“음영”만 하는 것이 아니다. 정점의 자리를 정하는 것도 셰이더다"],
    ], cell_cls=["lab", "", ""], compact=True),

    h3("2.2", "왜 삼각형인가"),
    p("GPU가 면으로 그릴 줄 아는 도형은 삼각형뿐이다. 사각형은 삼각형 둘이고(2-3강) 캐릭터 모델은 삼각형 "
      "수만 개다(4-3강). 이유는 둘이다. 점 셋은 언제나 한 평면 위에 있어서 “휘어진 삼각형”이라는 것이 없다. "
      "그리고 삼각형 안의 한 점은 세 꼭짓점의 값을 섞어서 나타낼 수 있어서, 꼭짓점에만 값을 주면 안쪽의 값이 "
      "저절로 정해진다. 뒤쪽 성질은 미션의 마지막에 색으로 직접 본다."),

    h3("2.3", "정점 셰이더가 내놓아야 하는 좌표: NDC"),
    FIG_NDC.render("왼쪽이 정규화 장치 좌표(NDC)다. 창이 어떤 크기든 가운데가 (0, 0)이고 왼쪽 끝이 -1, 오른쪽 끝이 1이다. "
                   "오른쪽은 같은 삼각형이 800 × 600 프레임버퍼에 놓인 자리다. 창이 정사각형이 아니면 삼각형이 늘어난다."),
    p("정점 셰이더가 `gl_Position`에 적는 좌표는 픽셀이 아니다. x, y, z가 모두 -1에서 1 사이인 상자 안의 "
      "좌표다. 이 상자를 정규화 장치 좌표, 줄여서 NDC라고 부른다. 상자 밖으로 나간 부분은 잘려서 그려지지 "
      "않는다. NDC를 픽셀로 바꾸는 일은 GL이 하고, 그때 쓰는 것이 1-2강 6장에서 정해 둔 뷰포트다."),
    box("ex", "예시: NDC의 점이 픽셀이 되는 계산", [
        p("뷰포트가 `( 0, 0, 800, 600 )`일 때 NDC의 `( 0.5, -0.5 )`가 놓이는 픽셀을 구한다. -1 〜 1을 0 〜 1로 "
          "옮긴 뒤 너비와 높이를 곱한다."),
        table([16, 42, 42], ["", "x", "y"], [
            ["0 〜 1로 옮기기", "( 0.5 + 1 ) / 2 = 0.75", "( -0.5 + 1 ) / 2 = 0.25"],
            ["크기를 곱하기", "0.75 × 800 = 600", "0.25 × 600 = 150"],
        ], cell_cls=["lab", "c", "c"], compact=True),
        p("그림 오른쪽의 `( 600, 150 )`이 이 값이다. 뷰포트의 원점이 0이 아니면 거기에 원점을 더한다. NDC에서 "
          "가로 1, 세로 1이던 삼각형이 픽셀로는 가로 400, 세로 300이 되었다. 창의 가로세로 비율이 그대로 "
          "도형에 묻어난다. 이것을 바로잡는 것이 2-6강의 투영 행렬이다."),
    ]),
    p("이 강의 정점 셰이더는 받은 위치를 그대로 내보낸다. 그래서 정점 데이터에 적는 숫자가 곧 NDC다. "
      "정확히는 `gl_Position`이 성분 넷(x, y, z, w)인 클립 공간 좌표이고, GL이 x, y, z를 w로 나눈 것이 NDC다. "
      "w를 1로 두면 둘이 같다. w가 왜 있는지는 2-6강에서 다룬다. z는 지금 0으로 둔다. 깊이 테스트가 꺼져 "
      "있는 동안에는 -1 〜 1 사이의 어떤 값이든 화면이 같다 (2-1강 3.2절)."),
    box("cs", None,
        "래스터화는 “연속된 도형을 격자 위의 칸들로 바꾸는 일”이다. 픽셀의 중심이 삼각형 안에 있는지를 세 변에 "
        "대한 부호 검사로 가리고, 안쪽 점의 값은 세 꼭짓점 값의 가중 평균(무게중심 좌표)으로 구한다. 컴퓨터 "
        "그래픽스 교재의 래스터화와 보간 항목에 닿는다."),
    box("ue", None,
        "언리얼에서 이 길은 머티리얼 뒤에 숨어 있다. 머티리얼 그래프의 World Position Offset 핀으로 들어가는 "
        "노드들이 정점 셰이더가 되고, Base Color 같은 핀으로 들어가는 노드들이 픽셀 셰이더가 된다. 언리얼과 "
        "DirectX는 프래그먼트 셰이더를 픽셀 셰이더라고 부른다."),
    box("api", None,
        "길의 모양은 DX11, DX12, Vulkan에서도 같다. 정점 버퍼, 입력 레이아웃, 정점 셰이더, 래스터라이저, 픽셀 "
        "셰이더, 렌더 타깃이다. 다른 것은 규약이다. NDC의 z 범위가 OpenGL은 -1 〜 1이고 나머지는 0 〜 1이며, "
        "Vulkan은 NDC의 y가 아래로 자란다. 지금처럼 z를 0에 두고 평면 도형만 그릴 때는 y만 차이가 보인다."),
], lead="삼각형 하나가 화면에 나오기까지 지나는 칸들을 먼저 한 번에 본다. 3 〜 6장은 이 그림의 칸을 왼쪽부터 "
        "차례로 채운다.")

ch3 = chapter(3, "정점 데이터와 버퍼", [
    h3("3.1", "정점 데이터는 숫자의 줄이다"),
    p("삼각형의 꼭짓점 셋을 NDC로 적으면 `float` 아홉 개다. 정점 하나가 x, y, z 셋이고 그런 정점이 셋이다. "
      "C++에서는 배열 하나다. GL은 이 배열이 “정점 셋”이라는 것을 모른다. GL이 받는 것은 바이트 덩어리이고, "
      "그것을 어떻게 잘라 읽을지는 4장에서 따로 알린다."),
    code(r"""
const float vertices[] = {
    -0.5f, -0.5f, 0.0f,     // vertex 0: bottom left
     0.5f, -0.5f, 0.0f,     // vertex 1: bottom right
     0.0f,  0.5f, 0.0f,     // vertex 2: top
};
""", title="nine floats, three per vertex (the triangle of the figure in 2.3)", tag="syntax"),
    p("정점을 적는 순서에도 뜻이 있다. 화면에서 보았을 때 반시계 방향으로 도는 삼각형이 앞면이다. 뒷면을 "
      "그리지 않는 스위치(`GL_CULL_FACE`)가 꺼져 있는 지금은 어느 방향으로 적어도 보인다. 2-3강에서 다룬다."),

    h3("3.2", "버퍼에 올리기"),
    p("배열은 CPU 쪽 메모리에 있고, 그리는 일은 GPU가 한다. 그래서 그리기 전에 데이터를 GL이 관리하는 메모리로 "
      "복사해 둔다. 그 메모리 덩어리가 2-1강 4장에서 이름만 받아 본 버퍼 객체다. 정점 데이터를 담은 버퍼를 "
      "정점 버퍼 객체, 줄여서 VBO라고 부른다. VBO라는 종류가 따로 있는 것은 아니고 쓰임새에 붙인 이름이다."),
    fn("glBufferData",
       "void glBufferData(GLenum target, GLsizeiptr size, const void *data, GLenum usage);",
       "`target` 슬롯에 꽂혀 있는 버퍼에 `size` 바이트의 저장 공간을 새로 잡고, `data`가 가리키는 곳에서 그만큼을 "
       "복사해 넣는다. 그 버퍼에 전에 있던 내용은 버려진다.",
       params=[("`target`", "슬롯의 이름. 정점 데이터는 `GL_ARRAY_BUFFER`. 버퍼의 이름을 받지 않는다 (2-1강 4.3절)"),
               ("`size`", "==바이트== 수. 원소의 개수가 아니다. 타입 `GLsizeiptr`는 포인터와 같은 크기의 부호 있는 "
                          "정수다"),
               ("`data`", "복사해 올 곳의 주소. `nullptr`이면 공간만 잡고 내용은 정해지지 않은 채로 둔다"),
               ("`usage`", "이 데이터를 어떻게 쓸지에 대한 귀띔 (아래 표)")],
       fails="`size`가 음수이면 `GL_INVALID_VALUE`, 슬롯에 아무것도 꽂혀 있지 않으면 `GL_INVALID_OPERATION`, "
             "공간을 잡지 못하면 `GL_OUT_OF_MEMORY`",
       notes=[("복사다", "호출이 돌아온 뒤에는 GL이 `data`를 다시 보지 않는다. 원래 배열은 지워도 되고 고쳐도 "
                        "버퍼에 닿지 않는다")],
       lib="OpenGL"),
    keep(table([24, 46, 30], ["`usage`", "뜻", "예"], [
        ["`GL_STATIC_DRAW`", "한 번 올리고 여러 번 그린다", "이 강의 삼각형. 대부분의 메시"],
        ["`GL_DYNAMIC_DRAW`", "자주 고치고 여러 번 그린다", "프레임마다 바뀌는 입자, UI"],
        ["`GL_STREAM_DRAW`", "올릴 때마다 한두 번 그리고 버린다", "즉석에서 만드는 디버그 선"],
    ], cell_cls=["lab", "", ""], compact=True),
    p("귀띔일 뿐이라 틀리게 주어도 동작은 같고 속도만 달라질 수 있다. 드라이버는 이 값을 보고 버퍼를 어느 "
      "메모리에 둘지 정한다.")),
    box("ex", "예시: size에 무엇을 넣는가", [
        table([44, 14, 42], ["식", "값", "뜻"], [
            ["`sizeof( vertices )` (위의 배열)", "36", "배열 전체의 바이트 수. 넣어야 하는 값이다"],
            ["`sizeof( vertices ) / sizeof( vertices[0] )`", "9", "원소의 개수. 넣으면 앞의 9바이트만 올라간다"],
            ["`sizeof( p )` (`const float* p = vertices;`)", "8", "포인터의 크기. 배열을 함수 인자로 넘기면 이 값이 된다"],
            ["`sizeof( v )` (`std::vector<float> v`)", "24", "벡터 객체 자체의 크기 (MSVC x64, Release). 원소와 상관없다"],
            ["`v.size() * sizeof( float )`", "36", "벡터라면 이렇게 구한다"],
        ], cell_cls=["lab", "c", ""], compact=True),
        p("틀린 값을 넣어도 컴파일되고 GL 오류도 나지 않는다. 9를 넣으면 정점 0의 x와 y, 그리고 z의 첫 바이트만 "
          "올라간다. 그릴 때 그 뒤를 읽으면 무슨 값이 나올지 정해져 있지 않다. C++20의 `std::span`으로 넘기면 `size_bytes()`가 바이트 수를 준다 "
          "(1-7강 4.4절). 포인터와 길이를 따로 들고 다니다가 어긋나는 일이 없어진다."),
    ]),

    h3("3.3", "올라갔는지 확인하기"),
    p("버퍼에 데이터를 올려도 화면은 그대로다. 삼각형이 나오기 전까지 이 단계가 됐는지는 상태를 읽어서 확인한다 "
      "(2-1강 3.4절). 아래 두 함수는 이 강의 미션에서 확인용으로만 쓴다."),
    table([46, 54], ["함수", "하는 일"], [
        ["`void glGetBufferParameteriv( GLenum target, GLenum pname, GLint* params )`",
         "슬롯에 꽂힌 버퍼의 성질 하나를 읽는다. `pname`에 `GL_BUFFER_SIZE`를 주면 저장 공간의 바이트 수"],
        ["`void glGetVertexAttribiv( GLuint index, GLenum pname, GLint* params )`",
         "꽂힌 VAO에서 속성 하나의 기록을 읽는다 (4.3절). `GL_VERTEX_ATTRIB_ARRAY_ENABLED`, "
         "`GL_VERTEX_ATTRIB_ARRAY_BUFFER_BINDING` 등"],
    ], cell_cls=["lab", ""], compact=True),
    p("디버그 콜백에도 소식이 올 수 있다. 2-1강 6.3절 예시의 둘째 메시지가 바로 이 호출 뒤에 오는 알림이다. "
      "버퍼를 어느 메모리에 두었는지 드라이버가 알려 주는 것이고 오류가 아니다. 오지 않는 드라이버도 있다."),
    box("cs", None,
        "CPU가 쓰는 메모리와 GPU가 쓰는 메모리는 따로 있고, 둘 사이를 오가는 데는 시간이 든다. 그래서 데이터를 "
        "그릴 때마다 보내지 않고 한 번 올려 두고 여러 번 쓴다. 전공서의 메모리 계층과 버스 항목에 닿는다. "
        "`glBufferData`가 돌아온 순간 복사가 끝났는지는 드라이버가 정한다. 약속된 것은 “그 뒤로 `data`를 다시 "
        "보지 않는다”뿐이다."),
    box("api", None,
        "DX11은 `CreateBuffer`에 크기, 쓰임새(`D3D11_BIND_VERTEX_BUFFER`), 초기 데이터를 한 번에 넘겨 "
        "`ID3D11Buffer*`를 받는다. 꽂아 놓고 채우는 단계가 없다. Vulkan은 버퍼를 만드는 일과 메모리를 잡아 "
        "붙이는 일이 따로이고, GPU 전용 메모리에 올리려면 중간 버퍼를 거쳐 복사하는 명령을 직접 낸다."),
], lead="파이프라인의 첫 두 칸이다. 삼각형을 숫자로 적고, 그 숫자를 GPU 쪽으로 올린다.")

ch4 = chapter(4, "정점 속성과 VAO", [
    h3("4.1", "바이트를 잘라 읽는 법"),
    FIG_BYTES.render("버퍼 안의 바이트. 위는 위치만 담은 36바이트이고, 아래는 정점마다 위치와 색을 번갈아 담은 "
                     "72바이트다. 칸 하나가 `float` 하나(4바이트)이고, 아래 숫자는 버퍼 처음부터의 바이트 위치다."),
    p("버퍼는 바이트 덩어리일 뿐이다. 그 안에서 “정점 i의 위치”를 찾으려면 네 가지를 알아야 한다. 어디서 "
      "시작하는가(offset), 성분이 몇 개인가(size), 성분의 타입이 무엇인가(type), 다음 정점의 같은 값까지 몇 "
      "바이트인가(stride)다. 정점 i의 값은 `offset + stride × i`에서 시작한다. 이렇게 잘라 낸 값 한 줄기를 "
      "정점 속성(vertex attribute)이라고 하고, 속성마다 0부터 시작하는 번호가 있다."),
    fn("glVertexAttribPointer",
       "void glVertexAttribPointer(GLuint index, GLint size, GLenum type, GLboolean normalized,\n"
       "                           GLsizei stride, const void *pointer);",
       "속성 하나를 어느 버퍼에서 어떻게 잘라 읽을지 서술한다. 버퍼는 인자로 받지 않는다. 호출하는 순간 "
       "`GL_ARRAY_BUFFER` 슬롯에 꽂혀 있는 버퍼가 그 속성의 버퍼로 기록된다. 기록되는 곳은 꽂혀 있는 VAO다 (4.3절).",
       params=[("`index`", "속성의 번호. 정점 셰이더의 `layout (location = …)`과 같은 숫자여야 한다 (5.1절)"),
               ("`size`", "성분의 개수. 1 〜 4. ==바이트 수가 아니다==. x, y, z면 3"),
               ("`type`", "성분 하나의 타입. `float`이면 `GL_FLOAT`"),
               ("`normalized`", "정수 타입을 0 〜 1(부호가 있으면 -1 〜 1)로 바꿔 읽을지. `GL_FLOAT`에는 뜻이 없다. "
                                "`GL_FALSE`를 준다"),
               ("`stride`", "한 정점에서 다음 정점까지의 바이트 수. 0을 주면 “빈틈없이 붙어 있다”는 뜻으로, "
                            "`size`와 `type`에서 계산한 값을 쓴다"),
               ("`pointer`", "이름과 달리 주소가 아니다. 버퍼 처음부터의 바이트 위치(offset)를 포인터 타입에 담아 "
                             "넘긴다. 0이면 `nullptr`")],
       fails="VAO가 꽂혀 있지 않으면 `GL_INVALID_OPERATION` (코어 프로필). `index`가 `GL_MAX_VERTEX_ATTRIBS` "
             "이상이거나 `size`가 범위 밖이거나 `stride`가 음수이면 `GL_INVALID_VALUE`. 슬롯에 버퍼가 없는데 "
             "`pointer`가 0이 아니면 `GL_INVALID_OPERATION`",
       notes=[("값이 틀리면", "`size`, `stride`, `pointer`가 데이터와 맞지 않아도 범위 안이면 오류가 아니다. 엉뚱한 "
                             "자리의 바이트를 좌표로 읽을 뿐이고, 디버그 콜백은 조용하다 (2-1강 1.2절의 둘째 줄)"),
              ("속성의 개수", "`GL_MAX_VERTEX_ATTRIBS`는 16 이상이다. `glGetIntegerv`로 읽는다")],
       lib="OpenGL"),
    box("ex", "예시: 그림의 두 버퍼를 서술하는 인자", [
        table([20, 10, 10, 16, 12, 12, 20], ["속성", "`index`", "`size`", "`type`", "`stride`", "offset", "정점 2의 시작"], [
            ["위치만: 위치", "0", "3", "`GL_FLOAT`", "12 (또는 0)", "0", "0 + 12 × 2 = 24"],
            ["위치 + 색: 위치", "0", "3", "`GL_FLOAT`", "24", "0", "0 + 24 × 2 = 48"],
            ["위치 + 색: 색", "1", "3", "`GL_FLOAT`", "24", "12", "12 + 24 × 2 = 60"],
        ], cell_cls=["lab", "c", "c", "c", "c", "c", "c"], compact=True),
        code(r"""
struct Vertex                 // plain data: no GL names inside
{
    float position[3];
    float color[3];
};
// stride: sizeof( Vertex ) == 24        offset of the color: offsetof( Vertex, color ) == 12
const void* color_offset = reinterpret_cast<const void*>( offsetof( Vertex, color ) );
""", title="letting the compiler count the bytes (the struct is an example)", tag="syntax"),
        p("아래 줄처럼 두 속성이 한 버퍼에 번갈아 들어 있으면 stride에 0을 쓸 수 없다. 0은 “이 속성끼리 붙어 "
          "있다”는 뜻인데 사이에 다른 속성이 끼어 있기 때문이다. 숫자를 손으로 세는 대신 정점을 구조체로 적고 "
          "`sizeof`와 `offsetof`(`<cstddef>`)에 맡기면, 멤버를 더하거나 순서를 바꿔도 값이 따라온다. 마지막 "
          "인자는 정수를 포인터 타입으로 바꿔서 넘긴다. 버퍼를 쓰지 않던 옛 OpenGL에서 이 자리가 진짜 주소였던 "
          "흔적이다."),
    ]),

    h3("4.2", "속성을 켠다"),
    fn("glEnableVertexAttribArray", "void glEnableVertexAttribArray(GLuint index);",
       "꽂혀 있는 VAO에서 속성 하나를 켠다. 켜진 속성만 버퍼에서 값을 읽는다.",
       params=[("`index`", "켤 속성의 번호")],
       fails="VAO가 꽂혀 있지 않으면 `GL_INVALID_OPERATION` (코어 프로필). `index`가 `GL_MAX_VERTEX_ATTRIBS` "
             "이상이면 `GL_INVALID_VALUE`",
       notes=[("처음 값", "모든 속성이 꺼져 있다. 서술만 하고 켜지 않으면 읽지 않는다"),
              ("꺼진 속성", "오류가 아니다. 셰이더는 모든 정점에서 같은 값 하나를 받는다. 처음 값은 `( 0, 0, 0, 1 )`이다. "
                           "위치 속성이 꺼져 있으면 세 꼭짓점이 한 점에 모여 아무것도 그려지지 않는다"),
              ("짝", "`glDisableVertexAttribArray`. 서술과 켜기의 순서는 상관없다. 그리기 전에만 둘 다 되어 있으면 된다")],
       lib="OpenGL"),

    h3("4.3", "VAO: 서술을 적어 두는 객체"),
    FIG_VAO.render("VAO 하나에 들어 있는 것. 속성마다 켜짐 여부, 읽는 법, 읽어 올 버퍼의 이름이 한 줄씩 있다. 점선은 "
                   "`glVertexAttribPointer`를 부르는 순간 슬롯에 꽂혀 있던 이름이 그 속성의 “버퍼” 칸에 베껴지는 것을 뜻한다."),
    p("4.1절과 4.2절의 호출이 적는 곳이 정점 배열 객체(VAO)다. VAO는 정점 데이터를 담지 않는다. 데이터는 "
      "버퍼에 있고, VAO는 “어느 버퍼를 어떻게 읽는가”라는 기록만 가진다. 그릴 때는 VAO 하나를 꽂는 것으로 "
      "그 기록 전체가 한 번에 돌아온다."),
    keep(table([46, 54], ["함수", "하는 일"], [
        ["`void glGenVertexArrays( GLsizei n, GLuint* arrays )`", "쓰이지 않은 VAO 이름 `n`개를 준다. 이름만 준다"],
        ["`void glBindVertexArray( GLuint array )`",
         "VAO를 꽂는다. 슬롯이 하나뿐이라 `target`이 없다. 처음 꽂을 때 객체가 생긴다. 0을 주면 뽑는다. 받은 적 "
         "없는 이름이면 `GL_INVALID_OPERATION`"],
        ["`void glDeleteVertexArrays( GLsizei n, const GLuint* arrays )`",
         "VAO를 없앤다. 꽂혀 있던 것이면 슬롯이 0이 된다. 가리키던 버퍼는 지워지지 않는다"],
    ], cell_cls=["lab", ""], compact=True),
    p("받고, 꽂고, 고치고, 지우는 차례는 2-1강 4.2절의 버퍼와 같다. 2-1강 미션 3에서 같은 차례를 다뤘다. "
      "꽂혀 있는 VAO의 이름은 `glGetIntegerv`에 `GL_VERTEX_ARRAY_BINDING`을 주어 읽는다.")),
    keep(table([50, 50], ["VAO에 기록되는 것", "VAO에 기록되지 않는 것"], [
        ["속성마다: 켜졌는가", "`GL_ARRAY_BUFFER` 슬롯에 지금 무엇이 꽂혀 있는가"],
        ["속성마다: `size`, `type`, `normalized`, `stride`, offset", "버퍼 안의 데이터"],
        ["속성마다: 서술할 때 `GL_ARRAY_BUFFER`에 꽂혀 있던 버퍼의 이름", "어느 프로그램으로 그릴 것인가"],
        ["인덱스 버퍼 슬롯(`GL_ELEMENT_ARRAY_BUFFER`)에 꽂힌 이름 (2-3강)", "뷰포트, 스위치 같은 그 밖의 상태"],
    ], compact=True),
    p("오른쪽 첫 줄이 가장 자주 밟는 함정이다. `GL_ARRAY_BUFFER` 슬롯은 컨텍스트의 것이고 VAO를 갈아 꽂아도 "
      "바뀌지 않는다. VAO가 기억하는 것은 슬롯이 아니라, 서술하던 순간 슬롯에 있던 이름을 속성마다 베껴 둔 것이다.")),
    code(r"""
glBindVertexArray( vao_a );     // vao_a's attributes read from buffer_a ...
glBufferData( GL_ARRAY_BUFFER, size, data, GL_STATIC_DRAW );    // ... but this fills the slot's buffer
""", title="binding a VAO does not bind \"its\" buffer (names are examples)", tag="bad"),
    p("둘째 줄은 `buffer_a`가 아니라 그때 슬롯에 꽂혀 있던 버퍼를 채운다. 규칙에 맞는 호출이라 디버그 콜백은 "
      "조용하다 (2-1강 4.4절). 거꾸로, 속성을 서술한 뒤에는 `GL_ARRAY_BUFFER`에서 버퍼를 뽑아도 된다. VAO는 "
      "이미 이름을 베껴 두었다."),
    flow([
        ("VAO를 꽂는다", "기록할 곳"),
        ("버퍼를 꽂는다", "읽어 올 곳"),
        ("서술한다", "glVertexAttribPointer", "accent"),
        ("켠다", "glEnableVertexAttribArray", "accent"),
        ("뽑는다", "해도 되고 안 해도 된다"),
    ], "서술하는 순간에 VAO와 버퍼가 둘 다 꽂혀 있어야 한다. 데이터를 올리는 `glBufferData`는 이 줄의 앞이든 뒤든 "
       "그리기 전이면 된다."),
    box("why", "VAO 없이는 그릴 수 없다",
        "엔진은 코어 프로필 컨텍스트를 요청한다 (1-1강 4장). 코어 프로필에서는 VAO가 꽂혀 있지 않으면 속성을 "
        "서술하는 호출도 드로우 콜도 `GL_INVALID_OPERATION`이다. 옛 OpenGL에는 이름이 0인 기본 VAO가 있어서 "
        "VAO를 몰라도 그릴 수 있었고, 인터넷의 오래된 예제는 그렇게 쓰여 있다. 그런 예제를 옮기면 오류 없이 "
        "컴파일되고 화면만 검다."),
    box("ue", None,
        "언리얼에서 같은 자리는 `FVertexDeclarationRHI`다. 정점 스트림의 각 요소(`FVertexElement`)가 스트림 번호, "
        "offset, 타입, 속성 번호, stride를 가진다. `glVertexAttribPointer`의 인자와 한 칸씩 대응한다. 스태틱 "
        "메시가 위치, 탄젠트, UV를 서로 다른 버퍼에 나눠 담는 것도 “속성마다 버퍼를 따로 기록한다”는 같은 구조다."),
    box("api", None,
        "DX11의 입력 레이아웃(`ID3D11InputLayout`)이 VAO의 서술 부분에 해당한다. 다만 버퍼는 레이아웃에 들어가지 "
        "않고 그릴 때 `IASetVertexBuffers`로 따로 꽂는다. stride도 그때 넘긴다. Vulkan은 이 서술을 파이프라인을 "
        "만들 때 구조체로 넘겨서 파이프라인 안에 굽는다. OpenGL 4.3부터는 서술과 버퍼를 나눠 다루는 함수"
        "(`glVertexAttribFormat`, `glBindVertexBuffer`)도 있다. 2-3강의 DSA와 함께 다룬다."),
], lead="버퍼에 올린 것은 바이트 덩어리다. 그 안의 어디가 위치이고 어디가 색인지를 GL에 알려야 한다. 그 설명을 "
        "적어 두는 객체가 VAO다.")

ch5 = chapter(5, "셰이더: 컴파일과 링크", [
    h3("5.1", "가장 작은 셰이더 둘"),
    p("셰이더는 GLSL이라는 언어로 쓴다. C와 닮았고, 벡터와 행렬이 기본 타입으로 들어 있다. 프로그램은 단계마다 "
      "하나씩, 적어도 정점 셰이더와 프래그먼트 셰이더 둘을 내야 한다. 아래가 삼각형을 그리는 데 필요한 가장 "
      "작은 한 쌍이다. 언어 자체는 2-4강에서 다룬다. 여기서는 이 두 덩어리의 줄마다 무슨 뜻인지만 안다."),
    code(r"""
#version 460 core

layout (location = 0) in vec3 aPos;

void main()
{
    gl_Position = vec4( aPos, 1.0 );
}
""", lang="glsl", title="vertex shader: runs once per vertex", tag="syntax"),
    code(r"""
#version 460 core

out vec4 FragColor;

void main()
{
    FragColor = vec4( 1.0, 0.5, 0.2, 1.0 );
}
""", lang="glsl", title="fragment shader: runs once per fragment", tag="syntax"),
    keep(table([36, 64], ["줄", "뜻"], [
        ["`#version 460 core`", "GLSL 4.60, 코어 프로필로 읽으라는 선언. 엔진이 요청한 OpenGL 4.6과 짝이다. 주석과 빈 줄을 "
                              "빼면 맨 처음에 와야 한다"],
        ["`layout (location = 0) in vec3 aPos;`", "0번 속성을 성분 셋짜리 벡터 `aPos`로 받는다. `location`의 숫자가 "
                                                 "`glVertexAttribPointer`의 `index`다 (4.1절). 이름은 마음대로 짓는다"],
        ["`gl_Position = vec4( aPos, 1.0 );`", "`gl_Position`은 GL이 정해 둔 출력이다. 이 정점의 클립 공간 좌표를 적는다. "
                                               "받은 x, y, z에 w로 1을 붙였다 (2.3절)"],
        ["`out vec4 FragColor;`", "프래그먼트 셰이더의 출력을 선언한다. 이름은 마음대로 짓는다. 출력이 하나뿐이면 "
                                 "그것이 화면으로 가는 색이다"],
        ["`FragColor = vec4( 1.0, 0.5, 0.2, 1.0 );`", "빨강, 초록, 파랑, 알파. 각 성분은 0 〜 1이다. 모든 프래그먼트가 "
                                                      "같은 주황색이 된다"],
    ], cell_cls=["lab", ""], compact=True)),
    p("C++ 프로그램이 보기에 셰이더 소스는 글자일 뿐이다. C++ 컴파일러는 그 안을 들여다보지 않는다. 그래서 "
      "GLSL의 오타는 빌드할 때가 아니라 실행 중에, 드라이버 안의 GLSL 컴파일러가 잡는다. 이 강에서는 소스를 "
      "코드 안의 문자열로 둔다. 줄바꿈과 따옴표를 그대로 적을 수 있는 원시 문자열 리터럴(raw string literal)이 "
      "편하다. 파일에서 읽는 것은 2-4강이다."),
    code(r"""
const char* source = R"(#version 460 core
// ... the rest of the shader, written exactly as it should reach the compiler ...
)";
""", title="a raw string literal keeps line breaks; nothing inside R\"( ... )\" is escaped", tag="syntax"),

    h3("5.2", "소스가 프로그램이 되기까지"),
    FIG_SHADER.render("셰이더 객체는 단계 하나의 소스와 그 컴파일 결과를 담는다. 프로그램 객체는 셰이더 객체 둘을 "
                      "이어 붙인 결과를 담는다. 그릴 때 쓰는 것은 프로그램이다."),
    fn("glCreateShader", "GLuint glCreateShader(GLenum type);",
       "빈 셰이더 객체 하나를 만들고 그 이름을 돌려준다. 버퍼와 달리 이름과 객체가 한 번에 생기고, 꽂는 단계가 "
       "없다. 뒤의 함수들은 이름을 인자로 직접 받는다.",
       params=[("`type`", "어느 단계의 셰이더인가. `GL_VERTEX_SHADER` 또는 `GL_FRAGMENT_SHADER`. 다른 단계도 "
                         "있지만 이 강의에서는 둘만 쓴다")],
       returns="새 셰이더 객체의 이름. 만들지 못하면 0",
       fails="`type`이 셰이더 단계의 상수가 아니면 `GL_INVALID_ENUM`이고 0을 돌려준다",
       lib="OpenGL"),
    fn("glShaderSource",
       "void glShaderSource(GLuint shader, GLsizei count, const GLchar *const*string, const GLint *length);",
       "셰이더 객체에 소스 글자를 넣는다. 전에 넣은 소스는 버려진다. 넣기만 하고 컴파일하지는 않는다.",
       params=[("`shader`", "소스를 넣을 셰이더 객체의 이름"),
               ("`count`", "문자열의 개수. 소스를 여러 조각으로 나눠 넘길 수 있고, GL이 차례로 이어 붙인다. 통째로 "
                          "넘기면 1"),
               ("`string`", "문자열의 주소가 `count`개 든 배열. 문자열이 하나여도 “포인터의 주소”를 넘긴다. "
                           "`GLchar`는 `char`다"),
               ("`length`", "문자열마다의 글자 수가 든 배열. `nullptr`이면 모두 0으로 끝나는 문자열로 읽는다")],
       notes=[("복사다", "GL이 글자를 객체 안으로 복사한다. 호출이 돌아온 뒤 원래 문자열은 없어져도 된다")],
       lib="OpenGL"),
    fn("glCompileShader", "void glCompileShader(GLuint shader);",
       "셰이더 객체에 들어 있는 소스를 컴파일한다. 결과는 객체 안에 기록된다.",
       params=[("`shader`", "컴파일할 셰이더 객체의 이름")],
       returns="없다. 성공했는지도 돌려주지 않는다",
       fails="GLSL이 틀려도 GL 오류는 나지 않는다. `glGetError`는 `GL_NO_ERROR`를 준다. `gl*` 호출의 규칙을 어긴 것이 "
             "아니라 넘긴 글이 틀린 것이기 때문이다. 결과는 직접 물어야 한다 (5.3절)",
       lib="OpenGL"),

    h3("5.3", "컴파일 결과는 물어야 안다"),
    fn("glGetShaderiv", "void glGetShaderiv(GLuint shader, GLenum pname, GLint *params);",
       "셰이더 객체의 성질 하나를 읽어 `params`가 가리키는 곳에 적는다.",
       params=[("`pname`", "`GL_COMPILE_STATUS`: 마지막 컴파일이 성공했으면 `GL_TRUE`, 아니면 `GL_FALSE`. "
                          "`GL_INFO_LOG_LENGTH`: 컴파일러가 남긴 글의 길이. 끝의 0을 포함한 글자 수이고, 글이 없으면 0"),
               ("`params`", "값을 받을 `GLint` 하나의 주소")],
       lib="OpenGL"),
    fn("glGetShaderInfoLog",
       "void glGetShaderInfoLog(GLuint shader, GLsizei bufSize, GLsizei *length, GLchar *infoLog);",
       "컴파일러가 남긴 글(info log)을 `infoLog`가 가리키는 곳에 복사한다. 오류와 경고가 사람이 읽는 문장으로 들어 있다.",
       params=[("`bufSize`", "`infoLog`가 가리키는 곳의 크기(글자 수). 끝의 0까지 포함해 이만큼만 적는다. 글이 더 길면 잘린다"),
               ("`length`", "실제로 적은 글자 수(끝의 0은 빼고)를 받을 곳. 필요 없으면 `nullptr`"),
               ("`infoLog`", "글을 받을 곳. `GL_INFO_LOG_LENGTH`로 길이를 먼저 물어 그만큼 잡거나, 넉넉한 고정 크기로 잡는다")],
       notes=[("성공해도 글이 있을 수 있다", "경고만 있는 경우다. 성공 여부는 글의 유무가 아니라 `GL_COMPILE_STATUS`로 가린다")],
       lib="OpenGL"),
    box("ex", "예시: 세미콜론 하나를 뺐을 때", [
        p("정점 셰이더의 `gl_Position = vec4( aPos, 1.0 )` 뒤에서 세미콜론을 뺀다. C++ 빌드는 성공한다. 실행하면 "
          "`glCompileShader`는 조용히 돌아오고, `GL_COMPILE_STATUS`는 `GL_FALSE`가 되고, info log에 아래 같은 글이 남는다."),
        console(Raw(
            '<span class="err">0(8) : error C0000: syntax error, unexpected \'}\', expecting \',\' or \';\' at token "}"</span>\n'
            '\n'
            '<span class="err">ERROR: 0:8: \'}\' : syntax error syntax error</span>'
        ), title="같은 오류에 대한 info log 두 가지 (드라이버마다 문장과 형식이 다르다. 값은 예시)"),
        p("앞의 0은 `glShaderSource`에 넘긴 문자열 가운데 몇 번째인가이고, 그 뒤가 그 문자열 안의 줄 번호다. "
          "오류는 세미콜론이 빠진 줄이 아니라 그다음 줄에서 난다. 줄 번호는 넘긴 문자열의 첫 글자부터 센다. "
          "원시 문자열을 `R\"(` 다음 줄에서 시작하면 첫 줄이 빈 줄이 되어 번호가 하나씩 밀린다. 문장의 형식은 "
          "드라이버마다 다르므로 코드에서 문장을 해석하려 하지 않고, 통째로 로그에 남긴다."),
    ]),
    p("디버그 콜백으로도 같은 소식이 올 수 있다. 2-1강 6.3절 표의 출처 `SHADER_COMPILER`가 그 자리다. 다만 "
      "보낼지는 드라이버가 정하므로 콜백만 믿지 않는다. 컴파일할 때마다 `GL_COMPILE_STATUS`를 묻는 것이 "
      "빠뜨릴 수 없는 길이다."),

    h3("5.4", "링크: 둘을 하나로"),
    keep(table([46, 54], ["함수", "하는 일"], [
        ["`GLuint glCreateProgram( void )`", "빈 프로그램 객체를 만들고 이름을 돌려준다. 실패하면 0"],
        ["`void glAttachShader( GLuint program, GLuint shader )`",
         "셰이더 객체를 프로그램에 붙인다. 이미 붙어 있으면 `GL_INVALID_OPERATION`"],
        ["`void glLinkProgram( GLuint program )`",
         "붙어 있는 셰이더들을 이어 실행할 수 있는 프로그램으로 만든다. 결과는 객체 안에 기록되고, 돌려주는 값은 없다"],
        ["`void glGetProgramiv( GLuint program, GLenum pname, GLint* params )`",
         "`GL_LINK_STATUS`와 `GL_INFO_LOG_LENGTH`를 읽는다. 뜻은 셰이더 쪽과 같다"],
        ["`void glGetProgramInfoLog( GLuint program, GLsizei bufSize, GLsizei* length, GLchar* infoLog )`",
         "링커가 남긴 글을 복사한다. 인자의 뜻은 `glGetShaderInfoLog`와 같다"],
    ], cell_cls=["lab", ""], compact=True),
    p("확인하는 절차가 컴파일과 똑같다. 시키고, 상태를 묻고, 실패했으면 글을 읽는다. 함수의 이름만 `Shader`에서 "
      "`Program`으로 바뀐다. 한 프로그램에서 이 절차를 세 번(셰이더 둘, 프로그램 하나) 되풀이하게 된다.")),
    keep(table([22, 39, 39], ["", "컴파일이 잡는다", "링크가 잡는다"], [
        ["보는 범위", "셰이더 하나의 안", "셰이더와 셰이더 사이"],
        ["예", "문법 오류. 선언하지 않은 이름. 타입이 맞지 않는 대입",
         "`main`이 없는 단계. 앞 단계가 내보내지 않은 값을 뒤 단계가 받아 쓴다. 같은 이름의 출력과 입력이 타입이 다르다"],
        ["앞 단계가 실패했다면", "—", "컴파일에 실패한 셰이더가 붙어 있으면 링크도 실패한다"],
    ], cell_cls=["lab", "", ""], compact=True),
    p("`main`의 이름을 `mian`으로 잘못 쓴 셰이더는 컴파일에 성공한다. 문법에 맞는 함수 하나가 있을 뿐이기 "
      "때문이다. 그 단계에 `main`이 없다는 것은 링크할 때 드러난다. C++에서 선언만 있고 정의가 없는 함수를 "
      "링커가 잡는 것과 같은 구조다 (1-1강 2.1절).")),
    fn("glUseProgram", "void glUseProgram(GLuint program);",
       "프로그램 하나를 “현재 프로그램”으로 정한다. 그 뒤의 드로우 콜은 이 프로그램의 셰이더로 그린다. 버퍼의 "
       "`glBindBuffer`에 해당하는 호출이다 (2-1강 4.3절의 표).",
       params=[("`program`", "쓸 프로그램의 이름. 0을 주면 현재 프로그램이 없는 상태가 된다")],
       fails="링크에 성공한 적이 없는 프로그램이면 `GL_INVALID_OPERATION`이고 현재 프로그램은 바뀌지 않는다",
       notes=[("상태다", "다시 바꿀 때까지 남는다. 프레임이 넘어가도 그대로다 (2-1강 3.3절)"),
              ("프로그램 없이 그리면", "오류가 아니다. 결과가 정해져 있지 않고, 대개 아무것도 그려지지 않는다. 디버그 콜백은 조용하다"),
              ("읽기", "`glGetIntegerv`에 `GL_CURRENT_PROGRAM`을 주면 현재 프로그램의 이름이 나온다")],
       lib="OpenGL"),

    h3("5.5", "셰이더 객체는 링크가 끝나면 필요 없다"),
    p("링크가 성공하면 프로그램 객체가 실행할 것을 자기 안에 갖는다. 재료였던 셰이더 객체 둘은 그 뒤로 쓰이지 "
      "않는다. C++에서 실행 파일이 만들어진 뒤에 `.obj` 파일이 없어도 되는 것과 같다."),
    table([40, 60], ["함수", "하는 일"], [
        ["`void glDetachShader( GLuint program, GLuint shader )`", "프로그램에서 셰이더를 뗀다. 이미 링크된 결과는 그대로다"],
        ["`void glDeleteShader( GLuint shader )`",
         "셰이더 객체를 지운다. 프로그램에 붙어 있는 동안에는 “지울 것”이라는 표시만 되고, 떼어지거나 그 프로그램이 "
         "지워질 때 사라진다. 0은 말없이 넘어간다"],
        ["`void glDeleteProgram( GLuint program )`",
         "프로그램 객체를 지운다. 현재 프로그램이면 표시만 되고, 다른 프로그램으로 바뀔 때 사라진다. 붙어 있던 "
         "셰이더는 떼어진다"],
    ], cell_cls=["lab", ""], compact=True),
    p("어떤 이름이 지금 객체인지는 `glIsShader`와 "
      "`glIsProgram`으로 묻는다. 셰이더 객체를 언제 지울지는 7.2절에서 정한다."),
    h3("5.6", "단계 사이로 값 넘기기"),
    p("정점 셰이더가 `out`으로 선언한 변수와 프래그먼트 셰이더가 `in`으로 선언한 변수는, 이름과 타입이 같으면 "
      "링크할 때 이어진다. 정점 셰이더는 꼭짓점마다 값을 하나씩 적는다. 래스터화 단계가 세 꼭짓점의 값을 섞어 "
      "프래그먼트마다 하나씩 만들어 넘긴다 (2.2절). 미션의 마지막에 색을 이 길로 보낸다."),
    code(r"""
// vertex shader: new declarations            // fragment shader: new declaration
layout (location = 1) in vec3 aColor;         in vec3 vColor;       // same name, same type as the out
out vec3 vColor;
""", lang="glsl", title="declarations only; what each main() does with them is left as an exercise", tag="syntax"),
    table([40, 60], ["이렇게 쓰면", "일어나는 일"], [
        ["두 변수의 이름이 다르다", "링크 오류. 뒤 단계가 받아 쓰는 값을 앞 단계가 내보내지 않았다 (5.4절의 표)"],
        ["이름은 같고 타입이 다르다", "링크 오류"],
        ["정점 셰이더가 `out` 변수에 값을 적지 않는다", "오류가 아니다. 프래그먼트 셰이더가 받는 값이 정해져 있지 않다"],
        ["프래그먼트 셰이더가 받은 값을 출력에 쓰지 않는다", "오류가 아니다. 색이 전과 같다"],
    ], cell_cls=["lab", ""], compact=True),
    p("출력 색은 성분이 넷이고 넘어온 색은 셋이다. 5.1절에서 위치에 w를 붙인 것과 같은 방법으로 알파를 붙인다."),
    box("cs", None,
        "드라이버 안에 컴파일러가 통째로 들어 있다. GLSL 글자를 받아 구문을 분석하고, 그 GPU의 명령으로 바꾼다. "
        "단계별로 따로 번역한 뒤 서로 주고받는 값을 맞춰 잇는 구조는 C++의 번역 단위와 링커 그대로다. 컴파일러 "
        "교재의 분리 컴파일과 심벌 해석 항목에 닿는다. 드라이버마다 컴파일러가 달라서, 한 PC에서 되는 셰이더가 "
        "다른 PC에서 오류를 내는 일이 실제로 있다."),
    box("ue", None,
        "언리얼은 머티리얼 그래프를 HLSL 글자로 바꾼 뒤 플랫폼마다 미리 컴파일해 둔다. 에디터에서 머티리얼을 "
        "고쳤을 때 뜨는 “Compiling Shaders”가 이 단계다. 실행 중에 드라이버가 글자를 컴파일하는 OpenGL과 달리, "
        "오류가 에디터의 머티리얼 창에서 먼저 드러난다."),
    box("api", None,
        "DX11과 DX12는 HLSL을 미리 바이트코드로 컴파일하고, 실행 중에는 바이트코드를 넘겨 셰이더 객체를 만든다. "
        "Vulkan은 SPIR-V라는 중간 코드만 받는다. 둘 다 글자를 해석하는 일이 드라이버 밖에 있다. 프로그램 객체에 "
        "해당하는 “링크 결과”가 따로 없고, 셰이더들은 파이프라인 상태를 만들 때 함께 묶인다."),
], lead="정점을 어디에 둘지와 픽셀을 무슨 색으로 칠할지는 GL이 정해 주지 않는다. 프로그램이 GLSL로 써서 넘기고, "
        "드라이버가 실행 중에 컴파일한다. 컴파일도 링크도 실패를 스스로 알려 주지 않는다.")

ch6 = chapter(6, "드로우 콜", [
    h3("6.1", "그리라는 호출"),
    FIG_DRAW.render("드로우 콜이 읽는 것. 2-1강 3.1절의 다섯 갈래로 보면 왼쪽 셋은 “정해 두는” 호출의 결과이고, "
                    "가운데가 “쓰는” 호출이다."),
    fn("glDrawArrays", "void glDrawArrays(GLenum mode, GLint first, GLsizei count);",
       "꽂혀 있는 VAO의 켜진 속성들에서 정점을 차례로 읽어, 현재 프로그램으로 도형을 그린다.",
       params=[("`mode`", "정점들을 어떤 도형으로 묶을지 (6.2절). 삼각형이면 `GL_TRIANGLES`"),
               ("`first`", "몇 번째 정점부터 읽을지. 처음부터면 0"),
               ("`count`", "정점 몇 개를 읽을지. ==삼각형의 개수가 아니다==. 삼각형 하나면 3")],
       fails="VAO가 꽂혀 있지 않으면 `GL_INVALID_OPERATION` (코어 프로필). `mode`가 틀리면 `GL_INVALID_ENUM`, "
             "`count`가 음수이면 `GL_INVALID_VALUE`",
       notes=[("오류가 아닌 것들", "현재 프로그램이 없다. 속성이 꺼져 있다. `count`가 3보다 작다. 삼각형이 NDC 상자 밖에 "
                                  "있다. 전부 규칙에 맞는 호출이고, 아무것도 그려지지 않을 뿐이다"),
              ("버퍼보다 많이 읽으면", "`first + count`가 버퍼에 든 정점 수를 넘어도 GL은 검사하지 않는다. 무엇을 읽을지 "
                                      "정해져 있지 않고 프로그램이 죽을 수도 있다"),
              ("남는 정점", "`GL_TRIANGLES`에서 `count`가 3의 배수가 아니면 끝의 한두 개는 버려진다")],
       lib="OpenGL"),
    p("드로우 콜은 프레임마다 부른다. back buffer는 프레임마다 지워지기 때문이다 (1-2강 5장). 객체를 만드는 "
      "호출은 한 번이면 된다. 프로그램과 VAO를 고르는 호출은 상태를 정하는 것이라 한 번만 해도 남지만 "
      "(2-1강 3.3절), 그릴 것이 둘 이상이 되면 그리기 직전마다 다시 골라야 한다. 어느 쪽으로 할지는 "
      "7.2절에서 정한다."),

    h3("6.2", "도형의 종류"),
    FIG_MODES.render("같은 정점 여섯 개를 `mode`만 바꿔 그린 모습. 숫자는 버퍼에 든 순서다."),
    table([26, 50, 24], ["`mode`", "정점을 묶는 법", "정점 n개로"], [
        ["`GL_POINTS`", "정점 하나가 점 하나", "점 n개"],
        ["`GL_LINES`", "둘씩 끊어서 선 하나", "선 n / 2개"],
        ["`GL_LINE_STRIP`, `GL_LINE_LOOP`", "차례로 이어진 선. `LOOP`는 끝과 처음을 한 번 더 잇는다", "선 n - 1개, n개"],
        ["`GL_TRIANGLES`", "셋씩 끊어서 삼각형 하나", "삼각형 n / 3개"],
        ["`GL_TRIANGLE_STRIP`", "앞의 두 정점과 새 정점 하나로 삼각형 하나", "삼각형 n - 2개"],
    ], cell_cls=["lab", "", "c"], compact=True),
    p("이 강의는 `GL_TRIANGLES`만 쓴다. 나머지는 미션에서 "
      "한 번 눈으로 보고 넘어간다. 아래 둘은 그때 쓰는 상태 함수다. 둘 다 상태라서 되돌릴 때까지 남는다."),
    table([46, 54], ["함수", "하는 일"], [
        ["`void glPolygonMode( GLenum face, GLenum mode )`",
         "삼각형을 채울지(`GL_FILL`, 처음 값), 변만 그릴지(`GL_LINE`) 정한다. `face`에는 `GL_FRONT_AND_BACK`만 줄 수 있다"],
        ["`void glPointSize( GLfloat size )`", "`GL_POINTS`로 그리는 점의 지름(픽셀). 처음 값은 1이라 잘 보이지 않는다"],
    ], cell_cls=["lab", ""], compact=True),

    h3("6.3", "창 크기와 뷰포트"),
    p("1-2강 6장에서 창 크기가 바뀌면 `cbFramebufferSize`가 불리게 하고 그 안에서 `glViewport`를 부르게 했다. "
      "그때는 그리는 것이 없어서 효과를 볼 수 없었다. 이제 삼각형이 있으므로 그 통로가 일하는지 눈으로 본다."),
    table([30, 35, 35], ["", "뷰포트를 새 크기에 맞춘다", "뷰포트를 그대로 둔다"], [
        ["800 × 600 창을 1200 × 900으로 키우면", "삼각형이 창과 함께 커진다. 창에서 차지하는 비율이 같다",
         "삼각형이 왼쪽 아래 800 × 600 안에 같은 픽셀 크기로 남는다"],
        ["창을 가로로만 늘이면", "삼각형이 가로로 늘어난다", "삼각형은 그대로이고 오른쪽에 배경색만 늘어난다"],
        ["배경색 지우기", "창 전체", "창 전체. `glClear`는 뷰포트를 보지 않는다 (1-2강 6장)"],
    ], cell_cls=["lab", "", ""], compact=True),
    p("뷰포트는 컨텍스트가 처음 창에 연결될 때 그 창의 크기로 정해진다. 그래서 창 크기를 건드리지 않는 동안에는 "
      "`glViewport`를 한 번도 부르지 않아도 삼각형이 제자리에 나온다. 맞춘 쪽에서 삼각형이 늘어나는 것은 "
      "버그가 아니다. NDC가 창의 비율을 모르기 때문이고 (2.3절), 바로잡는 것은 2-6강의 일이다."),

    h3("6.4", "치우기"),
    p("만든 객체 다섯 가운데 셰이더 둘은 링크 뒤에 지울 수 있다 (5.5절). 나머지 셋은 그리는 동안 내내 필요하고, "
      "루프가 끝난 뒤에 지운다. 지우는 함수는 `glDeleteVertexArrays`(4.3절), `glDeleteBuffers`(2-1강 4.2절), "
      "`glDeleteProgram`(5.5절)이다. 셋 다 컨텍스트가 살아 있을 때만 부를 수 있다. 엔진의 `Shutdown()`이 창을 "
      "없애면 컨텍스트도 사라지므로 (1-4강 4.2절), 지우는 줄은 `Run()`이 돌아온 뒤, `Shutdown()` 앞에 둔다."),
    p("지우지 않아도 컨텍스트가 사라질 때 그 안의 객체는 함께 사라진다 (2-1강 2.1절). 프로그램이 곧 끝나는 지금은 "
      "결과가 같다. 그래도 지우는 줄을 쓰는 까닭은 둘이다. 실행 중에 객체를 만들고 버리기 시작하면(장면이 바뀔 때) "
      "지우지 않은 객체가 쌓인다. 그리고 “누가 언제 지우는가”는 Part 3에서 클래스를 설계할 때 맨 먼저 정해야 "
      "하는 것이라, 지금 손으로 해 본 경험이 그때의 재료가 된다."),
    box("ue", None,
        "언리얼에서 드로우 콜은 `FRHICommandList::DrawPrimitive`와 `DrawIndexedPrimitive`다. 화면의 `stat RHI`에 "
        "나오는 “DrawPrimitive calls”가 이 호출의 횟수다. 드로우 콜마다 상태를 맞추는 비용이 들기 때문에, 같은 "
        "메시와 머티리얼을 쓰는 물체를 한 번에 그리도록 묶는 일(인스턴싱, 배칭)이 최적화의 큰 주제가 된다."),
    box("api", None,
        "DX11은 `Draw( 3, 0 )`이다. 도형의 종류는 인자가 아니라 `IASetPrimitiveTopology`로 정해 두는 상태다. "
        "Vulkan은 `vkCmdDraw`이고 도형의 종류가 파이프라인 안에 구워져 있다. 두 API 모두 뷰포트를 정하지 않으면 "
        "그려지지 않는다. 처음 값이 창 크기로 잡혀 있는 것은 OpenGL의 편의다."),
], lead="준비한 것을 실제로 쓰는 호출이다. 인자는 셋뿐이고, 무엇을 어떻게 그릴지는 전부 그 순간의 상태에서 읽는다.")

ch7 = chapter(7, "설계", [
    h3("7.1", "파일 배치와 코드가 놓이는 자리"),
    tree("""
Client/
└── main.cpp  #vertex data, shader sources, setup, the draw call, cleanup
Engine/  #not touched in this lesson
Docs/
└── WrapList.md  #new lines (7.4, the name is the one chosen in lesson 2-1)
"""),
    table([30, 34, 36], ["자리", "여기서 하는 일", "이유"], [
        ["`main`: `Init` 뒤, `Run()` 앞", "객체 다섯을 만들고 채운다. 컴파일과 링크를 확인한다",
         "`gl*`은 GLAD가 끝난 뒤에만 부를 수 있다 (1-1강 5.2절). 한 번만 하면 된다"],
        ["`cbUpdate`", "프로그램과 VAO를 고르고 드로우 콜을 부른다", "프레임마다 지워지므로 프레임마다 그린다"],
        ["`cbFramebufferSize`", "뷰포트를 새 크기에 맞춘다. 1-2강에서 이미 썼다", "6.3절"],
        ["`main`: `Run()` 뒤, `Shutdown()` 앞", "남은 객체를 지운다", "컨텍스트가 살아 있어야 한다 (6.4절)"],
    ], cell_cls=["lab", "", ""], compact=True),
    p("이 강의 `gl*` 코드는 전부 Client의 임시 코드다. Part 3에서 엔진의 클래스로 옮겨 간다. 엔진 쪽 파일은 "
      "고치지 않는다."),

    h3("7.2", "결정할 것"),
    table([19, 37, 44], ["결정", "선택지", "따져 볼 것"], [
        ["셰이더 소스를 두는 곳", "`main.cpp` 안의 문자열 리터럴 / 소스만 모은 헤더 파일",
         "소스가 두 벌뿐이다. 2-4강에서 파일로 옮기면 이 문자열은 사라진다. 그때 고칠 곳이 몇 군데인가"],
        ["객체의 이름을 `cbUpdate`에 전하는 방법", "파일 범위 변수 / `cbUpdate`를 람다로 바꿔 캡처한다",
         "`cbUpdate`는 인자로 `float` 하나만 받는다. Update 콜백의 그릇은 `std::function`이다 (1-2강 4.2절). "
         "그리는 데 이름이 필요한 객체는 다섯 가운데 몇인가"],
        ["컴파일·링크가 실패했을 때", "로그만 남기고 계속 간다 / 로그를 남기고 `main`을 끝낸다 / `ASSERT`로 멈춘다",
         "지금 소스는 코드 안의 글자다. 틀렸다면 버그인가 실패인가 (1-6강 2.1절). 2-4강에서 파일로 옮긴 뒤에는 "
         "답이 달라지는가. 계속 가면 그 뒤의 호출들은 무엇을 하는가"],
        ["info log를 받을 곳", "고정 크기 배열 / 길이를 먼저 물어 그만큼 잡는다",
         "고정 크기는 줄이 적고, 글이 길면 잘린다. 물어서 잡으면 호출이 하나 늘고 잘리지 않는다. 길이가 0일 때는"],
        ["준비가 끝난 뒤 뽑을 것인가", "VAO와 버퍼를 0으로 되돌린다 / 꽂힌 채로 둔다",
         "2-1강 3.3절의 두 규칙. 뽑아 두면 뒤의 코드가 실수로 고치지 못한다. 그리는 쪽이 어차피 다시 꽂는가"],
        ["셰이더 객체를 지우는 때", "링크를 확인한 직후 / 끝날 때 다른 객체와 함께",
         "5.5절. 링크가 실패했을 때도 지워지는가. 끝까지 들고 있으려면 이름 둘을 더 보관해야 한다"],
        ["함수로 나눌 것인가", "전부 `main`에 차례로 쓴다 / 되풀이되는 절차를 함수로 뺀다",
         "컴파일하고 확인하는 절차가 셰이더마다 똑같다. 함수로 나누는 것은 괜찮다. GL 객체의 이름을 멤버로 쥐는 "
         "클래스는 만들지 않는다 (2-1강 7.4절)"],
    ], cell_cls=["lab", "", ""], compact=True),
    box("decide", None,
        "일곱 가지에 정답은 없다. 미션 전에 행마다 하나를 고르고 이유를 한 줄씩 적어 둔다. 셋째가 가장 무겁다. "
        "1-6강에서 정한 정책을 처음으로 GL 코드에 적용하는 자리다. 어느 쪽을 고르든 Part 3에서 이 코드의 자리와 "
        "모양을 다시 정한다."),

    keep(h3("7.3", "선언 스케치"),
    code(r"""
// One shader stage: create, give the source, compile, check, log the info log on failure.
// What does it return when compilation fails? Who deletes the object then? (decision 3)
GLuint CompileShader( GLenum type, const char* source );

// Attach, link, check, log. Who deletes the two shader objects, and when? (decision 6)
GLuint LinkProgram( GLuint vertex_shader, GLuint fragment_shader );

namespace
{
    // Names that must outlive main's setup block (decision 2).
    // Which of the five objects does the draw call need by name? Which does cleanup need?
    GLuint g_triangle_vao{};
    GLuint g_triangle_vbo{};
    GLuint g_program{};
}
""", title="Client/main.cpp: one possible split (decision 7; all names are examples)", tag="sketch"),
    p("함수 둘의 본문은 5장의 카드에 나온 호출을 차례로 부르는 것이다. 차례는 5.2절의 그림에 있다. 본문에서 "
      "정해야 하는 것은 실패했을 때의 길이다.")),

    keep(h3("7.4", "감싸고 싶은 것 목록에 더하기"),
    p("2-1강 7.4절에서 시작한 목록을 이어 간다. 이 강은 Part 2에서 `gl*` 호출이 가장 많이 늘어나는 강이라 "
      "목록도 가장 많이 길어진다. 규칙은 같다. 불편했던 사실만 적고 해법은 적지 않는다."),
    table([10, 44, 36, 10], ["강", "되풀이했거나 불편했던 것", "그때 일어난 일", "횟수"], [
        ["2-2", "(예) 컴파일하고, 상태를 묻고, 글을 읽는 절차를 세 번 썼다", "한 곳에서 상태 확인을 빼먹어 검은 화면이 나왔다", "3"],
        ["2-2", "(예) stride와 offset을 손으로 세어 적었다", "색 속성을 더할 때 한 곳을 고치지 않았다", "2"],
        ["2-2", "(예) 지우는 줄을 만든 줄과 멀리 떨어진 곳에 썼다", "버퍼 하나를 지우지 않은 것을 나중에 알았다", "1"],
    ], cell_cls=["c", "", "", "c"], compact=True)),

    keep(h3("7.5", "이 강에서 하지 않는 것"),
    table([32, 68], ["미루는 것", "이유"], [
        ["정점을 여러 삼각형이 함께 쓰기", "2-3강이다. 인덱스 버퍼가 필요하다. 꽂지 않고 고치는 함수들(DSA)도 그때 다룬다"],
        ["셰이더를 파일에서 읽기, 실행 중에 값 넘기기", "2-4강이다. 파일 읽기는 1-7강의 함수를 쓰고, 값은 uniform으로 넘긴다"],
        ["삼각형이 창의 비율에 따라 늘어나는 것 바로잡기", "2-6강이다. 행렬이 필요하다"],
        ["움직이는 삼각형", "정점 데이터를 프레임마다 다시 올리면 되지만, 제대로 된 방법은 2-4강의 uniform과 2-6강의 행렬이다"],
        ["GL 호출을 클래스로 감싸기", "Part 3이다 (7.4절)"],
    ], cell_cls=["lab", ""], compact=True)),
], lead="엔진은 고치지 않는다. 새 코드는 전부 `Client/main.cpp`에 들어간다. 어디에 무엇을 둘지와 실패했을 때 "
        "어떻게 할지는 직접 정한다.")

def steps_two_pages(items: list, on_first: int) -> Raw:
    """steps() with a page break after step `on_first`.

    With the pass conditions written out the ten steps need two pages. steps()
    numbers from 1 on every call, so it cannot simply be called twice.
    """
    marker = '<div class="step">'
    parts = str(steps(items)).split(marker)
    assert len(parts) == len(items) + 1, "steps() markup changed: look at common.steps()"
    return Raw(marker.join(parts[:on_first + 1]) + pagebreak() + marker + marker.join(parts[on_first + 1:]))


ch8 = chapter(8, "구현 미션", [
    steps_two_pages([
        ("시작 코드를 읽고, 결정을 적는다",
         "할 일은 둘이다. (가) 1.3절 표의 다섯 줄마다 시작 코드에서 “볼 자리”를 찾아 파일과 함수를 적는다. "
         "(나) 7.2절의 일곱 가지를 하나씩 고르고 이유를 한 줄씩 적는다. **통과:** 실행하면 시작할 때의 로그에 디버그 "
         "컨텍스트가 “맞다”로 찍히고, 일곱 결정이 글로 적혀 있다.",
         ["2-1강을 끝낸 뒤 콜백을 건드린 적이 있다면 `glDebugMessageInsert`로 한 줄을 넣어 살아 있는지 본다 (2-1강 6.5절)."]),
        ("정점 데이터를 버퍼에 올린다",
         "삼각형의 꼭짓점 셋을 NDC로 정해 `float` 배열로 적는다. 2.3절 그림의 값을 써도 되고 직접 정해도 된다. "
         "`Init`이 성공한 뒤에 버퍼 이름을 하나 받아 `GL_ARRAY_BUFFER`에 꽂고 데이터를 올린다. **통과:** 그 슬롯에 "
         "꽂힌 버퍼의 `GL_BUFFER_SIZE`를 읽어 찍으면 `float` 아홉 개의 바이트 수가 나온다. 화면은 아직 그대로다.",
         ["크기 인자에 무엇을 넣는지는 3.2절 예시의 표에 있다. 읽는 함수는 3.3절의 표에 있다."]),
        ("VAO를 만들고 위치 속성을 서술한다",
         "VAO 이름을 하나 받아 꽂는다. 0번 속성이 2단계의 버퍼에서 `float` 셋씩을 읽도록 서술하고, 그 속성을 켠다. "
         "**통과:** `glGetVertexAttribiv`로 0번 속성을 읽으면 켜져 있고, 기록된 버퍼의 이름이 2단계에서 받은 이름과 "
         "같다. 디버그 콜백에 오류가 없다.",
         ["서술하는 순간에 꽂혀 있어야 하는 것이 둘이다 (4.3절의 흐름 그림).",
          "콜백에 `GL_INVALID_OPERATION`이 왔다면 4.1절 카드의 “실패하면” 첫 문장을 본다."]),
        ("셰이더 둘을 컴파일하고 결과를 확인한다",
         "5.1절의 두 소스를 문자열로 적는다. 단계마다 셰이더 객체를 만들고, 소스를 넣고, 컴파일하고, "
         "`GL_COMPILE_STATUS`를 묻는다. 실패했으면 어느 단계인지와 info log를 Error 로그로 남기고, 7.2절의 셋째 "
         "결정대로 한다. **통과:** 정점 셰이더에서 세미콜론 하나를 빼고 실행하면 단계의 이름과 컴파일러의 글이 로그에 "
         "찍힌다. 되돌리면 조용하다. 프래그먼트 셰이더로도 한 번 해 본다.",
         ["`glShaderSource`의 셋째 인자는 문자열이 아니라 문자열의 주소를 담은 배열이다 (5.2절 카드).",
          "로그에 단계의 이름이 없으면 둘 중 어느 쪽이 틀렸는지 알 수 없다."]),
        ("프로그램을 링크하고 결과를 확인한다",
         "프로그램 객체를 만들어 셰이더 둘을 붙이고 링크한 뒤 `GL_LINK_STATUS`를 묻는다. 실패했으면 info log를 Error "
         "로그로 남기고 셋째 결정대로 한다. 셰이더 객체는 여섯째 결정대로 지운다. **통과:** 한쪽 셰이더의 `main`을 "
         "다른 이름으로 바꾸고 실행하면 컴파일은 통과하고 링크 실패가 로그에 찍힌다. 되돌리면 조용하다.",
         ["확인하는 절차는 4단계와 같고 함수의 이름만 다르다 (5.4절의 표)."]),
        ("삼각형을 그린다",
         "`cbUpdate`에서 프로그램과 VAO를 고르고 드로우 콜을 부른다. 객체의 이름을 `cbUpdate`에 전하는 방법은 "
         "둘째 결정이다. **통과:** 창에 주황색 삼각형이 보인다. 디버그 콜백에 오류가 없다. 보이지 않으면 9장의 표를 "
         "위에서부터 본다.",
         ["`glDrawArrays`의 셋째 인자는 정점의 개수다 (6.1절 카드)."]),
        ("창 크기, 뷰포트, NDC를 눈으로 본다",
         "실험이 셋이다. (가) 창의 모서리를 끌어 크기와 비율을 바꾼다. (나) `cbFramebufferSize`를 등록하는 줄을 "
         "잠시 빼고 같은 일을 한다. (다) 꼭짓점 하나의 x를 1보다 큰 값으로 바꾼다. 볼 때마다 삼각형이 어떻게 "
         "보였는지 적는다. **통과:** 세 관찰이 적혀 있고 (가)와 (나)가 6.3절의 표와 맞는다. 코드는 원래대로 돌려놓았다.",
         ["(다)에서 잘려 나간 자리의 모양을 본다. 꼭짓점이 셋인 도형이 아니게 된다."]),
        ("일부러 한 칸씩 망가뜨린다",
         "8.1절 기록표의 여섯 줄을 한 번에 하나씩 해 본다. 줄마다 화면에 보인 것과 디버그 콜백이 한 말을 표에 적고, "
         "원래대로 돌린 뒤 다음 줄로 간다. 끝나면 `glPolygonMode`로 변만 그려 보고 되돌린다. **통과:** 여섯 줄이 채워져 "
         "있고, 콜백이 알려 준 것과 알려 주지 않은 것을 가를 수 있다. 코드는 원래대로다.",
         ["콜백이 조용했던 줄이 2-1강 1.2절 표의 둘째 종류다. 그런 줄을 찾는 방법은 9장의 “확인 방법” 칸에 있다."]),
        ("꼭짓점마다 색을 준다",
         "정점 데이터에 정점마다 색(빨강, 초록, 파랑)을 더해 위치와 색이 번갈아 놓이게 한다. 0번 속성의 서술을 "
         "고치고, 1번 속성을 서술하고 켠다. 정점 셰이더가 색을 받아 다음 단계로 넘기고, 프래그먼트 셰이더가 받아서 "
         "출력하도록 두 소스를 고친다 (5.6절). **통과:** 세 꼭짓점이 빨강, 초록, 파랑이고 안쪽에서 색이 섞인다.",
         ["stride와 offset은 4.1절 예시의 표에 있다. 0번 속성의 stride도 바뀐다.",
          "삼각형이 사라졌다면 4단계와 5단계의 로그부터 본다. 셰이더를 고쳤기 때문이다."]),
        ("치우고, 목록에 적고, 묶는다",
         "`Run()`이 돌아온 뒤, `Shutdown()` 앞에서 VAO, 버퍼, 프로그램을 지운다. 2 〜 3단계의 확인용 읽기와 7 〜 8단계의 "
         "실험 흔적을 지운다. 7.4절의 목록에 세 줄 이상 더하고, 7.2절의 일곱 결정과 이유가 적혀 있는지 본 뒤 커밋 "
         "하나로 묶는다. **통과:** 10장의 여섯 줄을 확인하고 커밋했다.",
         ["지운 뒤에 `glIsBuffer`, `glIsVertexArray`, `glIsProgram`으로 물으면 셋 다 `GL_FALSE`다. 확인하고 그 줄도 지운다."]),
    ], on_first=6),

    keep(h3("8.1", "미션 8의 기록표"),
    p("한 번에 한 줄만 바꾼다. 화면 칸에는 본 것을, 콜백 칸에는 디버그 콜백이 낸 메시지의 종류와 심각도를 "
      "적는다. 아무 말이 없었으면 “조용”이라고 적는다."),
    table([6, 42, 26, 26], ["", "바꿀 것", "화면", "디버그 콜백"], [
        ["1", "드로우 콜 바로 앞에 `glBindVertexArray( 0 )`을 넣는다", "", ""],
        ["2", "드로우 콜 바로 앞에 `glUseProgram( 0 )`을 넣는다", "", ""],
        ["3", "0번 속성을 켜는 줄을 뺀다", "", ""],
        ["4", "0번 속성의 `stride`를 8로 바꾼다", "", ""],
        ["5", "드로우 콜의 `count`를 2로 바꾼다", "", ""],
        ["6", "드로우 콜의 `mode`를 `GL_LINE_LOOP`로 바꾼다", "", ""],
    ], cell_cls=["num", "", "", ""])),
], lead="5단계까지는 화면에 아무 변화가 없다. 그래서 단계마다 상태를 읽거나 일부러 틀려서 확인한다. 한 번 할 일은 "
        "`main`의 `Init`과 `Run()` 사이에, 프레임마다 할 일은 `cbUpdate`에 쓴다. 무엇을 하라는 것인지 분명하지 "
        "않으면 맨 뒤 14장에 단계별로 풀어 적은 목록이 있다.", pb=True)

ch9 = chapter(9, "흔한 함정", [
    table([26, 40, 34], ["증상", "원인", "확인 방법"], [
        ["배경색뿐이고, 콜백에 `GL_INVALID_OPERATION`이 프레임마다 온다",
         "드로우 콜을 부를 때 VAO가 꽂혀 있지 않다. 또는 링크에 실패한 프로그램을 `glUseProgram`에 넘겼다",
         "동기 출력을 켜고 콜백에 중단점을 걸어 호출 스택에서 틀린 호출을 찾는다 (2-1강 6.4절)"],
        ["배경색뿐이고, 콜백은 조용하다",
         "현재 프로그램이 없다. 위치 속성이 꺼져 있다. 버퍼에 올린 크기가 틀렸다. `count`가 3보다 작다",
         "드로우 콜 바로 앞에서 `GL_CURRENT_PROGRAM`, `GL_VERTEX_ARRAY_BINDING`, 0번 속성의 켜짐, "
         "`GL_BUFFER_SIZE`를 읽어 찍는다"],
        ["아무것도 안 보이거나 첫 프레임에만 보인다", "드로우 콜을 `Run()` 앞에서 한 번만 불렀다. 엔진이 프레임마다 지운다",
         "드로우 콜이 `cbUpdate` 안에 있는지 본다 (1-2강 5장)"],
        ["삼각형이 엉뚱한 모양이다", "`size`, `stride`, offset 가운데 하나가 데이터와 맞지 않는다. 오류는 나지 않는다",
         "4.1절 예시의 표와 인자를 한 칸씩 맞춰 본다"],
        ["셰이더를 고친 뒤 삼각형이 사라졌다", "컴파일이나 링크가 실패했는데 상태를 묻지 않았다. 그 뒤의 호출들이 그대로 지나갔다",
         "`GL_COMPILE_STATUS`와 `GL_LINK_STATUS`를 묻는 줄이 셋 다 있는지 본다 (5.3절, 5.4절)"],
        ["info log가 비었거나 깨진 글자가 찍힌다",
         "셰이더의 글을 프로그램용 함수로(또는 거꾸로) 읽었다. 글이 없는데 채워지지 않은 배열을 찍었다",
         "함수 이름의 `Shader`와 `Program`을 본다. 배열을 0으로 채워 두었는지 본다"],
        ["`glShaderSource`를 부르는 줄에서 형 변환 오류 (C2664)", "셋째 인자에 문자열을 그대로 넘겼다",
         "`const char*` 변수의 주소를 넘긴다 (5.2절 카드의 `string`)"],
        ["색을 더했더니 삼각형이 일그러지거나 한 가지 색이다",
         "0번 속성의 `stride`를 고치지 않았다. 1번 속성을 켜지 않았다. 프래그먼트 셰이더가 받은 색을 쓰지 않는다",
         "`glGetVertexAttribiv`로 두 속성의 기록을 읽는다. 프래그먼트 셰이더의 출력에 무엇을 넣었는지 본다"],
        ["창을 키우면 삼각형이 왼쪽 아래에 그대로 있다", "`cbFramebufferSize`가 등록되지 않았거나 안에서 `glViewport`를 부르지 않는다",
         "1-2강 9장의 같은 줄. 콜백 안에서 새 크기를 로그로 찍어 본다"],
        ["끝날 때 죽거나 콜백에 오류가 온다", "`Shutdown()` 뒤에 `glDelete*`를 불렀다. 컨텍스트가 이미 없다",
         "지우는 줄과 `Shutdown()`의 순서 (6.4절)"],
    ], compact=True),
], lead="증상에서 거꾸로 찾는 표다. 화면이 배경색뿐일 때는 콜백이 무슨 말을 했는지부터 본다.", pb=True)

ch10 = chapter(10, "완료 기준", [
    checklist([
        "실행하면 창 가운데에 삼각형이 보이고, 세 꼭짓점의 색이 달라 안쪽에서 섞인다.",
        "창의 크기를 바꾸면 삼각형이 창을 따라 커지고 줄어든다.",
        "시작부터 끝까지 디버그 콜백에 오류나 경고 레벨의 메시지가 없다.",
        "셰이더 소스에 오타를 넣으면 어느 단계(또는 프로그램)인지와 컴파일러의 글이 Error 로그로 찍히고, "
        "그 뒤는 7.2절의 셋째 결정대로 된다.",
        "`glDeleteVertexArrays`, `glDeleteBuffers`, `glDeleteProgram`이 `Run()` 뒤, `Shutdown()` 앞에 있다. "
        "`Engine/`과 `Client/`에서 `glGetBufferParameteriv`, `glGetVertexAttribiv`, `glPolygonMode`는 검색되지 않는다.",
        "7.2절의 일곱 가지에 고른 것과 이유가 적혀 있고, 감싸고 싶은 것 목록에 이 강의 줄이 세 줄 이상 있다. 커밋 하나로 묶였다.",
    ]),
    console(Raw(
        '<span class="dim">[21:14:32.105]</span> <span class="ok">[Info ]</span> [GL   ] Debug context: yes, '
        'synchronous output: on\n'
        '<span class="dim">[21:14:32.131]</span> <span class="ok">[Info ]</span> [GL   ] Shader program linked '
        '(vertex + fragment)\n'
        '\n'
        '<span class="dim">[21:20:07.482]</span> <span class="err">[Error]</span> [GL   ] Vertex shader failed to compile:\n'
        '<span class="dim">(드라이버의 컴파일러가 쓴 글. 줄 번호가 들어 있다)</span>'
    ), title="기대하는 출력 (위는 평소, 아래는 오타를 넣었을 때. 형식과 문장은 예시)"),
], lead="전부 눈이나 검색으로 확인할 수 있는 조건이다.")

ch11 = chapter(11, "생각해 볼 질문", [
    exgroup("A", "코드를 쓰지 않고 답하시오", "한두 문장으로, 이유까지"),
    qlist([
        "`glDrawArrays( GL_TRIANGLES, 0, 3 )`의 인자에는 버퍼도 셰이더도 없다. GL은 어느 데이터를 어느 셰이더로 "
        "그릴지 어떻게 아는가?",
        "`glBufferData`로 올린 뒤에 C++ 쪽 배열의 값을 바꿨다. 화면의 삼각형이 바뀌는가? 왜인가?",
        "속성을 서술한 뒤에 `glBindBuffer( GL_ARRAY_BUFFER, 0 )`으로 버퍼를 뽑았다. 그 VAO로 그릴 수 있는가? 왜인가?",
        "위치와 색을 한 버퍼에 번갈아 담고, 색 속성의 `stride`에 0을 주었다. GL은 오류를 내는가? 정점 1의 색으로 "
        "읽히는 것은 버퍼의 어느 바이트인가?",
        "프래그먼트 셰이더의 `main`을 `mian`으로 잘못 썼다. 컴파일과 링크 가운데 어디서 드러나는가? 그때 "
        "`glGetError`는 무엇을 돌려주는가?",
        "컴파일 실패를 확인하지 않고 끝까지 갔다. 링크, `glUseProgram`, 드로우 콜에서 차례로 무슨 일이 생기는가? "
        "디버그 콜백이 처음 말하는 곳은 어디인가?",
        "색은 꼭짓점 셋에만 주었다. 삼각형 안쪽 픽셀의 색은 어디서 정해지는가? 프래그먼트 셰이더는 몇 번 실행되는가?",
        "`glDeleteBuffers`를 `Shutdown()` 뒤에 불렀다. 무엇이 문제인가? 지우는 줄을 아예 빼면 버퍼는 어떻게 되는가?",
    ], lines=2),
], lead="답을 보기 전에 소리 내어 설명해 본다. 막히는 문항이 다시 읽을 장이다.", pb=True)

ch12 = chapter(12, "해설", [
    answers("질문 A", [
        ("그 순간의 상태에서 읽는다. 꽂혀 있는 VAO가 데이터를, 현재 프로그램이 셰이더를 정한다.",
         "VAO의 켜진 속성마다 버퍼의 이름과 읽는 법이 기록되어 있다. 드로우 콜은 2-1강의 구분으로 “쓰는” 호출이고, "
         "결과가 인자가 아니라 호출 앞의 상태에 달려 있다. (6.1절, 2-1강 3.1절)"),
        ("바뀌지 않는다. `glBufferData`는 복사다.",
         "호출이 돌아온 뒤 GL은 원래 배열을 다시 보지 않는다. 바꾸려면 버퍼에 다시 올려야 한다. (3.2절 카드의 “복사다”)"),
        ("그릴 수 있다. VAO가 버퍼의 이름을 이미 베껴 두었기 때문이다.",
         "`glVertexAttribPointer`를 부르는 순간 슬롯에 있던 이름이 그 속성의 기록에 적힌다. 그 뒤로 슬롯이 어떻게 "
         "바뀌든 기록은 그대로다. `GL_ARRAY_BUFFER` 슬롯 자체는 VAO에 들어 있지 않다. (4.3절)"),
        ("오류를 내지 않는다. 정점 1의 색으로 바이트 24 〜 35, 곧 정점 1의 위치가 읽힌다.",
         "`stride` 0은 “이 속성끼리 붙어 있다”는 뜻이라 12로 계산된다. 색의 offset이 12이므로 정점 1은 12 + 12 × 1 = 24에서 "
         "시작한다. 범위 안의 값이라 규칙에는 맞고, 디버그 콜백은 조용하다. (4.1절)"),
        ("링크에서 드러난다. `glGetError`는 `GL_NO_ERROR`다.",
         "`mian`이라는 함수가 있는 셰이더는 문법에 맞아 컴파일된다. 그 단계에 `main`이 없다는 것은 링크가 잡는다. "
         "컴파일과 링크의 실패는 GL 오류가 아니라서 상태를 직접 물어야 한다. (5.2절, 5.4절)"),
        ("링크가 조용히 실패하고, `glUseProgram`이 `GL_INVALID_OPERATION`을 내고, 드로우 콜은 조용히 아무것도 그리지 않는다.",
         "콜백이 반드시 말하는 곳은 `glUseProgram`이다. 드라이버에 따라 컴파일할 때 먼저 말할 수도 있다. 현재 프로그램이 "
         "없는 채로 그리는 것은 오류가 아니다. 원인에서 세 호출이나 떨어진 곳에서 처음 소식이 온다. (5.3절, 5.4절)"),
        ("래스터화 단계가 세 꼭짓점의 값을 섞어서 프래그먼트마다 넘겨준다. 프래그먼트 셰이더는 삼각형이 덮은 픽셀 수만큼 실행된다.",
         "정점 셰이더의 출력은 세 번만 계산된다. 안쪽의 값은 꼭짓점까지의 가까움에 따른 가중 평균이다. 프래그먼트 "
         "셰이더는 섞인 값을 받아 그대로 출력했을 뿐이다. (2.1절, 2.2절, 5.6절)"),
        ("컨텍스트가 이미 없어서 `gl*` 호출의 대상이 없다. 빼면 컨텍스트가 사라질 때 함께 사라진다.",
         "현재 컨텍스트 없이 부른 `gl*` 함수는 무슨 일이 일어날지 정해져 있지 않다. 지우지 않은 객체는 창이 없어질 "
         "때 컨텍스트와 함께 정리된다. (6.4절, 2-1강 2.1절)"),
    ]),
])

ch13 = glossary_chapter(13, [
    ("파이프라인", "graphics pipeline", "정점 데이터가 화면의 픽셀이 되기까지 차례로 지나는 단계들"),
    ("정점", "vertex", "도형의 꼭짓점 하나에 딸린 값의 묶음. 위치, 색 등"),
    ("정점 속성", "vertex attribute", "정점마다 하나씩 있는 값 한 종류. 번호로 가리킨다"),
    ("정규화 장치 좌표", "normalized device coordinates, NDC", "x, y, z가 -1 〜 1인 좌표. 창의 크기와 상관없다"),
    ("클립 공간", "clip space, `gl_Position`", "정점 셰이더가 내놓는 성분 넷짜리 좌표. w로 나누면 NDC가 된다"),
    ("뷰포트 변환", "viewport transform", "NDC를 프레임버퍼의 픽셀 좌표로 바꾸는 일. `glViewport`의 사각형을 쓴다"),
    ("정점 버퍼 객체", "vertex buffer object, VBO", "정점 데이터를 담은 버퍼 객체. 쓰임새에 붙인 이름이다"),
    ("정점 배열 객체", "vertex array object, VAO", "속성마다 어느 버퍼를 어떻게 읽는지를 적어 둔 객체"),
    ("스트라이드", "stride", "버퍼 안에서 한 정점의 값에서 다음 정점의 같은 값까지의 바이트 수"),
    ("오프셋", "offset", "버퍼 처음부터 그 속성의 첫 값까지의 바이트 수"),
    ("셰이더", "shader", "파이프라인의 한 단계에서 GPU가 실행하는 프로그램"),
    ("정점 셰이더", "vertex shader", "정점마다 한 번 실행되어 그 정점의 자리를 정하는 셰이더"),
    ("프래그먼트 셰이더", "fragment shader", "프래그먼트마다 한 번 실행되어 색을 정하는 셰이더. DirectX의 픽셀 셰이더"),
    ("프래그먼트", "fragment", "삼각형이 덮은 픽셀 하나에 대해 만들어지는 픽셀 후보"),
    ("래스터화", "rasterization", "도형이 덮는 픽셀을 찾아 프래그먼트를 만드는 일"),
    ("보간", "interpolation", "꼭짓점의 값을 섞어 안쪽 점의 값을 구하는 일"),
    ("셰이더 객체", "shader object", "단계 하나의 GLSL 소스와 컴파일 결과를 담는 GL 객체"),
    ("프로그램 객체", "program object", "셰이더 객체들을 링크한 결과를 담는 GL 객체. 그릴 때 쓴다"),
    ("인포 로그", "info log", "GLSL 컴파일러와 링커가 남기는 글. 오류와 경고가 들어 있다"),
    ("드로우 콜", "draw call, `glDrawArrays`", "지금의 상태로 도형을 그리라는 호출"),
    ("프리미티브", "primitive", "점, 선, 삼각형처럼 GPU가 그리는 도형의 단위"),
    ("원시 문자열 리터럴", "raw string literal, `R\"( … )\"`", "줄바꿈과 따옴표를 그대로 적을 수 있는 C++ 문자열 표기"),
], pb=False)


def todo(mission: str, rows: list) -> Raw:
    """One mission of the task list: a heading and a small table kept on one page."""
    return keep(h4(mission),
                table([6, 54, 40], ["", "할 일", "됐는지 보는 법"], rows, cell_cls=["num", "", ""], compact=True))


ch14 = chapter(14, "할 일 목록", [
    keep(h3("14.1", "결정이 막히면"),
    p("7.2절의 일곱 가지를 고르지 못해 미션이 멈출 때 쓰는 기본 선택이다. 정답이 아니라 줄 수가 가장 적고 나중에 "
      "바꾸기 쉬운 쪽이다. 다른 선택을 해도 미션의 “통과”만 맞으면 된다."),
    table([36, 64], ["결정", "막혔을 때의 기본 선택"], [
        ["셰이더 소스를 두는 곳", "`main.cpp` 안의 원시 문자열 리터럴 둘"],
        ["객체의 이름을 `cbUpdate`에 전하는 방법", "`main.cpp`의 이름 없는 네임스페이스에 둔 파일 범위 변수"],
        ["컴파일·링크가 실패했을 때", "Error 로그를 남기고 `main`을 끝낸다. 엔진은 이미 켜져 있으므로 끝내기 전에 끈다"],
        ["info log를 받을 곳", "0으로 채운 고정 크기 배열 (1024글자)"],
        ["준비가 끝난 뒤 뽑을 것인가", "VAO와 버퍼를 뽑아 둔다. `cbUpdate`가 그리기 직전에 프로그램과 VAO를 고른다"],
        ["셰이더 객체를 지우는 때", "링크 결과를 확인한 직후. 성공했든 실패했든 지운다"],
        ["함수로 나눌 것인가", "7.3절 스케치의 함수 둘로 나눈다"],
    ], cell_cls=["lab", ""], compact=True)),

    h3("14.2", "미션별 할 일"),
    todo("미션 1 — 시작 코드를 읽고, 결정을 적는다", [
        ["1", "1.3절 표의 다섯 줄마다 시작 코드(15장)에서 그 자리를 찾아 파일과 함수를 적는다", "빈 칸이 없다"],
        ["2", "실행해서 디버그 콜백이 살아 있는지 본다", "시작할 때의 로그에 디버그 컨텍스트가 “맞다”로 찍힌다"],
        ["3", "7.2절의 일곱 가지를 하나씩 고르고 이유를 한 줄씩 적는다. 막히면 14.1절의 것을 쓴다", "일곱 줄이 적혀 있다"],
    ]),
    todo("미션 2 — 정점 데이터를 버퍼에 올린다", [
        ["1", "꼭짓점 셋의 x, y, z를 NDC로 정해 `float` 배열 하나로 적는다. 모두 -1 〜 1 사이여야 한다",
         "배열의 원소가 아홉 개다"],
        ["2", "`Init`이 성공한 뒤에 버퍼 이름을 하나 받아 `GL_ARRAY_BUFFER`에 꽂는다 (2-1강 4.2절)",
         "`GL_ARRAY_BUFFER_BINDING`을 읽으면 받은 이름이 나온다"],
        ["3", "`glBufferData`로 배열을 올린다. `usage`는 3.2절의 표에서 고른다", "디버그 콜백에 오류가 없다"],
        ["4", "`glGetBufferParameteriv`로 `GL_BUFFER_SIZE`를 읽어 찍는다", "`float` 아홉 개의 바이트 수가 찍힌다"],
    ]),
    todo("미션 3 — VAO를 만들고 위치 속성을 서술한다", [
        ["1", "VAO 이름을 하나 받아 꽂는다", "`GL_VERTEX_ARRAY_BINDING`을 읽으면 받은 이름이 나온다"],
        ["2", "VAO와 미션 2의 버퍼가 둘 다 꽂힌 상태에서 0번 속성을 서술한다. 인자 여섯은 4.1절 예시 표의 첫 줄이다",
         "디버그 콜백에 오류가 없다"],
        ["3", "0번 속성을 켠다", "`glGetVertexAttribiv`에 `GL_VERTEX_ATTRIB_ARRAY_ENABLED`를 주면 1이 나온다"],
        ["4", "0번 속성에 기록된 버퍼의 이름을 읽는다", "`GL_VERTEX_ATTRIB_ARRAY_BUFFER_BINDING`으로 읽은 값이 미션 2의 이름과 같다"],
        ["5", "다섯째 결정대로 VAO와 버퍼를 뽑거나 그대로 둔다", "결정과 코드가 맞다"],
    ]),
    todo("미션 4 — 셰이더 둘을 컴파일하고 결과를 확인한다", [
        ["1", "5.1절의 두 소스를 첫째 결정에서 고른 곳에 문자열로 적는다", "`#version` 줄이 각 문자열의 맨 앞에 있다"],
        ["2", "정점 셰이더 객체를 만들고, 소스를 넣고, 컴파일한다", "만든 이름이 0이 아니다"],
        ["3", "`GL_COMPILE_STATUS`를 묻는다. 실패했으면 info log를 읽어 단계의 이름과 함께 Error 로그로 남긴다. "
              "받을 곳은 넷째 결정이다", "소스가 맞을 때는 아무것도 찍히지 않는다"],
        ["4", "실패했을 때의 길을 셋째 결정대로 넣는다", "결정과 코드가 맞다"],
        ["5", "프래그먼트 셰이더에 2 〜 4번을 되풀이한다. 일곱째 결정에 따라 함수 하나로 묶을 수 있다", "두 단계 모두 확인하는 줄이 있다"],
        ["6", "정점 셰이더에서 세미콜론 하나를 빼고 실행한다. 되돌린 뒤 프래그먼트 셰이더로도 해 본다",
         "틀린 단계의 이름과 컴파일러의 글이 Error 로그에 찍힌다. 되돌리면 조용하다"],
    ]),
    todo("미션 5 — 프로그램을 링크하고 결과를 확인한다", [
        ["1", "프로그램 객체를 만들고 셰이더 둘을 붙인 뒤 링크한다", "만든 이름이 0이 아니다"],
        ["2", "`GL_LINK_STATUS`를 묻는다. 실패했으면 info log를 Error 로그로 남기고 셋째 결정대로 한다",
         "소스가 맞을 때는 아무것도 찍히지 않는다"],
        ["3", "셰이더 객체를 여섯째 결정대로 지운다", "링크 직후에 지우기로 했다면 `glIsShader`가 `GL_FALSE`를 준다"],
        ["4", "한쪽 셰이더의 `main`을 다른 이름으로 바꾸고 실행한다. 끝나면 되돌린다",
         "컴파일 실패 로그는 없고 링크 실패 로그가 찍힌다"],
    ]),
    todo("미션 6 — 삼각형을 그린다", [
        ["1", "프로그램과 VAO의 이름을 둘째 결정대로 `cbUpdate`에서 쓸 수 있게 한다", "`cbUpdate` 안에서 두 이름이 0이 아니다"],
        ["2", "`cbUpdate`에서 프로그램을 고르고, VAO를 꽂고, `glDrawArrays`를 부른다. 인자는 6.1절의 카드에 있다",
         "창에 주황색 삼각형이 보인다"],
        ["3", "디버그 콜백을 본다", "오류나 경고 레벨의 메시지가 없다"],
    ]),
    todo("미션 7 — 창 크기, 뷰포트, NDC를 눈으로 본다", [
        ["1", "창의 모서리를 끌어 크기와 비율을 바꾸고 삼각형이 어떻게 되는지 적는다", "6.3절 표의 가운데 칸과 맞는다"],
        ["2", "`cbFramebufferSize`를 등록하는 줄을 잠시 빼고 같은 일을 한다. 끝나면 되돌린다", "6.3절 표의 오른쪽 칸과 맞는다"],
        ["3", "꼭짓점 하나의 x를 1보다 큰 값으로 바꾸고 본 것을 적는다. 끝나면 되돌린다", "잘린 도형의 모양이 글로 적혀 있다"],
    ]),
    todo("미션 8 — 일부러 한 칸씩 망가뜨린다", [
        ["1", "8.1절 기록표의 첫 줄대로 바꾸고 실행해 화면과 콜백 칸을 채운다. 원래대로 돌린다", "그 줄의 두 칸이 채워져 있다"],
        ["2", "나머지 다섯 줄도 한 번에 하나씩 같은 방법으로 한다", "여섯 줄이 모두 채워져 있다"],
        ["3", "콜백이 조용했던 줄마다, 상태를 읽어서 찾으려면 무엇을 읽어야 하는지 적는다 (9장의 표)", "조용했던 줄마다 읽을 상태가 적혀 있다"],
        ["4", "`glPolygonMode`로 변만 그리게 해서 보고, 처음 값으로 되돌린다", "삼각형이 다시 채워져 보인다"],
    ]),
    todo("미션 9 — 꼭짓점마다 색을 준다", [
        ["1", "정점마다 위치 다음에 색 셋(r, g, b)을 더한다. 4.1절 그림의 아래 줄과 같은 배치다", "`GL_BUFFER_SIZE`가 `float` 열여덟 개의 바이트 수다"],
        ["2", "0번 속성의 서술을 새 배치에 맞게 고친다", "삼각형의 모양이 미션 6과 같다"],
        ["3", "1번 속성을 서술하고 켠다. 인자는 4.1절 예시 표의 셋째 줄이다", "`glGetVertexAttribiv`로 읽으면 1번이 켜져 있다"],
        ["4", "정점 셰이더가 1번 속성으로 색을 받아 다음 단계로 내보내게 고친다 (5.6절)", "컴파일 실패 로그가 없다"],
        ["5", "프래그먼트 셰이더가 그 값을 받아 출력 색으로 쓰게 고친다", "링크 실패 로그가 없다"],
        ["6", "실행한다", "세 꼭짓점이 빨강, 초록, 파랑이고 안쪽에서 색이 섞인다"],
    ]),
    todo("미션 10 — 치우고, 목록에 적고, 묶는다", [
        ["1", "`Run()`이 돌아온 뒤, `Shutdown()` 앞에서 VAO, 버퍼, 프로그램을 지운다", "지운 직후 `glIsVertexArray`, `glIsBuffer`, "
                                                                                 "`glIsProgram`이 모두 `GL_FALSE`다"],
        ["2", "미션 2 〜 3의 확인용 읽기, 미션 7 〜 8의 실험 흔적, 방금 쓴 `glIs*` 확인을 지운다",
         "`glGetBufferParameteriv`, `glGetVertexAttribiv`, `glPolygonMode`가 검색되지 않는다"],
        ["3", "7.4절의 목록에 이 강에서 되풀이했거나 불편했던 것을 세 줄 이상 적는다. 해법은 적지 않는다", "이 강의 줄이 세 줄 이상 있다"],
        ["4", "7.2절의 일곱 결정마다 고른 것과 이유가 적혀 있는지 보고, 커밋 하나로 묶는다", "10장의 여섯 줄이 모두 맞다"],
    ]),
], lead="미션의 문장만으로 무엇을 하라는 것인지 분명하지 않을 때 보는 목록이다. 미션마다 할 일을 한 줄씩 풀고, 됐는지 "
        "보는 법을 옆에 적었다. 어떻게 하는지는 적지 않았다. 그것은 2 〜 6장과 미션의 힌트에 있다.", pb=True)

L = "2-2"
SHOT = image(CODE_DIR / "2-2" / "result.png", "완성 코드를 800 × 600 창으로 실행한 화면.", width="62%")

ch15 = chapter(15, "시작 코드", [
    listing(L, "start", "Client/main.cpp"),
    p("엔진 쪽 파일은 이 강에서 고치지 않는다. `EngineCore.cpp`의 `GEngine::Init`은 2-1강 16.1절의 것이고, 나머지는 "
      "1-7강 14장과 15.1절에 실려 있다."),
], lead="2-1강까지 끝낸 상태다. 이 강에서 고치는 파일은 `Client/main.cpp` 하나이고, 아래가 그 전체다.", pb=True)

ch16 = chapter(16, "완성 코드", [
    box("warn", "먼저 해 보고 본다",
        "8장의 미션을 직접 해 본 뒤에 견주어 보는 용도다. 14.1절의 기본 선택을 따른 한 가지 답이고, 다른 결정을 했다면 "
        "모양이 다른 것이 맞다. 색이 깔린 줄이 시작 코드에 없던 줄이다."),
    h3("16.1", "main"),
    listing(L, "final", "Client/main.cpp", base="start"),
    ul([
        "**두 함수 모두 실패하면 0을 돌려준다.** 이유는 함수 안에서 로그로 남기고, 끝낼지는 `main`이 정한다. "
        "`glDeleteShader`는 0을 말없이 넘기므로 한쪽만 성공했을 때도 같은 줄로 치운다.",
        "**소스의 첫 줄이 `R\"(` 바로 뒤에서 시작한다.** 그래서 info log의 줄 번호가 소스의 줄 번호와 같다 (5.3절).",
        "**배경색이 달라도 삼각형은 그대로다.** A, S, D를 눌러 지우기와 그리기가 따로임을 볼 수 있다.",
    ]),
    keep(h3("16.2", "실행한 모습"),
    SHOT,
    p("이 코드는 MinGW-w64의 GCC 13(C++20)으로 컴파일하고 Wine과 Mesa의 소프트웨어 드라이버 위에서 실행해 확인했다. "
      "MSVC로 빌드해 보지는 않았다.")),
], lead="미션 10까지 끝낸 상태다. 꼭짓점마다 색이 있고, 확인용 읽기와 실험 흔적은 지웠다.", pb=True)

if __name__ == "__main__":
    info = build(
        {"title": f"ClaudGL Engine {ME['id']} {ME['title']} v{ME['ver']}",
         "footer": f"ClaudGL Engine · {ME['id']} {ME['title']} · v{ME['ver']}"},
        COVER, [ch1, ch2, ch3, ch4, ch5, ch6, ch7, ch8, ch9, ch10, ch11, ch12, ch13, ch14, ch15, ch16], OUT_HTML,
    )
    pages = render(OUT_HTML, OUT_PDF)
    print(f"pdf: {OUT_PDF} ({pages} pages)")
    print(f"tables: {info['tables']}  diagrams: {info['diagrams']}  code blocks: {info['code_blocks']}")
    print(f"issues: {info['issues']}")
