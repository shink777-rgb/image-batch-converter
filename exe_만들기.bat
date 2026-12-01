@echo off
cd /d "%~dp0"
title 이미지 일괄 변환기 - exe 빌드 (SHINK777)

python --version >nul 2>&1
if errorlevel 1 goto NOPY

if not exist image_batch_converter.py goto NOSRC

echo ==================================================
echo  exe 빌드에 필요한 라이브러리를 설치합니다.
echo   - pillow, pillow-heif, pyinstaller
echo ==================================================
set /p ANS=설치하고 빌드를 진행할까요? [Y/N] :
if /i not "%ANS%"=="Y" goto CANCEL

python -m pip install --upgrade pillow pillow-heif pyinstaller
if errorlevel 1 goto FAIL

echo.
echo exe 빌드 중... (1~3분 소요)
python -m PyInstaller --noconfirm --clean --onefile --noconsole ^
  --name ImageBatchConverter ^
  --collect-all pillow_heif ^
  image_batch_converter.py
if errorlevel 1 goto FAIL

rmdir /s /q build >nul 2>&1
del /q ImageBatchConverter.spec >nul 2>&1

echo.
echo ==================================================
echo  완료!  dist\ImageBatchConverter.exe
echo  이 exe 하나만 복사하면 Python 없는 PC에서도 실행됩니다.
echo ==================================================
explorer dist
pause
exit /b

:NOPY
echo [!] 빌드하는 PC에는 Python이 한 번 필요합니다. python.org 에서 설치하세요.
echo     (설치 시 "Add python.exe to PATH" 체크)
pause
exit /b

:NOSRC
echo [!] image_batch_converter.py 가 같은 폴더에 없습니다.
pause
exit /b

:CANCEL
echo 취소했습니다.
pause
exit /b

:FAIL
echo [!] 빌드 중 오류가 발생했습니다. 위 메시지를 확인하세요.
pause
