@echo off
cd /d "%~dp0"
python -c "import bs4, ctranslate2, sentencepiece" 2>nul
if errorlevel 1 python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
if not exist models\opus-en-tr\model.bin python setup_model.py
if errorlevel 1 exit /b 1
echo http://127.0.0.1:8765/
python server.py
