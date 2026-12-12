@echo off
setlocal
pushd "%~dp0viewer"
if not exist "..\model\jade.glb" (
  echo Le modele est absent. Consulter README.md pour le reconstruire.
  pause
  exit /b 1
)
if not exist "node_modules\three\build\three.module.js" (
  call npm.cmd ci --cache D:\Codex\caches\npm --ignore-scripts --no-audit --no-fund
  if errorlevel 1 (
    pause
    exit /b 1
  )
)
python ouvrir.py
if errorlevel 1 pause
popd
