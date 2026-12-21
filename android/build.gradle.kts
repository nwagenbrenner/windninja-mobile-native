plugins {
    id("com.android.application") version "8.7.3"
    id("org.jetbrains.kotlin.android") version "2.0.21"
}
android {
    namespace = "com.nwagenbrenner.windninja"
    compileSdk = 35
    defaultConfig { minSdk = 29; targetSdk = 35; versionCode = 1; versionName = "0.1" }
}
