@echo off
cd /d "%~dp0"
py -m pip install -r requirements.txt || goto fail
cd server
py manage.py migrate || goto fail
py manage.py seed || goto fail
start http://127.0.0.1:8000/
py manage.py runserver
:fail
pause
