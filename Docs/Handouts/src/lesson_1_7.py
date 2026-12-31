"""Lesson 1-7 -- files and paths (question-first layout).

Self-contained: the lesson starts from the code printed in chapter 10 (what
lessons 1-1 to 1-6 of the handouts add up to) and ends at the code printed in
chapter 11. Both states live in src/code/1-7/{start,final}.

Version 6 (2026-12-30): rebuilt in the question-first layout. The first page
states the goal, the state before and after, what is made and four questions.
Chapters 1 to 4 take one question each (preface, problem, the facts needed,
decision, missions in place, summary), 5 wraps up, 6 and 7 are check questions
and answers, 8 is reference, 9 the glossary, 10 and 11 the code. The eight
decisions of v5 became three; the rest are fixed with a reason. Code unchanged.
Versions 1 to 5 are described in git history (v5: Legacy PDF).

Run:  python -I src/lesson_1_7.py      (from Docs/Handouts, with the handout venv)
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

ME = lesson("1-7")
OUT_PDF = ROOT / handout_name(ME["id"])
OUT_HTML = ROOT / "_build" / "lesson_1_7.html"
MSVC_VER = "MSVC 14.44"
SDK_VER = "Windows SDK 10.0.26100.0"

# --------------------------------------------------------------------------
# figures
# --------------------------------------------------------------------------

def _pbox(fig, x, y, w, h, mono, sub=None, kind="", size=10):
    """Box whose first line is monospace (a path or an identifier), with an optional small second line."""
    fig.box(x, y, w, h, kind=kind)
    cx = x + w / 2
    if sub:
        fig.text(cx, y + h / 2 - 2.5, mono, kind="mono", size=size)
        fig.text(cx, y + h / 2 + 11.5, sub, kind="s", size=9.5)
    else:
        fig.text(cx, y + h / 2 + 4, mono, kind="mono", size=size)
    return fig


def _cell(fig, x, y, w, label, kind="", h=26, size=10.5):
    """One memory or file cell with a monospace label."""
    fig.box(x, y, w, h, kind=kind, r=3)
    fig.text(x + w / 2, y + h / 2 + 4, label, kind="mono", size=size)
    return fig


# 1.1 -- the same relative path lands in three places.
FIG_CWD = Fig(188)
FIG_CWD.text(89, 13, "실행하는 방법", kind="s", size=9.5)
FIG_CWD.text(291, 13, "프로세스가 받는 작업 디렉터리", kind="s", size=9.5)
FIG_CWD.text(532, 13, "Assets/Text/hello.txt 를 열면 찾아가는 곳", kind="s", size=9.5)
for _y, _how, _how_sub, _cwd, _cwd_sub, _hit, _hit_sub, _kind in (
    (22, "Visual Studio", "F5 · Ctrl+F5", "C:\\Dev\\ClaudGL\\Client\\", "프로젝트 폴더",
     "…\\Client\\Assets\\Text\\hello.txt", "그런 파일은 없다", "ghost"),
    (78, "탐색기", "Client.exe를 더블클릭", "C:\\Dev\\ClaudGL\\Debug\\x64\\", "실행 파일이 있는 폴더",
     "…\\Debug\\x64\\Assets\\Text\\hello.txt", "그런 파일은 없다", "ghost"),
    (134, "명령 프롬프트", "저장소 폴더에 선 채로 실행", "C:\\Dev\\ClaudGL\\", "셸이 있던 폴더",
     "C:\\Dev\\ClaudGL\\Assets\\Text\\hello.txt", "실제 파일", "accent"),
):
    FIG_CWD.box(14, _y, 150, 44, _how, _how_sub)
    FIG_CWD.arrow((164, _y + 22), (192, _y + 22))
    _pbox(FIG_CWD, 192, _y, 198, 44, _cwd, _cwd_sub, kind="soft")
    FIG_CWD.arrow((390, _y + 22), (418, _y + 22), kind="accent" if _kind == "accent" else "muted")
    _pbox(FIG_CWD, 418, _y, 228, 44, _hit, _hit_sub, kind=_kind, size=9.5)

# 3.1 -- the pieces of one path.
FIG_PATH = Fig(150)
FIG_PATH.text(249, 22, "parent_path()", kind="mono", size=10)
FIG_PATH.line((110, 38), (110, 30), (388, 30), (388, 38), kind="muted")
FIG_PATH.text(493, 22, "filename()", kind="mono", size=10)
FIG_PATH.line((426, 38), (426, 30), (560, 30), (560, 38), kind="muted")
for _x, _w, _label, _kind in ((110, 50, "C:", "soft"), (164, 30, "/", ""), (198, 190, "Game/Assets/Shaders", "soft"),
                              (392, 30, "/", ""), (426, 70, "basic", "accent"), (500, 60, ".vert", "accent")):
    _cell(FIG_PATH, _x, 42, _w, _label, kind=_kind, h=30, size=12)
FIG_PATH.line((135, 72), (135, 82), kind="muted").text(135, 94, "root_name()", kind="mono", size=9.5)
FIG_PATH.line((179, 72), (179, 100), kind="muted").text(179, 112, "root_directory()", kind="mono", size=9.5)
FIG_PATH.line((461, 72), (461, 82), kind="muted").text(461, 94, "stem()", kind="mono", size=9.5)
FIG_PATH.line((530, 72), (530, 82), kind="muted").text(530, 94, "extension()", kind="mono", size=9.5)
FIG_PATH.line((198, 120), (198, 128), (560, 128), (560, 120), kind="muted")
FIG_PATH.text(379, 142, "relative_path()", kind="mono", size=9.5)

# 4.2 -- the same eight bytes read in text mode and in binary mode.
_DISK = ["48", "69", "0D", "0A", "4F", "4B", "0D", "0A"]
_GLYPH = ["H", "i", "\\r", "\\n", "O", "K", "\\r", "\\n"]
_X0, _STEP = 240, 48
FIG_MODE = Fig(166)
FIG_MODE.text(14, 30, "디스크에 있는 바이트", kind="t", anchor="start", size=10.5)
FIG_MODE.text(14, 45, "8바이트", kind="s", anchor="start", size=9.5)
for _i, _b in enumerate(_DISK):
    _cell(FIG_MODE, _X0 + _i * _STEP, 16, 44, _b, kind="accent" if _b in ("0D", "0A") else "")
    FIG_MODE.text(_X0 + _i * _STEP + 22, 55, _GLYPH[_i], kind="s", size=9)
FIG_MODE.text(14, 88, "텍스트 모드로 읽은 것", kind="t", anchor="start", size=10.5)
FIG_MODE.text(14, 103, "6글자. 0D 0A가 0A 하나가 된다", kind="s", anchor="start", size=9.5)
for _i in (0, 1, 4, 5):
    _cell(FIG_MODE, _X0 + _i * _STEP, 74, 44, _DISK[_i])
for _i in (2, 6):
    FIG_MODE.arrow((_X0 + _i * _STEP + 46, 60), (_X0 + _i * _STEP + 46, 73), kind="accent")
    _cell(FIG_MODE, _X0 + _i * _STEP, 74, 92, "0A", kind="accent")
FIG_MODE.text(14, 142, "바이너리 모드로 읽은 것", kind="t", anchor="start", size=10.5)
FIG_MODE.text(14, 157, "8바이트. 디스크와 같다", kind="s", anchor="start", size=9.5)
for _i, _b in enumerate(_DISK):
    _cell(FIG_MODE, _X0 + _i * _STEP, 128, 44, _b)

# 4.4 -- a vector owns the bytes, a span only points at a run of them.
FIG_SPAN = Fig(150)
FIG_SPAN.text(448, 22, "vector가 잡은 메모리 (10바이트)", kind="s", size=9.5)
_pbox(FIG_SPAN, 20, 30, 170, 46, "std::vector<byte>", "주인: 메모리를 잡고 놓는다", kind="accent")
FIG_SPAN.arrow((190, 53), (256, 53), kind="accent")
for _i in range(10):
    _cell(FIG_SPAN, 258 + _i * 38, 40, 36, f"{_i:02X}", kind="accent" if 3 <= _i <= 7 else "", size=10)
FIG_SPAN.line((372, 70), (372, 78), (560, 78), (560, 70), kind="muted")
_pbox(FIG_SPAN, 20, 96, 170, 46, "std::span<const byte>", "빌린 쪽: 주소와 개수만", kind="soft")
FIG_SPAN.arrow((190, 119), (466, 119), (466, 80))
FIG_SPAN.text(328, 112, "data()  ·  size() == 5", kind="mono", size=9.5)
FIG_SPAN.text(480, 104, "span이 가리키는 구간", kind="s", anchor="start", size=9.5)

# 6.2 -- walking up from the executable's folder.
FIG_WALK = Fig(206)
FIG_WALK.text(20, 11, "폴더 (위가 루트)", kind="s", anchor="start", size=9.5)
FIG_WALK.text(340, 11, "그 폴더 바로 아래에 Assets\\ 가 있는가", kind="s", anchor="start", size=9.5)
_pbox(FIG_WALK, 20, 18, 250, 36, "C:\\", "여기까지 올라와도 없으면", kind="ghost")
_pbox(FIG_WALK, 20, 66, 250, 36, "C:\\Dev\\ClaudGL\\", "3  한 칸 더 위", kind="accent")
_pbox(FIG_WALK, 20, 114, 250, 36, "C:\\Dev\\ClaudGL\\Debug\\", "2  한 칸 위")
_pbox(FIG_WALK, 20, 162, 250, 36, "C:\\Dev\\ClaudGL\\Debug\\x64\\", "1  실행 파일이 있는 폴더에서 출발", kind="soft")
FIG_WALK.arrow((145, 162), (145, 151))
FIG_WALK.arrow((145, 114), (145, 103))
FIG_WALK.arrow((145, 66), (145, 55), kind="muted dash")
FIG_WALK.text(153, 160, "parent_path()", kind="mono", anchor="start", size=8.5)
FIG_WALK.arrow((270, 180), (338, 180), kind="muted dash")
FIG_WALK.arrow((270, 132), (338, 132), kind="muted dash")
FIG_WALK.arrow((270, 84), (338, 84), kind="accent")
_pbox(FIG_WALK, 340, 162, 300, 36, "…\\Debug\\x64\\Assets\\", "없다", kind="ghost")
_pbox(FIG_WALK, 340, 114, 300, 36, "…\\Debug\\Assets\\", "없다", kind="ghost")
_pbox(FIG_WALK, 340, 66, 300, 36, "C:\\Dev\\ClaudGL\\Assets\\", "있다. 이 폴더가 에셋 루트다", kind="accent")
FIG_WALK.text(340, 33, "무엇을 할지 정해 두어야 한다.", kind="s", anchor="start", size=9.5)
FIG_WALK.text(340, 47, "반복이 끝나는 조건도 여기에 있다.", kind="s", anchor="start", size=9.5)
COVER = goal_cover(
    f"CLAUDGL ENGINE · PART {ME['part']} · {ME['id']} · v{ME['ver']}",
    Raw('FileSystem::<span class="ac">ReadText</span>'),
    ME["title"],
    goal="Client를 어디서 어떻게 실행하든 엔진이 같은 에셋 파일을 찾아, 디스크에 있는 그대로 메모리에 올리게 만든다.",
    now="`\"Assets/Text/hello.txt\"`를 열면 어떤 방법으로 실행했느냐에 따라 열리기도 하고 열리지 않기도 한다. "
               "열리지 않아도 이유를 알 수 없다.",
    after="Visual Studio에서, 더블클릭으로, 다른 폴더의 터미널에서 실행해도 같은 파일이 같은 크기로 읽힌다. "
                 "읽지 못하면 어느 자리를 찾아갔는지가 로그에 남는다.",
    makes=[
        "`Engine/Core/FileSystem.h`·`.cpp`: 에셋 폴더를 찾는 함수와, 텍스트 파일과 바이너리 파일을 통째로 읽는 함수",
        "`Assets/` 폴더와 시험 파일 둘",
        "`main`에서 두 파일을 읽어 결과를 로그로 찍는 코드",
    ],
    questions=[
        ("코드도 파일도 그대로인데, 왜 실행하는 방법에 따라 파일을 찾기도 하고 못 찾기도 하는가?", "1장 · 미션 1, 2"),
        ("실행하는 방법이 달라져도 에셋 폴더를 찾아내려면 무엇을 기준으로 삼아야 하는가?", "2장 · 미션 3"),
        ("파일의 내용이 읽는 도중에 바뀌거나 잘리지 않게 하려면 어떻게 읽어야 하는가?", "3장 · 미션 4, 5"),
        ("파일을 읽지 못했을 때 무엇을 남겨야 원인을 찾을 수 있는가?", "4장 · 미션 6"),
    ],
    note=("1 〜 4장은 질문 하나씩을 맡는다. 장마다 머리말에서 작은 목표를 보고, 문제와 필요한 지식을 거쳐 바로 미션을 한 뒤, 끝의 표로 정리한다. "
               "5장에서 일부러 깨뜨려 보고 마무리한다. 8장은 참고이고 읽지 않아도 미션을 끝낼 수 있다. "
               "10장의 시작 코드에서 출발하고, 11장의 완성 코드는 미션을 해 본 뒤에 본다."),
    foot=f"선수 지식: 1-4강(실패를 알리는 `Init`), 1-5강(로그 매크로), 1-6강(assert와 오류 정책) · 예상 시간: {ME['hours']}시간",
)


# --------------------------------------------------------------------------

ch1 = chapter(1, "왜 어떤 때는 찾고 어떤 때는 못 찾는가", [
    chapter_head("같은 파일을 찾기도 하고 못 찾기도 하는 까닭을 알고, 지금 쓰는 PC에서 직접 확인한다.",
         "상대 경로가 어디서부터 세는 경로인지, 그 출발점을 누가 정하는지, 프로젝트 설정으로는 왜 부족한지",
         "세 가지 방법으로 실행해 작업 디렉터리를 적고(미션 1), 시험 파일을 만들어 상대 경로로 열어 본다(미션 2)"),
    h3("1.1", "문제: 바뀐 것이 없는데 결과가 다르다"),
    p("에셋 폴더 `Assets/`를 저장소 폴더 바로 아래에 두고, `main`에서 그 안의 파일을 이렇게 연다고 하자."),
    code('std::ifstream file( "Assets/Text/hello.txt" );', tag="usage"),
    p("저장소 폴더에서 터미널을 열고 `Client.exe`를 실행하면 파일이 열린다. 같은 `Client.exe`를 탐색기에서 더블클릭하면 "
      "열리지 않는다. Visual Studio에서 F5를 눌러도 열리지 않는다. 코드도, 실행 파일도, `hello.txt`도 그대로다."),
    p("시작 코드에도 이미 같은 증상이 있다. `main`의 첫 줄은 로그 파일을 `\"ClaudGL.log\"`라는 이름으로 연다. 이 파일은 "
      "실행하는 방법에 따라 `Client/`에 생기기도 하고 `Debug/x64/`에 생기기도 한다. 로그는 어디에 생겨도 프로그램이 "
      "돌아가서 넘어갈 수 있었다. 앞으로 읽을 셰이더와 이미지는 찾지 못하면 화면에 아무것도 나오지 않는다."),

    h3("1.2", "알아야 할 것: 상대 경로의 출발점"),
    p("`\"Assets/Text/hello.txt\"`처럼 드라이브부터 적지 않은 경로를 상대 경로라고 한다. 어디서부터 센 것인지가 빠져 있어서, "
      "파일을 열 때 운영체제가 앞부분을 채운다. 채워 넣는 폴더가 ==작업 디렉터리==다."),
    p("작업 디렉터리는 실행 중인 프로그램마다 하나씩 있고, ==프로그램을 실행시킨 쪽이 정한다==. 실행 파일이 있는 폴더라는 "
      "보장은 없다. 세 가지 실행 방법이 주는 값은 이렇다."),
    FIG_CWD.render("저장소가 `C:\\Dev\\ClaudGL\\`이고 실행 파일이 그 아래 `Debug\\x64\\`에 만들어질 때다. 코드에 적힌 경로는 "
                   "같지만 앞에 붙는 폴더가 달라서 찾아가는 곳이 셋으로 갈린다."),

    h3("1.3", "프로젝트 설정만 고치면 안 되는가"),
    p("Visual Studio의 프로젝트 속성에는 작업 디렉터리를 적는 칸이 있다. 거기에 저장소 폴더를 적으면 F5에서는 파일이 "
      "열린다. 하지만 이 설정은 Visual Studio가 실행할 때만 쓰인다. 더블클릭은 그대로 실패한다. 또 값이 "
      "`Client.vcxproj.user`에 저장되는데, 이 파일은 보통 저장소에 올리지 않아서 다른 PC에서 받으면 설정이 사라진다."),

    h3("1.4", "미션: 직접 확인한다"),
    p("위의 그림은 한 PC의 예다. 다음 두 미션에서 지금 쓰는 PC의 실제 값을 확인한다. 여기서 적은 결과는 2장에서 만든 것이 "
      "제대로 동작하는지 견주는 기준이 된다."),
    mission(1, "작업 디렉터리를 세 번 찍는다",
            "같은 `Client.exe`를 세 가지 방법으로 실행해 작업 디렉터리가 어떻게 달라지는지 본다. 지금의 작업 디렉터리는 "
            "`std::filesystem::current_path()`가 돌려준다 (`<filesystem>`).", [
        ("`main`에서 Logger를 켠 바로 다음에 작업 디렉터리를 로그로 한 줄 찍는다", "실행하면 그 줄이 보인다"),
        ("세 가지로 실행한다. Visual Studio에서, 탐색기에서 더블클릭해서, 터미널에서 다른 폴더에 선 채로다", "찍힌 값 셋이 적혀 있다"),
        ("실행마다 `ClaudGL.log`가 어느 폴더에 생겼는지 찾는다", "세 자리가 세 값 옆에 적혀 있다"),
    ], ["로그 매크로의 `{}`에는 `path`가 바로 들어가지 않는다. `.generic_string()`으로 바꾼다."]),
    mission(2, "에셋을 만들고 상대 경로로 열어 본다",
            "앞으로 계속 쓸 시험 파일 둘을 만들고, 1.1절의 문제를 직접 일으킨다.", [
        ("저장소 폴더(`.sln`이 있는 폴더) 바로 아래에 `Assets/Text/`와 `Assets/Data/`를 만든다", "탐색기에 두 폴더가 보인다"),
        ("`Text/hello.txt`를 만든다. 영문 세 줄이고 줄마다 끝에서 줄을 바꾼다. 줄 끝은 CRLF, 인코딩은 BOM 없는 UTF-8로 저장한다",
         "아래의 `Format-Hex`로 보면 `EF BB BF`로 시작하지 않고 줄마다 `0D 0A`로 끝난다"),
        ("`Data/ramp.bin`을 만든다. `00`부터 `FF`까지 차례로 든 256바이트다 (아래 명령)", "`Format-Hex`의 출력이 `00`에서 `FF`까지 이어진다"),
        ("`main`에서 상대 경로 `\"Assets/Text/hello.txt\"`를 `std::ifstream`에 그대로 주어 열고, `is_open()`의 결과를 로그로 찍는다. "
         "임시 코드이고 미션 8에서 지운다", "실행하면 그 줄이 보인다"),
        ("미션 1의 세 가지 방법으로 실행한다", "세 결과가 미션 1의 세 작업 디렉터리 옆에 적혀 있다"),
    ]),
    code(r"""
[IO.File]::WriteAllBytes( "$PWD\Assets\Data\ramp.bin", [byte[]](0..255) )
Format-Hex Assets\Data\ramp.bin
Format-Hex Assets\Text\hello.txt
""", lang="powershell", title="PowerShell, in the repository folder", tag="usage"),
    chapter_summary("1.5", [
        ["상대 경로", "드라이브부터 적지 않은 경로. 앞에 작업 디렉터리가 붙어야 실제 위치가 된다"],
        ["작업 디렉터리", "프로그램을 실행시킨 쪽이 정한다. 실행 파일이 있는 폴더라는 보장은 없다"],
        ["프로젝트 설정", "Visual Studio에서 실행할 때만 통하고, 보통 저장소에 올라가지 않는다"],
        ["다음 장으로", "에셋은 절대 경로로 열어야 한다. 그 절대 경로를 얻는 방법을 2장에서 정한다"],
    ], answer="상대 경로는 작업 디렉터리에서부터 세고, 작업 디렉터리는 실행시킨 쪽이 정하기 때문이다.", question=1),
], lead="질문 1. 코드도 파일도 그대로인데, 왜 실행하는 방법에 따라 파일을 찾기도 하고 못 찾기도 하는가?")

ch2 = chapter(2, "무엇을 기준으로 에셋 폴더를 찾는가", [
    chapter_head("어떻게 실행해도 같은 에셋 폴더를 찾는 `FileSystem::Init`을 만든다.",
         "에셋 폴더를 찾는 방법 셋과 고르는 기준, 고른 방법을 만드는 데 필요한 호출",
         "찾는 방법을 하나 고르고(2.3절), `Init`, `GetAssetRoot`, `GetAssetPath`를 만든다(미션 3)"),
    h3("2.1", "문제: 기준으로 삼을 폴더가 필요하다"),
    p("`Assets/` 폴더의 절대 경로를 ==에셋 루트==라고 부르자. 에셋 루트만 알면 어떤 에셋이든 그 뒤에 이어 붙여 절대 경로로 열 "
      "수 있다. 문제는 프로그램이 에셋 루트를 어떻게 아느냐다."),
    p("코드에 `C:/Dev/ClaudGL/Assets`라고 적으면 이 PC에서는 어떻게 실행해도 열린다. 다른 PC에서 다른 폴더에 저장소를 받으면 "
      "바로 깨진다. 작업 디렉터리는 1장에서 본 대로 믿을 수 없다. 실행하는 방법에도, PC에도 흔들리지 않는 것이 필요하다."),

    h3("2.2", "알아야 할 것: 에셋 루트를 얻는 방법들"),
    p("흔히 쓰는 방법은 셋이다. ==실행 파일이 놓인 폴더==는 실행하는 방법이 달라져도 바뀌지 않으므로 A와 C가 이것을 기준으로 "
      "삼는다. 표의 앞 글자는 고르기 쉽게 붙인 이름이다."),
    keep(table([31, 30, 39], ["방법", "통하는 범위", "내주는 것"], [
        ["**A** 실행 파일의 폴더에서 위로 올라가며 `Assets`를 찾는다", "세 실행 방법 모두. 저장소를 다른 PC의 어느 폴더에 받아도 된다",
         "위쪽에 다른 `Assets`가 있으면 잘못 잡을 수 있다. 실행 파일만 저장소 밖으로 옮기면 못 찾는다"],
        ["**B** 빌드할 때 경로를 코드에 넣는다", "세 실행 방법 모두. 단, 빌드한 그 폴더에서만",
         "저장소 폴더를 옮기면 다시 빌드해야 하고, 다른 PC로 실행 파일을 보내면 깨진다"],
        ["**C** 빌드한 뒤 `Assets`를 실행 파일 옆으로 복사한다", "세 실행 방법 모두. 폴더째 옮겨도 된다",
         "에셋이 두 벌이 된다. 에셋만 고치면 빌드가 일어나지 않아 옛 복사본을 읽는다"],
    ], cell_cls=["lab", "", ""], compact=True)),

    h3("2.3", "결정: 어느 방법으로 찾는가"),
    box("decide", None, [
        p("이 강의에서 가장 고민할 가치가 있는 선택이다. 따져 볼 것은 둘이다. 개발하는 동안 에셋을 고치고 바로 실행했을 때 고친 "
          "내용이 읽히는가? 실행 파일을 다른 곳으로 옮길 일이 지금 있는가?"),
        p("**막히면 A를 고른다.** 앞으로 셰이더를 자주 고치게 되는데 A는 원본을 그 자리에서 읽는다. 프로젝트 설정도 건드리지 "
          "않는다. 배포는 이 강의에서 하지 않으므로 A의 약점은 아직 문제가 되지 않는다. 완성 코드도 A다. B나 C를 고르면 8.6절의 "
          "설정을 쓴다."),
    ]),
    fixed(ul([
        "**찾는 때:** 프로그램을 시작할 때 한 번이다. 에셋 폴더가 없다는 사실을 한참 뒤 첫 파일을 읽을 때가 아니라 바로 알 수 있다.",
        "**실패를 알리는 모양:** `bool` 반환값이다. `GEngine::Init`처럼 부른 쪽이 확인한다. 1-6강에서 다른 규칙을 골랐다면 그 모양으로 바꾼다.",
        "**함수를 두는 곳:** `FileSystem` 이름 공간의 자유 함수다. 기억할 값이 에셋 루트 하나뿐이라 클래스를 만들지 않는다.",
        "**에셋 이름:** 폴더와 파일 이름은 ASCII로만 짓는다. 글자 인코딩 문제를 만나지 않는다 (까닭은 8.5절).",
    ])),

    h3("2.4", "A를 만드는 데 필요한 호출"),
    FIG_WALK.render("A가 하는 일이다. 실행 파일의 폴더에서 출발해 `Assets`가 있는지 묻고, 없으면 한 칸 올라가 다시 묻는다."),
    p("그림을 코드로 옮기려면 세 가지가 필요하다. 한 칸 올라가는 것, 폴더가 있는지 묻는 것, 출발점을 얻는 것이다."),
    h4("올라가기와 잇기: `path`"),
    p("`std::filesystem::path`는 경로를 담는 타입이다. 이 미션에는 두 가지만 있으면 된다. `parent_path()`는 마지막 조각을 "
      "떼고, `/`는 구분자를 끼워 잇는다."),
    keep(table([44, 26, 30], ["식", "결과", "쓰는 곳"], [
        ["`path( \"D:/Demo/Bin/Demo.exe\" ).parent_path()`", "`D:/Demo/Bin`", "실행 파일의 경로에서 폴더 얻기"],
        ["`path( \"D:/Demo/Bin\" ).parent_path()`", "`D:/Demo`", "한 칸 올라가기"],
        ["`path( \"D:/\" ).parent_path()`", "`D:/`", "루트의 부모는 자기 자신이다. 반복을 끝낼 조건이 된다"],
        ["`path( \"D:/Demo\" ) / \"Assets\"`", "`D:/Demo\\Assets`", "찾을 폴더의 경로 만들기. Windows는 `/`와 `\\`를 똑같이 읽는다"],
    ], cell_cls=["lab", "", ""], compact=True)),
    h4("있는지 묻기: `is_directory`"),
    p("`path`는 글자일 뿐이라 그 폴더가 실제로 있는지는 모른다. `std::filesystem::is_directory( p, ec )`로 묻는다. "
      "폴더가 있으면 `true`, 없으면 `false`다. 둘째 인자 `ec`는 `std::error_code` 변수이고, 묻는 일 자체가 실패했을 때의 "
      "이유가 담긴다. `ec`를 주지 않으면 그때 예외를 던진다. 실패를 반환값으로 다루기로 했으므로 `ec`를 주는 쪽을 쓴다."),
    h4("출발점: 실행 파일의 경로"),
    p("C++ 표준에는 실행 파일의 경로를 알려 주는 함수가 없어서 운영체제에 묻는다."),
    fn("GetModuleFileNameW",
       "DWORD GetModuleFileNameW(HMODULE hModule, LPWSTR lpFilename, DWORD nSize);",
       "실행 파일의 전체 경로를 버퍼에 적는다.",
       params=[("`hModule`", "`nullptr`을 주면 이 프로그램의 실행 파일이다"),
               ("`lpFilename`", "경로를 받을 `wchar_t` 버퍼"),
               ("`nSize`", "버퍼의 크기. 바이트 수가 아니라 `wchar_t` 글자 수다")],
       returns="버퍼에 적은 글자 수. 끝의 널 문자는 세지 않는다",
       fails="0을 돌려준다. 버퍼가 작으면 경로를 자르고 `nSize`를 돌려준다. 그래서 반환값이 0이거나 `nSize`와 같으면 쓸 수 없는 결과다",
       notes=[("받은 뒤", "`wchar_t` 문자열은 `std::filesystem::path`에 그대로 넣는다"),
              ("헤더", "`<Windows.h>`. `Logger.cpp`에서처럼 `.cpp` 안에서만 포함하고, 앞에 같은 준비 줄(`NOMINMAX`, `#undef APIENTRY`)을 둔다")],
       lib="Win32"),

    h3("2.5", "미션: 에셋 루트를 찾는다"),
    code(r"""
#pragma once
#include <filesystem>

namespace FileSystem
{
    // Finds the asset root once and remembers it. False when there is none.
    [[nodiscard]] bool Init();

    // Both need a successful Init().
    const std::filesystem::path& GetAssetRoot();
    std::filesystem::path        GetAssetPath( const std::filesystem::path& relative_path );
}
""", title="Engine/Core/FileSystem.h", tag="sketch"),
    p("찾은 에셋 루트는 `FileSystem.cpp`의 이름 없는 이름 공간에 `path` 변수 하나로 둔다. `GetAssetPath( \"Text/hello.txt\" )`는 "
      "에셋 루트에 받은 경로를 이어 절대 경로로 돌려준다."),
    mission(3, "에셋 루트를 찾는다",
            "2.3절에서 고른 방법으로 `Init`을 만들고, 세 가지 방법으로 실행해도 같은 폴더를 찾는지 본다.", [
        ("`Engine/Core/FileSystem.h`와 `.cpp`를 Engine 프로젝트에 더한다", "빌드된다"),
        ("`Init`이 에셋 루트를 찾아 기억한다. 찾지 못하면 이유를 로그에 남기고 `false`를 돌려준다", "`Init` 끝의 중단점에서 기억한 값이 `Assets`의 절대 경로다"),
        ("`GetAssetRoot`와 `GetAssetPath`를 만든다", "`GetAssetPath( \"Text/hello.txt\" )`가 `hello.txt`의 절대 경로다"),
        ("`main`에서 Logger를 켠 뒤, 엔진을 시작하기 전에 `Init`을 부른다. 실패하면 0이 아닌 종료 코드로 끝낸다", "`Assets`의 이름을 잠깐 바꿔 실행하면 이유가 찍히고 끝난다"),
        ("성공하면 에셋 루트를 로그에 찍고, 미션 1의 세 가지 방법으로 실행한다", "작업 디렉터리 줄은 달라도 에셋 루트 줄은 세 번 모두 같다"),
    ], ["A의 반복은 멈추는 자리가 둘이다. `Assets`를 찾았을 때와, 더 올라갈 곳이 없을 때다.",
        "더 올라갈 곳이 없는지는 2.4절 표의 셋째 줄로 안다."]),
    chapter_summary("2.6", [
        ["에셋 루트", "`Assets/` 폴더의 절대 경로. 시작할 때 한 번 찾아 기억한다"],
        ["찾는 방법", "A 위로 올라가며 찾기, B 빌드할 때 경로 넣기, C 실행 파일 옆으로 복사. 막히면 A다"],
        ["A에 쓰는 호출", "`GetModuleFileNameW`로 출발하고, `parent_path`로 올라가고, `is_directory`로 묻는다"],
        ["에셋을 여는 법", "`GetAssetPath`가 준 절대 경로로만 연다"],
    ], answer="실행하는 방법에 따라 바뀌지 않는 것을 기준으로 삼는다. 실행 파일이 있는 폴더가 그렇다.", question=2),
], lead="질문 2. 실행하는 방법이 달라져도 에셋 폴더를 찾아내려면 무엇을 기준으로 삼아야 하는가?", pb=True)

ch3 = chapter(3, "어떻게 읽어야 있는 그대로 읽히는가", [
    chapter_head("파일을 디스크에 있는 그대로 읽는 함수 둘을 만든다.",
         "여는 방식에 따라 읽히는 내용이 달라지는 까닭, 파일 하나를 통째로 읽는 순서",
         "`ReadBinary`를 만들고(미션 4), 텍스트를 읽는 방법을 고른 뒤(3.5절) `ReadText`를 만든다(미션 5)"),
    h3("3.1", "문제: 256바이트 파일이 다 읽히지 않는다"),
    p("이제 파일을 제대로 찾는다. 그런데 `ramp.bin`을 `std::ifstream file( path );`로 열어 끝까지 읽으면, Windows에서는 "
      "256바이트 가운데 앞부분 조금만 읽힌다. 파일은 정상으로 열렸고 오류도 없다. 읽은 크기를 세어 보지 않으면 모르고 "
      "지나간다. 이미지나 모델 파일에서 이런 일이 생기면 원인을 엉뚱한 곳에서 찾게 된다."),

    h3("3.2", "알아야 할 것: 여는 방식이 내용을 바꾼다"),
    p("`std::ifstream`은 따로 말하지 않으면 ==텍스트 모드==로 연다. Windows의 텍스트 모드는 글자 파일을 다루기 편하도록 읽는 "
      "도중에 내용을 고친다. 하는 일은 둘이다."),
    ul([
        "**`0D 0A` 두 바이트를 `0A` 하나로 줄인다.** Windows의 텍스트 파일은 줄 끝을 `0D 0A`(CRLF)로 적고, C++ 코드는 줄 끝을 "
        "`'\\n'`(`0A`) 하나로 여기기 때문이다.",
        "**`1A`를 만나면 파일이 끝난 것으로 여긴다.** `41 1A 42 43`을 읽으면 `41` 하나만 읽힌다. 이미지나 모델 안에는 `1A`가 "
        "얼마든지 들어 있다.",
    ]),
    p("`std::ios::binary`를 주어 ==바이너리 모드==로 열면 아무것도 고치지 않는다."),
    FIG_MODE.render("`Hi`와 `OK` 두 줄이 든 8바이트 파일을 두 가지로 읽은 결과다."),
    p("텍스트 모드와 바이너리 모드는 파일의 종류가 아니라 여는 방식의 이름이다. 글자가 아닌 파일은 반드시 바이너리 모드로 "
      "연다. Linux와 macOS에서는 두 모드가 똑같이 동작해서 이 실수가 Windows에서만 드러난다."),

    h3("3.3", "파일 하나를 통째로 읽는 순서"),
    p("셰이더도 이미지도 한 번에 메모리로 올려서 쓴다. 바이너리 모드에서는 파일 크기와 읽히는 바이트 수가 같으므로, 크기를 "
      "먼저 묻고 그만큼 자리를 잡아 한 번에 읽으면 된다."),
    flow([
        ("크기", "`file_size`"),
        ("열기", "`std::ios::binary`", "accent"),
        ("자리", "`resize`"),
        ("읽기", "`read`"),
        ("확인", "gcount", "dark"),
    ], "마지막 칸이 3.1절의 문제를 막는다. 실제로 읽은 수가 파일 크기와 같은지 본다."),
    p("크기는 `std::filesystem::file_size( p, ec )`가 바이트 수로 준다. 파일이 없으면 `ec`에 오류가 담긴다. 읽는 함수는 다음 둘이다."),
    fn("std::istream::read · gcount",
       "std::istream&  read(char* s, std::streamsize count);\n"
       "std::streamsize gcount() const;",
       "`read`는 `count`바이트를 꺼내 `s`가 가리키는 곳에 적는다. `gcount`는 바로 앞의 `read`가 실제로 꺼낸 수다.",
       params=[("`s`", "받을 버퍼의 시작 주소. `count`바이트를 담을 자리가 이미 있어야 한다"),
               ("`count`", "꺼낼 바이트 수. 부호 있는 정수라 `file_size`의 결과를 `static_cast`로 바꿔 넘긴다")],
       fails="다 채우기 전에 파일이 끝나면 스트림이 실패 상태가 된다. 그때까지 읽은 것은 버퍼에 있다",
       notes=[("버퍼의 타입", "`char*`만 받는다. 다른 타입의 버퍼는 주소를 `reinterpret_cast<char*>`로 바꿔 넘긴다"),
              ("헤더", "`<fstream>`")],
       lib="C++"),
    fixed("바이트는 `std::vector<unsigned char>`에 담는다. `char`에 담으면 0x80 이상의 값이 MSVC에서 음수로 보이고, 뒤에서 쓸 이미지 "
          "라이브러리도 `unsigned char`를 받는다."),

    h3("3.4", "미션: 바이너리 파일을 읽는다"),
    p("앞의 8바이트를 찍을 때는 `std::span`을 쓴다. 메모리의 한 구간을 주소와 개수로 가리키는 작은 값이고, 원소를 "
      "복사하지 않는다. `std::vector`를 그대로 넘겨도 되고 앞부분만 넘겨도 되는 함수를 만들 수 있다."),
    code(r"""
[[nodiscard]] bool ReadBinary( const std::filesystem::path& file,
                               std::vector<unsigned char>& out_bytes );
""", title="Engine/Core/FileSystem.h, one more declaration", tag="sketch"),
    code(r"""
std::string HexText( std::span<const unsigned char> bytes );   // in main.cpp; needs <span>

std::span<const unsigned char> all = bytes;                    // bytes is the vector; nothing is copied
HexText( all.first( 8 ) );                                     // only the first eight
""", tag="usage"),
    mission(4, "바이너리 파일을 통째로 읽는다",
            "`ReadBinary`로 `ramp.bin`을 읽고, 256바이트가 하나도 바뀌지 않았는지 확인한다.", [
        ("`ReadBinary`를 만든다. 3.3절의 순서대로 읽고, 중간에 하나라도 실패하면 `false`를 돌려준다", "빌드된다"),
        ("`main`에서 `GetAssetPath( \"Data/ramp.bin\" )`을 읽고 크기를 찍는다", "256이 찍힌다"),
        ("바이트들을 16진수 두 자리씩 찍는 함수를 만들어 앞의 8개를 찍는다", "`00 01 02 03 04 05 06 07`이 찍힌다"),
        ("모든 바이트가 자기 위치와 같은 값인지 확인해 결과를 찍는다", "모두 같다는 결과가 찍힌다"),
    ], ["16진수 두 자리의 형식은 `{:02X}`다."]),

    h3("3.5", "결정: 텍스트 파일은 어떻게 읽는가"),
    p("글자가 든 파일은 두 모드 모두로 읽을 수 있어서 선택이 남는다. 바이너리 모드로 읽으면 디스크에만 있던 것들이 문자열에 "
      "그대로 들어온다. 줄 끝의 `\\r`(`0D`)이 남고, 파일이 BOM으로 시작하면 그것도 남는다. BOM은 일부 편집기가 “이 파일은 "
      "UTF-8이다”라는 표식으로 맨 앞에 붙이는 `EF BB BF` 세 바이트다."),
    keep(table([33, 33, 34], ["`ReadText`가 읽는 방법", "좋은 점", "내주는 것"], [
        ["바이너리 모드로 읽고 그대로 준다", "`ReadBinary`와 같은 방법으로 읽는다. 크기가 늘 맞다", "받는 쪽이 `\\r`과 BOM을 만날 수 있다"],
        ["바이너리 모드로 읽고 `\\r`과 BOM을 뗀다", "받는 쪽은 깨끗한 글자만 본다", "디스크의 내용과 달라진다. 떼는 코드가 는다"],
        ["텍스트 모드로 읽는다", "`\\r`은 저절로 없어진다", "파일 크기와 읽은 수가 어긋나 3.3절의 확인을 쓸 수 없다. BOM은 남는다"],
    ], cell_cls=["lab", "", ""], compact=True)),
    box("decide", None,
        "따져 볼 것은 하나다. 다듬는 일은 읽는 함수의 몫인가, 받아 쓰는 쪽의 몫인가? **막히면 첫째를 고른다.** 파일을 받아 쓰는 코드가 "
        "아직 없어서 무엇을 떼야 할지 정할 근거가 없다. 셰이더를 읽는 2-4강에서 필요해지면 그때 더해도 된다. 완성 코드도 첫째다."),

    h3("3.6", "미션: 텍스트 파일을 읽는다"),
    code(r"""
[[nodiscard]] bool ReadText( const std::filesystem::path& file, std::string& out_text );
""", title="Engine/Core/FileSystem.h, one more declaration", tag="sketch"),
    mission(5, "텍스트 파일을 통째로 읽는다",
            "`ReadText`로 `hello.txt`를 읽고 세 줄이 다 들어왔는지 확인한다.", [
        ("`ReadText`를 만든다. 여는 모드와 다듬기는 3.5절에서 고른 대로다", "빌드된다"),
        ("`main`에서 `GetAssetPath( \"Text/hello.txt\" )`를 읽는다", "중단점에서 본 문자열이 `hello.txt`의 내용이다"),
        ("디스크의 크기, 읽은 글자 수, 줄 수를 한 줄로 찍는다", "크기가 탐색기의 속성에 보이는 값과 같고 줄 수가 3이다"),
        ("미션 1의 세 가지 방법으로 실행한다", "`hello.txt`와 `ramp.bin`의 줄이 세 번 모두 같다"),
    ], ["첫째 방법을 골랐다면 `ReadBinary`와 담는 그릇만 다르다. 같은 코드를 두 번 적지 않을 방법을 생각해 본다.",
        "줄 수는 문자열에 든 `'\\n'`의 수다."]),
    chapter_summary("3.7", [
        ["텍스트 모드", "Windows에서 `0D 0A`를 `0A`로 줄이고 `1A`에서 멈춘다. 따로 말하지 않으면 이 모드다"],
        ["바이너리 모드", "아무것도 바꾸지 않는다. 글자가 아닌 파일은 반드시 이 모드로 연다"],
        ["읽는 순서", "`file_size`, 열기, `resize`, `read`, `gcount`로 확인"],
        ["텍스트를 다듬는 일", "`\\r`과 BOM을 떼는 일은 읽는 일과 나누어 생각한다. 막히면 그대로 준다"],
    ], answer="바이너리 모드로 열고, 파일 크기만큼 한 번에 읽고, 실제로 읽은 수를 확인한다.", question=3),
], lead="질문 3. 파일의 내용이 읽는 도중에 바뀌거나 잘리지 않게 하려면 어떻게 읽어야 하는가?", pb=True)

ch4 = chapter(4, "읽지 못했을 때 무엇을 남기는가", [
    chapter_head("로그만 보고 파일을 읽지 못한 까닭을 찾을 수 있게 한다.",
         "실패한 이유를 얻는 곳, 실패로 알릴 일과 assert로 멈출 일의 구분",
         "이유를 누가 찍을지 고르고(4.4절), 실패 로그와 assert를 넣는다(미션 6)"),
    h3("4.1", "문제: “읽기 실패” 한 줄로는 고칠 수 없다"),
    p("파일 이름을 잘못 적으면 `ReadText`는 `false`를 돌려준다. 로그에 “읽기 실패”만 남았다면 파일이 없는 것인지, 다른 폴더를 "
      "찾아간 것인지, 읽다가 끊긴 것인지 알 수 없다. `Text/helo.txt`처럼 받은 경로를 그대로 찍어도 부족하다. 1장에서 본 "
      "것처럼 글자가 같은 경로도 다른 곳을 가리킬 수 있다."),

    h3("4.2", "알아야 할 것: 이유는 어디에서 얻는가"),
    p("`std::ifstream`은 열지 못해도 예외를 던지지 않고, 왜 못 열었는지도 말해 주지 않는다. 이유는 읽는 순서의 다른 칸에서 "
      "모은다."),
    keep(table([27, 38, 35], ["무슨 일이 생겼나", "어디서 드러나는가", "로그에 남길 것"], [
        ["파일이 없다", "`file_size( p, ec )` 뒤에 `ec`가 참이 된다", "찾아간 절대 경로, `ec.value()` (Windows에서 파일이 없으면 2, 중간 폴더부터 없으면 3)"],
        ["있는데 열리지 않는다", "`is_open()`이 `false`다", "찾아간 절대 경로"],
        ["끝까지 읽히지 않았다", "`gcount()`가 크기보다 작다", "절대 경로, 읽은 수와 크기"],
    ], cell_cls=["lab", "", ""], compact=True)),
    p("절대 경로는 `std::filesystem::absolute( p, ec )`로 얻는다. 상대 경로를 받았다면 작업 디렉터리를 앞에 붙여 준다. 파일이 "
      "없어도 동작하므로 실패한 경로를 찍는 데 쓸 수 있다."),

    h3("4.3", "실패가 아니라 버그인 경우"),
    p("파일이 없는 것은 코드가 맞아도 생기는 일이다. 그래서 반환값으로 알린다. 반면 다음 둘은 코드를 잘못 쓴 것이므로 "
      "1-6강의 assert로 그 자리에서 멈춘다."),
    ul([
        "**`Init`이 성공하기 전에 `GetAssetRoot`를 불렀다.** 부르는 순서가 틀렸다. 그대로 두면 빈 경로가 돌아가 에셋이 다시 상대 "
        "경로로 열린다.",
        "**`GetAssetPath`에 `\"/Text/hello.txt\"`처럼 `/`로 시작하는 경로나 절대 경로를 넘겼다.** `path`의 `/` 연산자는 오른쪽이 "
        "이런 경로면 왼쪽의 폴더를 버린다. 결과가 에셋 루트 밖을 가리킨다.",
    ]),

    h3("4.4", "결정: 이유는 누가 찍는가"),
    box("decide", None, [
        p("읽는 함수가 찍으면 이유를 가장 잘 아는 곳에서 남길 수 있다. 부른 쪽이 찍으면 “파일이 없어도 괜찮은” 경우에 조용히 "
          "넘어갈 수 있지만, 이유를 따로 전해 받아야 한다. 둘 다 찍으면 실패 하나에 로그가 두 줄이 된다."),
        p("**막히면 읽는 함수가 찍는다.** 부른 쪽은 `false`를 보고 어떻게 할지만 정한다. 아직 없어도 괜찮은 파일이 없다. 완성 코드도 "
          "이렇게 한다."),
    ]),

    h3("4.5", "미션: 실패를 알아볼 수 있게 한다"),
    mission(6, "못 읽은 이유를 남긴다",
            "일부러 없는 파일을 읽어, 로그만 보고 원인을 찾을 수 있는지 확인한다.", [
        ("4.2절 표의 세 경우마다 이유와 절대 경로를 로그에 남긴다", "빌드된다"),
        ("`main`에서 없는 이름 `Text/none.txt`를 읽어 본다", "`false`가 돌아오고, 찾아간 절대 경로가 로그에 한 번만 찍힌다"),
        ("`GetAssetRoot`와 `GetAssetPath`에 4.3절의 두 조건을 assert로 적는다", "`Init`보다 먼저 `GetAssetRoot`를 부르면 그 줄에서 멈춘다"),
        ("시험하려고 넣은 두 호출을 지운다", "미션 5까지의 출력이 그대로 나온다"),
    ], ["`/`로 시작하는 경로와 절대 경로는 `path`의 `has_root_path()`로 한꺼번에 알아낼 수 있다."]),
    chapter_summary("4.6", [
        ["이유를 얻는 곳", "`std::ifstream`은 이유를 말해 주지 않는다. `ec`, `is_open()`, `gcount()`에서 모은다"],
        ["로그에 찍을 경로", "받은 경로가 아니라 `absolute`로 바꾼 절대 경로다"],
        ["실패", "코드가 맞아도 생기는 일. 파일이 없는 경우다. `false`로 알린다"],
        ["버그", "코드를 잘못 쓴 것. `Init` 전에 부르거나 절대 경로를 넘긴 경우다. assert로 멈춘다"],
    ], answer="찾아간 절대 경로와, 어느 단계에서 왜 멈췄는지를 남긴다.", question=4),
], lead="질문 4. 파일을 읽지 못했을 때 무엇을 남겨야 원인을 찾을 수 있는가?", pb=True)

ch5 = chapter(5, "깨뜨려 보고 마무리한다", [
    chapter_head("만든 것이 잘 될 때도 깨질 때도 예상대로 움직이는지 확인하고 강의를 끝낸다.",
         "완성된 출력의 모습과 완료 기준",
         "네 가지로 깨뜨려 보고(미션 7), 결정과 이유를 적어 커밋한다(미션 8)"),
    h3("5.1", "미션: 네 가지로 깨뜨린다"),
    mission(7, "일부러 깨뜨린다",
            "하나씩 해 보고, 실행하기 전에 결과를 먼저 예상해 적는다. 예상이 틀린 항목이 다시 볼 장이다. 확인한 뒤에는 되돌린다.", [
        ("(가) `ramp.bin`을 `std::ios::binary` 없이 읽는다 (3장)", "읽힌 바이트 수가 적혀 있다"),
        ("(나) `hello.txt`를 BOM이 붙는 UTF-8로 저장하고 읽는다 (3장)", "달라진 숫자가 적혀 있다"),
        ("(다) `Assets` 폴더의 이름을 바꾸고 실행한다 (2장)", "이유가 로그에 남고 종료 코드가 0이 아니다"),
        ("(라) `Client.exe`만 바탕 화면에 복사해 실행한다 (2장)", "로그의 마지막 줄과 종료 코드가 적혀 있다"),
        ("넷을 모두 되돌리고 다시 실행한다", "미션 5까지의 출력이 그대로 나온다"),
    ], ["(가)에서 읽힌 바이트 수를 16진수로 바꿔 본다."]),

    h3("5.2", "완성된 모습"),
    console(Raw(
        '<span class="dim">[14:02:07.101]</span> <span class="ok">[Info ]</span> [File ] working directory: '
        "C:/Dev/ClaudGL/Client\n"
        '<span class="dim">[14:02:07.102]</span> <span class="ok">[Info ]</span> [File ] asset root: C:/Dev/ClaudGL/Assets\n'
        '<span class="dim">[14:02:07.104]</span> <span class="ok">[Info ]</span> [File ] Text/hello.txt: 44 bytes on disk, '
        "44 characters, 3 lines\n"
        '<span class="dim">[14:02:07.105]</span> <span class="ok">[Info ]</span> [File ] Data/ramp.bin: 256 bytes, '
        "first 8: 00 01 02 03 04 05 06 07, ramp ok\n"
        '<span class="dim">[14:02:07.318]</span> <span class="ok">[Info ]</span> [Core ] Engine initialized: 800x600\n'
        '<span class="dim">--- the same Client.exe, started by a double click ---</span>\n'
        '<span class="dim">[14:05:31.440]</span> <span class="ok">[Info ]</span> [File ] working directory: '
        '<span class="warn">C:/Dev/ClaudGL/Debug/x64</span>\n'
        '<span class="dim">[14:05:31.441]</span> <span class="ok">[Info ]</span> [File ] asset root: C:/Dev/ClaudGL/Assets'
    ), title="기대하는 출력 (줄 끝의 파일 위치는 뺐다. 경로와 숫자는 예시)"),
    p("작업 디렉터리 줄이 달라져도 에셋 루트부터 아래의 줄은 같아야 한다. 텍스트 모드로 읽기를 골랐다면 글자 수가 줄 수만큼 작다."),

    keep(h3("5.3", "완료 기준"),
    checklist([
        "세 가지 방법으로 실행해도 같은 에셋 루트가 절대 경로로 찍힌다.",
        "세 경우 모두 `hello.txt`와 `ramp.bin`의 크기와 내용이 똑같이 찍힌다.",
        "없는 파일을 읽으면 `false`가 돌아오고, 찾아간 절대 경로가 로그에 남는다.",
        "`Assets` 폴더가 없으면 이유가 로그에 남고 종료 코드가 0이 아니다.",
        "`Engine/`과 `Client/`에서 `ifstream`을 검색하면 `FileSystem.cpp` 한 파일만 나온다.",
    ])),

    h3("5.4", "미션: 정리하고 묶는다"),
    mission(8, "정리하고 묶는다",
            "임시 코드를 지우고, 고른 것과 이유를 남긴다. 나중에 다른 선택으로 바꿀 때 왜 이렇게 했는지 알기 위해서다.", [
        ("미션 2에서 `main`에 넣은 임시 코드를 지운다", "5.3절의 마지막 기준이 맞는다"),
        ("세 결정(2.3절, 3.5절, 4.4절)과 이유를 1-6강의 오류 정책 문서에 한 줄씩 적는다", "세 줄이 있다"),
        ("git이 에셋을 거르지 않는지 보고, 5.3절을 확인한 뒤 커밋 하나로 묶는다", "`git status -u`에 두 시험 파일이 보였고, 다섯 기준이 모두 맞다"),
    ]),
    p("로그 파일은 지금처럼 작업 디렉터리에 둔다. 자리를 고정하려면 실행 파일의 폴더를 Logger보다 먼저 알아야 하는데, 이 "
      "강의의 목표는 읽을 파일이므로 건드리지 않는다."),
], lead="네 질문에 답하면서 만든 것을 한꺼번에 시험한다. 잘 될 때뿐 아니라 깨질 때도 예상한 대로인지 본다.", pb=True)

ch6 = chapter(6, "확인 질문", [
    qlist([
        "에셋 폴더를 `Client/Assets/`에 두고 `\"Assets/Text/hello.txt\"`로 열었다. Visual Studio에서는 열리는데 "
        "`Client.exe`를 더블클릭하면 열리지 않는다. 두 실행에서 무엇이 달랐는가?",
        "프로젝트 속성에서 작업 디렉터리를 고쳐 위 문제를 풀었다. 이 저장소를 다른 PC에서 받아 빌드하고 F5를 누르면 "
        "어떻게 되는가? 그 PC에서 실행 파일을 더블클릭하면?",
        "에셋 루트가 `C:/Dev/ClaudGL/Assets`일 때 `root / \"/Shaders/basic.vert\"`는 어떤 경로가 되는가? 왜 그런가?",
        "줄이 10개이고 줄 끝이 CRLF인 300바이트 파일을 텍스트 모드로 열어 300바이트를 읽으라고 했다. `gcount()`는 "
        "얼마인가? 왜 그런가?",
        "`ramp.bin`을 텍스트 모드로 읽었더니 26바이트가 읽혔다. 왜 26인가? `0A`와 `0D`도 들어 있는데 그 둘은 왜 "
        "영향을 주지 않았는가?",
        "`Init`보다 먼저 `GetAssetRoot()`를 불렀다. 또 다른 날에는 `Assets` 폴더가 없어서 `Init`이 루트를 찾지 못했다. "
        "둘은 각각 버그인가 실패인가? 각각 무엇으로 다루는가?",
    ], lines=2),
], lead="답을 보기 전에 한두 문장으로, 이유까지 적어 본다. 막히는 문항이 다시 읽을 장이다.", pb=True)

ch7 = chapter(7, "해설", [
    answers("확인 질문", [
        ("작업 디렉터리가 달랐다.",
         "Visual Studio는 프로젝트 폴더 `Client/`를 주어서 `Client/Assets/…`가 맞았다. 탐색기는 실행 파일이 있는 "
         "`Debug/x64/`를 주어서 `Debug/x64/Assets/…`를 찾았다. (1.2절)"),
        ("F5에서도 다시 열리지 않는다. 더블클릭은 처음부터 풀린 적이 없다.",
         "속성 창의 값은 `.vcxproj.user`에 저장되고 보통 저장소에 올라가지 않는다. 그리고 이 설정은 Visual Studio가 실행할 "
         "때만 쓰인다. (1.3절)"),
        ("`C:/Shaders/basic.vert`가 된다.",
         "`/` 연산자는 오른쪽이 `/`로 시작하면 왼쪽에서 드라이브만 남기고 폴더를 버린다. 그래서 `GetAssetPath`가 이런 경로를 "
         "assert로 막는다. (4.3절)"),
        ("290이다.",
         "텍스트 모드가 `0D 0A` 열 쌍을 열 글자로 줄여서 읽을 수 있는 것이 290뿐이다. 300을 채우기 전에 파일이 끝났으므로 "
         "스트림은 실패 상태가 된다. (3.2절, 3.3절)"),
        ("27번째 바이트가 `1A`이고, 텍스트 모드는 그 값을 파일의 끝으로 여긴다.",
         "그 앞의 `00` 〜 `19` 스물여섯 개만 읽혔다. `0A`와 `0D`는 `0D 0A` 순서로 붙어 있지 않아서 줄어들지 않았다. (3.2절)"),
        ("앞은 버그이고 뒤는 실패다.",
         "`Init` 전에 부른 것은 코드의 순서가 틀린 것이므로 assert로 멈춘다. 폴더가 없는 것은 맞게 쓴 프로그램에서도 "
         "일어나므로 반환값으로 알린다. (4.3절)"),
    ]),
])

# Reference material, unchanged from v5 except for section numbers.
R_CWD = [
    p("운영체제는 프로세스마다 작업 디렉터리를 하나씩 기억한다. 파일을 여는 함수에 상대 경로를 주면 운영체제가 그 "
      "앞에 작업 디렉터리를 붙여 절대 경로로 만든다. 처음 값은 프로세스를 만든 쪽이 정하고, 따로 정하지 않으면 "
      "만든 쪽의 작업 디렉터리를 그대로 물려받는다."),
    table([34, 66], ["실행시킨 쪽", "프로세스가 받는 작업 디렉터리"], [
        ["탐색기에서 실행 파일을 더블클릭", "그 실행 파일이 있는 폴더"],
        ["바로 가기(`.lnk`)", "바로 가기 속성의 “시작 위치” 칸에 적힌 폴더"],
        ["명령 프롬프트, PowerShell", "셸이 지금 서 있는 폴더. 프롬프트에 보이는 경로다"],
        ["Visual Studio의 F5, Ctrl+F5", "프로젝트 속성에 적힌 폴더 (아래)"],
        ["다른 프로그램 (런처, 배치 파일)", "그 프로그램이 정해 준 폴더. 정하지 않았으면 그 프로그램의 작업 디렉터리"],
    ], cell_cls=["lab", ""], compact=True),
    fn("std::filesystem::current_path",
       "path current_path();\n"
       "void current_path(const path& p);\n"
       "// each also has an overload with a trailing std::error_code& parameter",
       "인자 없이 부르면 지금의 작업 디렉터리를 돌려준다. 경로를 주면 작업 디렉터리를 그곳으로 바꾼다.",
       params=[("`p`", "새 작업 디렉터리로 삼을 폴더")],
       returns="읽는 쪽은 절대 경로를 담은 `path`. 바꾸는 쪽은 없다",
       fails="바꾸는 쪽은 그 폴더가 없으면 실패한다. 예외를 던지거나, `std::error_code`에 오류를 담는다",
       notes=[("바꿀 때의 주의", "프로세스 전체에 하나뿐인 값이다. 바꾼 뒤에 여는 파일은 모두 새 기준으로 풀린다. 이미 열어 "
                              "둔 로그 파일은 그대로다"),
              ("헤더", "`<filesystem>`")],
       lib="C++17"),
    box("ex", "예시: 같은 프로그램을 세 번 실행하면", [
        p("작업 디렉터리를 한 줄 찍고 끝나는 `Where.exe`가 `D:\\Tools\\`에 있다고 하자."),
        console(Raw(
            '<span class="dim">D:\\Tools&gt;</span> Where.exe\n'
            "D:\\Tools\n"
            '<span class="dim">D:\\&gt;</span> Tools\\Where.exe\n'
            "D:\\\n"
            '<span class="dim">D:\\Tools\\Sub&gt;</span> ..\\Where.exe\n'
            "D:\\Tools\\Sub"
        ), title="명령 프롬프트"),
        p("실행 파일은 한 번도 움직이지 않았다. 달라진 것은 셸이 서 있던 폴더뿐이다."),
    ]),
]

R_VS = [
    p("F5나 Ctrl+F5로 실행할 때의 작업 디렉터리는 프로젝트 속성 → 디버깅 → 작업 디렉터리 칸에 있다. 기본값은 "
      "`$(ProjectDir)`, 곧 프로젝트 파일이 있는 폴더다. 실행 파일이 만들어지는 `$(OutDir)`가 아니다."),
    keep(table([20, 42, 38], ["매크로", "저장소가 `C:\\Dev\\ClaudGL\\`에 있을 때의 값", "뜻"], [
        ["`$(SolutionDir)`", "`C:\\Dev\\ClaudGL\\`", "`.sln` 파일이 있는 폴더"],
        ["`$(ProjectDir)`", "`C:\\Dev\\ClaudGL\\Client\\`", "`.vcxproj` 파일이 있는 폴더. 작업 디렉터리의 기본값"],
        ["`$(OutDir)`", "`C:\\Dev\\ClaudGL\\Debug\\x64\\`", "결과물이 만들어지는 폴더"],
        ["`$(TargetPath)`", "`C:\\Dev\\ClaudGL\\Debug\\x64\\Client.exe`", "만들어진 실행 파일. F5가 실행하는 것"],
    ], cell_cls=["lab", "", ""], compact=True)),
    p("속성 창에서 이 칸을 고치면 값은 `Client.vcxproj`가 아니라 그 옆의 `Client.vcxproj.user`에 "
      "`LocalDebuggerWorkingDirectory`라는 이름으로 저장된다. 사용자마다 따로 두는 설정 파일이라, Visual Studio용 "
      "`.gitignore`는 보통 `*.user`를 올리지 않는다. 그래서 ==속성 창에서 고친 작업 디렉터리는 그 PC에만 남는다==. "
      "저장소를 새로 받은 PC에서는 다시 기본값이다."),
    p("같은 이름의 속성을 `Client.vcxproj`의 `OutDir`가 적힌 `PropertyGroup`에 손으로 적어 저장소에 올릴 수도 있다 "
      "(CMake가 만드는 프로젝트 파일이 그렇게 한다. 실행해서 확인하지는 않았다). 기본값은 Visual Studio 2022의 "
      "`Microsoft.Cpp.Common.props`에서 읽었다. 다른 IDE는 기본값이 다를 수 있다. 그래서 미션의 첫 단계는 짐작하지 "
      "않고 직접 찍어 보는 것이다."),
]

R_PATH = [
    p("`std::filesystem::path`는 경로를 조각들의 줄로 본다. 드라이브, 루트, 폴더들, 파일 이름이 조각이고, 멤버 함수가 "
      "조각을 꺼내 준다."),
    FIG_PATH.render("`path`의 멤버 함수가 잘라 주는 조각들 (`C:/Game/Assets/Shaders/basic.vert`). 모두 글자만 보고 자른다. "
                    "`extension()`은 점을 포함한다."),
    fn("std::filesystem::path",
       "class path;                                               // namespace std::filesystem\n"
       "template<class Source> path(const Source& source, format fmt = auto_format);\n"
       "friend path operator/(const path& lhs, const path& rhs);",
       "경로 하나를 담는 값 타입이다. 글자열을 들고 있을 뿐 디스크를 건드리지 않는다. 그 경로에 파일이 실제로 있는지는 "
       "모른다.",
       params=[("`source`", "`const char*`, `std::string`, `std::wstring`, `u8\"…\"` 같은 문자열. `fmt`는 기본값 그대로 둔다"),
               ("`lhs / rhs`", "두 경로를 구분자 하나로 잇는다. `/=`는 왼쪽을 바꾼다")],
       notes=[("구분자", "Windows에서는 `/`와 `\\`를 둘 다 구분자로 읽는다. 코드에는 `/`로 적어 두면 다른 운영체제에서도 통한다. "
                        "`/` 연산자가 새로 끼우는 구분자는 Windows에서 `\\`다"),
              ("`/`의 예외", "오른쪽이 절대 경로면 왼쪽을 버리고 오른쪽이 결과가 된다. 오른쪽이 `/`로 시작해도 왼쪽의 "
                           "폴더가 버려진다"),
              ("글자로 꺼내기", "`string()`, `wstring()`, `u8string()`, 그리고 구분자를 `/`로 통일한 `generic_string()`. "
                              "`c_str()`은 Windows에서 `const wchar_t*`를 준다"),
              ("헤더", "`<filesystem>`")],
       lib="C++17"),
    box("ex", "예시: `/` 연산자가 하는 일 (Windows)", [
        table([42, 26, 32], ["식", "결과", "읽는 법"], [
            ["`path( \"Data\" ) / \"Maps\" / \"town.map\"`", "`Data\\Maps\\town.map`", "구분자를 하나씩 끼워 잇는다"],
            ["`path( \"D:/Demo/Data/\" ) / \"a.txt\"`", "`D:/Demo/Data/a.txt`", "이미 구분자로 끝나면 더 끼우지 않는다"],
            ["`path( \"D:/Demo\" ) / \"Data\"`", "`D:/Demo\\Data`", "두 구분자가 섞여 보여도 같은 경로다"],
            ["`path( \"D:/Demo\" ) / \"E:/Other\"`", "`E:/Other`", "오른쪽이 절대 경로라 왼쪽이 버려졌다"],
            ["`path( \"D:/Demo/Data\" ) / \"/a.txt\"`", "`D:/a.txt`", "오른쪽이 `/`로 시작해 드라이브만 남았다"],
            ["`path( \"town\" ) += \".map\"`", "`town.map`", "`+=`는 구분자 없이 글자만 잇는다"],
        ], cell_cls=["lab", "", ""], compact=True),
        p("넷째와 다섯째 줄은 오류가 아니라 정해진 동작이다. 바깥에서 받은 글자를 오른쪽에 놓을 때 조심할 자리다."),
    ]),
]

R_ASK = [
    fn("std::filesystem::exists · is_regular_file · file_size",
       "bool           exists(const path& p);\n"
       "bool           is_regular_file(const path& p);\n"
       "std::uintmax_t file_size(const path& p);\n"
       "// each also has an overload: (const path& p, std::error_code& ec) noexcept",
       "그 경로에 무엇이 있는지, 얼마나 큰지 운영체제에 묻는다. 파일의 내용은 읽지 않는다.",
       params=[("`p`", "물어볼 경로")],
       returns="`exists`는 무엇이든 있으면 `true`. `is_regular_file`은 보통 파일이면 `true`이고 폴더면 `false`다 "
               "(폴더는 `is_directory`). `file_size`는 바이트 수를 부호 없는 64비트 정수로 준다",
       fails="`exists`와 `is_regular_file`에게 “없다”는 실패가 아니라 `false`라는 답이다. `file_size`는 파일이 없으면 "
             "실패하고, `ec`를 받는 쪽은 `static_cast<std::uintmax_t>( -1 )`을 돌려준다",
       notes=[("주의", "물어본 순간의 답이다. 확인한 직후에 파일이 지워질 수 있으므로, 여는 쪽의 실패 확인은 그대로 있어야 한다"),
              ("크기와 글자 수", "`file_size`는 디스크의 바이트 수다. 텍스트 모드로 읽은 글자 수와 다를 수 있다 (3.2절). "
                              "`std::size_t`나 `std::streamsize`로 넘길 때는 `static_cast`가 필요하다"),
              ("헤더", "`<filesystem>`")],
       lib="C++17"),
    p("경로를 절대 경로로 바꾸거나 `.`과 `..`를 정리해 주는 함수도 넷 있다. 로그에 경로를 찍을 때 쓴다. 상대 경로만 "
      "찍힌 로그로는 어느 폴더에서 찾았는지 알 수 없다."),
    keep(table([26, 44, 30], ["함수", "하는 일", "없는 파일의 경로를 주면"], [
        ["`absolute( p )`", "상대 경로 앞에 작업 디렉터리를 세운다. 디스크를 보지 않는다. `..`까지 정리하는지는 구현마다 "
                           "다르다 (MSVC는 정리한다)", "그대로 바꿔 준다"],
        ["`weakly_canonical( p )`", "실제로 있는 앞부분은 링크까지 풀고, 없는 뒷부분은 글자만 정리한다", "된다. 첫 조각부터 없으면 결과도 상대 경로다"],
        ["`canonical( p )`", "`.`, `..`, 링크를 모두 푼 절대 경로를 만든다", "실패한다"],
        ["`p.lexically_normal()`", "`path`의 멤버. 디스크를 보지 않고 `.`과 `..`만 글자로 정리한다", "된다. 상대 경로는 상대 경로로 남는다"],
    ], cell_cls=["lab", "", ""], compact=True)),
    p("작업 디렉터리가 `D:\\Demo\\Bin`일 때 MSVC에서 `absolute( \"../Data/a.txt\" )`는 `D:\\Demo\\Data\\a.txt`다. "
      "`D:\\Demo\\Data\\`가 있고 그 안에 `none.txt`가 없다면 `weakly_canonical( \"../Data/none.txt\" )`는 "
      "`D:\\Demo\\Data\\none.txt`를 주고, `canonical`은 실패한다."),
]

R_SPAN = [
    p("통째로 읽은 바이트는 `std::vector`가 들고 있다. 그 일부를 다른 함수에 보여 줄 때 벡터를 복사하면 낭비이고, "
      "포인터와 길이를 따로 넘기면 둘이 어긋날 수 있다. C++20의 `std::span`은 그 둘을 한 값으로 묶은 것이다."),
    FIG_SPAN.render("`span`은 원소를 들고 있지 않다. 남의 메모리의 한 구간을 가리키는 주소와 개수뿐이다."),
    fn("std::span",
       "template<class T, std::size_t Extent = std::dynamic_extent>\n"
       "class span;",
       "연속으로 놓인 원소들의 한 구간을 가리키는 값이다. 시작 주소와 개수만 들고, 원소를 소유하지 않는다.",
       params=[("`T`", "원소의 타입. `const`를 붙이면 읽기만 하는 구간이 된다. `Extent`는 개수를 컴파일할 때 고정할 "
                      "때만 적는다")],
       notes=[("만들기", "`std::vector`, `std::array`, C 배열에서 저절로 만들어진다. 포인터와 개수로도 만든다"),
              ("주요 멤버", "`size()` · `size_bytes()` · `data()` · `[i]` · 범위 기반 `for` · 일부만 가리키는 새 `span`을 주는 "
                          "`first( n )`, `last( n )`, `subspan( offset, n )`. 범위는 검사하지 않는다"),
              ("수명", "빌린 것이다 (1-4강의 빌린 포인터). 원본 `vector`가 사라지거나 크기가 바뀌어 메모리를 옮기면 댕글링이 된다"),
              ("헤더", "`<span>`")],
       lib="C++20"),
    box("ex", "예시: 300바이트를 헤더와 본문으로 나눠 보여 주기", [
        code(r"""
std::uint32_t Checksum( std::span<const std::uint8_t> bytes );    // accepts any run of bytes

std::vector<std::uint8_t>     file_bytes( 300 );
std::span<const std::uint8_t> all    = file_bytes;                // 300 bytes, nothing is copied
std::span<const std::uint8_t> header = all.first( 12 );           // bytes 0 .. 11
std::span<const std::uint8_t> body   = all.subspan( 12 );         // bytes 12 .. 299
""", tag="usage"),
        p("`Checksum`은 전체로도, 헤더만으로도, 본문만으로도 부를 수 있고 복사는 한 번도 일어나지 않는다. 받는 쪽은 "
          "그 바이트가 `vector`에 있는지 배열에 있는지 알 필요가 없다."),
    ]),
]

R_ENC = [
    h4("UTF-8"),
    p("ASCII는 영문자와 숫자, 기호를 0x00 〜 0x7F의 한 바이트로 적는다. UTF-8은 그 범위를 그대로 두고 나머지 글자를 "
      "2 〜 4바이트로 적는다. 한글 한 글자는 3바이트다. 같은 글자도 인코딩이 다르면 다른 바이트가 된다."),
    keep(table([20, 26, 26, 28], ["글자", "UTF-8", "CP949 (한국어 Windows)", "메모"], [
        ["`A`", "`41`", "`41`", "ASCII 범위는 어디서나 같다"],
        ["`가`", "`EA B0 80`", "`B0 A1`", "같은 글자, 다른 바이트"],
        ["`한`", "`ED 95 9C`", "`C7 D1`", ""],
    ], cell_cls=["c", "", "", ""], compact=True)),
    p("`std::string`은 `char`가 늘어선 줄일 뿐 인코딩을 모른다. `size()`는 글자 수가 아니라 바이트 수다. `가나`를 "
      "UTF-8로 담으면 `size()`는 6이다. 파일의 바이트를 그대로 `std::string`에 담아 두는 동안에는 아무 문제도 없다. "
      "문제는 그 바이트를 글자로 해석하는 자리에서 생긴다. 콘솔에 찍을 때와 경로로 쓸 때다."),
    box("cs", None,
        "글자에 번호를 매긴 표(유니코드의 코드 포인트)와 그 번호를 바이트로 적는 방법(UTF-8, UTF-16)은 별개의 층이다. "
        "UTF-8은 첫 바이트의 윗자리 비트로 그 글자가 몇 바이트인지 알리는 가변 길이 부호다."),

    h4("BOM"),
    p("UTF-8 파일의 맨 앞에 `EF BB BF` 세 바이트가 붙어 있을 수 있다. “이 파일은 UTF-8이다”라는 표식이고 BOM이라고 "
      "부른다. Windows의 편집기들은 저장 옵션에 따라 이것을 붙인다 (옵션 이름은 `UTF-8 with BOM`, "
      "`UTF-8 with signature` 같은 식이다). `std::ifstream`은 BOM을 떼어 주지 않는다. 읽은 문자열의 처음 세 글자가 된다."),
    box("ex", "예시: 같은 한 줄을 두 가지로 저장하면", [
        console(Raw(
            '<span class="dim">PS&gt;</span> Format-Hex plain.glsl\n'
            "00000000   23 76 65 72 73 69 6F 6E 20 34 36 30 0D 0A        #version 460..\n"
            '<span class="dim">PS&gt;</span> Format-Hex with_bom.glsl\n'
            '00000000   <span class="warn">EF BB BF</span> 23 76 65 72 73 69 6F 6E 20 34 36 30 0D  '
            "ï»¿#version 460.\n"
            "00000010   0A                                               ."
        ), title="PowerShell (출력 형식은 버전마다 조금 다르다)"),
        p("`Format-Hex`는 파일의 바이트를 16진수로 보여 주는 PowerShell 명령이다. 아래 파일은 3바이트가 더 크고, "
          "글자로 읽는 쪽은 `#` 앞에서 모르는 글자 셋을 만난다. 2-4강의 GLSL 컴파일러는 대개 여기서 오류를 낸다. "
          "줄 끝의 `0D 0A`도 눈으로 확인할 수 있다."),
    ]),

    h4("Windows의 경로와 글자"),
    p("Windows의 파일 이름은 UTF-16이고 C++에서는 `wchar_t` 문자열이다. `std::filesystem::path`도 Windows에서는 안에 "
      "`wchar_t` 문자열을 들고 있다. `char` 문자열로 `path`를 만들면 표준 라이브러리가 `wchar_t`로 바꾸는데, MSVC는 "
      "그때 UTF-8이 아니라 시스템의 현재 코드 페이지(한국어 Windows에서는 CP949)로 해석한다."),
    keep(table([36, 22, 42], ["`path`를 만드는 재료", "해석", "한글이 든 경로에서"], [
        ["`wchar_t` 문자열 (`L\"…\"`, `GetModuleFileNameW`가 준 것)", "그대로", "안전하다"],
        ["`char8_t` 문자열 (`u8\"…\"`, C++20)", "UTF-8", "안전하다"],
        ["`char` 문자열 (`\"…\"`, `std::string`)", "현재 코드 페이지", "그 바이트가 실제로 그 코드 페이지일 때만 맞다. UTF-8 바이트를 넣으면 다른 이름이 된다"],
        ["거꾸로: `path::string()`", "현재 코드 페이지로", f"그 코드 페이지에 없는 글자가 있으면 예외(`std::system_error`)가 난다 ({MSVC_VER})"],
    ], cell_cls=["lab", "", ""], compact=True)),
    ul([
        "**에셋의 폴더와 파일 이름은 ASCII로만 짓는다.** 코드에 적는 에셋 경로가 어떤 인코딩에서도 같은 바이트가 된다.",
        "**경로는 `path`끼리 잇는다.** 중간에 `std::string`으로 바꿨다가 다시 `path`로 만들지 않는다. 실행 파일의 폴더에는 "
        "사용자 이름처럼 한글이 들어 있을 수 있고, 그 부분은 `wchar_t`인 채로 두면 안전하다.",
        "**글자로 바꾸는 자리는 로그뿐이다.** `std::format`의 `{}`에는 `path`를 바로 넣을 수 없어서(C++26부터 된다) "
        "`string()`이나 `generic_string()`으로 바꿔야 하고, 변환은 그 자리에서 일어난다.",
    ]),
    p("콘솔에 한글이 맞게 보이는지는 콘솔의 코드 페이지에 달린 또 다른 문제이고, 소스 파일의 인코딩과 컴파일러 옵션도 "
      "얽혀 있다. 이 강에서는 다루지 않는다. 에셋 이름을 ASCII로 지으면 그 문제들을 만나지 않고 지나갈 수 있다."),
]

ch8 = chapter(8, "참고", [
    table([12, 52, 36], ["절", "내용", "이럴 때 본다"], [
        ["8.1", "작업 디렉터리를 정하는 쪽들, Visual Studio의 설정", "1.2절의 셋 말고 다른 방법으로 실행할 때"],
        ["8.2", "`path`의 조각과 `/` 연산자의 예외", "경로를 자르거나 이은 결과가 예상과 다를 때"],
        ["8.3", "파일 시스템에 묻는 함수, 경로를 정리하는 함수", "함수의 반환값과 실패를 자세히 알고 싶을 때"],
        ["8.4", "`std::span`", "미션 4의 `span`을 더 알고 싶을 때"],
        ["8.5", "글자와 인코딩, BOM, 한글이 든 경로", "글자가 깨지거나 첫 줄 앞에 모르는 글자가 보일 때"],
        ["8.6", "방법 B와 C의 설정", "2.3절에서 B나 C를 골랐을 때"],
        ["8.7", "증상에서 거꾸로 찾기", "미션이 막혔을 때"],
        ["8.8", "언리얼과 다른 API에서는, 뒤의 강과의 연결", "이 강의 내용이 어디에 이어지는지 볼 때"],
    ], cell_cls=["lab", "", ""], compact=True),
    h3("8.1", "작업 디렉터리"), *R_CWD, h4("Visual Studio가 정하는 값"), *R_VS,
    h3("8.2", "path"), *R_PATH,
    h3("8.3", "파일 시스템에 묻는 함수"), *R_ASK,
    h3("8.4", "std::span"), *R_SPAN,
    h3("8.5", "글자와 인코딩"), *R_ENC,
    h3("8.6", "방법 B와 C의 설정"),
    code(r"""
ENGINE_ASSET_ROOT=R"($(SolutionDir)Assets)"
xcopy "$(SolutionDir)Assets" "$(OutDir)Assets" /E /I /Y /D
""", lang="text", title="line 1: a preprocessor definition (B)   line 2: a post-build command (C)", tag="syntax"),
    p("첫 줄은 그 매크로를 쓰는 `.cpp`가 속한 프로젝트의 C/C++ → 전처리기 → 전처리기 정의에 더한다(이름은 예시). 원시 문자열 "
      "리터럴 `R\"( … )\"`는 안의 `\\`를 이스케이프로 읽지 않는다. 둘째 줄은 Client 프로젝트의 빌드 이벤트 → 빌드 후 이벤트 → "
      "명령줄에 적는다. `/E`는 하위 폴더까지, `/I`는 대상을 폴더로, `/Y`는 묻지 않고 덮어쓰기, `/D`는 더 새로운 파일만 복사한다는 "
      "뜻이다. 지운 파일은 복사본에 남는다. 두 줄 모두 빌드해서 확인하지는 않았다."),
    keep(h3("8.7", "증상에서 거꾸로 찾기"),
    table([30, 42, 28], ["증상", "원인", "확인 방법"], [
        ["Visual Studio에서는 파일을 찾는데 실행 파일을 직접 띄우면 못 찾는다", "상대 경로가 작업 디렉터리 기준으로 풀렸다", "`current_path()`를 찍는다 (1장)"],
        ["읽은 글자 수가 파일 크기보다 작고 문자열 끝에 `\\0`이 남아 있다", "텍스트 모드로 열고 `file_size`만큼 읽으라고 했다", "`gcount()`와 크기를 나란히 찍는다 (3장)"],
        ["바이너리 파일이 앞부분만 읽힌다", "`std::ios::binary`를 빼먹었다. `1A`에서 멈췄다", "읽은 크기와 `file_size`를 비교한다 (3장)"],
        ["첫 줄 앞에 모르는 글자 셋이 있다", "파일이 BOM으로 시작한다", "`Format-Hex`로 처음 세 바이트를 본다"],
        ["`path`를 넘긴 로그 호출이 컴파일되지 않는다", "C++20의 `std::format`은 `path`를 모른다", "`generic_string()`으로 바꿔 넘긴다"],
        ["다른 PC에서 받은 저장소에 에셋 파일이 없다",
         "`.gitignore`가 걸렀다. Visual Studio용 `.gitignore`에 흔한 `*.obj`는 OBJ 모델도 거르고, `[Bb]in/`은 `Bin` 폴더를 통째로 거른다",
         "`git check-ignore -v <경로>`"],
    ], compact=True)),
    h3("8.8", "더 넓게 보기"),
    keep(table([16, 34, 50], ["강", "읽을 파일", "이 강에서 가져가는 것"], [
        ["2-4강", "셰이더 소스 (글자)", "`GetAssetPath`와 `ReadText`"],
        ["2-5강", "이미지 (바이너리)", "`GetAssetPath`와 `ReadBinary`"],
        ["4-3강", "OBJ 모델 (글자)", "`ReadText`로 읽은 글자를 줄 단위로 나누는 출발점"],
    ], cell_cls=["lab", "", ""], compact=True)),
    box("ue", None,
        "언리얼도 실행 파일이 있는 폴더를 기준으로 삼는다. `FPlatformProcess::BaseDir()`가 그 폴더이고, 게임 코드는 "
        "`FPaths::ProjectContentDir()` 같은 함수로 폴더를 얻는다. 에디터는 프로젝트의 `Content/`를 그 자리에서 읽고(2.2절의 A에 가깝다), "
        "패키징할 때는 에셋을 묶어 실행 파일과 함께 내보낸다(C). `ReadText`와 `ReadBinary`에 해당하는 것은 "
        "`FFileHelper::LoadFileToString`과 `LoadFileToArray`이고, 둘 다 성공 여부를 `bool`로 돌려준다."),
    box("api", None,
        "OpenGL은 셰이더를 GLSL 글자로 받아 텍스트 읽기가 필요하다. DX11·DX12는 보통 미리 컴파일한 바이트코드 파일을, Vulkan은 "
        "SPIR-V 바이너리를 받으므로 바이너리 읽기를 쓴다."),
    box("cs", None,
        "작업 디렉터리는 운영체제가 프로세스마다 들고 있는 속성이고 자식 프로세스가 물려받는다. 운영체제 책의 프로세스 제어 "
        "블록(PCB) 항목에 닿는다. 파일의 크기는 내용과 따로 적혀 있어서(NTFS의 MFT 레코드, 유닉스의 inode) `file_size`는 내용을 읽지 않고 답한다."),
    p(f"표준 라이브러리와 Windows의 동작은 {MSVC_VER}(`<filesystem>`, `<fstream>`과 그 소스)와 {SDK_VER}(`libloaderapi.h`, "
      "C 런타임 소스 `ucrt/lowio/read.cpp`)에서 읽었다."),
], lead="미션에 꼭 필요하지는 않은 내용을 모았다. 처음부터 읽지 않고, 아래 표를 보고 필요할 때 찾아온다.", pb=True)

_TERMS = [
    ("작업 디렉터리", "working directory", "프로세스마다 하나 있는, 상대 경로의 출발점이 되는 폴더"),
    ("상대 경로 · 절대 경로", "relative / absolute path", "작업 디렉터리에서 센 경로와, 드라이브부터 다 적은 경로"),
    ("에셋 루트", "asset root", "에셋 폴더의 절대 경로. 에셋의 상대 경로를 여기에 잇는다"),
    ("텍스트 모드", "text mode", "읽고 쓸 때 C 런타임이 줄 끝을 바꿔 주는 방식"),
    ("바이너리 모드", "binary mode", "바이트를 아무것도 바꾸지 않고 읽고 쓰는 방식"),
    ("CRLF", "carriage return, line feed", "`0D 0A` 두 바이트로 된 줄 끝. Windows의 텍스트 파일이 쓴다"),
    ("span", "span (C++20)", "연속된 원소의 한 구간을 가리키는 주소와 개수. 소유하지 않는다"),
    ("인코딩", "encoding", "글자를 바이트로 적는 약속. UTF-8, UTF-16, CP949"),
    ("BOM", "byte order mark", "파일 맨 앞에 붙는 인코딩 표식. UTF-8에서는 `EF BB BF`"),
    ("코드 페이지", "code page", "Windows가 `char` 문자열을 해석할 때 쓰는 인코딩의 번호"),
]
ch9 = chapter(9, "용어집", [
    table([22, 26, 52], ["용어", "원어·식별자", "뜻"], sorted(_TERMS, key=lambda t: t[0].lower()),
          cell_cls=["lab", "", ""], compact=True),
])

L = "1-7"
ch10 = chapter(10, "시작 코드", [
    h3("10.1", "파일 목록"),
    table([40, 14, 46], ["파일", "실린 곳", "메모"], [
        ["`framework.h`, 두 프로젝트의 `pch.h`, `InputKeys.h`", "10.2절", "1-1강의 준비 파일"],
        ["`LogLevel.h`, `Logger.h`, `Logger.cpp`", "10.3절", "1-5강의 결과"],
        ["`Assert.h`, `Assert.cpp`", "10.4절", "1-6강의 결과"],
        ["`InputManager.h`, `InputManager.cpp`", "10.5절", "1-3강의 결과에 1-6강의 assert를 넣은 것"],
        ["`EngineCore.h`, `EngineCore.cpp`", "10.6절", "1-1, 1-2, 1-4강의 결과"],
        ["`main.cpp`", "10.7절", "A, S, D로 배경색을 바꾸고 Esc로 끝낸다"],
    ], cell_cls=["lab", "c", ""], compact=True),
    p("미션을 하는 동안 고치는 것은 `Client/main.cpp` 하나이고, 나머지는 읽기만 한다. 앞 강을 끝낸 코드가 이미 있다면 "
      "이름이 같은지만 맞춰 보고 넘어가도 된다. 싣지 않은 것은 `#include \"pch.h\"` 한 줄뿐인 두 `pch.cpp`와 "
      "바깥 라이브러리(GLFW, glad, GLM)다."),
    h3("10.2", "준비 파일"),
    listing(L, "start", "Engine/framework.h"),
    listing(L, "start", "Engine/pch.h"),
    listing(L, "start", "Client/pch.h"),
    listing(L, "start", "Engine/Enum/InputKeys.h"),
    h3("10.3", "Logger"),
    listing(L, "start", "Engine/Enum/LogLevel.h"),
    listing(L, "start", "Engine/Core/Logger.h"),
    listing(L, "start", "Engine/Core/Logger.cpp"),
    h3("10.4", "Assert"),
    listing(L, "start", "Engine/Core/Assert.h"),
    listing(L, "start", "Engine/Core/Assert.cpp"),
    h3("10.5", "InputManager"),
    listing(L, "start", "Engine/Manager/InputManager.h"),
    listing(L, "start", "Engine/Manager/InputManager.cpp"),
    h3("10.6", "EngineCore"),
    listing(L, "start", "Engine/Core/EngineCore.h"),
    listing(L, "start", "Engine/Core/EngineCore.cpp"),
    h3("10.7", "main"),
    listing(L, "start", "Client/main.cpp"),
], lead="1-6강까지 끝낸 상태의 코드 한 벌이다. 이 강의 미션은 여기서 출발한다. MinGW-w64의 GCC 13(C++20)으로 경고 없이 "
        "컴파일하고 Wine에서 실행해 확인했다. MSVC로 빌드해 보지는 않았다. 완성 코드도 같다.", pb=True)

ch11 = chapter(11, "완성 코드", [
    box("warn", "먼저 해 보고 본다",
        "미션을 직접 해 본 뒤에 견주어 보는 용도다. 세 결정에서 “막히면”에 적힌 쪽을 따른 한 가지 답이고, 다른 결정을 했다면 "
        "모양이 다른 것이 맞다."),
    h3("11.1", "새 파일: FileSystem"),
    p("나머지 엔진 파일은 10장과 같다. Engine 프로젝트에 두 파일을 더한다."),
    listing(L, "final", "Engine/Core/FileSystem.h"),
    listing(L, "final", "Engine/Core/FileSystem.cpp"),
    ul([
        "**두 읽기 함수는 본문이 같다.** 담는 그릇만 달라서 `ReadWhole` 하나로 묶었다. 텍스트도 바이너리 모드로 읽으므로 "
        "크기와 글자 수가 늘 같다 (3.2절).",
        "**실패는 두 층으로 나뉜다.** 파일이 없는 것은 로그와 `false`로, `Init` 전에 부른 것은 `ASSERT_MSG`로 다룬다 "
        "(4.3절).",
        "**남겨 둔 구멍이 하나 있다.** `generic_string()`은 현재 코드 페이지에 없는 글자를 만나면 예외를 던진다 (8.5절의 표). "
        "저장소를 그런 글자가 든 폴더에 두었을 때만 드러난다.",
    ]),
    h3("11.2", "바뀐 파일: main"),
    p("색이 깔린 줄이 시작 코드에 없던 줄이다."),
    listing(L, "final", "Client/main.cpp", base="start"),
    p("`Assets/Text/hello.txt`와 `Assets/Data/ramp.bin`은 미션 2에서 만든 것이다. 실행하면 5.2절의 출력이 나온다."),
], lead="미션 8까지 끝낸 상태다. 임시 코드는 지웠고, 읽기를 확인하는 `ReportTestFiles`는 남겼다.", pb=True)

if __name__ == "__main__":
    info = build(
        {"title": f"ClaudGL Engine {ME['id']} {ME['title']} v{ME['ver']}",
         "footer": f"ClaudGL Engine · {ME['id']} {ME['title']} · v{ME['ver']}"},
        COVER, [ch1, ch2, ch3, ch4, ch5, ch6, ch7, ch8, ch9, ch10, ch11], OUT_HTML,
    )
    pages = render(OUT_HTML, OUT_PDF)
    print(f"pdf: {OUT_PDF} ({pages} pages)")
    print(f"issues: {info['issues']}")
