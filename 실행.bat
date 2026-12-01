@echo off
cd /d "%~dp0"

python --version >nul 2>&1
if errorlevel 1 goto NOPY

python -c "import PIL, pillow_heif" >nul 2>&1
if not errorlevel 1 goto RUN

echo 필요한 라이브러리(pillow, pillow-heif)가 없습니다.
set /p ANS=지금 설치할까요? [Y/N] :
if /i not "%ANS%"=="Y" goto SKIP
python -m pip install pillow pillow-heif
goto RUN

:SKIP
echo 설치하지 않고 실행합니다. HEIC 변환은 동작하지 않습니다.
timeout /t 2 >nul

:RUN
start "" pythonw image_batch_converter.py
exit /b

:NOPY
echo [!] Python이 설치되어 있지 않습니다. python.org 에서 설치 후 다시 실행하세요.
pause
