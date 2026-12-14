#!/bin/bash
# Piyasa Radar - macOS Build Script

echo "PyInstaller yükleniyor..."
pip3 install pyinstaller

echo "Temizlik..."
rm -rf build dist

echo "Paket oluşturuluyor..."
pyinstaller \
  --name "PiyasaRadar" \
  --windowed \
  --onefile \
  --icon=none \
  --add-data "ui:ui" \
  --hidden-import=PyQt5 \
  --hidden-import=pandas \
  main.py

echo "Bitti! dist/PiyasaRadar.app klasörüne bak."