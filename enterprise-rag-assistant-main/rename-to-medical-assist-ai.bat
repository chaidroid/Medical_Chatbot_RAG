@echo off
REM Close Cursor/Streamlit, then run from Repos_51 parent folder:
cd /d "%~dp0\.."
if exist medical-assist-ai (
  echo Folder medical-assist-ai already exists.
  exit /b 1
)
ren enterprise-rag-assistant-main medical-assist-ai
echo Renamed to medical-assist-ai
