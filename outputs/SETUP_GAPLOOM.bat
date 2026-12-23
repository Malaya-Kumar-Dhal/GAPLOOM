@echo off
setlocal
cd /d "%~dp0.."
python -m venv .venv
if errorlevel 1 exit /b 1
if not exist vendor\PIL (
  .venv\Scripts\python.exe -m pip install --target vendor -r requirements-optional.txt
  if errorlevel 1 exit /b 1
)
if not exist "C:\Program Files\Tesseract-OCR\tesseract.exe" (
  winget install --id UB-Mannheim.TesseractOCR --exact --source winget --accept-package-agreements --accept-source-agreements --silent
  if errorlevel 1 echo Tesseract installation failed. Set GAPLOOM_TESSERACT to its executable path after manual installation.
)
echo GAPLOOM setup complete.
