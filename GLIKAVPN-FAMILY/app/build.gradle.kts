plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

val ksPath: String? = System.getenv("KEYSTORE_PATH")
val ksPass: String? = System.getenv("KEYSTORE_PASSWORD")

android {
    namespace = "ru.glika.vpn"
    compileSdk = 35
    // общий вид (цвета, карточки, «матрица») с Family и Kids
    sourceSets.getByName("main").java.srcDir("../shared/src")

    defaultConfig {
        applicationId = "ru.glika.vpn"
        minSdk = 24
        targetSdk = 35
        // больше, чем у прежнего приложения на базе Amnezia (2194), чтобы ставилось поверх него
        versionCode = 3000 + (System.getenv("CI_PIPELINE_IID") ?: "1").toInt()
        versionName = "0.1." + (System.getenv("CI_PIPELINE_IID") ?: "0")
        ndk { abiFilters += listOf("arm64-v8a", "armeabi-v7a") }
    }

    signingConfigs {
        if (ksPath != null && ksPass != null) {
            create("glika") {
                storeFile = file(ksPath)
                storePassword = ksPass
                keyAlias = "glika"
                keyPassword = ksPass
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = if (ksPath != null && ksPass != null)
                signingConfigs.getByName("glika") else signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    packaging { jniLibs.useLegacyPackaging = true }
}

kotlin {
    compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17) }
}

configurations.all {
    resolutionStrategy {
        force("androidx.core:core:1.13.1", "androidx.core:core-ktx:1.13.1")
    }
}

dependencies {
    implementation("com.zaneschepke:amneziawg-android:2.3.7")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("com.journeyapps:zxing-android-embedded:4.3.0")
    implementation("com.google.zxing:core:3.5.3")
}
