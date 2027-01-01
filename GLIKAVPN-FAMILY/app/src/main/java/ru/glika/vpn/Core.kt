package ru.glika.vpn

import android.content.Context
import android.content.SharedPreferences
import android.os.Handler
import android.os.Looper
import org.amnezia.awg.backend.GoBackend
import org.amnezia.awg.backend.NoopTunnelActionHandler
import org.amnezia.awg.backend.Tunnel
import org.amnezia.awg.config.Config
import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayInputStream
import kotlin.concurrent.thread

const val SUPPORT_MAIL = "glika3190@gmail.com"
const val BUY_URL = "https://glika.ru/vpn/"
const val IT_URL = "https://glika.ru/it/"
val FALLBACK_PORTS = listOf(5000, 500, 123)

data class SavedConfig(val id: String, var name: String, val conf: String)

/** Хранилище настроек и конфигураций. */
object Store {
    private lateinit var sp: SharedPreferences

    fun init(ctx: Context) { sp = ctx.getSharedPreferences("glika", Context.MODE_PRIVATE) }

    var firstRunDone: Boolean
        get() = sp.getBoolean("first_done", false)
        set(v) { sp.edit().putBoolean("first_done", v).apply() }

    /** "auto" | "orig" | номер порта */
    var route: String
        get() = sp.getString("route", "auto") ?: "auto"
        set(v) { sp.edit().putString("route", v).apply() }

    var lastPort: Int
        get() = sp.getInt("last_port", 0)
        set(v) { sp.edit().putInt("last_port", v).apply() }

    var selectedId: String
        get() = sp.getString("selected", "") ?: ""
        set(v) { sp.edit().putString("selected", v).apply() }

    /** "all" | "include" | "exclude" */
    var splitMode: String
        get() = sp.getString("split_mode", "all") ?: "all"
        set(v) { sp.edit().putString("split_mode", v).apply() }

    var splitApps: Set<String>
        get() = sp.getStringSet("split_apps", emptySet()) ?: emptySet()
        set(v) { sp.edit().putStringSet("split_apps", v).apply() }

    var autoConnectAllowed: Boolean
        get() = sp.getBoolean("auto_fallback", true)
        set(v) { sp.edit().putBoolean("auto_fallback", v).apply() }

    fun configs(): MutableList<SavedConfig> {
        val out = mutableListOf<SavedConfig>()
        val arr = try { JSONArray(sp.getString("configs", "[]")) } catch (e: Exception) { JSONArray() }
        for (i in 0 until arr.length()) {
            val o = arr.getJSONObject(i)
            out.add(SavedConfig(o.getString("id"), o.getString("name"), o.getString("conf")))
        }
        return out
    }

    private fun saveAll(list: List<SavedConfig>) {
        val arr = JSONArray()
        list.forEach { arr.put(JSONObject().put("id", it.id).put("name", it.name).put("conf", it.conf)) }
        sp.edit().putString("configs", arr.toString()).apply()
    }

    fun add(name: String, conf: String): SavedConfig {
        val list = configs()
        val c = SavedConfig(System.currentTimeMillis().toString(), name, conf)
        list.add(c); saveAll(list)
        if (selectedId.isEmpty() || list.none { it.id == selectedId }) selectedId = c.id
        return c
    }

    fun rename(id: String, name: String) {
        val list = configs(); list.firstOrNull { it.id == id }?.name = name; saveAll(list)
    }

    fun remove(id: String) {
        val list = configs().filter { it.id != id }; saveAll(list)
        if (selectedId == id) selectedId = list.firstOrNull()?.id ?: ""
    }

    fun selected(): SavedConfig? = configs().let { l -> l.firstOrNull { it.id == selectedId } ?: l.firstOrNull() }

    fun exportJson(): String = sp.getString("configs", "[]") ?: "[]"

    fun importJson(text: String): Int {
        val arr = JSONArray(text); var n = 0
        val list = configs()
        for (i in 0 until arr.length()) {
            val o = arr.getJSONObject(i)
            val conf = o.getString("conf")
            if (!validConf(conf)) continue
            list.add(SavedConfig(System.currentTimeMillis().toString() + i, o.optString("name", "Конфигурация"), conf)); n++
        }
        saveAll(list)
        if (selectedId.isEmpty()) selectedId = list.firstOrNull()?.id ?: ""
        return n
    }
}

private val ENDPOINT_RE = Regex("(?m)^(\\s*Endpoint\\s*=\\s*)(.+):(\\d+)\\s*$")

fun validConf(text: String): Boolean = try {
    Config.parse(ByteArrayInputStream(text.toByteArray())); true
} catch (e: Exception) { false }

fun confPort(conf: String): Int? = ENDPOINT_RE.find(conf)?.groupValues?.get(3)?.toIntOrNull()
fun confHost(conf: String): String = ENDPOINT_RE.find(conf)?.groupValues?.get(2) ?: ""

fun withPort(conf: String, port: Int): String =
    ENDPOINT_RE.replace(conf) { m -> m.groupValues[1] + m.groupValues[2] + ":" + port }

/** Добавляет в [Interface] список приложений для раздельного туннелирования. */
fun withSplit(conf: String, mode: String, apps: Set<String>): String {
    if (mode == "all" || apps.isEmpty()) return conf
    val key = if (mode == "include") "IncludedApplications" else "ExcludedApplications"
    val line = key + " = " + apps.joinToString(", ")
    val m = Regex("(?m)^[ \\t]*\\[Interface\\][ \\t]*$").find(conf) ?: return conf
    return conf.substring(0, m.range.last + 1) + "\n" + line + conf.substring(m.range.last + 1)
}

/** Управление туннелем с автоматическим переключением портов. */
object Vpn {
    enum class S { OFF, CONNECTING, ON }

    @Volatile var state = S.OFF
    @Volatile var activePort = 0
    @Volatile var message = ""
    @Volatile private var attempt = 0
    private var backend: GoBackend? = null
    private val main = Handler(Looper.getMainLooper())
    var onChange: (() -> Unit)? = null

    private val tunnel = object : Tunnel {
        override fun getName() = "glika"
        override fun onStateChange(newState: Tunnel.State) {}
        override fun isIpv4ResolutionPreferred(): Boolean = true
        override fun isMetered(): Boolean = false
    }

    fun init(ctx: Context) {
        backend = GoBackend(ctx.applicationContext, NoopTunnelActionHandler())
        try {
            if (backend!!.runningTunnelNames.contains("glika")) state = S.ON
        } catch (e: Exception) {}
    }

    private fun notifyChange() { main.post { onChange?.invoke() } }

    private fun portsFor(conf: String): List<Int> {
        val orig = confPort(conf) ?: 443
        return when (val r = Store.route) {
            "orig" -> listOf(orig)
            "auto" -> {
                val list = mutableListOf<Int>()
                if (Store.lastPort != 0) list.add(Store.lastPort)
                list.add(orig); list.addAll(FALLBACK_PORTS)
                if (Store.autoConnectAllowed) list.distinct() else listOf(orig)
            }
            else -> listOf(r.toIntOrNull() ?: orig)
        }
    }

    fun connect() {
        val cfg = Store.selected() ?: return
        val my = ++attempt
        state = S.CONNECTING; message = "Подключение…"; notifyChange()
        thread(name = "glika-connect") {
            val b = backend ?: return@thread
            val ports = portsFor(cfg.conf)
            for ((i, port) in ports.withIndex()) {
                if (my != attempt) return@thread
                message = "Порт $port (${i + 1}/${ports.size})"; notifyChange()
                try {
                    val text = withSplit(withPort(cfg.conf, port), Store.splitMode, Store.splitApps)
                    val config = Config.parse(ByteArrayInputStream(text.toByteArray()))
                    b.setState(tunnel, Tunnel.State.UP, config)
                    if (waitHandshake(b, my)) {
                        if (my != attempt) return@thread
                        activePort = port; Store.lastPort = port
                        state = S.ON; message = "Порт $port"; notifyChange(); return@thread
                    }
                    b.setState(tunnel, Tunnel.State.DOWN, null)
                } catch (e: Exception) {
                    message = "Ошибка: " + (e.message ?: e.javaClass.simpleName)
                    try { b.setState(tunnel, Tunnel.State.DOWN, null) } catch (_: Exception) {}
                }
            }
            if (my == attempt) {
                state = S.OFF
                message = "Не удалось подключиться. Нажмите «Не подключается?»"
                notifyChange()
            }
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
            state = S.OFF; message = ""; activePort = 0; notifyChange()
        }
    }

    /** (получено, отправлено) в байтах */
    fun traffic(): Pair<Long, Long>? = try {
        val st = backend!!.getStatistics(tunnel); Pair(st.totalRx(), st.totalTx())
    } catch (e: Exception) { null }
}
