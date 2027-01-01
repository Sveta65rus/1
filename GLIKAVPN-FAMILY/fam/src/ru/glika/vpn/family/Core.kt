package ru.glika.vpn.family

import android.app.Application
import android.content.Context
import android.content.SharedPreferences
import android.net.VpnService
import android.os.Handler
import android.os.Looper
import org.amnezia.awg.backend.AbstractBackend
import org.amnezia.awg.backend.GoBackend
import org.amnezia.awg.backend.NoopTunnelActionHandler
import org.amnezia.awg.backend.Tunnel
import org.amnezia.awg.config.Config
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.net.HttpURLConnection
import java.net.URL
import kotlin.concurrent.thread
import ru.glika.vpn.R

const val API_URL = "https://glika.ru/family/api"
const val SUPPORT_MAIL = "glika3190@gmail.com"
const val SITE_URL = "https://glika.ru"
const val BOT_URL = "https://t.me/NetbezGranicbot"
private val PORTS = listOf(5000, 500, 123)

class FamilyApp : Application() {
    override fun onCreate() {
        super.onCreate()
        Session.init(this)
        Vpn.init(this)
    }
}

/** Вход и последние данные с сервера (чтобы подключаться и без связи с ним). */
object Session {
    private lateinit var sp: SharedPreferences
    var kids = false
        private set

    fun init(ctx: Context) {
        sp = ctx.getSharedPreferences("family", Context.MODE_PRIVATE)
        kids = ctx.resources.getBoolean(R.bool.is_kids)
    }

    var token: String
        get() = sp.getString("token", "") ?: ""
        set(v) { sp.edit().putString("token", v).apply() }

    var me: JSONObject?
        get() = sp.getString("me", null)?.let { try { JSONObject(it) } catch (e: Exception) { null } }
        set(v) { sp.edit().putString("me", v?.toString()).apply() }

    var lastPort: Int
        get() = sp.getInt("last_port", 0)
        set(v) { sp.edit().putInt("last_port", v).apply() }

    fun paid(): Boolean = me?.optBoolean("paid", true) ?: true

    fun config(): String = me?.let { if (it.isNull("config")) "" else it.optString("config") } ?: ""

    fun clear() { sp.edit().clear().apply() }
}

class ApiError(val code: Int, message: String) : Exception(message)

object Api {
    private val main = Handler(Looper.getMainLooper())

    private fun request(method: String, path: String, body: JSONObject?): JSONObject {
        val c = URL(API_URL + path).openConnection() as HttpURLConnection
        try {
            c.connectTimeout = 10000; c.readTimeout = 15000
            c.requestMethod = method
            if (Session.token.isNotEmpty()) c.setRequestProperty("Authorization", "Bearer " + Session.token)
            if (body != null) {
                c.doOutput = true
                c.setRequestProperty("Content-Type", "application/json")
                c.outputStream.use { it.write(body.toString().toByteArray()) }
            }
            val code = c.responseCode
            val text = (if (code < 400) c.inputStream else c.errorStream)?.bufferedReader()?.use { it.readText() } ?: ""
            val json = try { JSONObject(text) } catch (e: Exception) { JSONObject() }
            if (code >= 400) throw ApiError(code, json.optString("error", "Ошибка сервера ($code)"))
            return json
        } finally { c.disconnect() }
    }

    /** Запрос в фоне; ответ приходит в главный поток. */
    fun call(method: String, path: String, body: JSONObject? = null, fail: (ApiError) -> Unit = {}, ok: (JSONObject) -> Unit) {
        thread(name = "glika-api") {
            try {
                val r = request(method, path, body)
                main.post { ok(r) }
            } catch (e: ApiError) {
                main.post { fail(e) }
            } catch (e: Exception) {
                main.post { fail(ApiError(0, "Нет связи с сервером. Проверьте интернет.")) }
            }
        }
    }
}

/** Туннель: конфигурацию даёт сервер, порты перебираются сами. */
object Vpn {
    enum class S { OFF, CONNECTING, ON }

    @Volatile var state = S.OFF
    @Volatile var message = ""
    @Volatile private var attempt = 0
    private var backend: GoBackend? = null
    private lateinit var app: Context
    private val main = Handler(Looper.getMainLooper())
    var onChange: (() -> Unit)? = null

    private val tunnel = object : Tunnel {
        override fun getName() = "glika"
        override fun onStateChange(newState: Tunnel.State) {}
        override fun isIpv4ResolutionPreferred(): Boolean = true
        override fun isMetered(): Boolean = false
    }

    fun init(ctx: Context) {
        app = ctx.applicationContext
        backend = GoBackend(app, NoopTunnelActionHandler())
        // «Постоянная VPN» в настройках Android: система сама поднимает туннель после перезагрузки
        AbstractBackend.setAlwaysOnCallback { connect() }
        try {
            if (backend!!.runningTunnelNames.contains("glika")) state = S.ON
        } catch (e: Exception) {}
    }

    private fun notifyChange() { main.post { onChange?.invoke() } }

    private fun prepared(conf: String, port: Int): Config {
        var text = conf.replace(Regex("(?m)^(\\s*Endpoint\\s*=\\s*.+):\\d+\\s*$"), "$1:$port")
        // приложение НЕ исключаем из туннеля: при «Блокировать без VPN» Android отрезал бы ему связь.
        // Сервер всегда доступен через туннель, даже когда интернет отключён расписанием или неоплатой.
        return Config.parse(ByteArrayInputStream(text.toByteArray()))
    }

    fun connect() {
        val conf = Session.config()
        if (conf.isEmpty() || state == S.CONNECTING || VpnService.prepare(app) != null) return
        val my = ++attempt
        state = S.CONNECTING; message = "Подключение…"; notifyChange()
        thread(name = "glika-connect") {
            val b = backend ?: return@thread
            val orig = Regex("(?m)^\\s*Endpoint\\s*=.+:(\\d+)").find(conf)?.groupValues?.get(1)?.toIntOrNull() ?: 51820
            val ports = (listOf(Session.lastPort, orig) + PORTS).filter { it != 0 }.distinct()
            for (port in ports) {
                if (my != attempt) return@thread
                try {
                    b.setState(tunnel, Tunnel.State.UP, prepared(conf, port))
                    if (waitHandshake(b, my)) {
                        Session.lastPort = port; state = S.ON; message = ""; notifyChange(); return@thread
                    }
                    b.setState(tunnel, Tunnel.State.DOWN, null)
                } catch (e: Exception) {
                    message = "Ошибка: " + (e.message ?: e.javaClass.simpleName)
                    try { b.setState(tunnel, Tunnel.State.DOWN, null) } catch (_: Exception) {}
                }
            }
            if (my == attempt) { state = S.OFF; message = "Не получилось подключиться. Проверьте интернет."; notifyChange() }
        }
    }

    private fun waitHandshake(b: GoBackend, my: Int): Boolean {
        val end = System.currentTimeMillis() + 8000
        while (System.currentTimeMillis() < end) {
            if (my != attempt) return false
            try {
                val st = b.getStatistics(tunnel)
                for (k in st.peers()) if ((st.peer(k)?.latestHandshakeEpochMillis() ?: 0L) > 0L) return true
            } catch (_: Exception) {}
            Thread.sleep(400)
        }
        return false
    }

    fun disconnect() {
        attempt++
        thread(name = "glika-disconnect") {
            try { backend?.setState(tunnel, Tunnel.State.DOWN, null) } catch (_: Exception) {}
            state = S.OFF; message = ""; notifyChange()
        }
    }

    /** (получено, отправлено) в байтах */
    fun traffic(): Pair<Long, Long>? = try {
        val st = backend!!.getStatistics(tunnel); Pair(st.totalRx(), st.totalTx())
    } catch (e: Exception) { null }
}
