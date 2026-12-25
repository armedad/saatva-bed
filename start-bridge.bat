@echo off
cd /d "%~dp0"
"C:\Users\chee\projects\.venv\Scripts\python.exe" "..\twilio-lookup-mcp\main.py" --config mcp-libraries.example.json --id saatva-bed
