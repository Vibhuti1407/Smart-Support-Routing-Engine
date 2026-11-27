@echo off
cd /d "D:\MSc DS P2"

REM If you use a virtual environment inside D:\MSc DS P2, uncomment the matching line below:
REM call venv\Scripts\activate.bat
REM call .venv\Scripts\activate.bat

set GMAIL_USER=your_project_email@gmail.com
set GMAIL_PASS=your_16_char_gmail_app_password
set POLL_INTERVAL_SECONDS=300
set USE_MOCK_FALLBACK=false

start "AI Routing - Gmail Worker" cmd /k python -m services.gmail_fetcher_new
start "AI Routing - Streamlit App" cmd /k streamlit run app\main.py

echo Started Gmail background fetcher and Streamlit app from D:\MSc DS P2.