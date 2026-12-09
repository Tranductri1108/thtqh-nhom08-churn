@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Dang cai thu vien (chi lan dau)...
python -m pip install -q -r requirements.txt
echo Dang mo dashboard tai http://localhost:8501 ...
python -m streamlit run app.py
pause
