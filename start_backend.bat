@echo off
cd /d "C:\Users\ASUS\Desktop\my project\empire_of_nations\backend"
"C:\Users\ASUS\Desktop\my project\empire_of_nations\backend\venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
