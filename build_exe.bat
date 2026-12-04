@echo off
rem Сборка исполняемого файла СМИБ-Витте.exe (Windows, Python 3.12+)
python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt
pyinstaller --noconfirm --windowed --name "SMIB-Vitte" --add-data "db;db" main.py
echo Готово: dist\SMIB-Vitte\SMIB-Vitte.exe
pause
