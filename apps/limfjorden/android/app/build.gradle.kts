plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "hr.nifurdi.limfjorden"
    compileSdk = 34

    signingConfigs {
        create("shared") {
            storeFile = file("../../keystore/limfjorden.jks")
            storePassword = "limfjorden"
            keyAlias = "limfjorden"
            keyPassword = "limfjorden"
        }
    }

    buildTypes {
        getByName("debug") {
            signingConfig = signingConfigs.getByName("shared")
        }
    }

    defaultConfig {
        applicationId = "hr.nifurdi.limfjorden"
        minSdk = 24
        targetSdk = 34
        versionCode = 6
        versionName = "1.0.5"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    implementation("androidx.webkit:webkit:1.11.0")
}
