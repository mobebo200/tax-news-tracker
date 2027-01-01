#!/usr/bin/env bash
# تنزيل تجهيز أدوات بناء APK (JDK 17 + Android SDK) في مجلد مؤقت — مرة واحدة.
# بعدها: bash android/build_apk.sh
set -e
TV="${TAXAPK_TOOLS:-$TEMP/taxapk}"
mkdir -p "$TV"
cd "$TV"

if [ ! -d "$TV/jdk" ]; then
  echo "== downloading JDK 17 =="
  curl -sL -o jdk.zip "https://api.adoptium.net/v3/binary/latest/17/ga/windows/x64/jdk/hotspot/normal/eclipse"
  python - <<'EOF'
import zipfile, os, shutil
tv = os.environ["TEMP"] + "/taxapk"
with zipfile.ZipFile(tv + "/jdk.zip") as z:
    z.extractall(tv)
for n in os.listdir(tv):
    if n.startswith("jdk-") and os.path.isdir(os.path.join(tv, n)):
        dst = os.path.join(tv, "jdk")
        if os.path.exists(dst):
            shutil.rmtree(dst)
        os.rename(os.path.join(tv, n), dst)
EOF
fi

if [ ! -d "$TV/sdk/cmdline-tools/latest" ]; then
  echo "== downloading Android cmdline-tools =="
  curl -sL -o cmdline-tools.zip "https://dl.google.com/android/repository/commandlinetools-win-11076708_latest.zip"
  python - <<'EOF'
import zipfile, os, shutil
tv = os.environ["TEMP"] + "/taxapk"
clt = os.path.join(tv, "sdk", "cmdline-tools", "latest")
os.makedirs(clt, exist_ok=True)
with zipfile.ZipFile(tv + "/cmdline-tools.zip") as z:
    z.extractall(os.path.join(tv, "sdk", "cmdline-tools", "_tmp"))
src = os.path.join(tv, "sdk", "cmdline-tools", "_tmp", "cmdline-tools")
for n in os.listdir(src):
    shutil.move(os.path.join(src, n), os.path.join(clt, n))
EOF
fi

export JAVA_HOME="$TV/jdk"
export PATH="$JAVA_HOME/bin:$PATH"
SM="$TV/sdk/cmdline-tools/latest/bin/sdkmanager.bat"
if [ ! -d "$TV/sdk/platforms/android-35" ] || [ ! -d "$TV/sdk/build-tools/35.0.0" ]; then
  echo "== installing SDK packages =="
  printf 'y\ny\ny\ny\ny\ny\ny\ny\ny\ny\n' | MSYS2_ARG_CONV_EXCL='*' "$SM" --sdk_root="$(cygpath -w "$TV/sdk")" --licenses > /dev/null 2>&1 || true
  MSYS2_ARG_CONV_EXCL='*' "$SM" --sdk_root="$(cygpath -w "$TV/sdk")" "platforms;android-35" "build-tools;35.0.0"
fi
echo "Tools ready in: $TV"
