#!/usr/bin/env bash
# بناء APK يدوي (من غير Gradle) — يحتاج JDK 17 + Android SDK (platforms;android-35 + build-tools;35.0.0).
# الاستخدام: bash android/build_apk.sh
# الناتج: apk/Daleeli.apk
set -e
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
TV="${TAXAPK_TOOLS:-$TEMP/taxapk}"
JDK="$TV/jdk"
SDK="$TV/sdk"
BT="$SDK/build-tools/35.0.0"
PLAT="$SDK/platforms/android-35/android.jar"
OUT="apk"
B="$ROOT/build/android"
KS="$ROOT/android/daleeli.keystore"

export JAVA_HOME="$JDK"
export PATH="$JDK/bin:$PATH"

rm -rf "$B"
mkdir -p "$B/gen" "$B/classes" "$B/dex" "$OUT"

echo "== aapt2 compile =="
"$BT/aapt2.exe" compile --dir "$ROOT/android/res" -o "$B/res.zip"

echo "== aapt2 link =="
"$BT/aapt2.exe" link \
  -o "$B/base.apk" \
  -I "$PLAT" \
  --manifest "$ROOT/android/AndroidManifest.xml" \
  --java "$B/gen" \
  --min-sdk-version 24 --target-sdk-version 35 \
  "$B/res.zip"

echo "== javac =="
javac --release 11 -cp "$PLAT" -d "$B/classes" \
  "$ROOT/android/src/eg/daleeli/app/MainActivity.java" \
  "$B/gen/eg/daleeli/app/R.java"

echo "== d8 =="
CLASSES=$(find "$B/classes" -name "*.class" | tr '\n' ' ')
"$BT/d8.bat" --release --lib "$PLAT" --min-api 24 --output "$B/dex" $CLASSES

echo "== package =="
cp "$B/base.apk" "$B/unsigned.apk"
python - "$B/unsigned.apk" "$B/dex/classes.dex" <<'EOF'
import sys, zipfile
apk, dex = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(apk, "a", zipfile.ZIP_DEFLATED) as z:
    z.write(dex, "classes.dex")
print("added classes.dex")
EOF
"$BT/zipalign.exe" -f 4 "$B/unsigned.apk" "$B/aligned.apk"

if [ ! -f "$KS" ]; then
  echo "== keystore =="
  keytool -genkeypair -keystore "$KS" -alias daleeli -keyalg RSA -keysize 2048 \
    -validity 10000 -storepass daleeli2027 -keypass daleeli2027 \
    -dname "CN=Daleeli, O=Daleeli, C=EG"
fi

echo "== sign =="
"$BT/apksigner.bat" sign --ks "$KS" --ks-key-alias daleeli \
  --ks-pass pass:daleeli2027 --key-pass pass:daleeli2027 \
  --out "$OUT/Daleeli.apk" "$B/aligned.apk"
"$BT/apksigner.bat" verify --print-certs "$OUT/Daleeli.apk" | head -3
ls -la "$OUT/Daleeli.apk"
echo "APK done: apk/Daleeli.apk"
