package ru.glika.vpn

import android.app.Application

class App : Application() {
    override fun onCreate() {
        super.onCreate()
        Store.init(this)
        Vpn.init(this)
    }
}
