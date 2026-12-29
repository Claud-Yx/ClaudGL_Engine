@echo off
rem Builds the log viewer and the LogDigest tool into the "publish" folder next to this file.
rem Put this file in Tools\LogViewer and double-click it, or run it from a terminal.
rem
rem Usage: build.bat [pull] [run] [nopause]
rem   pull     update the repository first with "git pull --ff-only"
rem   run      start the viewer when the build succeeds
rem   nopause  do not wait for a key at the end (for use from other scripts)
rem
rem Needs the .NET 10 SDK. The result runs on any PC that has the .NET 10 Desktop Runtime.
setlocal EnableExtensions

set "ROOT=%~dp0"
set "OUT=%ROOT%publish"
set "DO_PULL="
set "DO_RUN="
set "DO_PAUSE=1"
set "RESULT=1"

:args
if "%~1"=="" goto args_done
if /i "%~1"=="pull" (set "DO_PULL=1" & goto next_arg)
if /i "%~1"=="run" (set "DO_RUN=1" & goto next_arg)
if /i "%~1"=="nopause" (set "DO_PAUSE=" & goto next_arg)
echo Unknown option: %~1
echo Usage: %~nx0 [pull] [run] [nopause]
goto finish
:next_arg
shift
goto args
:args_done

pushd "%ROOT%"
if errorlevel 1 goto finish

if not exist "LogViewer\LogViewer.csproj" goto no_project

rem An SDK of version 10 or newer can build the projects.
set "SDK_OK="
for /f "tokens=1 delims=." %%v in ('dotnet --list-sdks 2^>nul') do if %%v GEQ 10 set "SDK_OK=1"
if not defined SDK_OK goto no_sdk

if not defined DO_PULL goto check_lock
echo === Updating the repository ===
call git -C "%ROOT%." pull --ff-only
if errorlevel 1 goto pull_failed
echo.
rem The pull may have replaced this file, so start it again from the top without "pull".
popd
set "NEXT_ARGS="
if defined DO_RUN set "NEXT_ARGS=run"
if not defined DO_PAUSE set "NEXT_ARGS=%NEXT_ARGS% nopause"
"%~f0" %NEXT_ARGS%

rem A running viewer keeps its exe open, and the build cannot replace it then.
:check_lock
if not exist "%OUT%\LogViewer.exe" goto build
2>nul ( >>"%OUT%\LogViewer.exe" (call ) ) && goto build
if not defined DO_PAUSE goto locked
echo The viewer in the publish folder seems to be running.
echo Close it, then press a key to go on. Close this window to cancel.
pause >nul
echo.

:build
echo === Building the viewer ===
call dotnet publish "LogViewer" -c Release -r win-x64 --no-self-contained -p:PublishSingleFile=true -o "publish" --nologo
if errorlevel 1 goto build_failed
if not exist "LogViewer.Cli\" goto built
echo.
echo === Building LogDigest ===
call dotnet publish "LogViewer.Cli" -c Release -r win-x64 --no-self-contained -p:PublishSingleFile=true -o "publish\cli" --nologo
if errorlevel 1 goto build_failed

:built
if not exist "%OUT%\LogViewer.exe" goto build_failed
echo.
echo === Done ===
for %%f in ("%OUT%\LogViewer.exe") do echo   Viewer : %%~ff
if exist "%OUT%\cli\" pushd "%OUT%\cli" && (for %%f in (*.exe) do echo   Tool   : %%~ff) & popd
set "RESULT=0"
if defined DO_RUN start "" "%OUT%\LogViewer.exe"
goto finish

:no_project
echo LogViewer\LogViewer.csproj was not found next to this file.
echo Put %~nx0 in the Tools\LogViewer folder of the repository.
goto finish

:no_sdk
echo The .NET 10 SDK was not found. Either it is not installed or "dotnet" is not on PATH.
echo Download: https://dotnet.microsoft.com/download/dotnet/10.0
goto finish

:pull_failed
echo.
echo "git pull --ff-only" failed, so nothing was built. See the message above.
goto finish

:locked
echo The viewer in the publish folder is running, so it cannot be replaced. Close it and run this again.
goto finish

:build_failed
echo.
echo The build failed. See the messages above.
echo If they say that a file is being used by another process, close the viewer and run this again.
goto finish

:finish
popd 2>nul
if defined DO_PAUSE pause
endlocal & exit /b %RESULT%
