plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

val ksPath: String? = System.getenv("KEYSTORE_PATH")
val ksPass: String? = System.getenv("KEYSTORE_PASSWORD")

android {
    namespace = "ru.glika.vpn"
    compileSdk = 35
    // один код на Family и Kids (../fam/src), вид — общий с VPN-приложением
    sourceSets.getByName("main").java.srcDirs("../shared/src", "../fam/src")
    sourceSets.getByName("main").res.srcDirs("../app/src/main/res", "../fam/res", "src/main/res")

    defaultConfig {
        applicationId = "ru.glika.family"
        minSdk = 24
        targetSdk = 35
        versionCode = (System.getenv("CI_PIPELINE_IID") ?: "1").toInt()
        versionName = "1.0." + (System.getenv("CI_PIPELINE_IID") ?: "0")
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
}
