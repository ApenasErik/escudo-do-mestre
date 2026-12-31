#!/usr/bin/env bash
# Compila o APK do Escudo do Mestre sem Gradle: aapt2 + javac + d8 + zipalign + apksigner.
# Requer JDK 17 e Android SDK (platforms;android-34, build-tools;34.0.0).
# A senha da chave vem da variável de ambiente ESCUDO_KEYSTORE_PASS —
# nunca fica escrita neste script nem no repositório.
# Uso: JAVA_HOME=... ANDROID_HOME=... ESCUDO_KEYSTORE_PASS=... ./compilar-apk.sh
set -euo pipefail
cd "$(dirname "$0")"

JAVA_HOME="${JAVA_HOME:?defina JAVA_HOME (JDK 17)}"
ANDROID_HOME="${ANDROID_HOME:?defina ANDROID_HOME}"
ESCUDO_KEYSTORE_PASS="${ESCUDO_KEYSTORE_PASS:?defina ESCUDO_KEYSTORE_PASS (senha da chave de assinatura)}"
export PATH="$JAVA_HOME/bin:$PATH"
BT="$ANDROID_HOME/build-tools/34.0.0"
JAR="$ANDROID_HOME/platforms/android-34/android.jar"
SAIDA="Escudo-do-Mestre-3.2.1.apk"
rm -rf build && mkdir -p build/res build/classes
"$BT/aapt2" compile --dir app/src/main/res -o build/res.zip
"$BT/aapt2" link -o build/base.apk -I "$JAR" --manifest app/src/main/AndroidManifest.xml \
  -A app/src/main/assets build/res.zip
"$JAVA_HOME/bin/javac" -encoding UTF-8 -source 8 -target 8 -bootclasspath "$JAR" -d build/classes \
  $(find app/src/main/java -name '*.java')
"$BT/d8" --lib "$JAR" --output build $(find build/classes -name '*.class')
cd build && zip -q base.apk classes.dex && cd ..
"$BT/zipalign" -f 4 build/base.apk build/alinhado.apk
CHAVE="${ESCUDO_KEYSTORE:-escudo-release.keystore}"
if [ ! -f "$CHAVE" ]; then
  "$JAVA_HOME/bin/keytool" -genkeypair -keystore "$CHAVE" -alias escudo \
    -keyalg RSA -keysize 2048 -validity 10000 \
    -storepass "$ESCUDO_KEYSTORE_PASS" -keypass "$ESCUDO_KEYSTORE_PASS" \
    -dname "CN=Apenas Erik, O=Escudo do Mestre, C=BR"
fi
"$BT/apksigner" sign --ks "$CHAVE" \
  --ks-pass "pass:$ESCUDO_KEYSTORE_PASS" \
  --key-pass "pass:$ESCUDO_KEYSTORE_PASS" --out "$SAIDA" build/alinhado.apk
"$BT/apksigner" verify --verbose --print-certs "$SAIDA" | head -12
ls -la "$SAIDA"
