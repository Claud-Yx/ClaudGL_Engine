# ClaudGL Engine - Project Memory

## Important: Interaction Rules
- **DO NOT provide complete code solutions**
- **Act as a professor/mentor** - guide direction, not answers
- User writes ALL code themselves
- Provide hints, concepts, architecture direction only
- Only show code when explicitly requested

## Working Agreements (decided 2026-11-17)
Assistant memory is stored per PC and is not shared between the home and office PCs, so agreements that
must hold on both are written here.
- **Hints only**: when Claud says "힌트만", find the real cause first (read files, check evidence), then
  give labelled hints from weak to strong and offer a way to ask for the answer. When Claud names the
  cause, confirm it with the evidence and then explain fully.
- **Commits**: commit straight to `main`, no feature branch. The code of one lesson is one commit with an
  annotated tag `lesson-<part>-<order>` (for example `lesson-1-2`); docs changes are separate `Docs:`
  commits; messages are Korean in the `Type: 설명` style. Push only when asked.
- **C++ level**: C++20 features are welcome in the engine code when the current lesson has a natural use
  for one (`std::numbers`, designated initializers, `std::format`, `std::source_location`, `using enum`,
  `std::span`, concepts). Suggest at most one per lesson. No modules, coroutines or a switch to
  `/std:c++latest` unless Claud brings it up.
- **Handouts are self-contained** (Claud, 2026-12-29; applied to every lesson, 1-1 to 2-2): they never refer
  to the state of the real engine code. The last two chapters print the starting code and the finished code,
  kept in `Docs/Handouts/src/code/<lesson>/{start,final}` and compiled and run before they are printed
  (MinGW-w64 GCC and Wine, not MSVC). The starting code of a lesson is the finished code of the lesson
  before it (2-1 only drops the file test of 1-7 from `main.cpp`), so the handout code is one line of
  code of its own. It is not Claud's engine code: names and details differ, and a change to a `final`
  tree has to be carried into every later lesson's trees.
- **Handouts are not personalized**: they must stay usable by anyone. No analogies or examples drawn from
  Claud's personal background, and Claud's own deviations (renames, extra experiments, skipped missions)
  are recorded in this file, not in the handouts. Such analogies are for chat only, when Claud asks
  directly. Fixes that help any reader (wrong line numbers, a missing pitfall row, an unclear sentence)
  are still made. The lesson-builder skill has the details.
- **Handouts are question-first** (Claud, 2026-12-30, after the complaint that the handouts did not say why
  something has to be known now; applies to every lesson). The layout, with helpers in
  `Docs/Handouts/_engine/common.py` and `lesson_1_6.py` / `lesson_1_7.py` as the models:
  - First page (`goal_cover`): the goal in one sentence, the state now, the state after, what is finally
    made (a numbered list), and three to five questions to think about, each with the chapter and missions
    that answer it.
  - One chapter per question. Each opens with a preface table (`chapter_head`: the chapter's small goal,
    what it explains, what the reader does), then the problem, then only the facts that question needs,
    then the decision (a `decide` box with a "막히면" default), then the missions right there
    (`mission`: a task table "할 일 / 됐는지 보는 법" and hints), and ends with "이 장 정리"
    (`chapter_summary`: the answer to the question and a table of what to remember).
  - Choices that are not worth the reader's time are made by the handout and listed with reasons in a
    "정해 두고 가는 것" box (`fixed`), so a lesson has about three or four real decisions.
  - Then a wrap-up chapter (break it on purpose, the finished look, the done criteria, tidy up and commit),
    check questions, answers, a reference chapter that opens with an index table ("절 / 내용 / 이럴 때
    본다") and holds everything the missions do not need (function cards, comparisons, pitfalls, UE and CS
    notes), the glossary, the starting code and the finished code. There is no "할 일 목록" chapter any more.
  - A fact goes in a question chapter only if a decision or mission of that chapter uses it; otherwise it
    goes to the reference chapter. References to another lesson name the lesson and the topic, not a
    section number.
- **When a change seems to have no effect**, or Engine breakpoints do not bind: compare the timestamps of
  `lib/Debug/x64/ClaudGL.lib` and `Debug/x64/Client.exe` with the source before reading code. Rider's
  incremental build can skip a project.
- **Codex mirrors**: `AGENTS.md` is an exact copy of this file. `.agents/skills/claudgl-lesson-builder/SKILL.md`
  is a copy of `.claude/skills/claudgl-lesson-builder/SKILL.md` with `CLAUDE.md` written as `AGENTS.md`
  and "Claude Docs" written as "Codex Docs". When an original changes, update its mirror in the same commit.
- **When Claud asks what a lesson wants**: answer with a short ordered list (what to do, where their code
  stands, how to tell it passes) and a recommended default for each open decision. The handouts carry the
  same thing in generic form: every mission is a task table ("할 일 / 됐는지 보는 법") placed in the chapter
  whose question it answers, and every decision box names a "막히면" default.

## Project Goal
Build one small game engine on OpenGL, start to finish: a lit, shadowed, post-processed scene you can
fly through, with every `gl*` call kept inside the renderer layer.
Other graphics APIs (DirectX 11, DirectX 12, Vulkan) are separate follow-up courses. A cross-API
interface is built only after each API has been used on its own, so do not add a backend-swapping
interface (virtual renderer interfaces, backend selection) in this course.

## Tech Stack
- **Language**: C++20
- **Build**: Visual Studio 2022 (MSVC v143)
- **Libraries**: GLFW, GLAD, GLM
- **Math**: GLM (API-agnostic, use #define for DX/Vulkan differences)

## Architecture Plan

Lesson numbers are `Part-order` (1-5 = fifth lesson of Part 1). The single source is
`Docs/Handouts/src/curriculum.py`; the full plan is `Docs/Handouts/ClaudGL_00_Plan_v<N>.pdf`
(the one in `Docs/Handouts/` is current; older ones are in `Legacy/`). If the lesson list changes, update curriculum.py first, then this section.

### Part 1: Core (API-agnostic)
- [x] 1-1 Project setup and window (GLFW + GLAD + GLM, GEngine singleton)
- [x] 1-2 Game Loop + Delta Time (Run, Update callback)
- [x] 1-3 Input System (MInputManager, EKey enum, GLFW callback pattern)
- [x] 1-4 Init failure and shutdown handling
- [x] 1-5 Logger (Debug logging)
- [ ] 1-6 Assert and error handling policy
- [ ] 1-7 Files and paths

### Part 2: Raw OpenGL (written directly, not wrapped yet)
- [ ] 2-1 OpenGL as a state machine (context, bind model, debug callback)
- [ ] 2-2 First triangle (VBO, VAO, shader compile/link)
- [ ] 2-3 Index buffer and quad
- [ ] 2-4 Shaders (GLSL, uniforms, loading from file)
- [ ] 2-5 Textures
- [ ] 2-6 Transforms and coordinate spaces (MVP, depth test)

### Part 3: Renderer Layer (concrete GL wrapper classes, no backend interface)
- [ ] 3-1 Renderer design (no code)
- [ ] 3-2 Window / RenderDevice split
- [ ] 3-3 Buffer and VertexLayout
- [ ] 3-4 Shader and Texture classes
- [ ] 3-5 Resource Manager (file loading + caching, wired to Shader/Texture)
- [ ] 3-6 Renderer wrap-up and validation (no `gl*` outside the renderer)
- [ ] 3-7 Render state

### Part 4: Scene
- [ ] 4-1 Transform / Hierarchy
- [ ] 4-2 Camera
- [ ] 4-3 Mesh
- [ ] 4-4 Material
- [ ] 4-5 Lighting (Phong/Blinn-Phong)
- [ ] 4-6 Renderer cleanup (submit / sort / draw)

### Part 5: Advanced
- [ ] 5-1 Framebuffer / Post-processing
- [ ] 5-2 Shadow mapping
- [ ] 5-3 (Optional) ImGui integration
- [ ] 5-4 Retrospective

### After this course (separate courses, not Parts)
- This course ends at 5-4. Each follow-up is planned when it starts; the plan lists them in chapter 9.
- Intended order: Animation, Sound, Physics (order among these three not decided), then DX11, DX12,
  Vulkan (each written raw first, with its own renderer), and last a unified engine with a cross-API interface.

## Current Status
Restarted on 2026-11-16 from a libraries-only baseline: project settings, `include/`, pch files and
`Engine/Enum/InputKeys.h` are kept; `Client/main.cpp` is an empty `main`. The first pass (1-1 to 1-3
plus a Logger skeleton, written 2026-04) is kept at tag `first-pass-2026-04` as an answer key:
`git diff first-pass-2026-04 -- <file>`.

Handouts for 1-1 to 1-6 were all rewritten on 2026-11-16 in one format: from scratch with missions,
function reference cards, worked examples and figures, and no quotes of the first-pass code.
`Docs/Handouts/` holds only the newest version of each PDF; older versions are in `Docs/Handouts/Legacy/`.
On 2026-11-19 all eight handouts (1-1 to 1-7 and 2-1) got the clearer mission format: each mission step
states the task and a "통과" condition, and a last chapter "할 일 목록" spells the missions out as task
lists, with default choices for the lesson's decisions where it has any.
On 2026-12-29 all nine handouts (1-1 to 2-2) were made self-contained (see Working Agreements): wording addressed
to one reader and every reference to the engine folder were removed, and each got the two code chapters.
Chapter and mission numbers of the earlier chapters did not change.
On 2026-12-30 Claud adopted the question-first layout (see Working Agreements) for every handout. Chapter and
mission numbers changed with it, so a handout version below that predates this layout still has the old
chapters (missions with "통과", last chapter "할 일 목록"). All nine were converted on 2026-12-30:
1-1 v7, 1-2 v8, 1-3 v8, 1-4 v6, 1-5 v6, 1-6 v6, 1-7 v6, 2-1 v6, 2-2 v5. The versions before them are in `Legacy/`.

- [x] 1-1 Project setup, window creation, GEngine singleton (handout v7, question-first since 2026-12-30; code at tag `lesson-1-1`,
  2026-11-17. Mission 7 "break it on purpose" and the first-pass comparison were not done)
- [x] 1-2 Game Loop + Delta Time (handout v8, question-first since 2026-12-30; code at tag `lesson-1-2`, 2026-11-17. The 2-second
  color cycle was skipped on purpose: `cbUpdate` takes absolute time from `GEngine::GetElapsedTime()`
  instead of accumulating dt)
- [x] 1-3 Input System (handout v8, question-first since 2026-12-30; code at tag `lesson-1-3`, 2026-11-18; the EKey list in
  `InputKeys.h` is kept, not retyped. Two items the handouts leave for 1-4 are already done:
  `cbSetKey` checks both ends of the key range with `IsValidKey`, and `GEngine::Stop()` exists and
  the client quits on Esc)
- [x] 1-4 Init failure and shutdown handling (handout v6, question-first since 2026-12-30; code at tag `lesson-1-4`, 2026-11-19.
  `Shutdown()` detaches the window's callbacks, then releases the input manager, the window and GLFW
  in that order, and is safe to call twice; a
  failed `Init` calls it before returning. The last cleanup was written by the assistant at Claud's
  request, to learn from the diff: the flag `_is_glfw_initialized`, `Shutdown()` in the failure branches,
  and the error codes `GLFW_InitFailed` / `GLFW_WindowFailed` / `GLAD_Failed`. None of the nine small
  items of section 6.4 (section 6.2 in v6) was done: first-frame dt, dt cap, vsync, an "is the key down" query, `const` on
  the queries, the Release link input. Later handouts may assume some of them)
- [x] 1-5 Logger (handout v6, question-first since 2026-12-30; code at tag `lesson-1-5`, 2026-12-29. Where the code differs from the
  handout: calls go through one macro per category, `LogCore`, `LogGLFW`, `LogInputManager`, `LogLogger`
  and `LogDefault`, each taking `( Level, Message, ... )` with a bare level name such as `Info`, and all of
  them expand to `LOG_THIS`. A category is a `constinit FLogCategory` object, declared with
  `DECLARE_LOG_CATEGORY` and defined with `DEFINE_LOG_CATEGORY`. The call site comes from
  `std::source_location`. `LOG_MIN_LEVEL` with `if constexpr` compiles Trace and Debug out of Release.
  Decided against: a compile-time level per category, and padding the level names to one width. Both
  projects compile with `/utf-8`. Left as is: `Log()` does not read `_is_color_enabled` yet, so color codes
  are written even when the output is not a console, and nothing uses the `Windows` category. The Release
  x64 link input, one of the 1-4 leftovers, was added here)
- [ ] 1-6 Assert and error policy (handout v6, question-first since 2026-12-30: four questions, ten missions,
  four decisions; chapters 10 and 11 are the starting and finished code. v5 in `Legacy/` has the old numbering)
- [ ] 1-7 Files and paths (handout v6, question-first since 2026-12-30; written 2026-11-18, made self-contained 2026-12-29. New declarations: `namespace FileSystem` with
  `Init`, `GetAssetRoot`, `GetAssetPath`, `ReadText`, `ReadBinary` in `Engine/Core/FileSystem.h`)
- [ ] 2-1 OpenGL as a state machine (handout v6, question-first since 2026-12-30, written 2026-11-18, made self-contained 2026-12-29. Names in it are examples:
  `cbGLDebugMessage`, a wrap list in `Docs/WrapList.md`)
- [ ] 2-2 First triangle (handout v5, question-first since 2026-12-30, written 2026-12-27 ahead of time, made self-contained 2026-12-29, before the code reached it. GL behaviour is
  stated from the 4.6 core spec and `glad.h`, the finished code was built with MinGW, not MSVC. Shader sources are string literals; files and
  uniforms stay in 2-4. Ten missions, the last one adds a per-vertex color attribute. Names in it are examples:
  `CompileShader`, `LinkProgram`, `g_triangle_vao`)
- [ ] **Next**: 1-6 with handout v6. Write the bodies yourself. Variable and function names may differ
  from the handouts and the first pass on purpose (renaming is a way to avoid just typing out the
  handout), so do not flag such differences; map the names when reading a later handout. So far:
  `GetMainWindow()` is `GetWindow()`, `SetUpdateCallback` is `SetCallback_Update`,
  `SetFramebufferSizeCallback` is `SetCallback_FramebufferSize`, `_on_update` is `_on_Update`,
  `_current_keys` / `_previous_keys` are `_cur_keys` / `_prev_keys`, and the single `InitErrorCode::Fail`
  is three codes, one per stage. The GLFW error callback is the static `GEngine::SetError`, which
  `GEngine::Init` registers before `glfwInit()`; failures are logged inside the engine, so the client only
  returns the code. `SetCallback_SetError` and the client's `std::cerr` lines are gone since 1-5.
  The code also has `GetDeltaTime()` and a
  static `GetElapsedTime()` that the handouts do not have. The old code-reading handouts in `Legacy/`
  (1-1 v2, 1-2 v2, 1-3 v3) are the commentary to read after each lesson's missions.
- Decided in 1-3: the key callback stays a static member of `MInputManager` and reaches the arrays
  through the engine stored in the window user pointer, as the handout has it. This makes the engine
  and the input manager know each other (in the `.cpp` files only). The alternative, a callback owned by
  the engine that forwards to the input manager, is left for 3-2.
- Deferred on purpose: drawing while the window is being resized. The loop stalls inside
  `glfwPollEvents()` during a resize drag; the fix is a window refresh callback plus a separate
  "one frame" function. No handout covers it. Revisit at 3-2, when window code is split from `GEngine`.
- `Client/Client.vcxproj` references the Engine project, so building Client rebuilds `ClaudGL.lib`
  first. Before that reference existed, running Client linked a stale library.
- `lib/Debug/x64/glfw3.lib` and `lib/x64/glfw3.lib` (the same file) are tracked in git, added with
  `git add -f` because `.gitignore` skips `x64/` folders. Everything else under `lib/` stays untracked.

## Notes
- GLM works with all APIs (OpenGL, DX, Vulkan) - just change #defines
- Vulkan: GLM_FORCE_DEPTH_ZERO_TO_ONE
- DirectX: GLM_FORCE_LEFT_HANDED, GLM_FORCE_DEPTH_ZERO_TO_ONE
- glfwGetTime() returns double, cast to float for game logic (GPU is float-optimized)

## Project Structure
```
ClaudGL_Engine/
├── Engine/          # Static library (.lib)
│   ├── Core/
│   │   ├── EngineCore.h/cpp
│   │   ├── InputManager.h/cpp
│   │   └── Keys.h
│   └── pch.h/cpp (framework.h)
├── Client/          # Executable (.exe)
│   └── main.cpp
├── include/         # External headers (GLAD, GLFW, GLM)
└── lib/             # External libraries
```
