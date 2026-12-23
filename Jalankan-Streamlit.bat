@echo off
setlocal
cd /d "%~dp0"
if not exist "ui\app.py" goto folder
if not exist "requirements-streamlit.txt" goto folder
set "PY=%CD%\.venv\Scripts\python.exe"
if exist "%PY%" goto check
set "PY=%USERPROFILE%\rsbp-env\Scripts\python.exe"
if exist "%PY%" goto check
echo Menyiapkan lingkungan Python di "%USERPROFILE%\rsbp-env"...
py -3.12 -m venv "%USERPROFILE%\rsbp-env" 2>nul
if exist "%PY%" goto check
py -3.11 -m venv "%USERPROFILE%\rsbp-env" 2>nul
if exist "%PY%" goto check
python -m venv "%USERPROFILE%\rsbp-env"
if not exist "%PY%" goto missing
:check
"%PY%" -c "import sys; assert sys.version_info[:2] >= (3,11)"
if errorlevel 1 goto missing
"%PY%" -c "import streamlit, networkx, pyvis, graphviz, neo4j; from packaging.version import Version; assert Version('1.55') <= Version(streamlit.__version__) < Version('2')" >nul 2>&1
if not errorlevel 1 goto run
echo Memasang pustaka aplikasi. Sambungan internet diperlukan pada pemasangan pertama.
"%PY%" -m pip install -r requirements-streamlit.txt
if errorlevel 1 goto deps
:run
echo Aplikasi akan terbuka di peramban. Biarkan jendela ini terbuka selama digunakan.
echo Jika tab belum muncul, buka Local URL yang tertera di bawah.
"%PY%" -m streamlit run ui/app.py --server.address=127.0.0.1 --browser.serverAddress=localhost
if errorlevel 1 goto fail
exit /b 0
:folder
echo Ekstrak semua isi ZIP dahulu. Simpan berkas ini di folder yang berisi ui dan requirements-streamlit.txt.
goto fail
:missing
echo Gunakan Python 3.12. Pastikan lingkungan Python aktif dan dapat dipanggil.
goto fail
:deps
echo Pemasangan belum berhasil. Periksa internet dan pesan pip di atas.
:fail
pause
exit /b 1
