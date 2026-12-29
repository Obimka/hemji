@echo off
rem Lance Hemji : met le jeu a jour, ouvre le site, puis la partie.
chcp 65001 >nul
title Hemji
cd /d "%~dp0.."
set PYTHONUTF8=1
set "PATH=%USERPROFILE%\.local\bin;%LOCALAPPDATA%\Programs\Python\Python312;%ProgramFiles%\Python312;%ProgramFiles%\Git\cmd;%PATH%"

where python >nul 2>&1 || (echo Python est introuvable : relancez l'installation de Hemji. & pause & exit /b 1)
where claude >nul 2>&1 || (echo Claude Code est introuvable : relancez l'installation de Hemji. & pause & exit /b 1)

git pull --ff-only -q >nul 2>&1 || echo (Mise a jour impossible pour l'instant : on joue avec la version actuelle.)

rem Le site, dans une fenetre reduite, puis le navigateur quand il repond.
curl -s -o nul http://127.0.0.1:8765/api/etat || start "Site de Hemji" /min python site\serveur.py
for /l %%i in (1,1,15) do (
  curl -s -o nul http://127.0.0.1:8765/api/etat && goto site
  timeout /t 1 /nobreak >nul
)
echo Le site ne repond pas : Hemji le relancera au besoin.
:site
start "" http://127.0.0.1:8765

claude --agent hemji
if errorlevel 1 pause
