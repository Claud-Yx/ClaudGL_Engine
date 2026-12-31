"""Lesson 1-5 -- Logger, built from scratch (question-first layout).

Self-contained: the lesson starts from the code printed in chapter 11 (the
finished code of lesson 1-4) and ends at the code printed in chapter 12. Both
states live in src/code/1-5/{start,final}; they were compiled with MinGW-w64
GCC 13 and run under Wine, not MSVC.

Version 6 (2026-12-30): rebuilt in the question-first layout. The first page
states the goal, the state before and after, what is made and five questions.
Chapters 1 to 5 take one question each (preface, problem, the facts needed,
decision, missions in place, summary), 6 wraps up, 7 and 8 are check questions
and answers, 9 is reference, 10 the glossary, 11 and 12 the code. The seven
decisions of v5 became five: where Init and Shutdown are called, when to flush,
how the call site is found, where the level check lives, and which level each
old spot gets. Category as a string, the message type and keeping Trace/Debug in
release builds are fixed with reasons. Eight missions as before. The "lesson 1-4
may not be done yet" branches are gone: the start code is the final code of 1-4.
Other lessons are cited by lesson and topic, not by section number. Code
unchanged.

Run:  python -I src/lesson_1_5.py      (from Docs/Handouts, with the handout venv)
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

ME = lesson("1-5")
OUT_PDF = ROOT / handout_name(ME["id"])
OUT_HTML = ROOT / "_build" / "lesson_1_5.html"


# HTML collapses runs of ordinary spaces, so padding shown inside an inline code
# chip is written with no-break spaces.
SP = " "

COVER = goal_cover(
    f"CLAUDGL ENGINE · PART {ME['part']} · {ME['id']} · v{ME['ver']}",
    Raw('G<span class="ac">Logger</span>'),
    ME["title"],
    goal="엔진에서 일어난 일이 시각, 레벨, 카테고리, 호출한 자리가 붙은 한 줄로 콘솔과 파일에 남게 한다.",
    now="문제가 생겨도 엔진은 거의 말이 없다. 말하는 곳은 `std::cout`과 `std::cerr`를 제각각 쓰고, 그 줄에는 시각도 "
        "심각도도 없고 끌 방법도 없다.",
    after="어디서든 `LOG_WARN( \"Input\", \"Invalid key: {}\", key )` 같은 한 줄로 알린다. 콘솔에는 레벨마다 색이 다른 "
          "줄이, 파일에는 같은 줄이 색 코드 없이 남는다. `std::cout`은 로거 안에만 있다.",
    makes=[
        "`Engine/Enum/LogLevel.h`의 `ELogLevel`",
        "`Engine/Core/Logger.h`·`.cpp`의 `GLogger`와 호출 매크로",
        "로그 호출로 바뀐 `EngineCore.cpp`, `InputManager.cpp`, `main.cpp`의 자리들",
    ],
    questions=[
        ("로그 한 줄에는 무엇이 들어가고, 어떤 줄을 버리는가?", "1장 · 미션 1 〜 2"),
        ("값과 시각은 어떻게 문장에 끼워 넣는가?", "2장 · 미션 3"),
        ("로그는 어디에 내보내고, 프로그램이 죽어도 남으려면 무엇이 필요한가?", "3장 · 미션 4 〜 5"),
        ("함수는 자기를 부른 파일과 줄을 어떻게 아는가?", "4장 · 미션 6"),
        ("엔진의 어느 자리가, 어떤 레벨로 말해야 하는가?", "5장 · 미션 7"),
    ],
    note=("1 〜 5장은 질문 하나씩을 맡는다. 장마다 머리말에서 작은 목표를 보고, 문제와 필요한 지식을 거쳐 바로 미션을 "
          "한 뒤, 끝의 표로 정리한다. Logger는 이 강에서 처음부터 만든다. 1.5절의 선언이 뼈대이고 본체는 전부 직접 "
          "쓴다. 미션 하나가 끝날 때마다 빌드해서 눈으로 확인한다. 9장은 참고이고 읽지 않아도 미션을 끝낼 수 있다. "
          "11장의 시작 코드에서 출발하고, 12장의 완성 코드는 미션을 해 본 뒤에 본다."),
    foot=f"선수 지식: 1-1 〜 1-4강 · 예상 시간: {ME['hours']}시간",
)

# --------------------------------------------------------------------------

ch1 = chapter(1, "로그 한 줄에 무엇이 들어가는가", [
    chapter_head("로그 한 줄의 모양을 정하고, 레벨과 카테고리가 붙은 줄을 콘솔에 찍는 가장 작은 로거를 세운다.",
                 "지금 엔진이 말하는 방식, 로그 한 줄의 다섯 조각, 레벨, 카테고리, `GLogger`의 뼈대, 최소 레벨",
                 "파일 셋을 만들어 첫 줄을 찍는다(미션 1). 최소 레벨보다 낮은 로그를 버린다(미션 2)"),
    h3("1.1", "문제: 지금 엔진이 말하는 방식"),
    p("1-1 〜 1-4강에서 쓴 코드에는 “문제가 생긴 자리”가 적어도 세 곳 있다. 미션에 들어가기 전에 11장의 시작 코드에서 "
      "아래 표의 자리를 찾아, 지금 무슨 일이 일어나는지 적어 둔다."),
    table([28, 30, 42], ["확인할 것", "볼 자리", "왜 문제인가"], [
        ["Update 콜백 없이 `Run()`을 불렀을 때", "`GEngine::Run`",
         "말이 없으면 “창은 뜨는데 아무 일도 없다”의 이유를 알 수 없다. `std::cout`으로 한 줄 찍고 있다면 그 줄에는 "
         "시각도 심각도도 없고, 끌 방법도 없다"],
        ["GLAD가 함수 주소를 얻지 못했을 때", "`GEngine::Init`의 실패 분기",
         "실패 코드만 돌려주면 엔진 쪽에는 이유가 남지 않는다. 이유를 다른 곳에서 `std::cerr`로 찍고 있다면 그 줄도 여기서 바꾼다"],
        ["잘못된 키로 상태를 물었을 때", "`MInputManager`의 조회 함수 셋 (`IsKeyPressed` 등)",
         "값 하나만 돌려주고 지나가면 잘못 부른 쪽은 틀린 줄 모른다"],
        ["그 밖에 화면에 글자를 찍는 곳", "`Engine/`에서 `std::cout`, `std::cerr`, `printf` 검색",
         "찍는 방식이 자리마다 다르면 한꺼번에 끄거나 파일로 남길 수 없다"],
    ], cell_cls=["lab", "", ""]),
    p("엔진이 커질수록 “화면이 검은데 왜인지 모르겠다”는 상황이 늘어난다. 2-1강부터는 GL이 내는 오류와 경고를 받아 적을 "
      "곳이 필요하고, 셰이더 컴파일 오류(2-4강)도 같은 통로로 나온다. 그 통로를 여기서 만든다."),
    box("ex", "예시: 같은 일을 알리는 두 줄", [
        console(Raw(
            'Shader compile failed\n'
            '<span class="dim">[14:02:07.320]</span> <span class="err">[Error]</span> [Render] '
            'Shader compile failed: basic.frag <span class="dim">(Shader.cpp:57)</span>'
        ), title="위: std::cout으로 찍은 줄 · 아래: 로거를 거친 줄 (형식과 숫자는 예시)"),
        p("아래 줄은 같은 소식에 네 가지를 더 달고 있다. 언제 일어났는지, 얼마나 심각한지, 어느 시스템의 일인지, 코드의 "
          "어디에서 났는지다. 무엇이 실패했는지도 메시지에 값으로 들어 있다. 1장에서 조각마다 살펴본다."),
    ]),

    h3("1.2", "알아야 할 것: 로그 한 줄의 다섯 조각"),
    Fig(104)
    .box(14, 10, 120, 30, kind="soft", r=4)
    .text(74, 30, "[14:02:07.318]", kind="mono", size=10.5)
    .box(150, 10, 70, 30, kind="accent", r=4)
    .text(185, 30, "[Warn ]", kind="mono", size=10.5)
    .box(240, 10, 70, 30, kind="soft", r=4)
    .text(275, 30, "[Input]", kind="mono", size=10.5)
    .box(330, 10, 140, 30, kind="soft", r=4)
    .text(400, 30, "Invalid key: 512", kind="mono", size=10.5)
    .box(484, 10, 162, 30, kind="soft", r=4)
    .text(565, 30, "(InputManager.cpp:41)", kind="mono", size=10.5)
    .line((74, 40), (74, 58), kind="muted")
    .line((185, 40), (185, 58), kind="muted")
    .line((275, 40), (275, 58), kind="muted")
    .line((400, 40), (400, 58), kind="muted")
    .line((565, 40), (565, 58), kind="muted")
    .text(74, 76, "시각", kind="t").text(74, 93, "언제 일어났나", kind="s", size=9.5)
    .text(185, 76, "레벨", kind="t").text(185, 93, "얼마나 심각한가", kind="s", size=9.5)
    .text(275, 76, "카테고리", kind="t").text(275, 93, "어느 시스템인가", kind="s", size=9.5)
    .text(400, 76, "메시지", kind="t").text(400, 93, "무슨 일인가", kind="s", size=9.5)
    .text(565, 76, "위치", kind="t").text(565, 93, "코드의 어디인가", kind="s", size=9.5)
    .render("로그 한 줄의 다섯 조각 (형식은 예시). 조각마다 나중에 로그를 읽는 사람의 질문 하나에 답한다."),
    keep(table([18, 82], ["조각", "메모"], [
        ["시각", "두 줄 사이에 얼마나 걸렸는지도 여기서 읽는다"],
        ["레벨", "걸러 내는 기준이자 색을 정하는 기준"],
        ["카테고리", "`Core`, `Input`, `Render`. 검색할 때 쓰는 손잡이"],
        ["메시지", "값이 들어간 문장. “실패했다”보다 “무엇이 왜 실패했다”"],
        ["위치", "파일과 줄 번호. 메시지만으로 찾기 어려울 때 쓴다"],
    ], cell_cls=["lab", ""], compact=True)),

    h3("1.3", "알아야 할 것: 레벨"),
    code(r"""
#pragma once

enum class ELogLevel : int
{
    Trace,      // no values are written: which number does each name get?
    Debug,
    Info,
    Warning,
    Error,
    Fatal
};
""", title="Engine/Enum/LogLevel.h", tag="sketch"),
    table([14, 44, 42], ["레벨", "언제 쓰는가", "예"], [
        ["`Trace`", "흐름을 따라갈 때만 켜는 아주 잦은 기록", "프레임마다 찍는 값, 함수 진입"],
        ["`Debug`", "개발 중에만 궁금한 값", "창 크기, 읽어 들인 파일 수"],
        ["`Info`", "정상적으로 일어난 큰 일", "엔진 초기화 완료"],
        ["`Warning`", "이상하지만 계속 갈 수 있다", "잘못된 키 코드, 콜백이 비어 있음"],
        ["`Error`", "요청받은 일이 실패했다", "파일을 열지 못함"],
        ["`Fatal`", "더 진행할 수 없다", "GL 함수 로드 실패"],
    ], cell_cls=["lab", "", ""], compact=True),
    p("값을 적지 않았으므로 `Trace`가 0이고 아래로 갈수록 1씩 커진다. 심각할수록 큰 숫자다. 이 순서가 걸러 내기의 "
      "근거가 된다. `enum class`는 정수로 저절로 바뀌지 않지만, 같은 타입끼리는 `<`와 `>=`로 바로 비교된다."),

    h3("1.4", "알아야 할 것: 카테고리"),
    p("레벨이 세로축이라면 카테고리는 가로축이다. 로그가 수천 줄이 되면 “입력 쪽 경고만” 보고 싶어진다. 1.5절의 선언은 "
      "카테고리를 `std::string_view`로 받는다. 문자열이면 새 카테고리를 만드는 데 아무 준비가 필요 없고, 대신 "
      "오타(`\"Inptu\"`)를 컴파일러가 잡아 주지 못한다."),

    h3("1.5", "알아야 할 것: 만들 뼈대"),
    p("Logger는 엔진처럼 프로그램에 하나만 있는 객체로 만든다. 클래스의 모양은 아래와 같이 정해 두고 시작한다. "
      "본체는 한 줄도 없다."),
    code(r"""
#pragma once
// Which standard headers does this file use directly? (std::ofstream, std::string, std::string_view)

#include "Enum/LogLevel.h"

class GLogger
{
public:
    static GLogger& Get();                    // same idea as GEngine::Get() (lesson 1-1)

    void Init( const char* file_name );       // what must be ready when this returns?
    void Shutdown();                          // what is lost if nobody calls this?

    void Log( ELogLevel log_level, std::string_view category, const char* file, int line,
              const std::string& message );

private:
    // Which special member functions keep this a singleton?

    std::ofstream _log_file{};
    ELogLevel     _min_level{ ELogLevel::Trace };
};
""", title="Engine/Core/Logger.h", tag="sketch"),
    keep(table([32, 68], ["`Log()`의 매개변수", "뜻"], [
        ["`ELogLevel log_level`", "얼마나 심각한가 (1.3절)"],
        ["`std::string_view category`", "어느 시스템의 로그인가 (1.4절)"],
        ["`const char* file`, `int line`", "로그를 부른 자리. 누가 채워 넣는지가 4장의 주제다"],
        ["`const std::string& message`", "이미 완성된 문자열. 값을 끼워 넣는 조립은 `Log()` 밖에서 끝난다는 뜻이다 (2장)"],
    ], cell_cls=["lab", ""])),
    table([30, 44, 26], ["부품", "해야 하는 일", "다루는 곳"], [
        ["싱글턴 접근 `Get()`", "어디서 불러도 같은 객체를 돌려준다", "1-1강"],
        ["`Init`", "로그 파일을 열고, 콘솔이 색 코드를 알아듣게 준비한다", "3.2절, 3.5절"],
        ["`Shutdown`", "남은 글자를 내보내고 파일을 닫는다", "3.4절"],
        ["`Log()` 본문", "거르고, 한 줄로 조립하고, 콘솔과 파일에 내보낸다", "1장, 2장, 3장"],
        ["최소 레벨 `_min_level`", "바꾸는 함수와 읽는 곳이 있어야 한다", "1.6절"],
        ["호출 매크로", "호출부가 파일과 줄을 손으로 적지 않게 한다", "4장"],
        ["`Init`·`Shutdown`을 부르는 곳", "엔진보다 먼저 켜지고 나중에 꺼져야 한다", "3.3절"],
    ], cell_cls=["lab", "", ""], compact=True),
    tree("""
Engine/
├── Enum/
│   └── LogLevel.h +  #enum class ELogLevel (2.1)
├── Core/
│   ├── EngineCore.cpp  #silent failures and std::cout -> log calls
│   ├── Logger.h +  #class GLogger (1.2); do the macros live here too?
│   └── Logger.cpp +  #Get, Init, Shutdown, Log and its helpers
└── Manager/
    └── InputManager.cpp  #invalid key -> log call
Client/
└── main.cpp  #temporary test calls, then removed
"""),
    fixed(ul([
        "**카테고리는 문자열로 받는다.** 새 카테고리를 만드는 데 준비가 필요 없다. 오타를 컴파일러가 잡지 못하는 것은 "
        "받아들인다. 카테고리마다 레벨을 따로 두고 싶어지면 그때 열거형이나 객체로 바꾼다.",
        "**`message`는 `const std::string&`으로 받는다.** 메시지는 `std::format`이 만든 `std::string`으로 넘어온다 "
        "(4.4절). 문자열 리터럴만 넘기면 임시 `std::string`이 하나 생기지만, 지금은 재 볼 만한 비용이 아니다.",
    ])),
    mission(1, "파일을 만들고 Log()가 콘솔에 한 줄을 찍는다",
            "먼저 지금 상태를 적어 두고, 가장 작은 로거를 세운다. 시각, 색, 파일, 매크로는 뒤의 미션에서 하나씩 붙인다.", [
        ("1.1절 표의 네 줄마다 시작 코드(11장)에서 그 자리를 찾아 지금 일어나는 일을 적는다", "11장 끝의 표와 견주어 맞다"),
        ("`Engine/Enum/LogLevel.h`, `Engine/Core/Logger.h`, `Engine/Core/Logger.cpp`를 만들어 Engine 프로젝트에 더한다",
         "`Engine/Engine.vcxproj`에 세 파일의 항목이 생겼다"),
        ("1.3절과 1.5절의 선언을 옮긴다. 1.5절 주석의 질문 둘(직접 쓰는 표준 헤더, 싱글턴을 지키는 특수 멤버 함수)에 "
         "답해 채운다", "`Logger.cpp`가 `Logger.h`를 포함한 채로 컴파일된다"),
        ("`GLogger::Get()`이 늘 같은 객체를 돌려준다", "두 곳에서 본 `&GLogger::Get()`의 주소가 같다"),
        ("`Log()`가 받은 레벨의 이름, 카테고리, 메시지를 한 줄로 콘솔에 찍는다. 시각과 색은 아직 넣지 않는다",
         "레벨 자리에 숫자가 아니라 이름이 찍힌다"),
        ("`main`에서 `Log()`를 직접 한 번 부른다. 파일과 줄 자리는 손으로 채운다. 미션 6에서 없앨 임시 호출이다",
         "콘솔에 그 한 줄이 찍힌다"),
    ], ["`Get()`은 1-1강에서 `GEngine::Get()`을 만든 것과 같은 방식이다. 새 `.cpp`의 첫 줄은 pch 헤더의 포함이다.",
        "`enum class`는 저절로 글자가 되지 않는다. `switch`로 레벨마다 문자열을 돌려주는 작은 함수가 먼저 필요하다."]),

    h3("1.6", "알아야 할 것: 최소 레벨로 걸러 낸다"),
    flow([
        ("호출", "레벨 + 메시지"),
        ("비교", "최소 레벨 이상인가", "accent"),
        ("조립", "시각·레벨·위치"),
        ("출력", "콘솔 · 파일", "dark"),
    ], "최소 레벨보다 낮으면 비교에서 끝난다. 비교가 조립보다 앞에 있어야 버려질 로그에 비용을 쓰지 않는다 (4.4절)."),
    p("최소 레벨이 `Warning`이면 `Trace`·`Debug`·`Info`는 찍히지 않는다. 평소에는 `Info`로 두고, 문제를 쫓을 때만 "
      "`Trace`까지 여는 식으로 쓴다. 그래서 레벨을 고를 때의 기준은 “이 줄을 평소에도 보고 싶은가”다."),
    box("ex", "예시: 같은 세 줄, 다른 최소 레벨", [
        code(r"""
LOG_DEBUG( "Core", "frame {}", frame );
LOG_INFO( "Core", "window resized to {}x{}", w, h );
LOG_WARN( "Audio", "device {} is missing", id );
""", title="three calls (the macro names are the examples of 4.5)", tag="usage"),
        Fig(104)
        .text(14, 33, "최소 레벨 Info", kind="t", anchor="start", size=10.5)
        .box(132, 14, 80, 30, "Trace", kind="ghost", r=4)
        .box(218, 14, 80, 30, "Debug", kind="ghost", r=4)
        .box(304, 14, 80, 30, "Info", kind="accent", r=4)
        .box(390, 14, 80, 30, "Warning", kind="accent", r=4)
        .box(476, 14, 80, 30, "Error", kind="accent", r=4)
        .box(562, 14, 80, 30, "Fatal", kind="accent", r=4)
        .text(14, 81, "최소 레벨 Warning", kind="t", anchor="start", size=10.5)
        .box(132, 62, 80, 30, "Trace", kind="ghost", r=4)
        .box(218, 62, 80, 30, "Debug", kind="ghost", r=4)
        .box(304, 62, 80, 30, "Info", kind="ghost", r=4)
        .box(390, 62, 80, 30, "Warning", kind="accent", r=4)
        .box(476, 62, 80, 30, "Error", kind="accent", r=4)
        .box(562, 62, 80, 30, "Fatal", kind="accent", r=4)
        .render("색이 든 칸은 찍히고 점선 칸은 버려진다. 위에서는 둘째와 셋째 호출이, 아래에서는 셋째 호출만 찍힌다."),
    ]),
    keep(p("1.5절의 선언에 더할 것의 모양이다. 주석은 답이 아니라 스스로에게 던질 질문이다. 검사를 어디에 둘지는 4.5절에서 "
           "다시 정한다."),
    code(r"""
class GLogger
{
public:
    void      SetMinLevel( ELogLevel level );
    ELogLevel GetMinLevel() const;      // who reads this: Log() only, or the macro too?

    // Log( level, category, file, line, message ) is declared in 1.5.
    // Where does the level check live: here, in the macro, or both?

private:
    // Which helpers does Log() need?
    //   - level -> text  ("Info ", "Warn ", ...)
    //   - level -> console color
    //   - text for "now"
    // Free functions inside Logger.cpp, or private members here?
    // Which choice keeps Logger.h small for everyone who includes it?
};
""", title="Engine/Core/Logger.h", tag="sketch")),
    mission(2, "최소 레벨보다 낮은 로그를 버린다",
            "로그를 끄고 켜는 손잡이를 만든다. 매크로는 미션 6에서 생기므로 검사는 지금 `Log()` 안에 둔다.", [
        ("`_min_level`을 바꾸는 함수를 만든다 (위 스케치의 `SetMinLevel`)", "선언과 본체가 있고 빌드된다"),
        ("호출의 레벨이 최소 레벨보다 낮으면 그 로그는 찍히지 않는다. 같거나 높으면 찍힌다",
         "최소 레벨을 `Error`로 올리면 `Warning` 호출은 안 찍히고 `Error` 호출은 찍힌다"),
        ("최소 레벨을 읽는 함수(`GetMinLevel`)를 둘지 정한다. 누가 읽는가는 위 스케치의 질문이다",
         "두기로 했다면 선언과 본체가 있다"),
    ], ["비교는 한 줄이다. `LogLevel.h`의 값 순서가 이미 맞춰져 있다 (1.3절)."]),

    chapter_summary("1.7", [
        ("다섯 조각", "시각, 레벨, 카테고리, 메시지, 위치다. 조각마다 로그를 읽는 사람의 질문 하나에 답한다"),
        ("레벨", "심각할수록 큰 숫자다. 이 순서가 걸러 내는 근거이고 색을 정하는 기준이다"),
        ("카테고리", "어느 시스템의 로그인지를 나타내는 문자열이다. 검색할 때 쓰는 손잡이다"),
        ("`GLogger`", "프로그램에 하나만 있는 객체다. `Log()`는 완성된 문자열을 받아 거르고, 조립하고, 내보낸다"),
        ("최소 레벨", "그보다 낮은 로그는 버린다. 레벨을 고르는 기준은 “이 줄을 평소에도 보고 싶은가”다"),
    ], answer="시각, 레벨, 카테고리, 메시지, 위치가 들어간다. 최소 레벨보다 낮은 줄을 버린다.", question=1),
], lead="질문 1. 로그 한 줄에는 무엇이 들어가고, 어떤 줄을 버리는가?")

ch2 = chapter(2, "값과 시각을 문장에 넣는다", [
    chapter_head("로그 줄 맨 앞에 지역 시각을 밀리초까지 붙인다.",
                 "`std::format`의 형식 문자열, 형식이 변수일 때의 `std::vformat`, 벽시계 시각을 얻고 글자로 만드는 법",
                 "시각을 붙인다(미션 3)"),
    h3("2.1", "문제: 문장에 끼워 넣을 것이 둘이다"),
    p("미션 2까지의 줄에는 “언제”가 없다. 두 줄 사이에 얼마나 걸렸는지, 어느 줄이 먼저였는지를 로그에서 읽을 수 없다. "
      "그리고 “실패했다”가 아니라 “무엇이 왜 실패했다”를 적으려면 메시지에 값이 들어가야 한다. 시각을 글자로 만드는 "
      "일과 값을 문장에 넣는 일은 같은 도구로 한다. C++20의 `<format>`이다."),

    h3("2.2", "알아야 할 것: 형식 문자열"),
    fn("std::format",
       "template<class... Args>\n"
       "std::string format(std::format_string<Args...> fmt, Args&&... args);",
       "형식 문자열의 `{}` 자리에 인자를 차례로 끼워 넣은 새 문자열을 만든다.",
       params=[("`fmt`", "형식 문자열. 컴파일할 때 내용이 정해진 상수여야 한다. 문자열 리터럴이면 된다"),
               ("`args`", "끼워 넣을 값들. 개수와 타입이 `fmt`와 맞는지 컴파일러가 검사한다")],
       returns="완성된 `std::string`. 호출할 때마다 새로 만들어진다",
       fails="`{}`의 개수나 형식 지정이 인자와 맞지 않으면 컴파일 오류가 난다",
       notes=[("헤더", "`<format>`. C++20이 필요하다 (프로젝트의 ‘C++ 언어 표준’ 설정. 1-1강)")],
       lib="C++20"),
    keep(table([20, 42, 38], ["표기", "뜻", "예 → 결과"], [
        ["`{}`", "다음 인자를 기본 모양으로", "`{}` , 42 → `42`"],
        ["`{:6}`", "폭 6. 숫자는 오른쪽, 문자열은 왼쪽 정렬", f"`{{:6}}` , \"ab\" → `ab{SP * 4}`"],
        ["`{:<6}` `{:>6}` `{:^6}`", "왼쪽, 오른쪽, 가운데 정렬", f"`{{:>6}}` , \"ab\" → `{SP * 4}ab`"],
        ["`{:05}`", "빈자리를 0으로 채운다", "`{:05}` , 42 → `00042`"],
        ["`{:.2f}`", "소수점 아래 2자리", "`{:.2f}` , 3.14159 → `3.14`"],
        ["`{:x}`", "16진수", "`{:x}` , 255 → `ff`"],
        ["`{0}` `{1}`", "인자를 번호로 가리킨다", "`{1}-{0}` , 1, 2 → `2-1`"],
    ], cell_cls=["lab", "", ""], compact=True)),
    box("ex", "예시: 호출 한 줄과 그 결과", [
        table([58, 42], ["호출", "돌려주는 문자열"], [
            ["`std::format( \"{} / {}\", 3, 4.5 )`", "`3 / 4.5`"],
            ["`std::format( \"[{:>6}]\", 42 )`", f"`[{SP * 4}42]`"],
            ["`std::format( \"[{:<8}]\", \"ab\" )`", f"`[ab{SP * 6}]`"],
            ["`std::format( \"{:06.2f}\", 3.14159 )`", "`003.14`"],
            ["`std::format( \"{:#x}\", 255 )`", "`0xff`"],
            ["`std::format( \"{0}{0}{1}\", \"na\", \"!\" )`", "`nana!`"],
        ], cell_cls=["lab", ""], compact=True),
        p("폭은 “적어도 이만큼”이다. 넷째 줄은 폭 6을 0으로 채우고 소수점 아래를 2자리로 자른 것이다. 로그의 레벨 이름을 "
          "같은 폭으로 맞출 때 둘째, 셋째 줄의 방법을 쓴다."),
    ]),
    table([22, 26, 26, 26], ["", "`printf`", "`<<`", "`std::format`"], [
        ["형식과 값이 한눈에", "보인다", "값 사이에 흩어진다", "보인다"],
        ["형식과 인자가 어긋나면", "실행 중에 깨진다", "어긋날 일이 없다", "컴파일 오류"],
        ["내가 만든 타입", "넣을 수 없다", "`operator<<`", "`std::formatter` 특수화"],
        ["결과", "화면이나 `char` 버퍼", "스트림", "`std::string`"],
    ], cell_cls=["lab", "", "", ""], compact=True),
    fn("std::vformat", "std::string vformat(std::string_view fmt, std::format_args args);",
       "`std::format`과 같은 일을 하되, 형식 문자열을 실행 중에 해석한다. 컴파일할 때의 검사가 없다.",
       params=[("`fmt`", "형식 문자열. 변수에 담긴 것이어도 된다"),
               ("`args`", "`std::make_format_args( a, b )`로 묶은 인자들. 최근 컴파일러에서는 변수만 받고 임시 값은 받지 않는다")],
       returns="완성된 `std::string`",
       fails="형식이 틀렸거나 인자와 맞지 않으면 `std::format_error` 예외를 던진다",
       notes=[("헤더", "`<format>` (C++20)")],
       lib="C++20"),
    p("결과는 `std::string`이다. 로그 한 줄마다 문자열 하나가 만들어지고 버려진다. 지금 규모에서는 문제가 되지 않는다. "
      "나중에 측정해서 문제가 되면 `std::format_to`로 미리 잡아 둔 버퍼에 쓰는 길이 있다."),

    h3("2.3", "알아야 할 것: 시각"),
    fn("std::chrono::system_clock::now",
       "static std::chrono::time_point<std::chrono::system_clock> now() noexcept;",
       "지금의 벽시계 시각을 돌려준다. 기준은 UTC다.",
       returns="시각을 나타내는 `time_point`. `std::format`의 `{:%H:%M:%S}` 같은 표기로 글자가 된다",
       notes=[("자릿수", "MSVC의 `system_clock`은 100나노초 단위로 센다. 그대로 찍으면 초 아래가 7자리까지 나온다"),
              ("자르기", "`std::chrono::floor<단위>( 시각 )`이 그 단위 아래를 버린 시각을 돌려준다"),
              ("헤더", "`<chrono>`")],
       lib="C++20"),
    box("ex", "예시: 날짜와 시각을 초 단위까지", [
        code(r"""
auto now = std::chrono::system_clock::now();
auto sec = std::chrono::floor<std::chrono::seconds>( now );   // drop everything below one second
std::string text = std::format( "{:%F %T}", sec );           // "2026-11-16 05:02:07" (UTC)
""", tag="usage"),
        p("`%F`는 `연-월-일`, `%T`는 `시:분:초`다. 한국의 오후 2시 2분에 실행하면 `05:02`가 찍힌다. 한국 시각이 UTC보다 "
          "9시간 앞서기 때문이다. 로그에 쓸 것은 날짜 없이 밀리초까지이므로 단위와 형식이 이 예와 다르다."),
    ]),
    table([30, 35, 35], ["", "`std::chrono` + `std::format`", "`localtime_s` + `std::strftime`"], [
        ["지금 시각을 얻는 곳", "`std::chrono::system_clock::now()`", "`std::time( nullptr )`"],
        ["형식", "`{:%H:%M:%S}`", "`\"%H:%M:%S\"`"],
        ["그대로 쓰면", "UTC로 나오고, MSVC에서는 초 아래 7자리까지 나온다", "지역 시각, 초 단위까지"],
        ["손볼 것", "지역 시각으로 바꾸기, 밀리초로 자르기", "밀리초를 따로 구해 붙이기"],
    ], cell_cls=["lab", "", ""]),
    p("지역 시각으로 바꾸는 도구는 `std::chrono::current_zone()`과 `zoned_time`이다 (MSVC에서는 Windows 10 1903 이상이 "
      "필요하다). 프레임 시간을 재는 `glfwGetTime()`(1-2강)은 프로그램이 시작한 뒤 흐른 초라서 벽시계 시각이 아니다. "
      "로그에는 벽시계 시각이 맞다."),
    mission(3, "시각을 붙인다",
            "로그 줄에 “언제”를 붙인다. `std::format`을 처음 쓰는 자리다.", [
        ("줄 맨 앞에 그 로그를 찍는 순간의 시각을 `시:분:초.밀리초`로 붙인다. 날짜는 넣지 않는다. 시각을 얻는 방법은 "
         "2.3절 표의 두 가지 가운데 고른다", "모든 줄이 시각으로 시작한다"),
        ("지역 시각으로 찍는다", "찍힌 시와 분이 컴퓨터의 시계와 같다. 9시간 차이가 나면 UTC다"),
        ("초 아래는 세 자리로 찍는다", "초 아래 숫자가 셋이다. 일곱이면 자르지 않은 것이다"),
    ], ["고칠 것 두 가지는 2.3절 표의 마지막 줄에 있다."]),

    chapter_summary("2.4", [
        ("`std::format`", "`{}` 자리에 값을 끼워 넣은 새 `std::string`을 만든다. 형식과 인자가 어긋나면 컴파일 오류다"),
        ("폭과 정렬", "`{:>6}`처럼 적는다. 로그의 레벨과 카테고리를 같은 폭으로 맞출 때 쓴다"),
        ("형식이 변수일 때", "`std::format`은 받지 않는다. `std::vformat`을 쓰고, 검사는 실행 중으로 밀린다"),
        ("벽시계 시각", "`system_clock::now()`로 얻는다. 그대로 쓰면 UTC이고 MSVC에서는 초 아래가 일곱 자리다"),
        ("손볼 것", "지역 시각으로 바꾸고 밀리초에서 자른다. `glfwGetTime()`은 벽시계 시각이 아니다"),
    ], answer="`std::format`의 `{}` 자리에 끼워 넣는다. 시각은 `system_clock`에서 얻어 지역 시각과 밀리초로 손본 뒤 "
              "같은 방법으로 글자로 만든다.", question=2),
], lead="질문 2. 값과 시각은 어떻게 문장에 끼워 넣는가?")

ch3 = chapter(3, "어디에 내보내는가: 콘솔과 파일", [
    chapter_head("같은 줄을 콘솔에는 레벨마다 다른 색으로, 파일에는 색 없이 남긴다.",
                 "색 코드와 가상 터미널 처리, `Init`과 `Shutdown`을 부르는 자리, 스트림 버퍼와 flush, 로그 파일",
                 "레벨마다 색을 입힌다(미션 4). 파일에도 쓴다(미션 5)"),
    h3("3.1", "문제: 지금 볼 것과 나중에 볼 것"),
    p("조립한 한 줄을 두 곳에 내보낸다. 콘솔은 지금 보려고, 파일은 나중에 보려고 쓴다. 콘솔에서는 수백 줄 가운데 "
      "경고와 오류가 눈에 띄어야 한다. 파일에서는 프로그램이 죽기 직전의 줄이 남아 있어야 한다. 로그가 가장 필요한 "
      "때가 그때이기 때문이다."),
    layers([
        ("CALL SITE", [("Engine 코드", "`EngineCore.cpp`, `InputManager.cpp`"), ("Client 코드", "`main.cpp`")]),
        ("LOGGER", [("GLogger::Log", "거르고, 조립하고, 내보낸다", "accent")]),
        ("SINK", [("콘솔", "색 있음", "dark"), ("파일", "색 없음", "dark"), ("VS 출력 창", "나중에", "ghost")]),
    ], "로그가 나가는 곳을 싱크(sink)라고 부른다. 지금은 둘이고, `Log()` 안에서 직접 쓴다."),

    h3("3.2", "알아야 할 것: 콘솔에 색 입히기"),
    code(r"""
std::cout << "\x1b[31m" << "red" << "\x1b[0m" << " normal\n";   // 31 = red, 0 = reset
""", tag="syntax"),
    p(r"`\x1b`는 ESC 문자(27)다. ESC, `[`, 숫자, `m`으로 이어지는 글자열을 콘솔은 화면에 찍지 않고 명령으로 "
      "받아들인다. ANSI 이스케이프 시퀀스라고 부른다. 한 번 바꾼 색은 되돌릴 때까지 이어지므로 끝에 0번(reset)을 "
      "보내야 한다."),
    box("ex", r"예시: \x1b[33m을 한 바이트씩", [
        table([18, 16, 66], ["바이트", "글자", "콘솔이 읽는 뜻"], [
            ["`0x1B`", "ESC", "여기서부터는 찍을 글자가 아니라 명령이다"],
            ["`0x5B`", "`[`", "인자가 붙는 명령이 이어진다"],
            ["`0x33` `0x33`", "`33`", "인자. 33번은 글자색 노랑이다"],
            ["`0x6D`", "`m`", "명령의 끝. `m`은 색과 글자 모양을 바꾸는 명령이다"],
        ], cell_cls=["lab", "c", ""], compact=True),
        p("다섯 바이트가 한 묶음이고 화면에는 아무것도 찍히지 않는다. 이 뒤에 오는 글자가 노랑으로 나온다."),
    ]),
    table([16, 20, 16, 20, 28], ["코드", "색", "코드", "색", "비고"], [
        ["`30` 〜 `37`", "기본 8색", "`90` 〜 `97`", "밝은 8색", "글자색"],
        ["`31`", "빨강", "`33`", "노랑", "오류, 경고에 흔히 쓴다"],
        ["`32`", "초록", "`36`", "청록", "정보, 디버그에 흔히 쓴다"],
        ["`90`", "회색", "`41`", "빨강 배경", "`40` 〜 `47`이 배경색"],
        ["`0`", "전부 되돌림", "`1`", "굵게", "`;`로 이어 쓴다: `1;31`"],
    ], cell_cls=["lab", "", "lab", "", ""], compact=True),
    p("Windows의 예전 콘솔 창은 이 글자열을 해석하는 기능(가상 터미널 처리)을 꺼 둔 채로 시작하고, Windows Terminal은 "
      "켜 둔 채로 시작한다. 어느 쪽에서 실행될지 모르므로 프로그램이 직접 켜 달라고 요청한다. 켜지 않은 채로 색 코드를 "
      "보내면 `←[31m` 같은 글자가 그대로 보인다. 요청에는 아래 세 함수를 쓴다."),
    fn("GetStdHandle", "HANDLE GetStdHandle(DWORD nStdHandle);",
       "이 프로세스의 표준 입력·출력·오류 가운데 하나를 가리키는 핸들을 돌려준다.",
       params=[("`nStdHandle`", "`STD_OUTPUT_HANDLE`, `STD_ERROR_HANDLE`, `STD_INPUT_HANDLE` 중 하나")],
       returns="핸들. `std::cout`이 쓰는 곳은 `STD_OUTPUT_HANDLE`이다",
       fails="`INVALID_HANDLE_VALUE`. 콘솔이 아예 없는 프로그램에서는 `NULL`이 올 수 있다. Client는 콘솔 프로그램이다",
       notes=[("헤더", "`<Windows.h>`")],
       lib="Win32"),
    fn("GetConsoleMode", "BOOL GetConsoleMode(HANDLE hConsoleHandle, LPDWORD lpMode);",
       "그 콘솔의 현재 모드(켜져 있는 기능들의 비트 묶음)를 읽는다.",
       params=[("`hConsoleHandle`", "콘솔의 입력 또는 출력 핸들"),
               ("`lpMode`", "읽은 값을 받을 `DWORD` 변수의 주소")],
       returns="성공하면 0이 아닌 값",
       fails="0. 핸들이 콘솔이 아닐 때 실패한다. `Client.exe > out.txt`처럼 출력을 파일로 돌리면 그렇게 된다",
       notes=[("헤더", "`<Windows.h>`")],
       lib="Win32"),
    fn("SetConsoleMode", "BOOL SetConsoleMode(HANDLE hConsoleHandle, DWORD dwMode);",
       "그 콘솔의 모드를 통째로 `dwMode`로 바꾼다.",
       params=[("`hConsoleHandle`", "콘솔의 입력 또는 출력 핸들"),
               ("`dwMode`", "새 모드. 출력 핸들에 `ENABLE_VIRTUAL_TERMINAL_PROCESSING` 비트가 들어 있으면 색 코드를 해석한다")],
       returns="성공하면 0이 아닌 값",
       fails="0. 콘솔이 아닌 핸들이거나, 그 기능을 모르는 오래된 Windows일 때",
       notes=[("부르는 순서", "모드는 통째로 바뀐다. 이미 켜져 있던 기능을 잃지 않으려면 먼저 읽은 값에 비트를 더해서 넘긴다"),
              ("헤더", "`<Windows.h>`")],
       lib="Win32"),
    p("세 함수 모두 실패할 수 있고, 실패는 반환값으로만 알려 준다. 출력이 콘솔이 아닐 때가 그렇다. 그때 색 코드를 "
      "그대로 보내면 그 글자들이 파일에 남는다. 반환값을 보고 무엇을 할지는 직접 정한다."),

    h3("3.3", "결정: Init과 Shutdown을 부르는 곳"),
    p("색을 켜 달라는 요청은 `GLogger::Init`이 한다. 그러면 `Init`은 엔진이 첫 로그를 찍기 전에 불려야 한다. 뒤에서 만들 "
      "`Shutdown`은 파일을 닫으므로 엔진의 마지막 로그보다 나중에 불려야 한다. 누가 부르는가?"),
    box("decide", None, [
        table([30, 70], ["부르는 곳", "얻는 것과 내주는 것"], [
            ["`Client/main.cpp`", "엔진보다 먼저 켜고 나중에 끄는 순서가 `main`에 그대로 보인다. 엔진의 `Init`이 실패한 "
                                "이유도 적힌다. 로그 파일 이름을 Client가 정한다. 엔진을 쓰는 프로그램마다 두 줄을 써야 한다"],
            ["`GEngine`의 `Init`과 `Shutdown` 안", "Client는 로거를 몰라도 된다. 엔진의 `Init` 앞과 `Shutdown` 뒤의 일은 "
                                                "적을 수 없고, 로그 파일 이름을 엔진이 정하거나 인자로 받아야 한다"],
        ], cell_cls=["lab", ""], compact=True),
        p("따져 볼 것은 둘이다. 엔진의 초기화가 실패했을 때 그 이유는 어디에 적히는가? 1-4강에서 정한 종료 순서의 어디에 "
          "`Shutdown`이 들어가는가? **막히면 `Client/main.cpp`에서 부른다.** 엔진의 `Init`보다 먼저 켜고, 엔진의 일이 "
          "끝난 뒤에 끈다. 완성 코드도 그렇다."),
    ]),
    mission(4, "레벨마다 색을 입힌다",
            "콘솔에서 경고와 오류가 눈에 띄게 한다. 색을 켜 달라는 요청이 실패하는 경우까지 다룬다.", [
        ("`GLogger::Init`이 콘솔에 색 코드를 해석해 달라고 요청한다. 쓸 함수는 3.2절의 셋이고, 부르는 순서는 카드의 "
         "“부르는 순서” 칸에서 찾는다", "색 코드를 보내도 `←[32m` 같은 글자가 화면에 보이지 않는다"),
        ("요청이 실패했을 때 무엇을 할지 정한다. 출력이 콘솔이 아니면 실패한다 (3.2절 끝)",
         "세 함수의 반환값을 받아 보는 줄이 있다"),
        ("레벨마다 다른 색을 정하고 (3.2절의 색 표), `Log()`가 콘솔로 가는 글자에만 그 색 코드를 넣는다",
         "레벨이 다른 두 줄의 색이 다르다"),
        ("엔진이 첫 로그를 찍기 전에 `GLogger::Init`을 부른다. 부르는 곳은 3.3절에서 고른 자리다",
         "첫 줄부터 색이 입혀져 나온다"),
    ], ["3.2절 함수 설명의 인자와 “부르는 순서” 칸을 이으면 `Init`에 쓸 순서가 나온다. 반환값을 본다."]),

    h3("3.4", "알아야 할 것과 결정: 버퍼와 flush"),
    Fig(138)
    .box(14, 24, 128, 50, "쓰기", "stream << text")
    .arrow((142, 49), (186, 49))
    .box(186, 24, 150, 50, "스트림 버퍼", "프로세스 안의 메모리", kind="accent")
    .arrow((336, 49), (398, 49), kind="accent")
    .text(367, 41, "flush", kind="accent", size=10)
    .box(398, 24, 132, 50, "운영체제", "파일 캐시")
    .arrow((530, 49), (566, 49))
    .box(566, 24, 80, 50, "디스크", "파일", kind="dark")
    .line((261, 74), (261, 90), kind="muted")
    .text(261, 106, "프로세스가 죽으면", kind="s", size=9.5)
    .text(261, 122, "여기 남은 글자는 사라진다", kind="s", size=9.5)
    .line((464, 74), (464, 90), kind="muted")
    .text(464, 106, "여기까지 오면", kind="s", size=9.5)
    .text(464, 122, "프로세스가 죽어도 남는다", kind="s", size=9.5)
    .render("`<<`로 쓴 글자는 먼저 프로세스 안의 버퍼에 모인다. 버퍼가 가득 차거나 flush할 때 운영체제로 넘어간다."),
    p(r"파일에 쓸 때마다 운영체제를 부르면 느리므로 스트림은 모았다가 한꺼번에 넘긴다. 문제는 프로그램이 "
      "비정상으로 죽을 때다. 버퍼에 남아 있던 글자는 프로세스와 함께 사라진다. 로그가 가장 필요한 순간이 바로 그때다."),
    fn("std::ofstream::flush", "std::ostream& flush();",
       "스트림 버퍼에 모여 있는 글자를 지금 운영체제로 내보낸다.",
       returns="스트림 자신. `file << text << std::flush;`처럼 이어 쓸 수도 있다",
       notes=[("flush가 일어나는 다른 때", r"`std::endl`은 `'\n'`을 쓰고 flush까지 한다. `'\n'`만 쓰면 flush하지 않는다. "
                                   "`close()`와 스트림의 소멸자도 flush한다"),
              ("비용", "부를 때마다 운영체제를 한 번 부른다. 줄마다 하면 로그가 많을 때 느려진다"),
              ("헤더", "`<ostream>`. `<fstream>`을 포함하면 따라온다")],
       lib="C++"),
    table([24, 38, 38], ["flush 시점", "얻는 것", "내주는 것"], [
        ["줄마다", "죽기 직전 줄까지 파일에 남는다", "로그가 많을 때 느려진다"],
        ["`Warning` 이상일 때만", "중요한 줄은 남고 평소에는 빠르다", "죽기 직전의 `Info`·`Debug`는 잃을 수 있다"],
        ["`Shutdown()`에서만", "가장 빠르다", "비정상 종료 때 마지막 부분이 통째로 없다"],
    ], cell_cls=["lab", "", ""]),
    box("decide", None,
        "위 표의 셋 가운데 하나를 고른다. 콘솔과 파일을 다르게 둘 수도 있다. 따져 볼 것은 둘이다. 프로그램이 죽었을 때 "
        "마지막 몇 줄이 없으면 얼마나 곤란한가? 지금 로그의 양은 flush 비용이 문제될 만큼인가? **막히면 줄마다 "
        "flush한다.** 완성 코드도 그렇다. 느려진 것을 재서 확인한 뒤에 바꿔도 늦지 않다."),

    h3("3.5", "알아야 할 것: 로그 파일"),
    fn("std::ofstream::open",
       "void open(const char* filename, std::ios_base::openmode mode = std::ios_base::out);",
       "파일을 열어 이 스트림에 연결한다.",
       params=[("`filename`", "파일 경로. 상대 경로는 작업 디렉터리 기준이다"),
               ("`mode`", "여는 방식. 기본값 `out`은 파일이 있으면 내용을 비우고 새로 쓴다. `std::ios::app`을 주면 끝에 이어 붙인다")],
       returns="없다",
       fails="예외를 던지지 않는다. 스트림이 실패 상태가 되고, 그 뒤의 쓰기는 조용히 무시된다",
       notes=[("헤더", "`<fstream>`"),
              ("짝이 되는 함수", "`close()`. 남은 글자를 flush하고 파일을 닫는다")],
       lib="C++"),
    fn("std::ofstream::is_open", "bool is_open() const;",
       "이 스트림에 지금 열린 파일이 연결되어 있는지 알려 준다.",
       returns="열려 있으면 `true`",
       notes=[("쓰는 때", "`open()` 바로 뒤. 열기에 실패했는지 알 수 있는 가장 간단한 방법이다"),
              ("헤더", "`<fstream>`")],
       lib="C++"),
    ul([
        "**실행할 때마다 지난 로그가 사라진다.** `open()`에 모드를 주지 않으면 파일을 비우고 새로 쓴다. 이어 붙일지는 "
        "직접 정한다.",
        "**파일이 생기는 곳은 실행하는 방법에 달렸다.** 상대 경로는 작업 디렉터리 기준이다. Visual Studio에서 실행하면 "
        "기본 작업 디렉터리는 프로젝트 폴더라서 `Client/` 아래에 생긴다. 경로를 제대로 다루는 일은 1-7강이다.",
        "**파일에는 색 코드를 넣지 않는다.** 메모장으로 열었을 때 `[31m`이 섞여 보인다.",
        "**로그 파일은 저장소에 올리지 않는다.** 실행할 때마다 바뀌는 결과물이다. Visual Studio용 `.gitignore`에는 보통 "
        "`*.log`가 들어 있어서, 확장자를 `.log`로 하면 저절로 빠진다.",
    ]),
    mission(5, "파일에도 쓴다",
            "같은 줄을 나중에 볼 수 있게 파일에 남긴다. 프로그램이 죽어도 남는 범위는 3.4절에서 고른 대로다.", [
        ("`Init`이 받은 이름으로 로그 파일을 연다. 지난 로그를 비울지 이어 붙일지는 직접 정한다 (3.5절)",
         "실행하면 그 이름의 파일이 생긴다. 안 보이면 작업 디렉터리를 찾는다"),
        ("파일을 열지 못했을 때 무엇을 할지 정한다. 열렸는지 아는 방법은 3.5절의 카드에 있다",
         "연 다음에 결과를 확인하는 줄이 있다"),
        ("`Log()`가 콘솔에 찍은 것과 같은 줄을 파일에도 쓴다. 색 코드는 넣지 않는다",
         "메모장으로 열면 콘솔과 같은 줄이 있고 `[31m` 같은 글자가 없다"),
        ("3.4절에서 고른 시점에 flush한다", "실행 중에 파일을 열어 보면 고른 대로다. 줄마다라면 방금 찍힌 줄까지 있다"),
        ("`Shutdown`이 남은 글자를 내보내고 파일을 닫는다", "끝낸 뒤 파일에 마지막 줄까지 있다"),
        ("3.3절에서 고른 자리에서 `Shutdown`을 부른다", "창을 닫으면 `Shutdown()`의 중단점에 한 번 걸린다"),
    ], ["콘솔용과 파일용 문자열이 어디서 갈라지는지 생각한다. 공통 부분을 먼저 만들고 색만 덧붙이는 순서가 있다.",
        "파일이 보이지 않으면 상대 경로의 기준이 되는 폴더를 본다. 열렸는지 묻는 함수도 3.5절에 있다."]),

    chapter_summary("3.6", [
        ("색 코드", "ESC로 시작하는 글자열이다. 콘솔로 가는 글자에만 넣고, 끝에 0번으로 되돌린다"),
        ("가상 터미널 처리", "Windows 콘솔에는 켜 달라고 요청해야 한다. 요청은 실패할 수 있고 반환값으로만 알려 준다"),
        ("`Init`과 `Shutdown`", "엔진의 첫 로그보다 먼저 켜고, 마지막 로그보다 나중에 끈다"),
        ("스트림 버퍼", "쓴 글자는 프로세스 안에 먼저 모인다. flush 전에 프로세스가 죽으면 그 글자는 사라진다"),
        ("flush 시점", "줄마다 하면 죽기 직전 줄까지 남고 느리다. 드물게 하면 빠르고 마지막 부분을 잃을 수 있다"),
        ("로그 파일", "상대 경로는 작업 디렉터리 기준이다. `open()`은 실패해도 예외를 던지지 않으므로 `is_open()`으로 묻는다"),
    ], answer="콘솔에는 색을 입혀, 파일에는 색 없이 같은 줄을 쓴다. 죽어도 남으려면 그 줄이 flush되어 있어야 한다.",
       question=3),
], lead="질문 3. 로그는 어디에 내보내고, 프로그램이 죽어도 남으려면 무엇이 필요한가?")

ch4 = chapter(4, "호출한 자리를 어떻게 아는가", [
    chapter_head("호출부가 레벨, 카테고리, 형식, 값만 적으면 파일과 줄이 저절로 붙게 한다.",
                 "`__FILE__`과 `__LINE__`, 매크로의 성질, `std::source_location`, 가변 인자, 레벨 검사의 자리",
                 "위치를 얻는 방법과 검사의 자리를 고르고, 매크로로 감싼다(미션 6)"),
    h3("4.1", "문제: 함수는 누가 불렀는지 모른다"),
    p("위치 정보는 `Log()`를 **부른 쪽**의 파일과 줄이어야 쓸모가 있다. 그런데 함수는 자기를 누가 불렀는지 모른다."),
    code(r"""
void GLogger::Log( /* ... */ )
{
    // __FILE__ and __LINE__ are replaced right here, inside Logger.cpp
    std::cout << __FILE__ << ":" << __LINE__;   // always "Logger.cpp:<this line>"
}
""", title="every log line points at the logger itself", tag="bad"),
    Fig(132)
    .text(170, 16, "함수 본문에 적으면", kind="t")
    .box(30, 28, 126, 46, "main.cpp 12행", "Log( … ) 호출")
    .arrow((156, 51), (184, 51))
    .box(184, 28, 126, 46, "Logger.cpp 40행", "__LINE__", kind="accent")
    .text(170, 98, "찍히는 값: 40", kind="accent", size=11)
    .text(170, 116, "어디서 불러도 같다", kind="s", size=9.5)
    .line((330, 8), (330, 124), kind="muted dash")
    .text(490, 16, "매크로 본문에 적으면", kind="t")
    .box(350, 28, 126, 46, "main.cpp 12행", "LOG( … ) 호출")
    .arrow((476, 51), (504, 51))
    .box(504, 28, 126, 46, "main.cpp 12행", "… __LINE__ …", kind="accent")
    .text(490, 98, "찍히는 값: 12", kind="accent", size=11)
    .text(490, 116, "매크로가 그 자리에 펼쳐진다", kind="s", size=9.5)
    .render("`__LINE__`은 그 글자가 놓인 줄의 번호가 된다. 함수 본문은 한 곳에 있고, 매크로 본문은 쓰는 자리마다 복사된다. "
            "(줄 번호는 예시)"),

    h3("4.2", "알아야 할 것: 방법 하나, 매크로"),
    p("`__FILE__`과 `__LINE__`은 전처리기가 **그 글자가 적힌 자리**의 파일 이름과 줄 번호로 바꿔 넣는 매크로다. "
      "매크로 호출은 함수 호출과 달리 본문이 호출한 자리에 그대로 펼쳐진다. 그래서 매크로 본문 안에 적은 `__LINE__`은 "
      "매크로를 쓴 줄의 번호가 된다."),
    code(r"""
#define LINE_HERE() ( __LINE__ )

int a = LINE_HERE();   // the number of THIS line, not the line of the #define
""", tag="syntax"),
    keep(table([30, 70], ["매크로의 성질", "로그 매크로에서 조심할 것"], [
        ["글자 치환이다", "여러 문장으로 된 매크로는 `if`·`else` 사이에서 깨진다. `do { … } while ( 0 )`으로 감싸는 "
                    "관용구가 여기서 나온다"],
        ["범위가 없다", "`namespace`나 클래스 안에 가둘 수 없다. 이름이 전역으로 퍼지므로 접두사로 구분한다"],
        ["인자가 여러 번 펼쳐질 수 있다", "본문에 인자를 두 번 적으면 `i++` 같은 인자가 두 번 실행된다"],
        ["사라지게 만들 수 있다", "릴리스 빌드에서 빈 내용으로 정의하면 호출과 인자 계산이 통째로 없어진다. "
                           "함수로는 할 수 없는 일이다"],
    ], cell_cls=["lab", ""])),
    box("ex", "예시: 인자가 두 번 펼쳐지는 매크로", [
        code(r"""
#define SQUARE( x ) ( ( x ) * ( x ) )

int i = 3;
int n = SQUARE( i++ );    // expands to ( ( i++ ) * ( i++ ) ): i is changed twice
""", tag="bad"),
        p("함수였다면 `i++`는 한 번만 계산되어 넘어온다. 매크로는 글자를 그대로 붙여 넣으므로 인자가 본문에 적힌 횟수만큼 "
          "실행된다. 로그 매크로의 본문에 인자를 한 번씩만 쓰는 이유다."),
    ]),
    p("`__FILE__`에 무엇이 들어가는지는 컴파일러에 넘어간 경로에 달렸다. MSVC는 `/FC` 옵션이 켜져 있으면 드라이브 "
      "문자부터 시작하는 전체 경로를 넣는다. 로그 한 줄이 길어지는 것이 싫으면 파일 이름만 남기는 처리가 필요하다."),

    h3("4.3", "알아야 할 것: 방법 둘, std::source_location (C++20)"),
    fn("std::source_location::current", "static consteval std::source_location current() noexcept;",
       "이 식이 계산되는 자리의 파일 이름, 줄, 함수 이름을 담은 객체를 만든다. 컴파일할 때 값이 정해진다.",
       returns="`std::source_location`. `file_name()`, `line()`, `column()`, `function_name()`으로 꺼낸다",
       notes=[("계산되는 자리", "함수 본문 안에서 부르면 그 줄이다. 매개변수의 기본 인자로 쓰면 그 함수를 **부른 줄**이 된다"),
              ("헤더", "`<source_location>`")],
       lib="C++20"),
    code(r"""
#include <source_location>

void Where( std::source_location loc = std::source_location::current() );

Where();    // loc describes THIS line: the default argument is evaluated at the call site
""", tag="syntax"),
    p("기본 인자는 함수를 **부르는 자리**에서 계산된다. 그래서 `current()`를 기본 인자로 두면 호출한 쪽의 위치가 "
      "들어온다. 매크로 없이 같은 일을 하는 표준 방법이다."),
    keep(table([28, 36, 36], ["", "매크로 + `__FILE__`·`__LINE__`", "`std::source_location`"], [
        ["호출부의 모양", "매크로 이름으로 부른다", "평범한 함수 호출"],
        ["함수 이름", "`__FUNCTION__`을 따로 넘긴다 (MSVC 확장)", "`function_name()`으로 함께 온다"],
        ["형식 인자와 함께 쓰기", "`...`으로 그대로 넘긴다", "기본 인자를 매개변수 팩 뒤에 둘 수 없어 우회가 필요하다"],
        ["릴리스에서 호출을 지우기", "매크로를 비우면 된다", "호출은 남는다"],
        ["디버거에서 따라 들어가기", "펼쳐진 코드라 한 줄로 보인다", "함수라서 그대로 들어간다"],
    ], cell_cls=["lab", "", ""], compact=True)),

    h3("4.4", "알아야 할 것: 형식 인자가 지나는 길"),
    flow([
        ("호출부", "형식 + 값들"),
        ("매크로", "가변 인자로 받는다", "accent"),
        ("std::format", "문자열 하나로"),
        ("Log()", "완성된 문자열", "dark"),
    ], "`Log()`가 완성된 문자열을 받으므로(1.5절), 값이 몇 개든 그 앞에서 하나로 합쳐져야 한다."),
    code(r"""
#define PRINT_ALL( ... ) std::printf( __VA_ARGS__ )

PRINT_ALL( "%d %d\n", 1, 2 );   // __VA_ARGS__ becomes: "%d %d\n", 1, 2
""", tag="syntax"),
    p("`...`으로 받은 인자 묶음은 `__VA_ARGS__` 자리에 쉼표째 그대로 들어간다. 여기서 순서 문제가 하나 생긴다. "
      "함수의 인자는 함수가 불리기 **전에** 계산된다. 조립한 문자열을 `Log()`에 넘기고 `Log()` 안에서 레벨을 "
      "검사하면, 버려질 로그도 조립 비용은 이미 치른 뒤다. 검사를 어디에 둘지는 4.5절에서 정한다."),

    h3("4.5", "결정: 위치를 얻는 방법과 레벨 검사의 자리"),
    p("1.5절의 `Log()`는 `const char* file, int line`을 받는다. 호출부가 이 둘을 손으로 적지 않게 하려면 `Log()` 앞에 "
      "한 겹이 더 있어야 한다. 그 한 겹을 무엇으로 만들지가 첫째 결정이다."),
    box("decide", None, [
        table([32, 68], ["방법", "얻는 것과 내주는 것"], [
            ["매크로와 `__FILE__`·`__LINE__`", "1.5절의 선언 그대로 간다. 형식 인자를 `...`으로 그대로 넘기고, 나중에 "
                                             "호출을 통째로 지울 수도 있다. 이름이 전역으로 퍼지고 4.2절 표의 조심할 것이 따라온다"],
            ["`std::source_location`", "호출부가 평범한 함수 호출이고 함수 이름도 함께 온다. `Log()`의 매개변수 둘이 "
                                      "하나로 바뀐다. 형식 인자와 함께 쓰려면 4.3절 표의 우회가 필요하다"],
        ], cell_cls=["lab", ""], compact=True),
        p("**막히면 매크로로 간다.** 완성 코드도 그렇다."),
    ]),
    p("둘째 결정은 최소 레벨과 견주는 검사를 어디에 두는가다. 미션 2에서는 `Log()` 안에 두었다."),
    box("decide", None, [
        table([32, 68], ["검사를 두는 곳", "얻는 것과 내주는 것"], [
            ["`Log()` 안 한 곳", "검사가 한 곳이라 빠뜨릴 수 없다. 버려질 로그도 문자열 조립은 이미 끝난 뒤다 (4.4절)"],
            ["매크로 안", "버려질 로그는 조립도 인자 계산도 건너뛴다. 매크로가 최소 레벨을 읽을 수 있어야 하고, "
                        "`Log()`를 직접 부르는 길은 검사를 지나친다"],
            ["둘 다", "어느 길로 불러도 걸러진다. 같은 비교가 두 번이다"],
        ], cell_cls=["lab", ""], compact=True),
        p("따져 볼 것: 버려지는 로그의 인자에 비싼 계산이 들어갈 일이 지금 있는가? **막히면 `Log()` 안 한 곳에 둔다.** "
          "완성 코드도 그렇다."),
    ]),
    fixed("**릴리스 빌드에서도 `Trace`와 `Debug` 호출을 남긴다.** 최소 레벨에서 걸러지므로 평소에는 찍히지 않는다. 빌드 "
          "종류에 따라 코드를 빼는 방법은 1-6강에서 다룬다. 로그를 빼는 일은 그 뒤에, 느린 것을 재 보고 정해도 늦지 않다."),
    p("미션 6이 끝난 뒤 호출부의 모양이다."),
    code(r"""
LOG_INFO( "Core", "Engine initialized: {}x{}", width, height );
LOG_WARN( "Input", "Invalid key: {}", static_cast<int>( key ) );
LOG_ERROR( "Core", "Failed to load GL functions" );
""", title="the call site when this lesson is done (names and argument order are examples)", tag="usage"),
    mission(6, "매크로로 감싼다",
            "호출부가 파일과 줄을 손으로 적지 않게 한다. 4.5절의 두 결정이 코드가 되는 자리다.", [
        ("호출부가 레벨, 카테고리, 형식 문자열, 값만 적으면 되는 호출 방법을 만든다. 방법은 4.5절에서 고른 것이다. "
         "이름과 인자 순서는 위의 예와 달라도 된다", "위의 세 줄과 같은 모양의 호출이 컴파일된다. 값이 둘, 하나, 없는 호출이다"),
        ("형식 문자열과 값이 `Log()`에 닿기 전에 문자열 하나로 합쳐진다 (4.4절)", "`{}` 자리에 값이 들어간 메시지가 찍힌다"),
        ("파일 이름과 줄 번호는 호출한 자리의 것이 저절로 들어가 줄 끝에 찍힌다",
         "찍힌 위치가 그 호출을 적은 파일과 줄이다. `Logger.cpp`로 나오면 4.1절을 다시 본다"),
        ("중괄호 없는 `if`와 `else` 사이에 써도 컴파일된다", "7장 4번의 줄을 그대로 적으면 컴파일된다"),
        ("레벨 검사를 4.5절에서 고른 자리에 둔다", "매크로 쪽을 골랐다면 낮은 레벨의 호출이 `Log()`의 중단점에 걸리지 않는다"),
        ("미션 1에서 `main`에 적은 직접 호출을 새 방법으로 바꾼다", "호출부에 파일 이름이나 줄 번호를 손으로 적은 곳이 없다"),
    ], ["`__FILE__`과 `__LINE__`은 매크로 본문 안에 적어야 호출한 자리의 값이 된다 (4.2절).",
        "형식 문자열까지 `...`에 포함시키면 값이 하나도 없는 호출을 따로 다루지 않아도 된다.",
        "`if`와 `else` 사이에서 깨지면 4.2절 표의 첫 줄을 본다.",
        "`std::source_location`을 골랐다면 4.3절 표의 “형식 인자와 함께 쓰기” 칸이 여기서 풀 문제다."]),

    chapter_summary("4.6", [
        ("`__FILE__`과 `__LINE__`", "적힌 자리의 값이 된다. `Log()` 본문에 적으면 어디서 불러도 `Logger.cpp`다"),
        ("매크로", "쓰는 자리마다 펼쳐지므로 호출한 자리의 값이 들어간다. 글자 치환이라 조심할 것이 따라온다"),
        ("`do { … } while ( 0 )`", "여러 문장으로 된 매크로를 `if`와 `else` 사이에서도 한 문장으로 만든다"),
        ("`std::source_location`", "기본 인자가 호출한 자리에서 계산되는 것을 쓴다. 매크로 없이 같은 일을 한다"),
        ("`__VA_ARGS__`", "`...`으로 받은 인자 묶음이 쉼표째 들어간다. 형식과 값은 `Log()` 앞에서 문자열 하나가 된다"),
        ("레벨 검사의 자리", "`Log()` 안이면 조립이 끝난 뒤에 버리고, 매크로 안이면 조립하기 전에 버린다"),
    ], answer="스스로는 알 수 없다. 호출한 자리에서 펼쳐지는 매크로나, 호출한 자리에서 계산되는 기본 인자로 넘겨받는다.",
       question=4),
], lead="질문 4. 함수는 자기를 부른 파일과 줄을 어떻게 아는가?")

ch5 = chapter(5, "엔진의 기존 코드를 바꾼다", [
    chapter_head("말이 없거나 제각각 찍던 자리가 모두 로거로 말하게 한다.",
                 "자리마다 레벨을 고르는 기준, 되풀이되는 경고를 다루는 법",
                 "세 자리의 레벨을 고르고 기존 코드를 바꾼다(미션 7)"),
    h3("5.1", "문제와 결정: 어느 자리가 어떤 레벨로 말하는가"),
    p("로거가 생겼으니 1.1절 표의 자리로 돌아간다. 자리마다 정할 것은 둘이다. 어느 레벨인가, 그리고 그 줄이 얼마나 "
      "자주 찍히는가."),
    box("decide", None, [
        table([32, 68], ["자리", "따져 볼 것"], [
            ["Update 콜백 없이 불린 `Run`", "한 번 일어나고, 프로그램은 계속 돈다. 1.3절의 표에서 어느 줄인가"],
            ["`Init`의 GLAD 실패 분기", "엔진은 더 갈 수 없다. 한편 `Init`은 실패를 반환값으로 알리고, 끝낼지는 부른 쪽이 "
                                     "정한다. `Error`인가 `Fatal`인가"],
            ["잘못된 키를 받은 조회 함수 셋", "프레임마다 불리는 함수다. 같은 경고가 초당 수백 줄 찍힐 수 있다. 그대로 둘 "
                                          "것인가, 처음 한 번만 찍을 것인가"],
        ], cell_cls=["lab", ""], compact=True),
        p("기준은 1.3절의 표와 1.6절에 있다. 그 일이 일어난 뒤에도 계속 갈 수 있는가, 그 줄을 평소에도 보고 싶은가다. "
          "**막히면 `Run`과 잘못된 키는 `Warning`, GLAD 실패는 `Error`로 두고, 되풀이되는 경고는 그대로 둔다.** 완성 "
          "코드도 그렇다. 잘못된 키를 버그로 볼지 실패로 볼지는 1-6강에서 다시 정한다."),
    ]),
    mission(7, "기존 코드를 바꾼다",
            "1.1절에서 찾아 둔 자리가 로거로 말하게 한다. `std::cout`이 로거 안에만 남으면 끝이다.", [
        ("`GEngine::Run`이 Update 콜백 없이 불리면 로그 호출로 알린다", "Update 콜백을 달지 않고 실행하면 그 줄이 찍힌다"),
        ("`GEngine::Init`의 GLAD 실패 분기가 로그 호출로 이유를 남긴다", "그 분기 안에 로그 호출이 보인다"),
        ("`MInputManager`의 조회 함수 셋이 잘못된 키를 받으면 로그 호출로 알린다",
         "잘못된 키로 조회 함수를 한 번 부르면 그 줄이 찍힌다"),
        ("세 자리의 레벨과 되풀이되는 경고는 5.1절에서 고른 대로 한다", "자리마다 그 레벨을 고른 이유를 한 줄로 말할 수 있다"),
        ("`Engine/`과 `Client/`에 남은 `std::cout`, `std::cerr`, `printf` 줄을 로그 호출로 바꾸거나 지운다",
         "검색하면 로거가 콘솔에 쓰는 줄에서만 나온다"),
        ("더는 쓰지 않는 `<iostream>` 포함을 지운다", "`<iostream>`이 남은 파일에는 그것을 실제로 쓰는 줄이 있다"),
    ], ["초기화가 끝났다는 `Info` 한 줄을 넣어 두면 그 뒤의 모든 로그에 기준점이 생긴다."]),

    chapter_summary("5.2", [
        ("레벨 고르기", "그 뒤에도 계속 갈 수 있는가, 평소에도 보고 싶은 줄인가로 고른다"),
        ("잦은 호출 안의 로그", "프레임마다 불리는 자리의 경고는 로그를 덮을 수 있다. 그대로 둘지 정해 둔다"),
        ("기준점이 되는 줄", "초기화가 끝났다는 `Info` 한 줄이 있으면 그 뒤의 로그를 읽기 쉽다"),
        ("찍는 통로는 하나", "`std::cout`과 `std::cerr`는 로거 안에만 남긴다. 그래야 한꺼번에 끄고 파일로 남길 수 있다"),
    ], answer="문제가 생기고도 말이 없던 자리가, 계속 갈 수 있는지에 따라 고른 레벨로 말한다.", question=5),
], lead="질문 5. 엔진의 어느 자리가, 어떤 레벨로 말해야 하는가?")

ch6 = chapter(6, "검증하고 마무리한다", [
    chapter_head("여섯 레벨과 최소 레벨을 한 번에 확인하고, 시험용 코드를 걷어 낸 뒤 커밋한다.",
                 "완료 기준과 기대하는 출력",
                 "검증하고 치운다(미션 8)"),
    mission(8, "검증하고 치운다",
            "만든 것을 한 번에 확인한다. 끝나면 시험하려고 넣은 호출은 남기지 않는다.", [
        ("`main`에서 여섯 레벨을 한 번씩 찍는다", "여섯 줄이 나오고 레벨마다 색이 다르다"),
        ("최소 레벨을 `Warning`으로 올리고 다시 실행한다", "콘솔과 로그 파일 양쪽에 `Warning`·`Error`·`Fatal` 세 줄만 남는다"),
        ("시험하려고 넣은 호출을 지운다", "`Client/main.cpp`에 시험용 호출이 남아 있지 않다"),
        ("다섯 결정(3.3절, 3.4절, 4.5절의 둘, 5.1절)마다 고른 것과 이유를 한 줄씩 적는다", "다섯 줄이 채워져 있다"),
        ("6.1절의 일곱 줄을 확인하고 커밋 하나로 묶는다", "6.1절의 일곱 줄이 모두 맞다"),
    ]),

    keep(h3("6.1", "완료 기준"),
    checklist([
        "실행하면 콘솔에 시각, 레벨, 카테고리, 메시지, 위치가 붙은 줄이 나오고 레벨마다 색이 다르다.",
        "같은 내용이 로그 파일에 색 코드 없이 남는다.",
        "최소 레벨을 `Warning`으로 바꾸면 `Trace`·`Debug`·`Info`가 콘솔과 파일 양쪽에서 사라진다.",
        "호출부 어디에도 파일 이름이나 줄 번호를 손으로 적은 곳이 없다.",
        "`Engine/` 안에서 `std::cout`과 `std::cerr`는 로거가 콘솔에 쓰는 줄에서만 검색된다.",
        "다섯 결정(3.3절, 3.4절, 4.5절의 둘, 5.1절)에 고른 것과 이유가 적혀 있다.",
        "커밋 하나로 묶였다.",
    ])),
    console(Raw(
        '<span class="dim">[14:02:07.101]</span> <span class="ok">[Info ]</span> [Core ] Logger initialized: ClaudGL.log '
        '<span class="dim">(Logger.cpp:33)</span>\n'
        '<span class="dim">[14:02:07.318]</span> <span class="ok">[Info ]</span> [Core ] Engine initialized: 800x600 '
        '<span class="dim">(EngineCore.cpp:52)</span>\n'
        '<span class="dim">[14:02:07.320]</span> <span class="warn">[Warn ]</span> [Core ] Update callback is not set '
        '<span class="dim">(EngineCore.cpp:71)</span>\n'
        '<span class="dim">[14:02:09.774]</span> <span class="warn">[Warn ]</span> [Input] Invalid key: -1 '
        '<span class="dim">(InputManager.cpp:41)</span>'
    ), title="기대하는 출력 (형식, 문구, 줄 번호는 예시)"),
], lead="다섯 질문에 답하면서 만든 것을 한 번에 확인하고 묶는다.", pb=True)

ch7 = chapter(7, "확인 질문", [
    exgroup("A", "코드를 쓰지 않고 답하시오", "한두 문장으로, 이유까지"),
    qlist([
        "`GLogger::Log()`의 본문 안에 `__LINE__`을 적으면 로그에는 어떤 줄 번호가 찍히는가?",
        "최소 레벨이 `Warning`일 때 `LOG_DEBUG( \"Core\", \"{}\", BuildBigReport() )`를 부르면 `BuildBigReport()`는 "
        "실행되는가? 무엇에 따라 달라지는가?",
        "`Error` 로그를 찍은 바로 다음 줄에서 널 포인터를 건드려 프로그램이 죽었다. 콘솔에는 그 줄이 보였는데 "
        "파일에는 없다. 무슨 일이 있었는가?",
        "로그 매크로를 `{ … }`로만 감쌌다. `if ( x ) LOG_INFO( … ); else Foo();`는 왜 컴파일되지 않는가?",
        "로그 파일 이름을 `\"ClaudGL.log\"`로 주었다. Visual Studio에서 실행할 때와 탐색기에서 `Client.exe`를 "
        "더블클릭할 때 파일은 각각 어디에 생기는가?",
        "`GEngine`과 `GLogger`는 둘 다 함수 안의 `static` 지역 변수다. 나중에 `~GEngine()`에서 로그를 찍게 된다면 "
        "무엇을 확인해야 하는가?",
    ], lines=3),
], lead="답을 보기 전에 한두 문장으로, 이유까지 적어 본다. 막히는 문항이 다시 읽을 장이다.", pb=True)

ch8 = chapter(8, "해설", [
    answers("확인 질문", [
        ("`Logger.cpp` 안의 그 줄 번호가 찍힌다. 어디서 불러도 같다.",
         "`__LINE__`은 적힌 자리에서 치환된다. 호출부의 번호를 얻으려면 호출부에서 펼쳐지는 매크로 안에 적거나, "
         "호출부에서 계산되는 기본 인자를 써야 한다. (4장)"),
        ("레벨 검사가 어디에 있느냐에 달렸다.",
         "검사가 `Log()` 안에만 있으면 실행된다. 함수 인자는 호출 전에 계산되기 때문이다. 매크로가 먼저 검사하고 "
         "통과할 때만 조립하면 실행되지 않는다. 릴리스에서 매크로를 비웠다면 그때도 실행되지 않는다. (4.4절, 4.5절)"),
        ("파일로 갈 글자가 스트림 버퍼에 남은 채 프로세스가 죽었다.",
         "비정상 종료에서는 소멸자도 `Shutdown()`도 불리지 않아 flush될 기회가 없다. 콘솔과 파일의 flush 시점이 "
         "달랐던 것이다. (3.4절)"),
        ("`}` 뒤의 `;`가 `if` 문을 끝내 버려서 `else`가 짝을 잃는다.",
         "`do { … } while ( 0 )`은 끝에 `;`가 붙어야 비로소 한 문장이 되므로, 호출부의 `;`를 자연스럽게 받아 준다. (4.2절)"),
        ("Visual Studio에서는 `Client/` 폴더, 더블클릭하면 `Client.exe`가 있는 폴더.",
         "상대 경로는 작업 디렉터리 기준이다. Visual Studio의 기본 작업 디렉터리는 프로젝트 폴더이고, 탐색기는 "
         "실행 파일이 있는 폴더(Client의 출력 디렉터리)를 작업 디렉터리로 준다. (3.5절)"),
        ("두 객체가 파괴되는 순서를 확인해야 한다.",
         "함수 안의 `static` 객체는 생성이 끝난 순서의 반대로 파괴된다. `main`에서 `GEngine::Get()`이 먼저 불리고 "
         "`GLogger::Get()`이 그 뒤에 처음 불렸다면 Logger가 먼저 사라지고, `~GEngine()`은 이미 파괴된 객체에 로그를 "
         "쓰게 된다. 1-4강에서 정한 종료 순서에 Logger를 끼워 넣을 때 따져 볼 것이다. (3.3절)"),
    ]),
])

ch9 = chapter(9, "참고", [
    table([12, 52, 36], ["절", "내용", "이럴 때 본다"], [
        ["9.1", "증상에서 거꾸로 찾기", "미션이 막혔을 때"],
        ["9.2", "전처리기와 가변 인자", "매크로가 왜 타입도 범위도 모르는지 궁금할 때"],
        ["9.3", "언리얼의 로그", "`UE_LOG`의 인자와 출력 장치가 여기서 만든 것의 무엇에 해당하는지 볼 때"],
        ["9.4", "그래픽 API의 진단 통로", "Logger가 Core에 있는 이유가 궁금할 때"],
        ["9.5", "이 강에서 하지 않는 것", "더 해 보고 싶은 것이 뒤의 어느 강에 있는지 볼 때"],
    ], cell_cls=["lab", "", ""], compact=True),

    h3("9.1", "증상에서 거꾸로 찾기"),
    table([25, 47, 28], ["증상", "원인", "확인 방법"], [
        ["콘솔에 `←[32m` 같은 글자가 그대로 보인다", "가상 터미널 처리가 켜지지 않았다. `Init`을 부르지 않았거나 "
                                          "모드를 바꾸는 호출이 실패했다", "3.2절 세 함수의 반환값을 찍어 본다"],
        ["로그 파일이 비어 있거나 끝부분이 없다", "flush 전에 프로그램이 끝났다. `Shutdown()`이 불리지 않았다",
         "`Shutdown()`에 중단점을 걸어 본다"],
        ["로그 파일이 보이지 않는다", "상대 경로가 작업 디렉터리 기준이다", "프로젝트 속성 → 디버깅 → 작업 디렉터리"],
        ["형식 문자열이 상수가 아니라는 컴파일 오류", "변수에 담긴 문자열을 형식으로 넘겼다", "2.2절의 `std::vformat`"],
        ["`APIENTRY` 매크로 재정의 경고 (C4005)", "pch가 glad를 먼저 넣는다. `glad.h`가 `APIENTRY`를 정의해 두고, 뒤에 "
                                         "포함한 `Windows.h`가 다시 정의한다",
         "빌드 출력 창. `Windows.h`를 포함하기 직전에 `#undef APIENTRY`를 둔다 (12장의 `Logger.cpp`)"],
        ["`std::min`, `std::max`에서 엉뚱한 구문 오류", "`Windows.h`가 `min`, `max`를 매크로로 정의한다",
         "`Windows.h`를 포함하기 전에 `NOMINMAX`를 정의하거나, 포함을 `Logger.cpp` 안에만 둔다"],
        ["새 파일의 함수에서 `LNK2019`", "새 `.cpp`가 Engine 프로젝트에 들어가지 않았거나 Engine을 다시 빌드하지 않았다",
         "솔루션 전체를 빌드한다 (1-1강)"],
    ], compact=True),

    h3("9.2", "전처리기와 가변 인자"),
    box("cs", None,
        "전처리는 컴파일보다 앞 단계다. 전처리기는 타입도 범위도 모르고 토큰만 바꿔 끼운다. 매크로의 장점과 단점이 모두 "
        "여기서 나온다. 전공서의 번역 단계(translation phases) 항목과 닿는다."),
    box("cs", None,
        "`printf`의 `...`은 타입 정보 없이 값만 스택에 쌓아 넘기는 C의 가변 인자다. 형식 문자열의 `%d`를 믿고 꺼내므로 "
        "어긋나면 엉뚱한 메모리를 읽는다. `std::format`은 가변 인자 템플릿이라 컴파일러가 인자마다 타입을 안다. "
        "“컴파일 시점에 아는 것이 많을수록 실행 중 사고가 준다”는 C++의 방향을 보여 주는 예다."),

    h3("9.3", "언리얼의 로그"),
    box("ue", None,
        "`UE_LOG( LogTemp, Warning, TEXT( \"...\" ) )`의 세 인자가 카테고리, 레벨(Verbosity), 메시지다. 레벨은 `Fatal`, "
        "`Error`, `Warning`, `Display`, `Log`, `Verbose`, `VeryVerbose` 일곱 단계이고 `Fatal`은 찍은 뒤 프로그램을 "
        "멈춘다. 카테고리는 문자열이 아니라 `DECLARE_LOG_CATEGORY_EXTERN`으로 선언하는 객체라서, 카테고리마다 "
        "레벨을 따로 조절할 수 있다 (콘솔 명령 `Log LogTemp Verbose`)."),
    box("ue", None,
        "UE의 `GLog`에는 출력 장치(`FOutputDevice`)가 여럿 붙어 있다. 같은 로그가 `Saved/Logs/`의 파일, 에디터의 "
        "Output Log 창, 콘솔로 동시에 나간다. 여기서 싱크라고 부른 것이다."),

    h3("9.4", "그래픽 API의 진단 통로"),
    box("api", None,
        "Logger가 Core에 있는 이유는 어느 그래픽 API에도 기대지 않기 때문이다. API마다 진단 메시지를 내는 통로는 "
        "다르지만(OpenGL의 디버그 콜백, DX11·DX12의 InfoQueue, Vulkan의 검증 레이어) 받아 적는 곳은 이 Logger 하나다. "
        "OpenGL 쪽을 잇는 일이 2-1강이다."),

    keep(h3("9.5", "이 강에서 하지 않는 것"),
    table([30, 70], ["미루는 것", "이유"], [
        ["`Fatal`에서 멈추기", "이 강에서는 찍기만 한다. 조건이 깨진 자리에서 멈추는 일은 1-6강(Assert)이다"],
        ["초기화 실패 처리 전반", "실패 확인과 종료 순서는 1-4강에서 끝냈다. 여기서는 이미 있는 실패 분기에 로그만 넣는다"],
        ["스레드 안전", "지금은 스레드가 하나다. 잠금은 스레드가 생길 때 넣는다"],
        ["싱크 인터페이스", "출력 대상이 둘뿐이다. 셋째가 필요해질 때 추상화해도 늦지 않다"],
        ["오래된 로그 파일 지우기, 릴리스에서 로그 빼기", "지금은 파일 하나를 쓰고 모든 호출을 남긴다. 필요해졌을 때 더한다"],
    ], cell_cls=["lab", ""])),
], lead="미션에 꼭 필요하지는 않은 내용을 모았다. 처음부터 읽지 않고, 아래 표를 보고 필요할 때 찾아온다.", pb=True)

ch10 = glossary_chapter(10, [
    ("로그 레벨", "log level, verbosity", "로그의 심각도. 걸러 내는 기준이 된다"),
    ("카테고리", "category", "로그를 낸 시스템의 이름. `Core`, `Input`"),
    ("싱크", "sink", "로그가 나가는 곳. 콘솔, 파일"),
    ("전처리기 매크로", "preprocessor macro", "컴파일 전에 글자 치환으로 펼쳐지는 이름"),
    ("가변 인자 매크로", "variadic macro, __VA_ARGS__", "`...`으로 인자를 개수 제한 없이 받는 매크로"),
    ("소스 위치", "std::source_location", "파일·줄·함수 이름을 담는 C++20 타입"),
    ("형식 문자열", "format string", "`{}` 자리에 값을 끼워 넣는 틀이 되는 문자열"),
    ("벽시계 시각", "wall-clock time, system_clock", "달력과 시계가 가리키는 시각. 프로그램이 켜진 뒤 흐른 시간과 다르다"),
    ("스트림 버퍼", "stream buffer", "쓴 글자를 운영체제로 넘기기 전에 프로세스 안에 모아 두는 곳"),
    ("flush", "flush", "버퍼에 모인 글자를 운영체제로 내보내는 일"),
    ("ANSI 이스케이프 시퀀스", "ANSI escape sequence", "ESC로 시작해 콘솔에 색·커서 이동을 지시하는 글자열"),
    ("가상 터미널 처리", "ENABLE_VIRTUAL_TERMINAL_PROCESSING", "Windows 콘솔이 이스케이프 시퀀스를 해석하게 하는 모드"),
    ("핸들", "HANDLE", "운영체제가 관리하는 대상을 가리키는 값. 표준 출력, 파일, 창"),
    ("작업 디렉터리", "working directory", "상대 경로의 기준이 되는 폴더. 실행하는 방법에 따라 달라진다"),
], pb=False)

L = "1-5"
ch11 = chapter(11, "시작 코드", [
    p("1-4강 자료의 완성 코드와 같다. 이 강에서 고치는 세 파일만 다시 싣는다. `EngineCore.h`, `InputManager.h`는 1-4강 "
      "자료의 완성 코드 그대로이고, `framework.h`, 두 `pch.h`, `InputKeys.h`는 1-1강 자료의 코드 그대로다. 이 넷은 이 "
      "강에서 바뀌지 않는다."),
    listing(L, "start", "Engine/Core/EngineCore.cpp"),
    listing(L, "start", "Engine/Manager/InputManager.cpp"),
    listing(L, "start", "Client/main.cpp"),
    table([34, 66], ["1.1절 표의 자리", "시작 코드에서 일어나는 일"], [
        ["Update 콜백 없이 `Run()`", "`std::cout`으로 한 줄 찍고 돈다"],
        ["GLAD가 실패한 분기", "아무것도 찍지 않고 `GLADFailed`를 돌려준다. 어느 단계인지는 `main`이 `std::cerr`로 찍는다"],
        ["잘못된 키로 조회", "말없이 `false`를 돌려준다"],
        ["그 밖에 글자를 찍는 곳", "GLFW 오류 콜백의 `std::cerr`, `main`의 `std::cerr`"],
    ], cell_cls=["lab", ""], compact=True),
], lead="이 강의 미션이 출발하는 상태다. 엔진이 말하는 수단은 `std::cout`과 `std::cerr`뿐이다.", pb=True)

ch12 = chapter(12, "완성 코드", [
    box("warn", "먼저 해 보고 본다",
        "미션을 직접 해 본 뒤에 견주어 보는 용도다. 1.5절의 선언을 쓰고 결정마다 “막히면”에 적힌 쪽을 따른 한 가지 "
        "답이고, 다른 결정을 했다면 모양이 다른 것이 맞다."),
    h3("12.1", "새 파일: LogLevel과 Logger"),
    listing(L, "final", "Engine/Enum/LogLevel.h"),
    listing(L, "final", "Engine/Core/Logger.h"),
    listing(L, "final", "Engine/Core/Logger.cpp"),
    ul([
        "**도우미 넷은 `Logger.cpp`의 이름 없는 이름 공간에 있다.** 레벨의 글자, 레벨의 색, 지금 시각, 경로에서 파일 "
        "이름만 떼기다. 헤더에 두지 않아서 `Logger.h`를 포함하는 파일이 `<chrono>`나 `Windows.h`를 떠안지 않는다 (1.6절의 질문).",
        "**공통 부분을 먼저 만들고 색만 덧붙인다.** `text` 한 줄을 조립한 뒤, 콘솔에는 색 코드로 감싸서, 파일에는 그대로 쓴다.",
        "**색 요청이 실패하면 색 없이 찍는다.** `_use_color`가 그 결과를 든다. 출력을 파일로 돌렸을 때 색 코드가 섞이지 않는다.",
        "**파일을 열지 못하면 경고 한 줄을 남기고 콘솔만 쓴다.** 로그 파일이 없다고 프로그램을 멈추지는 않는다.",
        "**`Windows.h` 앞의 두 줄.** `NOMINMAX`는 `min`·`max` 매크로를 막고, `#undef APIENTRY`는 재정의 경고를 막는다 (9.1절).",
    ]),
    h3("12.2", "바뀐 파일"),
    p("색이 깔린 줄이 시작 코드에 없던 줄이다. `<iostream>`은 `Logger.cpp`에만 남는다."),
    listing(L, "final", "Engine/Core/EngineCore.cpp", base="start"),
    listing(L, "final", "Engine/Manager/InputManager.cpp", base="start"),
    listing(L, "final", "Client/main.cpp", base="start"),
    ul([
        "**Logger는 엔진보다 먼저 켜지고 나중에 꺼진다.** `main`의 첫 줄과 마지막 줄이다. 엔진의 `Init`이 실패한 분기에서도 "
        "끄고 나간다.",
        "**잘못된 키의 경고는 조회할 때마다 찍힌다.** 프레임마다 부르면 같은 줄이 이어진다. 이 자리를 버그로 볼지 실패로 "
        "볼지는 1-6강에서 다시 정한다.",
    ]),
    p("시작 코드와 완성 코드는 MinGW-w64의 GCC 13(C++20)으로 경고 없이 컴파일하고 Wine에서 실행해 확인했다. 여섯 레벨이 "
      "한 줄씩 찍히고, 최소 레벨을 `Warning`으로 올리면 그 아래 레벨이 콘솔과 파일에서 사라진다. 로그 파일에는 색 코드가 "
      "없다. MSVC로 빌드해 보지는 않았고, 콘솔의 색은 Windows 콘솔에서 직접 보지 못했다."),
], lead="미션 8까지 끝낸 상태다. 시험하려고 넣은 호출은 남아 있지 않다.", pb=True)

if __name__ == "__main__":
    info = build(
        {"title": f"ClaudGL Engine {ME['id']} {ME['title']} v{ME['ver']}",
         "footer": f"ClaudGL Engine · {ME['id']} {ME['title']} · v{ME['ver']}"},
        COVER, [ch1, ch2, ch3, ch4, ch5, ch6, ch7, ch8, ch9, ch10, ch11, ch12], OUT_HTML,
    )
    pages = render(OUT_HTML, OUT_PDF)
    print(f"pdf: {OUT_PDF} ({pages} pages)")
    print(f"tables: {info['tables']}  diagrams: {info['diagrams']}  code blocks: {info['code_blocks']}")
    print(f"issues: {info['issues']}")
