plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "hr.nifurdi.printerhub"
    compileSdk = 34

    signingConfigs {
        create("shared") {
            storeFile = file("../keystore/printerhub.jks")
            storePassword = "printerhub"
            keyAlias = "printerhub"
            keyPassword = "printerhub"
        }
    }

    buildTypes {
        getByName("debug") {
            signingConfig = signingConfigs.getByName("shared")
        }
    }

    defaultConfig {
        applicationId = "hr.nifurdi.printerhub"
        minSdk = 24
        targetSdk = 34
        versionCode = 2
        versionName = "1.0.1"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}
