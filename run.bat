@echo off
rem edu-video-forge run helper for Windows cmd. Passes everything to run.ps1.
rem   run.bat setup | doctor | new-lesson ... | render <lesson> | manual <lesson> | assist <lesson>
rem   run.bat gallery [subject] | ypp <lesson> | capcut <lesson> | demo | test
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run.ps1" %*
exit /b %ERRORLEVEL%
