# scripts/run_server.ps1
# اسکریپت ساده برای راه‌اندازی محیط توسعه و اجرای سرور Django.
# 1️⃣ استفاده از virtual environment موجود یا ایجاد آن
# 2️⃣ نصب بسته‌های مورد نیاز
# 3️⃣ اعمال migrations
# 4️⃣ اجرای سرور بر روی پورت 8000

Set-Location "C:/Users/ASUS/Desktop/my project/empire_of_nations"

# ایجاد virtual environment اگر موجود نیست
if (-Not (Test-Path -Path .\venv)) {
    Write-Host "در حال ساخت virtual environment..."
    python -m venv venv
}
# فعال‌سازی
.\venv\Scripts\Activate.ps1

# نصب وابستگی‌ها
Write-Host "نصب بسته‌های Python..."
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt

# اعمال migrations
Write-Host "در حال اعمال migrations..."
python backend\manage.py migrate

# اجرای سرور
Write-Host "در حال راه‌اندازی سرور Django..."
python backend\manage.py runserver 0.0.0.0:8000
