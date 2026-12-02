@echo off
setlocal
cd /d "%~dp0"

set "NODE_HOME=%~dp0.tools\node-v26.14.0-win-x64"
set "PATH=%NODE_HOME%;%PATH%"

if not exist "%NODE_HOME%\node.exe" (
  echo Node.js was not found in .tools\node-v26.14.0-win-x64.
  pause
  exit /b 1
)

python --version
if errorlevel 1 (
  echo Python 3.11 or later is required.
  pause
  exit /b 1
)

python -m pip install -r "api_python\requirements.txt"
if errorlevel 1 goto failed

if not exist "%~dp0node_modules" (
  echo Installing root dependencies...
  call npm install
  if errorlevel 1 goto failed
)

if not exist "%~dp0web\node_modules" (
  echo Installing web dependencies...
  call npm install --prefix web
  if errorlevel 1 goto failed
)

call npm run dev
exit /b %errorlevel%

:failed
echo.
echo Setup failed. Review the error output above.
pause
exit /b 1
