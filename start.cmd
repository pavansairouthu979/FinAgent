@echo off
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv
call .venv\Scripts\activate.bat || exit /b 1
python -m pip install -r requirements.txt || exit /b 1
if not exist frontend\dist\index.html (
 pushd frontend
 call npm ci --legacy-peer-deps || exit /b 1
 call npm run build || exit /b 1
 popd
)
python setup_demo.py || exit /b 1
python run_local.py
