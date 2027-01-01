#!/usr/bin/env bash
# بناء برنامج سطح المكتب (EXE) لبندوز — يشغّل build_app.py الأول عشان الصفحة تبقى محدثة.
# الناتج: dist/Daleeli.exe
set -e
cd "$(dirname "$0")/.."
python build_app.py
python desktop/make_icon.py
APP_WIN=$(python -c "import os;print(os.path.abspath('app'))")
ICON_WIN=$(python -c "import os;print(os.path.abspath('desktop/icon.ico'))")
python -m PyInstaller --noconfirm --clean --onefile --windowed \
  --name "Daleeli" \
  --icon "$ICON_WIN" \
  --add-data "$APP_WIN;app" \
  --distpath "dist" --workpath "build" --specpath "build" \
  desktop/app.py
echo "EXE done: dist/Daleeli.exe"
