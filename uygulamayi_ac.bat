@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\streamlit.exe" (
    echo [HATA] .venv\Scripts\streamlit.exe bulunamadi.
    echo Lutfen once kurulumu calistirin:
    echo   python -m venv .venv
    echo   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

if not exist "%USERPROFILE%\.streamlit\credentials.toml" (
    if not exist "%USERPROFILE%\.streamlit" mkdir "%USERPROFILE%\.streamlit"
    (
        echo [general]
        echo email = ""
    ) > "%USERPROFILE%\.streamlit\credentials.toml"
)

echo Sigorta Fiyatlandirma ve BI Platformu baslatiliyor...
echo Tarayici otomatik acilmazsa: http://localhost:8501
echo Kapatmak icin bu pencerede Ctrl+C tuslarina basin.
echo.

".venv\Scripts\streamlit.exe" run app\streamlit_app.py --browser.gatherUsageStats false --server.headless false --server.port 8501

if errorlevel 1 (
    echo.
    echo [HATA] Uygulama beklenmedik sekilde kapandi.
    pause
)
