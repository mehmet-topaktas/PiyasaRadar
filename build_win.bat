@echo off
echo PyInstaller yükleniyor...
pip install pyinstaller

echo Temizlik...
rmdir /s /q build dist

echo Paket oluşturuluyor...
pyinstaller --name "PiyasaRadar" --windowed --onefile --add-data "ui;ui" --hidden-import=PyQt5 --hidden-import=pandas main.py

echo Bitti! dist\PiyasaRadar.exe dosyasına bak.
pause