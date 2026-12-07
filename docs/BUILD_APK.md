# KIKSMA AI VIDEO STUDIO MOBILE — Android APK & AAB Build Guide

## 1. Prerequisites
- **Flutter SDK**: 3.24+ (`flutter doctor` passing Android toolchain)
- **Android SDK**: API 34 (`compileSdk = 34`, `minSdk = 26` / Android 8.0+)
- **Java**: OpenJDK 17
- **NDK**: `26.1.10909125` (configured in `mobile/android/app/build.gradle` for `arm64-v8a`, `armeabi-v7a`, `x86_64`)

## 2. Generate Release Keystore (One-Time)
```powershell
cd c:\Users\MMO\Downloads\ROUTER\kiksma_ai_video_studio_mobile\mobile\android
mkdir keystore
keytool -genkey -v -keystore keystore\kiksma-release.jks -keyalg RSA -keysize 2048 -validity 10000 -alias kiksma-release
copy key.properties.example key.properties
# Edit key.properties with your keystore passwords
```

## 3. Fetch Dependencies & Verify
```powershell
cd c:\Users\MMO\Downloads\ROUTER\kiksma_ai_video_studio_mobile\mobile
flutter pub get
flutter analyze
flutter test
```

## 4. Build Targets

### Development APK
```powershell
flutter build apk --debug
# Output: build\app\outputs\flutter-apk\app-debug.apk
```

### Release APK
```powershell
flutter build apk --release
# Output: build\app\outputs\flutter-apk\app-release.apk
```

### Split-per-ABI Release APK (Recommended for ARM64 distribution)
```powershell
flutter build apk --release --split-per-abi
# Output: build\app\outputs\flutter-apk\app-arm64-v8a-release.apk
```

### Android App Bundle (Google Play)
```powershell
flutter build appbundle --release
# Output: build\app\outputs\bundle\release\app-release.aab
```
