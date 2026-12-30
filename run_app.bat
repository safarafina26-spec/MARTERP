@echo off
echo Menjalankan MATERP (Madura Tobacco ERP) di http://127.0.0.1:8000 ...
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
pause
