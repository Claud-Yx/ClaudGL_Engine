"""Lesson 1-6 -- Assert and the error-handling policy (question-first layout).

Self-contained: the lesson starts from the code printed in chapter 10 (the
final code of lesson 1-5) and ends at the code printed in chapter 11. The code
lives in src/code/1-6/{start,final}; it was compiled with MinGW-w64 GCC 13
(debug and NDEBUG) and run under Wine, not built with MSVC.

Version 6 (2026-12-30): rebuilt in the question-first layout. The first page
states the goal, the state before and after, what is made and four questions.
Chapters 1 to 4 take one question each (preface, problem, the facts needed,
decision, missions in place, summary), 5 wraps up, 6 and 7 are check questions
and answers, 8 is reference, 9 the glossary, 10 and 11 the code. The lesson is
about assert: failures are reported by return value, said once with reasons,
and the comparison with exceptions is reference material (Claud, 2026-12-30).
The eight decisions of v5 became four; the rest are fixed with a reason. Ten
missions instead of eight (judging the five spots and breaking things on
purpose are missions of their own). Code unchanged.

Run:  python -I src/lesson_1_6.py      (from Docs/Handouts, with the handout venv)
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

ME = lesson("1-6")
OUT_PDF = ROOT / handout_name(ME["id"])
OUT_HTML = ROOT / "_build" / "lesson_1_6.html"

# Toolchain of the PC the declarations were read on (the other PC may differ).
MSVC_VER = "MSVC 14.38"
SDK_VER = "Windows SDK 10.0.26100.0"

COVER = goal_cover(
    f"CLAUDGL ENGINE · PART {ME['part']} · {ME['id']} · v{ME['ver']}",
    Raw('<span class="ac">ASSERT</span>( cond )'),
    ME["title"],
    goal="코드가 잘못 쓰였을 때 엔진이 조용히 넘어가지 않고, 잘못된 그 줄에서 멈추게 만든다.",
    now="`IsKeyPressed`에 잘못된 키를 넘기면 경고 한 줄을 찍고 `false`를 돌려준다. “안 눌렸다”와 구별되지 않고, "
        "누가 잘못 불렀는지는 남지 않는다.",
    after="디버거가 검사한 줄에서 멈추고, 깨진 조건과 그때의 키 값이 로그 파일에 남는다. 호출 스택에서 누가 잘못 "
          "불렀는지 보인다.",
    makes=[
        "`ASSERT` 매크로가 든 `Engine/Core/Assert.h`",
        "엔진 코드 다섯 곳을 살펴보고, 필요한 곳에 넣은 assert",
        "오류를 다루는 규칙을 적은 한 쪽 문서",
    ],
    questions=[
        ("이 상황은 코드가 틀린 것(버그)인가, 맞는 코드에서도 생기는 일(실패)인가?", "1장 · 미션 1"),
        ("멈추기 전에 무엇을 남겨야 원인을 찾을 수 있는가?", "2장 · 미션 2 〜 6"),
        ("릴리스 빌드에서는 어떤 검사를 빼도 되는가?", "3장 · 미션 7"),
        ("버그가 아닌 실패는 호출한 쪽에 어떻게 알리는가?", "4장 · 미션 8"),
    ],
    note=("1 〜 4장은 질문 하나씩을 맡는다. 장마다 머리말에서 작은 목표를 보고, 문제와 필요한 지식을 거쳐 바로 미션을 "
          "한 뒤, 끝의 표로 정리한다. 5장에서 일부러 깨뜨려 보고 문서를 써서 마무리한다. 8장은 참고이고 읽지 않아도 "
          "미션을 끝낼 수 있다. 10장의 시작 코드에서 출발하고, 11장의 완성 코드는 미션을 해 본 뒤에 본다."),
    foot=f"선수 지식: 1-4강(실패를 알리는 `Init`), 1-5강(로그 매크로) · 예상 시간: {ME['hours']}시간",
)

# --------------------------------------------------------------------------
# figures
# --------------------------------------------------------------------------

def _frame(fig, x, y, w, h, name, sub=None, kind=""):
    """Call-stack frame: a box with a monospace name and an optional small second line."""
    fig.box(x, y, w, h, kind=kind)
    cx = x + w / 2
    if sub:
        fig.text(cx, y + h / 2 - 2.5, name, kind="mono", size=11)
        fig.text(cx, y + h / 2 + 11.5, sub, kind="s", size=9.5)
    else:
        fig.text(cx, y + h / 2 + 4, name, kind="mono", size=11)
    return fig


def _chip(fig, x, y, w, label, on=True):
    """One step of a macro: solid when the build keeps it, dashed when it is compiled out."""
    fig.box(x, y, w, 28, kind="accent" if on else "ghost")
    fig.text(x + w / 2, y + 18, label, kind="" if on else "s", size=10.5)
    return fig


def _kind_row(fig, y, name, english, off_eval, off_stop):
    """One macro kind: what is left in a build with checks on (left) and off (right)."""
    fig.box(20, y, 90, 40, name, english, kind="soft")
    for x0, ev, stop in ((125, True, True), (395, off_eval, off_stop)):
        _chip(fig, x0, y + 6, 105, "식을 계산한다", ev)
        _chip(fig, x0 + 125, y + 6, 120, "거짓이면 멈춘다", stop)
        if ev and stop:
            fig.arrow((x0 + 105, y + 20), (x0 + 125, y + 20))
        else:
            fig.line((x0 + 105, y + 20), (x0 + 125, y + 20), kind="muted dash")
    return fig


# 2.1 -- data from outside is validated once at the edge; inside, the promise is an assert.
FIG_BOUNDARY = (
    Fig(204)
    .text(20, 16, "프로그램 바깥", kind="s", anchor="start", size=10)
    .box(20, 26, 120, 34, "설정 파일")
    .box(20, 68, 120, 34, "사용자 입력")
    .box(20, 110, 120, 34, "네트워크")
    .box(250, 24, 390, 124, kind="soft")
    .text(628, 42, "프로그램 안쪽", kind="s", anchor="end", size=10)
    .text(250, 16, "경계", kind="t", size=10.5)
    .box(190, 58, 120, 54, "검증", "경계에서 한 번", kind="accent")
    .arrow((140, 43), (190, 72))
    .arrow((140, 85), (190, 85))
    .arrow((140, 127), (190, 98))
    .arrow((310, 85), (350, 85), kind="accent")
    .text(330, 77, "맞는 값", kind="s", size=9.5)
    .box(350, 66, 80, 38, "함수 A")
    .arrow((430, 85), (450, 85))
    .box(450, 66, 80, 38, "함수 B")
    .arrow((530, 85), (550, 85))
    .box(550, 66, 80, 38, "함수 C")
    .text(390, 120, "assert", kind="accent", size=9.5)
    .text(490, 120, "assert", kind="accent", size=9.5)
    .text(590, 120, "assert", kind="accent", size=9.5)
    .text(490, 138, "약속: 여기까지 온 값은 이미 검증되었다", kind="s", size=9.5)
    .arrow((205, 112), (205, 158))
    .text(198, 140, "틀린 값", kind="s", anchor="end", size=9.5)
    .box(130, 158, 150, 40, "실패로 처리", "반환값 · 로그 · 기본값", kind="dark")
    .text(445, 172, "이 약속이 깨졌다면 버그다", kind="t", size=10.5)
    .text(445, 188, "검증이 틀렸거나, 경계를 거치지 않은 길이 있다", kind="s", size=9.5)
)

# 3.4 -- what each macro kind leaves behind in the two builds.
FIG_KINDS = Fig(176)
FIG_KINDS.text(247, 16, "검사를 켠 빌드", kind="t").text(517, 16, "검사를 뺀 빌드", kind="t")
FIG_KINDS.line((382, 4), (382, 172), kind="muted dash")
_kind_row(FIG_KINDS, 26, "검사", "check", False, False)
_kind_row(FIG_KINDS, 76, "검증", "verify", True, False)
_kind_row(FIG_KINDS, 126, "항상", "always", True, True)

# 4.2 -- report, flush, stop: where the last log line is when the process dies.
FIG_ORDER = (
    Fig(162)
    .text(20, 15, "보고하고, flush하고, 멈출 때", kind="t", anchor="start", size=10.5)
    .box(20, 24, 130, 44, "보고", "글자가 버퍼에 들어간다")
    .arrow((150, 46), (180, 46))
    .box(180, 24, 130, 44, "flush", "버퍼에서 파일로 나간다", kind="accent")
    .arrow((310, 46), (340, 46))
    .box(340, 24, 130, 44, "멈춤", "프로세스가 끝난다", kind="dark")
    .arrow((470, 46), (500, 46), kind="muted")
    .box(500, 24, 140, 44, "로그 파일", "마지막 줄이 있다", kind="soft")
    .text(20, 99, "flush 없이 멈출 때", kind="t", anchor="start", size=10.5)
    .box(20, 108, 130, 44, "보고", "글자가 버퍼에 들어간다")
    .line((150, 130), (180, 130), kind="muted dash")
    .box(180, 108, 130, 44, "flush", "하지 않았다", kind="ghost")
    .arrow((310, 130), (340, 130), kind="muted dash")
    .box(340, 108, 130, 44, "멈춤", "버퍼도 함께 사라진다", kind="dark")
    .arrow((470, 130), (500, 130), kind="muted")
    .box(500, 108, 140, 44, "로그 파일", "마지막 줄이 없다", kind="ghost")
)

# 4.3 -- where the debugger stands: break inside a helper function vs inside the macro.
FIG_STACK = Fig(172)
FIG_STACK.text(20, 16, "멈추는 문장이 함수 안에 있을 때", kind="t", anchor="start", size=10.5)
FIG_STACK.text(350, 16, "멈추는 문장이 매크로 안에 있을 때", kind="t", anchor="start", size=10.5)
FIG_STACK.line((330, 6), (330, 168), kind="muted dash")
FIG_STACK.arrow((22, 48), (56, 48), kind="accent")
_frame(FIG_STACK, 60, 28, 250, 40, "Check( bool ok )", "보고 함수의 파일 · __debugbreak()가 적힌 줄", kind="accent")
_frame(FIG_STACK, 60, 73, 250, 40, "GetSlot( int index )", "Inventory.cpp · Check( index < count ) 줄")
_frame(FIG_STACK, 60, 118, 250, 28, "main()", kind="soft")
FIG_STACK.text(185, 163, "보고 싶은 줄은 둘째 칸이다. 매번 한 칸 옮겨 가야 한다", kind="s", size=9.5)
FIG_STACK.arrow((352, 48), (386, 48), kind="accent")
_frame(FIG_STACK, 390, 28, 250, 40, "GetSlot( int index )", "Inventory.cpp · ASSERT( index < count ) 줄", kind="accent")
_frame(FIG_STACK, 390, 73, 250, 28, "main()", kind="soft")
FIG_STACK.text(515, 163, "맨 위 칸이 곧 깨진 조건이 적힌 줄이다", kind="s", size=9.5)

# 5.2 -- an exception thrown in a callback has to cross a C frame.
FIG_EXC = (
    Fig(176)
    .text(20, 16, "호출 스택 (위가 가장 최근)", kind="s", anchor="start", size=10)
    .box(20, 26, 270, 42, "키 콜백 (C++)", "여기서 throw", kind="accent")
    .box(20, 76, 270, 42, "glfwPollEvents() 안쪽 (C)", "catch도 소멸자도 없다. 예외라는 것을 모른다", kind="dark")
    .box(20, 126, 270, 42, "main() (C++)", "catch ( … )", kind="soft")
    .arrow((290, 47), (318, 47), (318, 147), (290, 147), kind="accent")
    .text(328, 86, "예외가 지나가는 길", kind="accent", anchor="start", size=9.5)
    .text(328, 101, "C 프레임을 지나는 동작은", kind="s", anchor="start", size=9.5)
    .text(328, 115, "C++ 표준이 정하지 않는다", kind="s", anchor="start", size=9.5)
    .text(480, 16, "대신 할 수 있는 것", kind="s", anchor="start", size=10)
    .box(480, 26, 160, 42, "콜백 안에서 잡는다", "예외가 밖으로 나가지 않는다")
    .box(480, 76, 160, 42, "기록하고 돌아간다", "루프로 돌아온 뒤 처리한다")
)

# --------------------------------------------------------------------------

SPOT_HEADER = ["자리", "지금 일어나는 일", "판단할 때 물을 것"]

ch1 = chapter(1, "버그인가 실패인가", [
    chapter_head("엔진 코드의 의심스러운 자리마다 버그인지 실패인지 가를 수 있다.",
                 "조용히 넘어가는 코드가 왜 비싼지, 버그와 실패가 어떻게 다른지, 둘을 가르는 기준 하나",
                 "시작 코드의 다섯 자리를 찾아 판단과 이유를 적는다(미션 1)"),
    h3("1.1", "문제: 잘못 불러도 조용히 넘어간다"),
    p("입력을 묻는 함수 `IsKeyPressed`에 `EKey`에 없는 숫자를 넘기면 무슨 일이 일어나는가. 시작 코드는 경고 로그 한 줄을 "
      "찍고 `false`를 돌려준다. `false`는 “안 눌렸다”와 같은 값이다. 로그에는 누가 불렀는지가 없다. "
      "==잘못 부른 쪽은 아무것도 모른 채 계속 간다==."),
    p("이렇게 흘려보낸 잘못은 원인에서 먼 곳에서 다른 모습으로 나타난다."),
    box("ex", "예시: 원인과 증상 사이의 거리", [
        code(r"""
int FindSlot( int item_id );      // returns -1 when the id is unknown

int slot = FindSlot( 9999 );      // the bug is here: 9999 is a typo for 999
_counts[slot] += 1;               // writes to _counts[-1], and nothing visible happens
// ... much later a nearby variable holds a strange value, and nothing points back here
""", title="the cause and the symptom are far apart", tag="bad"),
        p("틀린 곳은 `FindSlot( 9999 )`를 부른 줄인데, 이상한 값이 눈에 띄는 것은 한참 뒤 다른 변수에서다. 그때의 호출 "
          "스택에는 이 줄이 없다. 배열에 쓰기 전에 “`slot`은 0 이상이다”라는 검사가 있었다면, 틀린 바로 그 자리에서 "
          "호출 스택과 지역 변수가 그대로 남은 채 멈춘다. 이 강에서 만드는 것이 그 검사다."),
    ]),
    p("바라는 것은 이것이다. 코드를 맞게 썼다면 일어나지 않는 일이 일어났을 때, 일어난 그 줄에서 멈춘다. 호출 스택과 "
      "지역 변수가 살아 있을 때 들여다보는 편이 싸다. 그런데 멈추면 안 되는 경우도 있다. 그 구분이 이 장의 질문이다."),

    h3("1.2", "알아야 할 것: 버그와 실패"),
    table([18, 41, 41], ["", "실패", "버그"], [
        ["무엇인가", "맞게 쓴 프로그램에서도 일어나는 일", "코드가 틀렸을 때만 일어나는 일"],
        ["예", "파일이 없다, 드라이버가 요청한 GL 버전을 만들지 못한다, 디스크가 찼다",
         "범위를 벗어난 인덱스, `Init` 전에 쓴 포인터, 있을 수 없는 열거형 값"],
        ["원인이 있는 곳", "프로그램 바깥 (환경, 사용자, 데이터)", "프로그램 안 (호출한 코드)"],
        ["고치는 사람", "사용자나 운영 환경. 프로그램은 알리고 물러난다", "프로그래머. 코드를 고친다"],
        ["다루는 도구", "반환값 (4장)", "assert (2장)"],
        ["릴리스 빌드에서", "반드시 처리한다", "검사를 뺄 수 있다 (3장)"],
    ], cell_cls=["lab", "", ""]),
    p("둘을 섞으면 양쪽으로 다 곤란해진다. 실패를 버그처럼 다루면, 사용자의 PC에 파일 하나가 없다는 이유로 프로그램이 "
      "멈춘다. 버그를 실패처럼 다루면, 틀린 코드는 고쳐지지 않은 채 남고 부르는 쪽마다 일어날 수 없는 경우를 "
      "처리하는 코드가 붙는다. 1.1절의 `false`가 뒤쪽이다."),

    h3("1.3", "가르는 기준: 그 값은 어디서 왔는가"),
    p("기준은 하나다. **그 값은 어디서 왔는가.** 코드 안에서 만들어진 값이 틀렸으면 버그이고, 바깥에서 들어온 값이 "
      "틀렸으면 실패다."),
    keep(table([44, 14, 42], ["경우", "어느 쪽", "이유"], [
        ["셰이더 파일이 그 경로에 없다", "실패", "파일은 프로그램 바깥에 있다. 배포한 폴더에서 빠질 수 있다"],
        ["`switch`가 모든 `ELogLevel`을 다뤘는데 `default`에 닿았다", "버그",
         "있을 수 없는 값이다. 열거형에 값을 더하고 `switch`를 잊었거나 메모리가 깨졌다"],
        ["키 콜백에 `GLFW_KEY_UNKNOWN`(-1)이 들어왔다", "둘 다 아니다",
         "GLFW가 모르는 키를 알리는 정상 값이다. 걸러 내는 코드가 있으면 된다"],
    ], cell_cls=["", "c", ""], compact=True)),
    FIG_BOUNDARY.render("바깥의 값은 경계에서 한 번 검증한다. 틀리면 실패로 처리하고, 맞으면 안으로 들인다. 안쪽의 "
                        "assert는 값을 다시 거르는 것이 아니라 “검증을 지나온 값”이라는 약속을 적는 것이다."),
    box("ex", "예시: 같은 값 0, 다른 도구", [
        table([40, 22, 38], ["상황", "값이 온 곳", "하는 일"], [
            ["설정 파일에서 읽은 창 너비가 0이다", "바깥 (파일)", "실패다. 경고를 남기고 기본값을 쓰거나 실행을 거절한다"],
            ["검증을 통과한 너비를 받은 함수 안에서 0이다", "안 (검증을 지난 값)",
             "버그다. assert로 멈춘다. 검증 코드가 틀렸거나 경계를 거치지 않은 길이 있다"],
            ["코드에 직접 적은 `Resize( 0, 600 )`", "안 (소스 코드의 상수)", "버그다. assert로 멈춘다. 고칠 것은 그 줄이다"],
        ], cell_cls=["", "c", ""], compact=True),
        p("숫자는 셋 다 0인데 다루는 도구가 다르다. 가르는 것은 값이 아니라 값이 지나온 길이다."),
    ]),
    box("warn", "바깥에서 온 값은 assert로 검사하지 않는다",
        "파일 내용, 사용자 입력, 네트워크로 받은 값은 틀릴 수 있는 것이 정상이다. assert는 배포하는 빌드에서 빠질 수 "
        "있어서(3장), 이런 값을 assert로 검사하면 그 빌드에서 틀린 값이 그대로 안으로 들어온다. 경계에서 한 번 검증해 "
        "실패로 처리하고, 그 안쪽에서는 “이미 검증된 값”이라는 약속을 assert로 적는다."),

    h3("1.4", "미션: 다섯 자리를 판단한다"),
    p("시작 코드에서 잘못된 일이 일어나도 조용히 넘어가는 자리 다섯이다. 오른쪽 칸은 답이 아니라 판단할 때 던질 질문이다."),
    keep(table([24, 36, 40], SPOT_HEADER, [
        ["`MInputManager`의 조회 함수 셋", "잘못된 키면 `Warn` 로그를 찍고 `false`를 돌려준다",
         "그 키는 코드에 적힌 상수인가, 바깥에서 읽은 값인가"],
        ["`GetInputManager`", "`Init` 전에는 `nullptr`을 돌려준다. 죽는 곳은 받아 쓴 쪽의 `->`다",
         "`Init`보다 먼저 부르는 일은 맞는 코드에서도 생기는가"],
        ["`cbSetKey`", "`key`의 범위는 거르지만, user pointer에서 꺼낸 값은 확인하지 않고 쓴다",
         "`key`는 GLFW가 준 값이다. user pointer는 누가 넣은 값인가"],
        ["`Run`", "Update 콜백이 없으면 경고한다. 창이 있는지는 확인하지 않는다",
         "엔진은 콜백 없이 도는 것을 허용하는가. 창 없이 부르는 일은 어떤가"],
        ["`LevelName` (`Logger.cpp`)", "여섯 레벨을 모두 다루고, 그 밖의 값이면 `\"?\"`를 돌려준다",
         "`switch` 밖으로 나오는 것은 어떤 종류의 일인가"],
    ], cell_cls=["lab", "", ""], compact=True)),
    mission(1, "다섯 자리를 판단한다",
            "코드는 아직 고치지 않는다. 자리마다 버그인지 실패인지 종이에 적는다. 여기서 적은 판단이 미션 8에서 assert를 "
            "넣을 자리를 정한다.", [
        ("위 표의 다섯 자리를 10장의 시작 코드에서 찾는다", "자리마다 파일 이름과 함수 이름이 적혀 있다"),
        ("자리마다 “여기서 지켜져야 하는 것”을 한 문장으로 적는다. 예: `key`는 `EKey`에 있는 값이다",
         "문장이 자리마다 하나 이상 있다. `cbSetKey`에는 둘이다"),
        ("문장마다 깨졌을 때 버그인지, 실패인지, 둘 다 아닌지 판단하고 이유를 한 줄 적는다", "판단과 이유가 문장마다 있다"),
    ], ["판단이 갈리지 않으면 1.3절의 질문으로 돌아간다. 그 값은 어디서 왔는가.",
        "한 가지 답은 11.3절에 있다. 판단을 적은 뒤에 견주어 본다."]),

    chapter_summary("1.5", [
        ("버그", "코드가 틀렸을 때만 생기는 일. 프로그래머가 고친다. 그 줄에서 멈춘다"),
        ("실패", "맞게 쓴 코드에서도 생기는 일. 호출한 쪽에 알리고 계속 간다"),
        ("가르는 기준", "값이 지나온 길이다. 숫자가 같아도 온 곳이 다르면 다루는 도구가 다르다"),
        ("바깥에서 온 값", "경계에서 한 번 검증해 실패로 처리한다. assert로 검사하지 않는다"),
        ("assert", "“지켜져야 하는 것”을 코드에 적는 방법이다. 주석과 달리, 깨지는 순간 알려 준다"),
    ], answer="틀린 값이 코드 안에서 만들어졌으면 버그이고, 바깥에서 들어왔으면 실패다.", question=1),
], lead="질문 1. 이 상황은 코드가 틀린 것(버그)인가, 맞는 코드에서도 생기는 일(실패)인가?")

ch2 = chapter(2, "멈추기 전에 무엇을 남기는가", [
    chapter_head("조건이 깨지면 그 줄에서 디버거가 서고, 깨진 식과 위치와 값이 로그 파일에 남는 `ASSERT` 매크로를 만든다.",
                 "표준 `assert`에 부족한 것, 그 줄에서 멈추는 방법, 깨진 식을 글자로 얻는 방법, 보고와 멈춤의 순서",
                 "표준 `assert`와 `__debugbreak()`를 깨뜨려 보고(미션 2, 3), 매크로를 세 단계로 만든다(미션 4 〜 6)"),
    h3("2.1", "문제: 깨진 순간에 필요한 세 가지"),
    p("1장에서 버그로 판단한 자리에는 “지켜져야 하는 것”을 검사하는 코드를 넣는다. 그 검사가 깨졌을 때 원인을 찾으려면 "
      "세 가지가 있어야 한다."),
    ol([
        "**깨진 조건이 적힌 줄에서 디버거가 선다.** 호출 스택과 지역 변수를 그 순간 그대로 볼 수 있다.",
        "**무엇이 깨졌는지 남는다.** 깨진 식, 파일과 줄, 그때의 값이다.",
        "**그 기록이 로그 파일에 있다.** 디버거 없이 실행하다 죽은 프로그램이 남기는 것은 로그 파일뿐이다.",
    ]),
    p("C++에는 이미 `assert`가 있다 (`<cassert>`). 조건이 거짓이면 식의 글자와 파일과 줄을 알리고 프로그램을 끝낸다. "
      "셋 가운데 일부만 해 준다."),
    keep(table([22, 38, 40], ["", "표준 `assert`", "이 강에서 만드는 매크로"], [
        ["멈추는 자리", "런타임 라이브러리 안. 조건이 적힌 줄은 호출 스택을 거슬러 올라가야 보인다", "조건이 적힌 줄"],
        ["남는 것", "식의 글자, 파일, 줄", "거기에 더해 그때의 값을 담은 메시지"],
        ["나가는 곳", "`stderr` 또는 대화상자. 로그 파일에는 없다", "엔진의 Logger. 콘솔과 파일에 같이 남는다"],
    ], cell_cls=["lab", "", ""], compact=True)),
    mission(2, "표준 assert가 깨지는 것을 본다",
            "만들기 전에 이미 있는 것이 무엇을 해 주는지 본다. 위 표의 왼쪽 칸을 눈으로 확인하는 미션이다.", [
        ("Debug 구성에서 `main`의 맨 앞에 일부러 거짓인 `assert`를 둔다 (`<cassert>`)", "빌드된다"),
        ("F5로 실행한다. 실패를 알리는 글이 나온 곳(콘솔인가 대화상자인가)과 디버거가 선 곳을 적는다",
         "나온 글에서 식, 파일, 줄을 짚을 수 있다"),
        ("Ctrl+F5로 실행한다. 글이 나온 곳과 프로그램이 끝난 모습을 적는다", "F5 때와 다른 점을 말할 수 있다"),
    ], ["F5는 디버거를 붙여 실행하고 Ctrl+F5는 붙이지 않고 실행한다."]),

    h3("2.2", "알아야 할 것: 그 줄에서 멈추기"),
    p("MSVC에는 디버거를 지금 이 줄에 세우는 `__debugbreak()`가 있다. 소스 코드에 적어 넣는 중단점이다."),
    fn("__debugbreak", "void __debugbreak(void);",
       "이 줄에서 중단점 예외를 일으킨다. 소스 코드에 박아 넣은 중단점이다.",
       returns="없다. 디버거에서 ‘계속’을 누르면 바로 다음 문장부터 이어서 실행된다",
       notes=[("디버거가 붙어 있으면", "디버거가 이 줄에 선다. 호출 스택과 지역 변수가 그대로 보인다"),
              ("디버거가 없으면", "아무도 받지 않는 예외가 되어 프로세스가 끝난다. 종료 코드는 예외 번호 `0x80000003`이다. "
                             "설정에 따라 디버거를 붙일지 묻는 창이 먼저 뜰 수 있다"),
              ("종류", "함수처럼 보이지만 컴파일러 내장 함수다. 호출이 아니라 CPU 명령 하나(x64에서는 `int 3`)로 바뀐다"),
              ("헤더", "`<intrin.h>`. MSVC 전용이다")],
       lib="MSVC 내장 함수"),
    mission(3, "`__debugbreak()`만으로 멈춰 본다",
            "멈추는 재료를 따로 떼어 본다. 디버거가 있을 때와 없을 때 무엇이 다른지가 2.5절의 결정에 쓰인다.", [
        ("미션 2의 `assert` 줄을 `__debugbreak()` 한 줄로 바꾼다 (`<intrin.h>`)", "빌드된다"),
        ("F5로 실행해 디버거가 선 곳을 적는다. ‘계속’을 누르면 어떻게 되는지도 본다", "미션 2의 F5 기록과 다른 점이 적혀 있다"),
        ("Ctrl+F5로 실행해 화면에 보인 것과 종료 코드를 적는다", "종료 코드가 카드의 “디버거가 없으면” 칸과 맞는다"),
    ], ["종료 코드는 Visual Studio 출력 창의 마지막 줄이나, 명령 프롬프트에서 실행한 바로 다음의 `echo %ERRORLEVEL%`로 본다."]),
    p("이 한 줄을 어디에 두느냐가 중요하다. 검사를 함수로 만들면 이렇게 된다."),
    code(r"""
void Check( bool ok )
{
    if ( !ok ) __debugbreak();    // the debugger stops HERE, inside Check()
}

Check( index < count );           // the line you wanted to see is in the caller's frame
""", title="a function cannot stop on the caller's line", tag="bad"),
    FIG_STACK.render("Visual Studio의 호출 스택 창처럼 가장 최근에 불린 함수를 맨 위에 그렸다. 화살표가 가리키는 칸이 "
                     "디버거가 서는 곳이다."),
    p("멈추는 문장이 함수 안에 있으면 디버거는 그 함수 안에서 멈춘다. 깨진 조건이 적힌 줄은 호출한 쪽으로 한 칸 옮겨 "
      "가야 보인다. 그래서 assert는 함수가 아니라 ==매크로==로 만든다. 매크로는 컴파일 전에 호출한 자리에 글자로 "
      "펼쳐지므로, 본문에 `__debugbreak()`가 있으면 디버거가 바로 그 줄에 선다."),
    p("매크로는 어디에 써도 문장 하나로 보여야 한다. 1-5강의 로그 매크로처럼 본문을 `do { … } while ( 0 )`으로 감싼다."),
    mission(4, "첫 매크로: 거짓이면 그 줄에서 멈춘다",
            "가장 작은 `ASSERT`를 만든다. 아직 아무것도 보고하지 않고 멈추기만 한다.", [
        ("`Engine/Core/Assert.h`를 새로 만들어 Engine 프로젝트에 더한다", "빌드된다"),
        ("조건 하나를 받는 매크로 `ASSERT( cond )`를 쓴다. 조건이 참이면 아무 일도 하지 않는다", "참인 조건을 넣으면 멈추지 않고 지나간다"),
        ("조건이 거짓이면 멈춘다. 멈추는 문장은 매크로 본문에 있다",
         "거짓인 조건을 넣고 F5로 실행하면 호출 스택 창의 맨 위가 매크로를 쓴 줄이다"),
        ("매크로가 문장 하나처럼 쓰이게 한다", "`if`와 `else` 사이에 중괄호 없이 넣어도 컴파일된다"),
    ], ["멈추는 문장을 함수로 옮기면 호출 스택의 맨 위가 어디로 바뀌는지도 한 번 본다."]),

    h3("2.3", "알아야 할 것: 무엇이 깨졌는지 얻기"),
    p("매크로여야 하는 이유가 하나 더 있다. 함수가 받는 것은 `false`라는 값 하나뿐이라, 어떤 식이 거짓이었는지 알 길이 "
      "없다. 매크로 안에서는 `#` 연산자로 인자의 글자를 그대로 얻을 수 있다."),
    code(r"""
#define TEXT_OF( x ) #x              // the # operator turns the argument into a string literal

const char* s = TEXT_OF( a + b );    // "a + b"
""", tag="syntax"),
    keep(table([40, 30, 30], ["쓴 것", "결과", "읽는 법"], [
        ["`TEXT_OF( hp <= max_hp )`", "`\"hp <= max_hp\"`", "쓴 그대로다"],
        ["`TEXT_OF( ptr )`", "`\"ptr\"`", "이름뿐이다. 값은 담기지 않는다 (2.6절)"],
    ], cell_cls=["", "", ""], compact=True)),
    p("파일과 줄은 1-5강의 로그 매크로와 같은 방법으로 얻는다. 매크로 본문에 적은 `__FILE__`과 `__LINE__`은 매크로를 "
      "쓴 자리의 값이 된다."),
    p("보고하는 일(문자열을 만들고 Logger를 부르는 일)은 함수로 뺀다. 멈추는 문장만 매크로에 남으면 되고, 호출부마다 "
      "펼쳐지는 코드가 줄어든다. 함수의 몸통을 `.cpp`에 두면 `Assert.h`가 `Logger.h`를 포함하지 않아도 된다."),
    code(r"""
#pragma once

// Reports what broke. Defined in Assert.cpp, so this header does not need Logger.h.
void ReportAssertFailure( const char* expression, const char* file, int line );

#define ASSERT( cond )    /* false: report the text of cond, the file and the line, then break here */
""", title="Engine/Core/Assert.h", tag="sketch"),
    fixed(ul([
        "**보고하는 통로:** Logger의 `Fatal` 레벨이다. 콘솔과 로그 파일에 같이 남는다. 그래서 Logger 자신의 코드 안에서는 "
        "`ASSERT`를 쓰지 않는다. 보고하려고 Logger를 부르다가 다시 깨지면 끝없이 물린다.",
        "**`Fatal` 로그의 뜻:** 찍기만 한다. 멈추는 일은 `ASSERT`만 맡는다. 둘이 같은 일을 하면 어느 쪽을 써야 할지 흐려진다.",
        "**매크로 이름:** `ASSERT`, `ASSERT_MSG`, `VERIFY`다. 다른 헤더의 같은 이름과 부딪히면 그때 접두사를 붙인다.",
    ])),

    h3("2.4", "알아야 할 것: 보고하고, 파일로 내보내고, 멈춘다"),
    p("순서가 중요하다. 로그 한 줄은 먼저 프로세스 안의 버퍼에 들어가고, flush해야 파일로 나간다. 멈춘 프로세스가 "
      "그대로 끝나면 버퍼도 함께 사라진다. 그래서 순서는 ==보고 → flush → 멈춤==이다."),
    FIG_ORDER.render("위는 마지막 줄이 파일에 남고, 아래는 남지 않는다."),
    p("시작 코드의 Logger는 줄마다 flush한다(`std::endl`). 그래서 보고를 멈춤보다 먼저 하기만 하면 순서가 지켜진다. "
      "flush를 `Shutdown()`으로 미뤄 둔 Logger라면 `Fatal` 줄에서는 flush하도록 고쳐야 한다."),

    h3("2.5", "결정: 디버거 없이 깨졌을 때"),
    box("decide", None, [
        p("미션 3에서 본 대로, 디버거 없이 `__debugbreak()`를 만나면 프로세스가 그대로 끝난다. 실행한 사람에게는 창이 "
          "말없이 사라진 것으로 보인다. 그때 무엇을 보여 줄지 고른다."),
        table([38, 62], ["선택", "얻는 것과 내주는 것"], [
            ["`__debugbreak()`만 쓴다", "코드가 가장 짧다. 무슨 일이 있었는지는 로그 파일에만 있다"],
            ["디버거가 없으면 `std::abort()`로 끝낸다", "비정상 종료라는 것이 분명해진다. 디버거가 붙었는지 묻는 "
                                               "`IsDebuggerPresent()`와 `<Windows.h>`가 필요하다 (8.4절)"],
        ], cell_cls=["lab", ""], compact=True),
        p("**막히면 첫째를 고른다.** 보고가 이미 로그 파일에 남아 있고, 지금 이 엔진을 실행하는 사람은 개발하는 사람뿐이다. "
          "완성 코드도 첫째다."),
    ]),
    mission(5, "무엇이 깨졌는지 남긴다",
            "미션 4의 매크로가 멈추기 전에 보고하게 만든다. 2.1절의 둘째와 셋째를 채우는 미션이다.", [
        ("`Assert.cpp`를 만들고 보고 함수를 쓴다. 식의 글자, 파일, 줄을 받아 `Fatal`로 찍는다", "빌드된다"),
        ("`ASSERT`가 거짓일 때 보고 함수를 부른 다음 멈춘다", "F5로 깨뜨리면 콘솔에 식, 파일, 줄이 보인다"),
        ("보고에 찍히는 파일과 줄은 `ASSERT`를 쓴 자리의 것이다", "찍힌 줄 번호가 편집기에서 `ASSERT`를 쓴 줄과 같다"),
        ("보고는 멈추기 전에 로그 파일까지 나가 있다", "디버거가 멈춘 채로 로그 파일을 열면 그 줄이 있다"),
        ("디버거 없이 실행했을 때의 동작을 2.5절에서 고른 대로 만든다", "Ctrl+F5로 깨뜨리면 고른 대로 끝나고, 로그 파일에 보고가 남아 있다"),
    ], ["보고 함수 안에서 1-5강의 로그 매크로를 그대로 부르면 위치가 어디로 찍히는가. `ASSERT`를 쓴 자리인가, `Assert.cpp`인가.",
        "`GLogger::Log`는 파일과 줄을 인자로 받는다."]),

    h3("2.6", "알아야 할 것: 그때의 값을 남기는 메시지"),
    p("식의 글자 `IsValidKey( key )`만으로는 `key`가 몇이었는지 알 수 없다. 조건 뒤에 형식 문자열과 값을 더 받는 "
      "매크로를 하나 더 둔다. 형식 문자열은 1-5강의 로그 매크로와 같은 `std::format`의 것이다."),
    code(r"""
ASSERT( index < count );
ASSERT_MSG( IsValidKey( key ), "key code was {}", static_cast<int>( key ) );
""", title="the two macros at the call site", tag="usage"),
    mission(6, "메시지를 받는다",
            "`ASSERT_MSG`를 만든다. 이 미션이 끝나면 2.1절의 세 가지가 모두 채워진다.", [
        ("조건 뒤에 형식 문자열과 값을 더 받는 `ASSERT_MSG`를 만든다", "위 사용 예의 둘째 줄과 같은 모양의 호출이 컴파일된다"),
        ("조건이 거짓이면 미션 5의 보고와 함께, 값이 채워진 메시지를 남긴다", "값 하나를 넣어 깨뜨리면 콘솔과 로그 파일에 그 값이 보인다"),
        ("멈추는 자리는 `ASSERT`와 같다", "호출 스택 창의 맨 위가 매크로를 쓴 줄이다"),
    ], ["1-5강에서 로그 매크로가 가변 인자(`...`와 `__VA_ARGS__`)를 넘긴 방법이 그대로 통한다.",
        "조건이 참일 때 메시지의 인자들은 계산되는가. 계산되면 곤란한 이유가 있는가."]),

    chapter_summary("2.7", [
        ("`__debugbreak()`", "디버거를 그 줄에 세운다. 디버거가 없으면 프로세스가 끝난다"),
        ("매크로인 이유", "멈추는 문장이 호출한 줄에 펼쳐지고, `#`으로 식의 글자를 얻는다. 함수로는 둘 다 못 한다"),
        ("보고 함수", "문자열을 만들고 Logger를 부르는 일은 함수로 뺀다. 멈추는 문장만 매크로에 남긴다"),
        ("순서", "보고, flush, 멈춤. flush 전에 멈추면 마지막 줄이 파일에 없다"),
        ("메시지", "식의 글자에는 값이 없다. `ASSERT_MSG`로 그때의 값을 함께 남긴다"),
    ], answer="깨진 식의 글자, 파일과 줄, 그때의 값을 로그 파일까지 내보낸 다음에 멈춘다.", question=2),
], lead="질문 2. 멈추기 전에 무엇을 남겨야 원인을 찾을 수 있는가?", pb=True)

ch3 = chapter(3, "릴리스 빌드에서는 무엇을 빼는가", [
    chapter_head("검사를 뺀 빌드를 만들고, 그 빌드에서 사라지면 안 되는 코드가 함께 사라지지 않게 한다.",
                 "검사를 빼는 이유, 뺄 때 식까지 사라지는 문제, 빌드를 가르는 스위치",
                 "빼는 기준을 고르고(3.3절), 검사를 뺀 빌드와 `VERIFY`를 만든다(미션 7)"),
    h3("3.1", "문제: 검사를 빼면 식도 사라진다"),
    p("`IsKeyPressed`는 프레임마다 여러 번 불린다. assert는 개발하는 동안 버그를 잡는 장치라서, 배포하는 빌드에서는 "
      "검사를 빼 그 비용을 없애는 것이 보통이다. 표준 `assert`도 `NDEBUG`가 정의되어 있으면 사라진다."),
    p("뺀다는 것은 매크로가 빈 것으로 펼쳐진다는 뜻이다. 이때 인자로 준 ==식도 함께 사라진다==."),
    code(r"""
ASSERT( ++_frame_count > 0 );            // checks off: the increment is gone too
ASSERT( _handles.erase( id ) == 1 );     // checks off: nothing is erased any more
""", title="work hidden inside an assert", tag="bad"),
    p("Debug에서는 맞게 돌고 Release에서만 값이 다른 프로그램이 된다. 찾기 어려운 종류의 버그다."),

    h3("3.2", "알아야 할 것: 사라지는 검사와 남는 식"),
    p("그래서 매크로를 종류로 나눈다. 식에 해야 하는 일이 들어 있으면, 검사는 빼더라도 식은 남기는 종류를 쓴다."),
    table([14, 27, 27, 32], ["종류", "검사를 켠 빌드", "검사를 뺀 빌드", "쓰는 곳"], [
        ["검사", "식을 계산하고, 거짓이면 멈춘다", "식도 검사도 없다", "비용이 드는 내부 점검. 식에 부작용이 없어야 한다"],
        ["검증", "식을 계산하고, 거짓이면 멈춘다", "식은 계산하고 결과는 버린다", "해야 하는 일을 하면서 그 결과도 확인할 때"],
        ["항상", "식을 계산하고, 거짓이면 멈춘다", "똑같이 한다", "싸고, 깨지면 더 갈 수 없는 조건"],
    ], cell_cls=["lab", "", "", ""]),
    FIG_KINDS.render("점선은 그 빌드에서 사라지는 조각이다. 검사는 식까지 사라지고, 검증은 식만 남고, 항상은 그대로 남는다."),
    code(r"""
VERIFY( _handles.erase( id ) == 1 );     // the erase runs in every build; only the check goes away
""", tag="usage"),
    p("질문 3의 답이 여기서 나온다. 빼도 되는 것은 ==식에 부작용이 없고 버그만 잡는 검사==다. 해야 하는 일이 든 식은 "
      "검증 종류로 남긴다. 바깥에서 온 값의 검증은 처음부터 assert가 아니므로(1.3절) 어느 빌드에나 남는다."),
    fixed("종류는 검사(`ASSERT`, `ASSERT_MSG`)와 검증(`VERIFY`) 둘만 둔다. 종류가 늘면 쓸 때마다 어느 것인지 골라야 한다. "
          "항상 켜진 종류는 필요한 자리가 생길 때 더한다."),

    h3("3.3", "알아야 할 것과 결정: 빌드를 가르는 스위치"),
    p("Visual Studio가 만든 프로젝트의 Debug 구성은 `_DEBUG`를, Release 구성은 `NDEBUG`를 정의한다 (프로젝트 속성의 "
      "전처리기 정의). 두 이름은 짝이 아니다. `NDEBUG`는 표준이 `assert`를 끄는 스위치로 정한 이름이고, `_DEBUG`는 "
      "MSVC가 디버그용 런타임 라이브러리를 쓸 때 정의하는 이름이다. 둘 다 없는 빌드도 만들 수 있다."),
    code(r"""
#ifdef NDEBUG
#define ASSERT( cond )    ( (void)0 )    // nothing is left: cond is not even evaluated
#else
#define ASSERT( cond )    /* the macro of chapter 2 */
#endif
""", title="one macro, two expansions", tag="syntax"),
    box("decide", None, [
        table([38, 62], ["검사를 빼는 기준", "얻는 것과 내주는 것"], [
            ["`NDEBUG`가 있을 때 뺀다", "표준 `assert`와 같은 기준이라 따로 설명할 것이 없다"],
            ["`_DEBUG`가 없을 때 뺀다", "MSVC의 구성과 그대로 맞는다. 다른 컴파일러에서는 이 이름이 없다"],
            ["따로 만든 스위치로 뺀다", "Release에서도 검사를 켜 볼 수 있다. 스위치를 정의할 곳을 정하고 관리해야 한다"],
        ], cell_cls=["lab", ""], compact=True),
        p("따져 볼 것은 하나다. 최적화된 빌드에서 검사를 켜 보고 싶은 때가 지금 있는가? **막히면 `NDEBUG`를 고른다.** 필요해지면 "
          "`#ifdef` 한 줄만 바꾸면 된다. 완성 코드도 `NDEBUG`다."),
    ]),

    h3("3.4", "미션: 검사를 뺀 빌드를 만든다"),
    mission(7, "검사를 뺀 빌드를 만든다",
            "같은 매크로가 빌드에 따라 다르게 펼쳐지게 하고, 무엇이 사라지고 무엇이 남는지 숫자로 확인한다.", [
        ("3.3절에서 고른 기준으로 `ASSERT`와 `ASSERT_MSG`가 두 가지로 펼쳐지게 한다", "검사를 뺀 빌드가 빌드되고 실행된다"),
        ("검사를 뺀 빌드에서 두 매크로는 멈추지도, 식을 계산하지도 않는다",
         "식 안에서 카운터를 올리고 찍어 보면 값이 그대로다"),
        ("`VERIFY`를 만든다. 검사를 뺀 빌드에서도 식은 계산하고 결과만 버린다", "같은 시험에서 카운터의 값이 늘어 있다"),
        ("시험하려고 넣은 카운터를 지운다", "두 빌드가 모두 빌드된다"),
    ], ["사라진 `ASSERT_MSG`의 메시지 인자는 계산되는가.",
        "검사를 뺀 빌드에서 “쓰지 않은 값” 경고가 나면 결과를 `(void)`로 받는다."]),

    chapter_summary("3.5", [
        ("빼는 이유", "assert는 개발 중에 버그를 잡는 장치다. 배포하는 빌드에서는 검사 비용을 없앤다"),
        ("함께 사라지는 것", "매크로의 인자로 준 식 전체. 해야 하는 일을 `ASSERT` 안에 적지 않는다"),
        ("검증 (`VERIFY`)", "검사를 뺀 빌드에서도 식은 계산한다. 일을 하면서 결과도 확인할 때 쓴다"),
        ("스위치", "`NDEBUG`는 표준의 이름, `_DEBUG`는 MSVC의 이름이다. 짝이 아니다"),
    ], answer="식에 부작용이 없고 버그만 잡는 검사는 뺀다. 해야 하는 일이 든 식과 바깥 값의 검증은 남긴다.", question=3),
], lead="질문 3. 릴리스 빌드에서는 어떤 검사를 빼도 되는가?", pb=True)

ch4 = chapter(4, "실패는 어떻게 알리는가", [
    chapter_head("버그로 판단한 자리에는 assert를 넣고, 실패로 판단한 자리는 반환값으로 알리게 해 다섯 자리를 고친다.",
                 "실패를 반환값으로 알리는 이유, assert를 넣은 자리에 있던 옛 검사를 어떻게 할지",
                 "옛 검사를 남길지 고르고(4.3절), 엔진 코드에 넣는다(미션 8)"),
    h3("4.1", "문제: assert를 넣지 않는 자리"),
    p("미션 1에서 실패나 “둘 다 아니다”로 판단한 자리에는 assert를 넣지 않는다. 실패는 맞는 코드에서도 생기므로 멈추면 "
      "안 되고, 호출한 쪽이 알고 대처할 수 있어야 한다. 알리는 방법이 함수마다 다르면 부르는 쪽이 매번 확인하는 법을 "
      "찾아봐야 한다. 그래서 하나로 정해 둔다."),

    h3("4.2", "정해 두고 가는 것: 반환값으로 알린다"),
    fixed([
        p("**엔진 코드는 실패를 반환값으로 알리고, 예외를 던지지 않는다.** 이유는 셋이다."),
        ul([
            "**이미 그렇게 하고 있다.** `GEngine::Init`은 `InitErrorCode`를 돌려준다. 같은 방법으로 통일하면 새로 배울 것이 없다.",
            "**예외는 GLFW 콜백을 안전하게 지나갈 수 없다.** GLFW는 C 라이브러리다. 콜백 안에서 던진 예외가 C 코드를 거슬러 "
            "올라가는 동작은 C++ 표준이 정하지 않는다.",
            "**무시되는 약점은 막을 수 있다.** 반환값은 확인하지 않고 지나칠 수 있지만, `[[nodiscard]]`를 붙이면 컴파일러가 경고한다.",
        ]),
        p("표준 라이브러리가 던지는 예외(`new`의 `std::bad_alloc` 등)는 잡지 않는다. 잡지 않은 예외는 프로그램을 끝내고, "
          "이 엔진에서 그런 일이 생겼다면 계속 갈 방법이 없다."),
    ]),
    p("다른 방법들(`std::optional`, 예외, `std::expected`)과의 비교는 8.5절에 있다. 이 강의 미션에는 필요하지 않다."),

    h3("4.3", "결정: assert를 넣은 자리의 옛 검사"),
    p("조회 함수에는 지금 `Warn` 로그와 `return false`가 있다. 그 자리를 버그로 판단해 assert를 넣는다면, 옛 검사를 "
      "남길지 뺄지를 정해야 한다."),
    box("decide", None, [
        table([24, 76], ["선택", "얻는 것과 내주는 것"], [
            ["옛 검사를 뺀다", "코드가 약속 하나로 정리된다. 검사를 뺀 빌드에서 잘못된 키가 들어오면 배열 밖을 읽는다. "
                          "버그는 검사를 켠 빌드에서 모두 잡는다는 것이 전제다"],
            ["옛 검사를 남긴다", "검사를 뺀 빌드에서도 배열 밖을 읽지 않는다. 대신 호출마다 범위 검사가 남고, 그 빌드에서는 "
                           "버그가 다시 조용한 `false`가 된다"],
        ], cell_cls=["lab", ""], compact=True),
        p("따져 볼 것은 하나다. 검사를 뺀 빌드에서 이 버그가 일어난다면 조용히 넘어가는 쪽과 눈에 띄게 깨지는 쪽 가운데 "
          "어느 쪽이 나은가? **막히면 뺀다.** 남긴 검사는 1.1절의 문제를 그 빌드에 그대로 되돌린다. 완성 코드도 뺐다."),
    ]),

    h3("4.4", "미션: 엔진 코드에 넣는다"),
    mission(8, "엔진 코드에 넣는다",
            "미션 1에서 적은 판단을 코드로 옮긴다. 조건은 그때 적은 “지켜져야 하는 것”이다.", [
        ("버그로 판단한 문장마다 그 자리에 `ASSERT`나 `ASSERT_MSG`를 넣는다. 값이 있으면 메시지에 담는다",
         "`ASSERT`를 검색하면 버그로 판단한 자리가 모두 나온다"),
        ("assert를 넣은 자리의 옛 검사를 4.3절에서 고른 대로 정리한다", "조회 함수 셋이 같은 모양이다"),
        ("실패나 “둘 다 아니다”로 판단한 자리는 assert 없이 둔다. 왜 그런지 주석 한 줄을 남긴다", "그 자리에는 `ASSERT`가 없다"),
        ("평소처럼 실행해 본다", "키 입력과 종료가 전과 같고, 어떤 assert도 깨지지 않는다"),
    ], ["조회 함수가 프레임마다 불린다는 점이 걸리면 3장을 다시 본다. 검사를 뺀 빌드에서 그 줄은 없다.",
        "`Logger.cpp` 안에는 `ASSERT`를 넣지 않는다 (2.3절의 정해 둔 것)."]),

    chapter_summary("4.5", [
        ("실패를 알리는 법", "반환값이다. 엔진 코드는 예외를 던지지 않는다"),
        ("이유", "`Init`이 이미 반환값을 쓰고, 예외는 GLFW 콜백을 안전하게 지날 수 없다"),
        ("`[[nodiscard]]`", "반환값을 확인하지 않고 지나치면 컴파일러가 경고한다"),
        ("옛 검사", "assert와 `return false`를 함께 두면 검사를 뺀 빌드에서 버그가 다시 조용해진다"),
    ], answer="반환값으로 알리고, 무시하지 못하게 `[[nodiscard]]`를 붙인다.", question=4),
], lead="질문 4. 버그가 아닌 실패는 호출한 쪽에 어떻게 알리는가?", pb=True)

ch5 = chapter(5, "깨뜨려 보고 마무리한다", [
    chapter_head("넣은 assert가 깨질 때 예상한 대로 움직이는지 확인하고, 정한 규칙을 문서 한 쪽으로 남긴다.",
                 "완성된 출력의 모습, 완료 기준, 문서에 적을 항목",
                 "넣은 조건을 일부러 깨뜨리고(미션 9), 문서를 써서 커밋한다(미션 10)"),
    h3("5.1", "미션: 일부러 깨뜨린다"),
    mission(9, "일부러 깨뜨린다",
            "하나씩 해 보고, 실행하기 전에 결과를 먼저 예상해 적는다. 예상이 틀린 항목이 다시 볼 장이다. 확인한 뒤에는 되돌린다.", [
        ("(가) `main`에서 `IsKeyPressed`에 `static_cast<EKey>( 512 )`를 넘기고 F5로 실행한다 (2장)",
         "디버거가 조회 함수의 `ASSERT_MSG` 줄에 서고, 로그 파일에 식과 512가 있다"),
        ("(나) 같은 코드를 Ctrl+F5로 실행한다 (2장)", "2.5절에서 고른 대로 끝나고, 로그 파일에 같은 보고가 있다"),
        ("(다) 같은 코드를 검사를 뺀 빌드로 실행한다 (3장, 4장)", "멈추지 않는다. 4.3절에서 고른 대로 움직인다"),
        ("(라) `main`에서 `Init`보다 먼저 `GetInputManager()`를 부른다 (1장)", "미션 1에서 적은 판단대로 움직인다"),
        ("넷을 모두 되돌린다", "평소처럼 실행되고 종료 코드가 0이다"),
    ], ["(다)에서 배열 밖을 읽는다면 무슨 일이 보이는가. 아무 일도 보이지 않는 것이 왜 더 나쁜가."]),

    h3("5.2", "완성된 모습"),
    console(Raw(
        '<span class="dim">[14:02:09.774]</span> <span class="err">[Fatal]</span> [Core ] '
        'Assertion failed: IsValidKey( key )  <span class="dim">(InputManager.cpp:31)</span>\n'
        '<span class="dim">[14:02:09.774]</span> <span class="err">[Fatal]</span> [Core ] key code was 512  '
        '<span class="dim">(InputManager.cpp:31)</span>'
    ), title="기대하는 출력: 미션 9의 (가) (형식과 문구는 예시)"),
    p("찍힌 위치는 보고 함수가 아니라 `ASSERT_MSG`를 쓴 줄이다. 디버거가 서는 줄도 같다."),

    keep(h3("5.3", "완료 기준"),
    checklist([
        "Debug 구성에서 F5로 조건을 깨뜨리면 디버거가 그 조건이 적힌 줄에서 멈춘다.",
        "그때 콘솔과 로그 파일에 깨진 식, 파일 이름, 줄 번호, 메시지의 값이 남아 있다.",
        "Ctrl+F5로 실행했을 때의 동작이 2.5절에서 고른 대로다.",
        "검사를 뺀 빌드에서 `ASSERT`의 식은 계산되지 않고 `VERIFY`의 식은 계산된다.",
        "`Engine/`과 `Client/`에서 `__debugbreak`를 검색하면 `Assert.h` 한 파일만 나온다.",
    ])),

    h3("5.4", "미션: 규칙을 문서로 남긴다"),
    p("이 강의 셋째 결과물이다. 앞으로 함수의 모양을 정할 때마다 이 문서를 본다. 1-7강의 파일 읽기가 첫 번째다."),
    keep(table([30, 70], ["문서의 항목", "적을 것"], [
        ["버그와 실패를 가르는 기준", "1.3절의 기준 한 문장"],
        ["버그를 다루는 법", "매크로 셋의 이름과 쓰임, 보고하는 통로"],
        ["검사를 빼는 기준", "3.3절에서 고른 것과 이유"],
        ["디버거 없이 깨졌을 때", "2.5절에서 고른 것과 이유"],
        ["실패를 알리는 법", "반환값과 `[[nodiscard]]`. 예외를 던지지 않는 이유"],
        ["assert를 넣은 자리의 옛 검사", "4.3절에서 고른 것과 이유"],
        ["다섯 자리의 판단", "미션 1의 표"],
    ], cell_cls=["lab", ""], compact=True)),
    mission(10, "문서를 쓰고 묶는다",
            "고른 것과 이유를 남긴다. 나중에 규칙을 바꿀 때 왜 이렇게 했는지 알기 위해서다.", [
        ("위 표의 일곱 항목을 한 쪽짜리 문서로 쓴다 (`Docs/ErrorPolicy.md`, 이름은 예시)", "일곱 항목이 있다"),
        ("미션 2 〜 9에서 시험하려고 넣은 코드가 남아 있지 않은지 본다", "5.3절의 마지막 기준이 맞는다"),
        ("5.3절을 확인하고 커밋 하나로 묶는다", "다섯 기준이 모두 맞다"),
    ]),
], lead="네 질문에 답하면서 만든 것을 한꺼번에 시험한다. 평소에는 아무 일도 하지 않는 코드라서, 깨뜨려 봐야 동작을 볼 수 있다.", pb=True)

ch6 = chapter(6, "확인 질문", [
    qlist([
        "로그 파일을 여는 줄 바로 뒤에 `ASSERT( _log_file.is_open() )`을 두었다. 무엇이 잘못되었는가?",
        "`ASSERT( ++_frame_count > 0 );`을 넣고 검사를 뺀 빌드로 실행했다. Debug와 무엇이 달라지는가?",
        "`__debugbreak()`를 보고 함수 안으로 옮겼다. 디버거는 어디에서 멈추는가? 무엇이 불편해지는가?",
        "보고를 찍고 바로 멈췄는데 로그 파일에 그 줄이 없다. 왜 그럴 수 있는가?",
        "GLFW의 키 콜백 `cbSetKey` 안에서 예외를 던지기로 했다. 무엇이 문제인가?",
        "키 설정을 파일에서 읽어 `IsKeyPressed`에 넘기는 기능이 생긴다고 하자. 범위 검사는 어디에, 무엇으로 두는가?",
    ], lines=2),
], lead="답을 보기 전에 한두 문장으로, 이유까지 적어 본다. 막히는 문항이 다시 읽을 장이다.", pb=True)

ch7 = chapter(7, "해설", [
    answers("확인 질문", [
        ("실패를 assert로 검사했다.",
         "파일을 열지 못하는 일은 맞게 쓴 프로그램에서도 일어난다. 검사를 뺀 빌드에서는 이 줄이 사라져, 열리지 않은 "
         "파일에 쓰는 코드가 그대로 돈다. 반환값이나 로그로 알리고 처리할 일이다. (1.2절, 1.3절)"),
        ("`_frame_count`가 늘지 않는다.",
         "검사를 뺀 빌드에서 매크로의 인자는 계산되지 않으므로 `++`도 사라진다. 해야 하는 일은 assert 밖에 적고, "
         "그 결과만 assert로 확인한다. 식을 남겨야 한다면 `VERIFY`를 쓴다. (3.1절, 3.2절)"),
        ("보고 함수 안에서 멈춘다.",
         "멈추는 문장이 있는 자리에서 멈추기 때문이다. 깨진 조건을 보려면 매번 호출 스택에서 호출한 쪽으로 한 칸 "
         "옮겨 가야 한다. 매크로 본문에 두면 호출한 줄에 펼쳐진다. (2.2절)"),
        ("버퍼에 남은 글자가 파일로 가기 전에 프로세스가 끝났다.",
         "로그 한 줄은 먼저 버퍼에 들어간다. 멈춘 프로세스가 그대로 끝나면 버퍼도 사라진다. 보고한 뒤 flush하고 나서 "
         "멈춰야 한다. (2.4절)"),
        ("예외가 C로 쓰인 GLFW의 코드를 지나 올라가야 한다.",
         "그 동작은 C++ 표준이 정하지 않는다. GLFW는 자기 상태를 정리할 기회 없이 건너뛰어진다. 콜백 안에서는 "
         "던지지 않고, 일어난 일을 기록해 두었다가 `glfwPollEvents()`가 돌아온 뒤에 처리한다. (4.2절, 8.5절)"),
        ("파일을 읽는 곳에서 한 번 검증해 실패로 처리하고, `IsKeyPressed` 안에서는 assert로 둔다.",
         "파일의 값은 바깥에서 온 것이라 틀릴 수 있다. 경계에서 걸러 내면 그 안쪽으로는 유효한 `EKey`만 들어온다는 "
         "약속이 생기고, 그 약속이 깨지는 것은 코드의 버그다. (1.3절)"),
    ]),
])

ch8 = chapter(8, "참고", [
    table([12, 52, 36], ["절", "내용", "이럴 때 본다"], [
        ["8.1", "약속의 세 종류: 전제 조건, 사후 조건, 불변식", "“지켜져야 하는 것”을 더 정확히 나눠 부르고 싶을 때"],
        ["8.2", "표준 `assert`와 `static_assert`", "표준의 것이 정확히 무엇을 하는지 알고 싶을 때"],
        ["8.3", "매크로라서 생기는 일", "조건에 쉼표가 있어 컴파일되지 않을 때"],
        ["8.4", "프로세스를 끝내는 함수와 종료 코드", "2.5절에서 `std::abort()`를 골랐을 때"],
        ["8.5", "실패를 알리는 방법의 비교, 예외", "반환값 말고 다른 방법이 궁금할 때"],
        ["8.6", "증상에서 거꾸로 찾기", "미션이 막혔을 때"],
        ["8.7", "더 넓게 보기", "언리얼의 `check`, 이 강에서 하지 않는 것"],
    ], cell_cls=["lab", "", ""], compact=True),

    h3("8.1", "약속의 세 종류"),
    p("미션 1에서 적은 “지켜져야 하는 것”에는 이름이 있다. 어떤 약속이 깨졌는지를 알면 어느 코드를 열어야 하는지가 정해진다."),
    table([18, 34, 48], ["종류", "뜻", "예 (시작 코드에서 찾아 본다)"], [
        ["전제 조건", "부르는 쪽이 지켜야 하는 것", "`IsKeyPressed( key )`에 넘기는 `key`는 `EKey`에 있는 값이다"],
        ["사후 조건", "함수가 끝났을 때 보장하는 것", "`Init`이 성공을 돌려주면 창과 입력 관리자가 만들어져 있다"],
        ["불변식", "객체가 살아 있는 동안 늘 참인 것", "`Run()`이 도는 동안 창 핸들을 담은 멤버는 `nullptr`이 아니다"],
    ], cell_cls=["lab", "", ""]),
    box("ex", "예시: 고정 크기 스택의 세 약속", [
        table([46, 18, 36], ["약속", "종류", "깨졌다면 틀린 코드는"], [
            ["`Pop()`은 비어 있지 않을 때만 부른다", "전제 조건", "`Pop()`을 부른 쪽"],
            ["`Push( v )`가 끝나면 `Top()`은 `v`이고 개수는 1 늘어 있다", "사후 조건", "`Push` 자신"],
            ["개수는 늘 0 이상 `kCapacity` 이하다", "불변식", "멤버를 건드리는 함수 가운데 하나"],
        ], cell_cls=["", "c", ""], compact=True),
        p("어떤 약속이 깨졌는지를 알면 어느 코드를 열어야 하는지가 정해진다. 전제 조건이 깨졌으면 그 함수 안이 아니라 "
          "부른 쪽을 본다. 디버거가 멈췄을 때 호출 스택에서 호출한 쪽의 칸으로 옮겨 가는 이유다."),
    ]),

    h3("8.2", "표준 assert와 static_assert"),
    fn("assert",
       "assert( expression );          // function-like macro, defined by <cassert>",
       "`expression`이 참이면 아무 일도 하지 않는다. 거짓이면 식의 글자, 파일 이름, 줄 번호를 알리고 `std::abort()`를 부른다.",
       params=[("`expression`", "참이어야 하는 조건. `bool`로 바뀔 수 있는 식이면 된다. 포인터를 그대로 넣으면 "
                               "`nullptr`이 아닌지를 본다")],
       returns="없다. 전체가 `void` 식이라 값을 받아 쓸 수 없다",
       notes=[("거짓이면", "`Assertion failed: 식, file 파일, line 줄` 꼴의 글을 내보낸 뒤 `std::abort()`(8.4절)를 부른다. "
                        "글은 콘솔 프로그램이면 `stderr`로, 창 프로그램이면 대화상자로 나간다"),
              ("`NDEBUG`가 있으면", "`((void)0)`으로 바뀐다. `expression`은 ==계산조차 되지 않는다=="),
              ("주의", "`NDEBUG`는 `<cassert>`를 포함하는 순간의 것을 본다. 포함할 때마다 `assert`가 다시 정의된다"),
              ("헤더", "`<cassert>`. MSVC에서 실제 정의는 Windows SDK의 `ucrt/assert.h`에 있다")],
       lib="C++ 표준 라이브러리"),
    p("MSVC는 실패 메시지를 `stderr`에 찍을지 대화상자로 띄울지를 프로그램 종류와 런타임 설정(`_set_error_mode`)에 "
      "따라 정한다."),
    box("ex", "예시: `assert`가 펼쳐진 모습", [
        code(r"""
assert( hp <= max_hp );                        // what you write: Player.cpp, line 27

// NDEBUG not defined: the condition runs; only when it is false, _wassert() reports and aborts
((void)( (!!( hp <= max_hp )) || ( _wassert( L"hp <= max_hp", L"Player.cpp", 27 ), 0 ) ));

// NDEBUG defined: nothing is left, hp and max_hp are not even read
((void)0);
""", title="what the preprocessor hands to the compiler (MSVC, simplified)", tag="syntax"),
        p("가운데 줄을 안쪽부터 읽는다. `!!( 조건 )`은 조건을 `bool`로 바꾼다. `A || B`는 `A`가 참이면 `B`를 계산하지 "
          "않으므로(단락 평가), 보고 함수 `_wassert`는 조건이 거짓일 때만 불린다. 맨 앞의 `(void)`는 결과 값을 버린다. "
          "`if` 문이 아니라 식 하나로 만든 것은, 식이 들어갈 수 있는 자리 어디에나 쓸 수 있게 하려는 것이다."),
        p("`L\"hp <= max_hp\"`는 조건의 글자이고(2.3절의 `#`), 파일 이름과 줄 번호는 `__FILE__`과 `__LINE__`이 펼쳐진 "
          "값이다. 파일 이름이 경로를 어디까지 담는지는 컴파일 옵션에 따라 다르다."),
    ]),
    fn("static_assert",
       "static_assert( constant_expression, \"message\" );\n"
       "static_assert( constant_expression );                // since C++17",
       "컴파일하는 동안 조건을 검사한다. 거짓이면 그 줄에서 컴파일이 멈춘다. 매크로도 함수도 아닌 키워드라서 헤더가 "
       "필요 없다.",
       params=[("`constant_expression`", "컴파일할 때 값이 정해지는 조건. `sizeof`, `constexpr` 상수, 타입 검사 같은 것"),
               ("`\"message\"`", "오류에 함께 나올 문자열 리터럴. C++17부터 생략할 수 있다 (이 프로젝트는 C++20이다)")],
       returns="없다. 실행 파일에 아무것도 남기지 않는다",
       notes=[("거짓이면", "컴파일 오류가 난다. MSVC의 번호는 C2338이고, 메시지를 생략했으면 C2607이다"),
              ("쓸 수 있는 곳", "함수 안, 클래스 안, 파일 범위 어디에나 선언처럼 쓴다"),
              ("`NDEBUG`", "영향을 받지 않는다. 모든 구성에서 검사한다")],
       lib="C++ 언어 (C++11)"),
    p("컴파일할 때 이미 알 수 있는 조건은 `static_assert`에 맡긴다. 빌드에서 걸리고 실행 비용이 없다."),
    box("ex", "예시: 언제 알 수 있는 조건인가", [
        table([42, 22, 36], ["조건", "값이 정해지는 때", "맞는 도구"], [
            ["`sizeof( FileHeader ) == 16`", "컴파일할 때", "`static_assert`"],
            ["`kMaxSlots <= 256` (`constexpr` 상수)", "컴파일할 때", "`static_assert`"],
            ["`index < count`", "실행 중", "`assert`"],
            ["`file.is_open()`", "실행 중", "둘 다 아니다. 버그가 아니라 실패다 (1장)"],
        ], cell_cls=["", "c", ""], compact=True),
    ]),

    h3("8.3", "매크로라서 생기는 일"),
    keep(table([28, 72], ["매크로라서 생기는 일", "assert에서 나타나는 모습"], [
        ["인자가 사라질 수 있다", "`ASSERT( ++count < 10 )`. 검사를 뺀 빌드에서는 `++count`도 사라진다. "
                           "Debug에서만 맞게 도는 프로그램이 된다"],
        ["쉼표가 인자를 가른다", "`ASSERT( Is<int, float>() )`. 전처리기는 `<>`를 괄호로 치지 않아 인자를 둘로 센다. "
                         "조건을 `( )`로 한 번 더 감싼다"],
        ["문장 하나로 보여야 한다", "`if ( x ) ASSERT( y ); else …`. 2.2절의 `do { … } while ( 0 )`이 "
                            "여기서도 필요하다"],
        ["검사에만 쓰는 변수", "검사를 뺀 빌드에서 그 변수는 쓰이지 않는 변수가 된다 (8.6절)"],
    ], cell_cls=["lab", ""])),
    box("ex", "예시: 쉼표가 든 조건", [
        table([40, 20, 40], ["쓴 것", "센 인자", "결과"], [
            ["`ASSERT( Max( a, b ) > 0 )`", "1개", "된다. `( )` 안의 쉼표는 세지 않는다"],
            ["`ASSERT( IsSame<int, float>() )`", "2개", "경고 C4002, 이어서 문법 오류가 난다"],
            ["`ASSERT( v == Vec2{ 1, 2 } )`", "2개", "위와 같다. `{ }`도 괄호로 치지 않는다"],
            ["`ASSERT( ( IsSame<int, float>() ) )`", "1개", "된다. 조건 전체를 `( )`로 감쌌다"],
        ], cell_cls=["", "c", ""], compact=True),
        p("전처리기가 인자를 셀 때 아는 괄호는 `( )` 하나뿐이다. 둘째 줄은 `IsSame<int`와 `float>()` 두 조각이 된다."),
    ]),
    box("cs", None,
        "Debug와 Release는 최적화만 다른 것이 아니다. 정의된 매크로가 다르고, 링크하는 런타임 라이브러리가 다르고, "
        "assert가 사라지면 실행되는 코드 자체가 달라진다. “Debug에서는 되는데 Release에서 안 된다”의 상당수가 "
        "여기서 나온다. 컴파일러 책의 조건부 컴파일과 최적화 장에 닿는다."),

    h3("8.4", "프로세스를 끝내는 함수와 종료 코드"),
    table([18, 36, 23, 23], ["방법", "일어나는 일", "디버거가 붙어 있으면", "디버거가 없으면"], [
        ["`__debugbreak`", "그 자리에서 중단점 예외를 일으킨다 (MSVC 내장 함수)", "그 줄에서 멈춘다. 이어서 실행할 수 있다",
         "처리되지 않은 예외로 프로세스가 끝난다"],
        ["`std::abort`", "정리 없이 끝낸다. 지역·정적 객체의 소멸자와 `atexit` 함수가 불리지 않는다",
         "런타임 라이브러리 안에서 멈춘다", "디버그용 런타임에서는 종료 코드 3으로 끝난다 (MSVC)"],
        ["`std::terminate`", "잡지 않은 예외나 `noexcept` 위반 때 불린다. 기본 동작은 `abort()`다", "`abort()`와 같다",
         "`abort()`와 같다"],
        ["`std::exit`", "정적 객체의 소멸자와 `atexit` 함수는 불린다. 지역 객체의 소멸자는 불리지 않는다",
         "멈추지 않고 끝난다", "준 코드로 끝난다"],
    ], cell_cls=["lab", "", "", ""], compact=True),
    fn("IsDebuggerPresent", "BOOL IsDebuggerPresent(void);",
       "이 함수를 부른 프로세스에 디버거가 붙어 있는지 알려 준다.",
       returns="붙어 있으면 0이 아닌 값, 아니면 0. `BOOL`은 `int`의 다른 이름이라 `if`에 그대로 쓸 수 있다",
       notes=[("보는 범위", "사용자 모드 디버거. Visual Studio에서 F5로 실행했거나, 실행 중인 프로세스에 디버거를 붙인 경우다"),
              ("값이 바뀐다", "실행 도중에 디버거를 붙이거나 떼면 그때부터 값이 달라진다. 한 번 물어 저장해 둔 값은 낡을 수 있다"),
              ("헤더", "`<Windows.h>` (선언은 `debugapi.h`). 무거운 헤더이고 `min`, `max` 같은 매크로를 함께 들여온다. "
                     "`Assert.h`가 아니라 `.cpp` 하나에서만 포함한다")],
       lib="Windows API"),
    p("`__debugbreak()`는 MSVC 전용이다. 멈추는 문장을 매크로 하나 뒤에 두면 다른 컴파일러로 갈 때 바꿀 곳이 한 줄이다. "
      "C++26의 `<debugging>`에 `std::breakpoint()`와 `std::is_debugger_present()`가 들어오지만 C++20 설정에서는 쓸 수 없다."),
    fn("std::abort", "[[noreturn]] void abort() noexcept;",
       "프로그램을 정리 없이 끝낸다. 정상이 아닌 종료를 알리는 방법이다.",
       returns="돌아오지 않는다 (`[[noreturn]]`)",
       notes=[("하지 않는 일", "지역 객체와 정적 객체의 소멸자, `atexit`로 등록한 함수를 부르지 않는다. 열린 스트림을 "
                           "비우는지도 표준이 보장하지 않는다"),
              ("디버거가 붙어 있으면", "멈추는 곳은 런타임 라이브러리 안이다. 깨진 조건을 보려면 호출 스택에서 내 코드의 "
                                "칸을 찾아가야 한다"),
              ("디버거가 없으면", "MSVC의 디버그용 런타임은 `abort() has been called`라는 글을 보여 주고 종료 코드 3으로 "
                             "끝낸다. 릴리스용 런타임은 글 없이 끝낸다 (아래 예시)"),
              ("헤더", "`<cstdlib>`")],
       lib="C++ 표준 라이브러리"),
    fn("std::terminate", "[[noreturn]] void terminate() noexcept;",
       "더 진행할 수 없을 때 C++ 런타임이 부르는 함수다. 직접 부르기보다 불리는 것을 보게 된다.",
       returns="돌아오지 않는다",
       notes=[("불리는 때", "던진 예외를 아무도 잡지 않았을 때, `noexcept` 함수 밖으로 예외가 나갈 때, 예외를 처리하는 "
                         "도중의 소멸자가 또 예외를 던질 때, `join`도 `detach`도 하지 않은 `std::thread`가 파괴될 때"),
              ("하는 일", "등록된 종료 처리기를 부른다. 기본 처리기는 `std::abort()`를 부르므로 그 뒤는 `std::abort`와 같다"),
              ("바꾸려면", "`std::set_terminate( 함수 )`로 처리기를 바꾼다. 처리기는 돌아오면 안 된다. 마지막 로그를 "
                        "남기고 끝내는 데 쓴다"),
              ("헤더", "`<exception>`")],
       lib="C++ 표준 라이브러리"),
    fn("std::exit", "[[noreturn]] void exit( int exit_code );",
       "프로그램을 정상 종료 절차로 끝낸다. `main`에서 `return`한 뒤에 일어나는 일과 같은 절차다.",
       params=[("`exit_code`", "운영체제에 남길 종료 코드. 0이나 `EXIT_SUCCESS`는 성공, `EXIT_FAILURE`는 실패를 뜻한다")],
       returns="돌아오지 않는다",
       notes=[("하는 일", "정적 객체의 소멸자와 `atexit`로 등록한 함수를 등록의 역순으로 부르고, 열린 C 스트림을 비우고 닫는다"),
              ("하지 않는 일", "==지역 객체의 소멸자는 부르지 않는다.== 호출 스택을 거슬러 올라가지 않기 때문이다. `main`의 "
                           "지역 변수가 쥔 자원(RAII, 1-4강)은 소멸자를 거치지 않는다"),
              ("디버거", "붙어 있어도 멈추지 않는다. 조용히 끝난다"),
              ("헤더", "`<cstdlib>`")],
       lib="C++ 표준 라이브러리"),
    box("ex", "예시: 끝난 방법은 종료 코드에 남는다", [
        table([36, 20, 44], ["끝낸 방법", "종료 코드", "숫자가 온 곳"], [
            ["`std::exit( 2 )`", "2", "내가 준 값. `main`의 `return 2;`도 같다"],
            ["`std::abort()`, 디버그용 런타임", "3", "런타임이 정한 값이다 (`_exit( 3 )`)"],
            ["`std::abort()`, 릴리스용 런타임", "`0xC0000409`", "빠른 실패(`__fastfail`)의 상태 코드다"],
            ["`__debugbreak()`, 디버거 없이", "`0x80000003`", "중단점 예외의 번호다 (`STATUS_BREAKPOINT`)"],
        ], cell_cls=["", "c", ""], compact=True),
        p("0이 성공이라는 것은 관례다. Visual Studio는 출력 창의 마지막 줄(`… has exited with code 3 (0x3).`)에, 명령 "
          "프롬프트는 실행한 바로 다음의 `echo %ERRORLEVEL%`에 이 숫자를 보여 준다. 디버거 없이 죽은 프로그램이 남기는 "
          "것은 이 숫자와 로그 파일뿐이다. `std::abort()`의 두 행은 런타임 소스(`ucrt/startup/abort.cpp`)에서 읽었다."),
    ]),

    h3("8.5", "실패를 알리는 방법의 비교"),
    table([25, 22, 30, 23], ["방법", "호출한 쪽의 모습", "무시하면", "이유를 담는가"], [
        ["`bool` 반환", "`if ( !Load() ) …`", "조용히 지나간다. `[[nodiscard]]`로 경고를 받는다", "담지 못한다"],
        ["오류 코드 열거형", "`if ( code != … ) …`", "위와 같다", "값의 종류만큼 담는다"],
        ["`std::optional<T>`", "값이 있거나 없다", "빈 값에 `value()`는 예외, `*`는 정의되지 않은 동작이다", "담지 못한다"],
        ["예외", "성공하는 길만 적힌다", "무시할 수 없다. 잡지 않으면 `std::terminate()`", "예외 객체에 담는다"],
        ["`std::expected<T, E>`", "값 또는 오류", "값을 꺼내려면 확인해야 한다", "담는다. C++23이라 지금 설정에서는 못 쓴다"],
    ], cell_cls=["lab", "", "", ""], compact=True),
    box("ex", "예시: 같은 함수를 다섯 가지로 선언하면", [
        code(r"""
bool                             ParseInt( std::string_view text, int& out );
EParseError                      ParseInt( std::string_view text, int& out );
std::optional<int>               ParseInt( std::string_view text );
int                              ParseInt( std::string_view text );   // throws std::invalid_argument
std::expected<int, EParseError>  ParseInt( std::string_view text );   // C++23
""", title="one job, five ways to report a failure (a real program picks one)", tag="syntax"),
        p("글자를 정수로 바꾸는 함수다. `ParseInt( \"12a\" )`가 실패했을 때 부른 쪽이 받는 것은 차례로 `false`, "
          "`EParseError::InvalidChar` 같은 열거형 값, 빈 `optional`, 날아오는 예외, 오류를 담은 `expected`다. 위의 둘은 "
          "결과를 출력 인자 `out`으로 돌려주므로, 실패했을 때 `out`에 무엇이 들어 있는지도 정해 두어야 한다."),
    ]),
    h4("예외를 고를 때 따져 볼 것"),
    p("4.2절에서 예외를 쓰지 않기로 한 근거를 더 자세히 적은 것이다."),
    ul([
        "**생성자에는 반환값이 없다.** 생성자가 실패를 알리는 표준 방법은 예외뿐이다. 예외를 쓰지 않기로 하면 "
        "1-4강처럼 `Init`을 따로 두는 모양이 따라온다.",
        "**C 코드를 지나갈 수 없다.** GLFW는 C 라이브러리다. 키 콜백 안에서 던진 예외가 `glfwPollEvents()`의 스택을 "
        "거슬러 올라가는 동작은 C++ 표준이 정하지 않는다. 콜백 안에서는 던지지 않거나, 던진 것을 콜백 안에서 잡는다.",
        "**표준 라이브러리는 어차피 던진다.** `new`는 `std::bad_alloc`을, `std::vector::at`은 `std::out_of_range`를, "
        "빈 `std::function` 호출은 `std::bad_function_call`을 던진다. “엔진은 예외를 쓰지 않는다”고 정해도 이 예외들은 남는다.",
        "**비용이 드는 곳이 다르다.** 던지지 않는 동안은 거의 비용이 없고 던질 때는 비싸다. 프레임마다 일어날 수 있는 "
        "실패에는 맞지 않는다.",
        "**지나가는 모든 코드가 준비되어 있어야 한다.** 예외가 지나가는 함수는 중간에 빠져나가도 자원이 새지 않게 "
        "써야 한다. RAII(1-4강)가 그 준비다.",
    ]),
    FIG_EXC.render("둘째 항목(C 코드를 지나갈 수 없다)의 그림이다. 콜백을 부른 것은 GLFW이므로, 콜백에서 던진 예외가 "
                   "`main`의 `catch`에 닿으려면 C로 쓰인 GLFW의 칸을 지나야 한다."),
    p("이 프로젝트는 Visual Studio의 기본 설정대로 C++ 예외가 켜져 있다(`/EHsc`). 프로젝트 파일에 이 설정을 따로 적은 "
      "줄은 없다."),

    keep(h3("8.6", "증상에서 거꾸로 찾기"),
    table([30, 38, 32], ["증상", "원인", "확인 방법"], [
        ["Debug에서는 맞게 도는데 Release에서 값이 다르다", "assert 안에 부작용이 있는 식을 넣었다. 검사를 뺀 빌드에서 "
                                                  "식이 통째로 사라졌다", "`ASSERT(`를 검색해 `++`, `=`, 함수 호출이 든 것을 본다"],
        ["디버거가 `Assert.h`나 보고 함수 안에서 멈춘다", "멈추는 문장이 함수 안에 있다", "호출 스택 창의 맨 위 줄"],
        ["Ctrl+F5로 실행하면 창이 말없이 사라진다", "디버거 없이 `__debugbreak()`를 만났다", "로그 파일의 마지막 줄. 2.5절의 결정"],
        ["로그 파일에 깨진 조건이 없다", "flush하기 전에 멈췄다", "멈춘 직후 파일을 연다 (2.4절)"],
        ["매크로 인자가 너무 많다는 경고 (C4002)", "조건 안의 쉼표를 전처리기가 인자 구분으로 읽었다", "조건을 `( )`로 한 번 더 감싼다"],
        ["보고하다가 다시 assert가 깨져 끝없이 반복된다", "Logger 안의 assert가 Logger로 보고한다", "보고 함수에 중단점을 걸고 호출 스택을 본다"],
        ["Release에서 “초기화했지만 참조하지 않은 지역 변수” 경고 (C4189)", "그 변수를 assert에서만 썼다",
         "`/W4`에서 나오는 경고다. Visual Studio가 만든 프로젝트의 기본값은 `Level3`이다"],
    ], compact=True),
    ),

    h3("8.7", "더 넓게 보기"),
    keep(table([30, 70], ["이 강에서 하지 않는 것", "이유"], [
        ["호출 스택을 로그에 찍기", "`<stacktrace>`는 C++23이다. 지금은 디버거의 호출 스택 창을 쓴다"],
        ["크래시 덤프 남기기", "디버거 없이 죽은 프로세스의 상태를 파일로 남기는 일은 따로 다룰 만한 주제다"],
        ["GL 오류를 assert로 잇기", "OpenGL이 내는 오류를 받는 통로는 2-1강(디버그 콜백)에서 만든다"],
    ], cell_cls=["lab", ""], compact=True)),
    box("ue", None,
        "`check( 조건 )`이 이 강의 `ASSERT`다. 거짓이면 멈춘다. `verify( 식 )`은 검사를 뺀 빌드에서도 식은 실행한다. "
        "`ensure( 조건 )`은 멈추지 않고 호출 스택을 보고한 뒤 계속 가며, 같은 자리에서는 한 번만 보고한다. "
        "`checkf`와 `ensureMsgf`는 형식 문자열로 메시지를 붙인다. Shipping 빌드에서는 `check`가 기본으로 빠진다. "
        "보고는 `FDebug`의 함수가, 멈추는 일은 매크로 본문의 `PLATFORM_BREAK()`가 맡아서 디버거가 `check`를 쓴 줄에 선다. "
        "엔진 코드는 C++ 예외를 쓰지 않고, 실패는 `bool`, `nullptr`인 포인터, 출력 인자로 알린다."),
    box("cs", None,
        "전제 조건·사후 조건·불변식은 “계약에 의한 설계(Design by Contract)”의 용어다. 자료구조 책의 루프 불변식, "
        "이진 탐색 트리의 “왼쪽은 작고 오른쪽은 크다”가 같은 종류의 문장이다. 정확성을 증명할 때 쓰는 문장을 "
        "실행 중에 검사하는 것이 assert다. 예외가 던져지면 런타임은 호출 스택을 거슬러 올라가며 지역 객체를 파괴하고 "
        "맞는 `catch`를 찾는다(스택 풀기). 컴퓨터구조의 호출 스택과 운영체제의 예외 처리(Windows의 SEH)에 닿는다."),
    p(f"표준 라이브러리와 Windows의 선언은 {MSVC_VER}과 {SDK_VER}의 헤더에서 읽었고, 카드에는 헤더 이름을 적었다."),
], lead="미션에 꼭 필요하지는 않은 내용을 모았다. 처음부터 읽지 않고, 아래 표를 보고 필요할 때 찾아온다.", pb=True)

ch9 = glossary_chapter(9, [
    ("assert", "assertion", "“여기서는 이것이 참이다”라는 약속을 코드로 적은 것. 거짓이면 알리고 멈춘다"),
    ("버그", "bug, programmer error", "코드가 틀려서 생기는 일. 고치는 사람은 프로그래머다"),
    ("실패", "failure, runtime error", "맞게 쓴 프로그램에서도 일어나는 일. 호출한 쪽에 알린다"),
    ("전제 조건", "precondition", "함수를 부르는 쪽이 지켜야 하는 조건"),
    ("사후 조건", "postcondition", "함수가 끝났을 때 보장하는 조건"),
    ("불변식", "invariant", "객체가 살아 있는 동안 늘 참인 조건"),
    ("문자열화 연산자", "stringizing operator, #", "매크로 인자를 문자열 리터럴로 바꾸는 전처리기 연산자"),
    ("단락 평가", "short-circuit evaluation", "`A || B`에서 `A`가 참이면 `B`를 계산하지 않는 규칙"),
    ("조건부 컴파일", "conditional compilation", "`#if`, `#ifdef`로 빌드에 따라 코드의 일부를 넣거나 빼는 일"),
    ("정의되지 않은 동작", "undefined behavior", "표준이 결과를 정하지 않은 코드. 무슨 일이 일어날지 약속된 것이 없다"),
    ("중단점 예외", "breakpoint exception, `__debugbreak`", "디버거에게 “여기서 멈춰라”를 알리는 예외"),
    ("내장 함수", "intrinsic function", "호출이 아니라 CPU 명령으로 바로 바뀌는, 컴파일러가 아는 함수"),
    ("호출 스택의 칸", "stack frame", "함수 호출 하나가 호출 스택에서 차지하는 자리. 지역 변수와 돌아갈 주소가 든다"),
    ("비정상 종료", "abnormal termination, `std::abort`", "소멸자와 `atexit` 함수를 부르지 않고 프로세스를 끝내는 일"),
    ("종료 코드", "exit code", "프로세스가 끝나며 운영체제에 남기는 정수. 0이 성공이라는 관례다"),
    ("스택 풀기", "stack unwinding", "예외가 올라가며 지나는 함수의 지역 객체를 파괴하는 과정"),
    ("오류 정책", "error-handling policy", "실패를 어떻게 알리고 버그를 어떻게 다룰지 정한 엔진의 규칙"),
], pb=False)

L = "1-6"
ch10 = chapter(10, "시작 코드", [
    p("1-5강의 완성 코드와 같다. 이 강에서 고치는 두 파일과, 판단할 자리가 든 `Logger.cpp`의 한 토막만 다시 싣는다. "
      "나머지 파일(`Logger.h`, `LogLevel.h`, `EngineCore.h`, `InputManager.h`, `main.cpp`)은 1-5강 자료의 완성 코드 그대로다."),
    listing(L, "start", "Engine/Manager/InputManager.cpp"),
    listing(L, "start", "Engine/Core/EngineCore.cpp"),
    listing(L, "start", "Engine/Core/Logger.cpp", only=("const char* LevelName", "    }")),
    p("시작 코드와 완성 코드는 MinGW-w64의 GCC 13(C++20)으로 경고 없이 컴파일하고(`NDEBUG`가 있는 빌드 포함) Wine에서 "
      "실행해 확인했다. MSVC로 빌드해 보지는 않았고, Visual Studio 디버거가 서는 줄은 직접 보지 못했다."),
], lead="이 강의 미션이 출발하는 상태다. 잘못 불러도 엔진은 값 하나를 돌려주거나 로그 한 줄을 찍고 계속 간다. 다섯 자리가 "
        "지금 어떻게 되어 있는지는 1.4절의 표에 있다.", pb=True)

ch11 = chapter(11, "완성 코드", [
    box("warn", "먼저 해 보고 본다",
        "미션을 직접 해 본 뒤에 견주어 보는 용도다. 결정마다 “막히면”에 적힌 쪽을 따른 한 가지 답이고, 다른 결정을 했다면 "
        "모양이 다른 것이 맞다."),
    h3("11.1", "새 파일: Assert"),
    listing(L, "final", "Engine/Core/Assert.h"),
    listing(L, "final", "Engine/Core/Assert.cpp"),
    ul([
        "**보고는 함수가, 멈추는 일은 매크로가 한다.** `ReportAssertFailure`는 `.cpp`에 있어서 `Assert.h`가 `Logger.h`를 "
        "포함하지 않는다. `__debugbreak()`는 매크로 본문에 있어서 디버거가 조건을 적은 줄에 선다 (2.2절).",
        "**보고에 찍히는 위치는 조건을 적은 자리다.** 로그 매크로를 거치지 않고 `Log()`에 `__FILE__`과 `__LINE__`을 직접 "
        "넘긴다. 로그 매크로를 썼다면 `Assert.cpp`의 줄이 찍혔을 것이다.",
        "**`NDEBUG`가 있으면 `ASSERT`의 식은 사라지고 `VERIFY`의 식은 남는다.** 사라진 매크로의 메시지 인자도 계산되지 않는다.",
        "**`Fatal` 줄은 멈추기 전에 파일까지 나간다.** Logger가 줄마다 flush하기 때문이다 (2.4절).",
        "**디버거 없이 실행하면** 보고가 로그에 남고 프로세스가 중단점 예외로 끝난다 (2.5절의 첫째).",
    ]),
    h3("11.2", "바뀐 파일"),
    p("색이 깔린 줄이 시작 코드에 없던 줄이다."),
    listing(L, "final", "Engine/Manager/InputManager.cpp", base="start"),
    listing(L, "final", "Engine/Core/EngineCore.cpp", base="start"),
    keep(h3("11.3", "다섯 자리의 판단"),
    table([28, 12, 60], ["1.4절의 자리", "판단", "이유와 한 일"], [
        ["조회 함수 셋", "버그", "키는 코드에 적힌 `EKey` 상수다. `ASSERT_MSG`를 넣고 `Warn` 로그와 `return false`를 뺐다 (4.3절)"],
        ["`GetInputManager`", "버그", "`Init`보다 먼저 부른 것은 순서를 틀린 코드다. 받아 쓰는 쪽마다가 아니라 여기 한 곳에서 검사한다"],
        ["`cbSetKey`의 user pointer", "버그", "`Init`이 콜백보다 먼저 맡긴다. `nullptr`이면 `Init`의 순서가 틀린 것이다"],
        ["`cbSetKey`의 `key`", "둘 다 아니다", "GLFW가 준 바깥의 값이다. assert 없이 걸러 내기만 한다"],
        ["`Run`", "버그", "창 없이 부른 것은 `Init`의 실패를 무시한 코드다. 콜백이 없는 것은 허용하고 경고만 남긴다"],
        ["`SetFramebufferSizeCallback`", "버그", "표에 없던 자리다. `Run`과 같은 판단이라 함께 넣었다"],
        ["`LevelName`의 `switch`", "그대로 둔다", "버그지만 Logger 안이다. Logger 안의 assert는 Logger로 보고하게 되어 서로 물린다 (2.3절)"],
    ], cell_cls=["lab", "c", ""], compact=True)),
    p("조회 함수에 512를 넘기면 5.2절의 두 줄이 `Fatal`로 찍히고 그 줄에서 중단점 예외가 난다. 평소 실행은 종료 코드 0으로 "
      "끝난다. 한 쪽짜리 문서는 5.4절의 표에 이유를 한 줄씩 붙인 것이면 된다."),
], lead="미션 10까지 끝낸 상태다. 시험하려고 넣은 코드는 남아 있지 않다.", pb=True)

if __name__ == "__main__":
    info = build(
        {"title": f"ClaudGL Engine {ME['id']} {ME['title']} v{ME['ver']}",
         "footer": f"ClaudGL Engine · {ME['id']} {ME['title']} · v{ME['ver']}"},
        COVER, [ch1, ch2, ch3, ch4, ch5, ch6, ch7, ch8, ch9, ch10, ch11], OUT_HTML,
    )
    pages = render(OUT_HTML, OUT_PDF)
    print(f"pdf: {OUT_PDF} ({pages} pages)")
    print(f"tables: {info['tables']}  diagrams: {info['diagrams']}  code blocks: {info['code_blocks']}")
    print(f"issues: {info['issues']}")
