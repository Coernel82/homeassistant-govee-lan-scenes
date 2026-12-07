@echo off
rem Runs the pure core test suite (no Home Assistant needed).
setlocal
set "ROOT=%~dp0.."
py -3.12 -B -m pytest "%ROOT%\tests\core" -p no:cacheprovider %*
exit /b %ERRORLEVEL%
