package ru.glika.vpn.family

import android.app.Activity
import android.app.TimePickerDialog
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.net.VpnService
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.Settings
import android.text.InputFilter
import android.text.InputType
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.EditText
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.appcompat.widget.SwitchCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import org.json.JSONArray
import org.json.JSONObject
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone
import ru.glika.vpn.C
import ru.glika.vpn.MatrixRain
import ru.glika.vpn.PowerButton
import ru.glika.vpn.R
import ru.glika.vpn.card
import ru.glika.vpn.dp
import ru.glika.vpn.fmtBytes
import ru.glika.vpn.icon
import ru.glika.vpn.neonButton
import ru.glika.vpn.row
import ru.glika.vpn.shape
import ru.glika.vpn.tv

/** Один код на два приложения: родительское (Family) и детское (Kids). */
class FamilyActivity : AppCompatActivity() {

    private lateinit var content: FrameLayout
    private lateinit var nav: LinearLayout
    private val ui = Handler(Looper.getMainLooper())
    private val kids get() = Session.kids
    private var tab = 0
    private var back: (() -> Unit)? = null
    private var refreshedAt = 0L

    private var power: PowerButton? = null
    private var friend: KidButton? = null
    private var pill: TextView? = null
    private var msg: TextView? = null
    private var hint: TextView? = null
    private var traffic: TextView? = null
    private var action: TextView? = null

    private val vpnPerm = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { r ->
        if (r.resultCode == Activity.RESULT_OK) Vpn.connect() else toast("Нужно разрешение на VPN")
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(C.BG) }
        content = FrameLayout(this)
        root.addView(content, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        nav = LinearLayout(this).apply { setBackgroundColor(0xFF08170F.toInt()); setPadding(0, dp(6), 0, dp(6)) }
        root.addView(nav, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        setContentView(root)
        ViewCompat.setOnApplyWindowInsetsListener(root) { v, insets ->
            val b = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout() or WindowInsetsCompat.Type.ime())
            v.setPadding(b.left, b.top, b.right, b.bottom)
            WindowInsetsCompat.CONSUMED
        }
        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() { back?.invoke() ?: finish() }
        })
        if (Session.token.isEmpty()) showSplash() else { showTab(0); refresh() }
    }

    override fun onResume() {
        super.onResume()
        Vpn.onChange = { refreshHome() }
        ui.post(ticker)
        if (Session.token.isNotEmpty()) refresh()
    }

    override fun onPause() {
        super.onPause()
        Vpn.onChange = null
        ui.removeCallbacks(ticker)
    }

    private val ticker = object : Runnable {
        override fun run() {
            refreshHome()
            if (Session.token.isNotEmpty() && System.currentTimeMillis() - refreshedAt > 60_000) refresh()
            ui.postDelayed(this, 1000)
        }
    }

    // ---------- связь с сервером ----------

    /** Свежие данные: расписание, срок подписки, конфигурация. */
    private fun refresh() {
        refreshedAt = System.currentTimeMillis()
        Api.call("GET", "/me", fail = { e -> if (e.code == 401) logout() }) { me ->
            Session.me = me
            // без оплаты родителю возвращаем обычный интернет; у ребёнка туннель остаётся
            if (!kids && !Session.paid() && Vpn.state != Vpn.S.OFF) Vpn.disconnect()
            // сами подключаемся только с уже выданным разрешением: окно разрешения — по нажатию на бабочку
            else if (kids && Vpn.state == Vpn.S.OFF) Vpn.connect()
            refreshHome()
        }
    }

    private fun logout() {
        Vpn.disconnect(); Session.clear(); showSplash()
    }

    private fun start() {
        if (Session.config().isEmpty()) return
        val i = VpnService.prepare(this)
        if (i != null) vpnPerm.launch(i) else Vpn.connect()
    }

    // ---------- каркас ----------

    private fun toast(t: String) = Toast.makeText(this, t, Toast.LENGTH_LONG).show()
    private fun col() = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
    private fun center(t: String, size: Float, color: Int = C.TEXT, bold: Boolean = false) =
        tv(t, size, color, bold).apply { gravity = Gravity.CENTER; setPadding(0, dp(4), 0, dp(4)) }
    private fun match(top: Int = 0) = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply { topMargin = dp(top) }
    private fun dialog() = AlertDialog.Builder(this, androidx.appcompat.R.style.Theme_AppCompat_Dialog_Alert)

    /** Страница с прокруткой на фоне: «матрица» у родителей, холмы у детей. */
    private fun page(body: LinearLayout, backdrop: Boolean = true): View {
        body.setPadding(dp(18), dp(14), dp(18), dp(20))
        val f = FrameLayout(this)
        val full = FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT)
        if (backdrop) f.addView(if (kids) KidScene(this) else MatrixRain(this), full)
        f.addView(ScrollView(this).apply { isFillViewport = true; addView(body) })
        return f
    }

    private fun setScreen(v: View) { content.removeAllViews(); content.addView(v); }

    private fun forget() { power = null; pill = null; friend = null; msg = null; hint = null; traffic = null; action = null }

    private fun logo(): View {
        val l = LinearLayout(this).apply { gravity = Gravity.CENTER }
        l.addView(ImageView(this).apply { setImageResource(R.drawable.butterfly); layoutParams = LinearLayout.LayoutParams(dp(34), dp(34)) })
        l.addView(tv("  GLIKA", 22f, C.TEXT, true))
        l.addView(tv("VPN", 22f, C.GREEN, true))
        l.addView(tv(if (kids) " Kids" else " Family", 20f, C.GREEN))
        return l
    }

    /** Семья под защитой щита — из макета Family. */
    private fun familyShield(c: LinearLayout, height: Int) {
        val v = ImageView(this).apply { setImageResource(R.drawable.family_shield); adjustViewBounds = true; contentDescription = "Семья под защитой" }
        c.addView(v, LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, dp(height)).apply { topMargin = dp(10); gravity = Gravity.CENTER_HORIZONTAL })
    }

    private fun buildNav() {
        nav.removeAllViews()
        val items = if (kids) listOf(R.drawable.ic_home to "Главная", R.drawable.ic_settings to "Настройки")
        else listOf(R.drawable.ic_home to "Главная", R.drawable.ic_shield to "Семья", R.drawable.ic_settings to "Настройки")
        items.forEachIndexed { i, (ic, name) ->
            val color = if (i == tab) C.GREEN else C.DIM
            val b = col().apply {
                gravity = Gravity.CENTER
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
                setOnClickListener { showTab(i) }
            }
            b.addView(icon(ic, color, if (kids) 30 else 24))
            b.addView(tv(name, if (kids) 13f else 11f, color, i == tab).apply { gravity = Gravity.CENTER })
            nav.addView(b)
        }
    }

    private fun showTab(i: Int) {
        tab = i; forget(); back = if (i == 0) null else ({ showTab(0) })
        nav.visibility = View.VISIBLE; buildNav()
        when {
            i == 0 -> showHome()
            kids -> showKidSettings()
            i == 1 -> showFamily()
            else -> showSettings()
        }
    }

    private fun sub(title: String, parent: () -> Unit, body: LinearLayout) {
        forget(); back = parent
        val p = col()
        val head = LinearLayout(this).apply { gravity = Gravity.CENTER_VERTICAL; setPadding(0, 0, 0, dp(12)) }
        head.addView(tv("←", 26f, C.TEXT, true).apply { setPadding(0, 0, dp(16), 0); setOnClickListener { parent() } })
        head.addView(tv(title, 21f, C.TEXT, true))
        p.addView(head); p.addView(body, match())
        setScreen(page(p, false))
    }

    // ---------- вход ----------

    private fun showSplash() {
        forget(); back = null; nav.visibility = View.GONE
        val c = col().apply { gravity = Gravity.CENTER }
        val art: View = if (kids) ButterflyFriend(this) else ImageView(this).apply { setImageResource(R.drawable.butterfly_splash); adjustViewBounds = true }
        c.addView(art, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        c.addView(logo(), match())
        if (!kids) familyShield(c, 130)
        c.addView(center(if (kids) "Безопасный интернет для детей" else "Безопасный интернет\nдля всей семьи", if (kids) 19f else 16f))
        c.addView(neonButton("ПРИСТУПИМ") { showLogin() }.apply { if (kids) textSize = 20f })
        if (kids) c.addView(View(this), LinearLayout.LayoutParams(1, dp(90)))
        setScreen(page(c))
    }

    private fun showLogin() {
        forget(); back = { showSplash() }; nav.visibility = View.GONE
        val c = col().apply { gravity = Gravity.CENTER }
        c.addView(logo(), match())
        c.addView(center(if (kids) "Попроси у мамы или папы\nсекретный код" else "Введите код семьи", if (kids) 20f else 18f, C.TEXT, true).apply { setPadding(0, dp(20), 0, dp(12)) })
        val code = EditText(this).apply {
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS or InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS
            filters = arrayOf(InputFilter.AllCaps(), InputFilter.LengthFilter(9))
            textSize = 28f; gravity = Gravity.CENTER; setTextColor(C.GREEN); setHintTextColor(C.STROKE); hint = "XXXXXXXX"
            letterSpacing = 0.15f
            background = shape(C.CARD, C.GREEN, 16, this@FamilyActivity, 2)
            setPadding(dp(12), dp(14), dp(12), dp(14))
        }
        c.addView(code, match())
        val err = center("", 14f, C.AMBER)
        c.addView(err, match(8))
        c.addView(neonButton("ВОЙТИ") {
            val body = JSONObject().put("code", code.text.toString().trim()).put("app", if (kids) "kids" else "family")
            err.text = "Проверяем…"
            Api.call("POST", "/activate", body, fail = { e -> err.text = e.message }) { r ->
                Session.token = r.getString("token")
                if (!kids) Api.call("POST", "/family/tz", JSONObject().put("tz", TimeZone.getDefault().id)) {}
                Api.call("GET", "/me", fail = { e -> err.text = e.message }) { me ->
                    Session.me = me; showTab(0)
                    if (kids) { showProtect(); start() }
                }
            }
        }.apply { if (kids) textSize = 20f })
        if (!kids) {
            c.addView(center("Нет кода? Купите подписку — код придёт после оплаты.", 13f, C.DIM).apply { setPadding(0, dp(18), 0, 0) })
            c.addView(neonButton("Купить на сайте") { openUrl("$SITE_URL/family.html") })
            c.addView(neonButton("Купить в боте NetbezGranic") { openUrl("$BOT_URL?start=family") })
        }
        setScreen(page(c))
    }

    /** Без этой настройки ребёнок может просто выключить VPN, а после перезагрузки он не включится. */
    private fun showProtect() {
        dialog().setTitle("Для мамы или папы")
            .setMessage("Включите в настройках Android «Постоянная VPN» для GlikaVPN Kids и «Блокировать подключения без VPN».\n\nНажмите на шестерёнку рядом с GlikaVPN Kids.")
            .setPositiveButton("Открыть настройки") { _, _ -> openVpnSettings() }
            .setNegativeButton("Позже", null).show()
    }

    private fun openVpnSettings() {
        try { startActivity(Intent(Settings.ACTION_VPN_SETTINGS)) } catch (e: Exception) { toast("Откройте Настройки → VPN") }
    }

    // ---------- главная ----------

    private fun showHome() {
        val c = col().apply { gravity = Gravity.CENTER_HORIZONTAL }
        c.addView(logo(), match())
        if (!kids) familyShield(c, 100)
        pill = tv("", if (kids) 17f else 14f, C.RED, true).apply { gravity = Gravity.CENTER; setPadding(dp(18), dp(8), dp(18), dp(8)) }
        c.addView(pill, LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply { topMargin = dp(14); gravity = Gravity.CENTER_HORIZONTAL })
        // у детей своя кнопка: бабочка в сердечке, спит и просыпается
        val button: View = if (kids) KidButton(this).also { friend = it } else PowerButton(this).also { power = it }
        button.setOnClickListener { onPower() }
        c.addView(button, LinearLayout.LayoutParams(dp(if (kids) 270 else 260), ViewGroup.LayoutParams.WRAP_CONTENT).apply { topMargin = dp(12); gravity = Gravity.CENTER_HORIZONTAL })
        msg = center("", 14f, C.DIM); c.addView(msg, match())
        hint = center("", if (kids) 18f else 13.5f, C.TEXT, kids); c.addView(hint, match(6))
        if (!kids) {
            val server = card()
            server.addView(center("Авто", 16f, C.TEXT, true))
            server.addView(center("Маршрут и порт выбираются сами", 12.5f, C.DIM))
            c.addView(server, match(10))
            traffic = center("", 15f, C.TEXT, true); c.addView(traffic, match())
            action = neonButton("ПОДКЛЮЧИТЬ") { onPower() }; c.addView(action)
            c.addView(neonButton("Купить / продлить подписку") { showSubscription { showTab(0) } })
        }
        setScreen(page(c))
        refreshHome()
    }

    private fun onPower() {
        if (!Session.paid() && Vpn.state == Vpn.S.OFF && !kids) { toast("Подписка закончилась"); refresh(); return }
        if (Session.config().isEmpty()) { refresh(); return }
        if (Vpn.state == Vpn.S.OFF) start()
        else if (kids) toast("Защита включена. Выключить может только родитель.")
        else Vpn.disconnect()
    }

    private fun refreshHome() {
        val p = pill ?: return
        val s = Vpn.state
        val me = Session.me
        val resting = kids && me != null && !me.optBoolean("allowed_now", true)
        val unpaid = !Session.paid()
        val mode = when (s) { Vpn.S.OFF -> 0; Vpn.S.CONNECTING -> 1; Vpn.S.ON -> 2 }
        power?.mode = mode
        // во время отдыха по расписанию и без подписки бабочка снова спит
        friend?.mode = if (resting || unpaid) 0 else mode
        fun pillStyle(t: String, color: Int) { p.text = t; p.setTextColor(color); p.background = shape((color and 0x00FFFFFF) or 0x22000000, color, 20, this, 2) }
        when {
            unpaid -> pillStyle("ПОДПИСКА ЗАКОНЧИЛАСЬ", C.RED)
            s == Vpn.S.CONNECTING -> pillStyle("ПОДКЛЮЧАЕМСЯ…", C.AMBER)
            s == Vpn.S.OFF -> pillStyle(if (kids) "РАЗБУДИ БАБОЧКУ" else "НЕ ПОДКЛЮЧЕНО", C.RED)
            resting -> pillStyle("СЕЙЧАС ОТДЫХ", C.AMBER)
            else -> pillStyle(if (kids) "ТЫ ПОД ЗАЩИТОЙ" else "ПОДКЛЮЧЕНО", C.GREEN)
        }
        msg?.text = Vpn.message
        hint?.text = if (kids) kidHint(me, resting) else me?.let { "${it.optString("plan")} · до ${date(it.optLong("expires_at"))}" } ?: ""
        action?.text = if (s == Vpn.S.OFF) "ПОДКЛЮЧИТЬ" else "ОТКЛЮЧИТЬ"
        traffic?.text = if (s == Vpn.S.ON) Vpn.traffic()?.let { "↓ ${fmtBytes(it.first)}     ↑ ${fmtBytes(it.second)}" } ?: "" else ""
    }

    private fun schedule(me: JSONObject?): JSONObject? = me?.optJSONObject("rules")?.optJSONObject("schedule")

    private fun hours(s: JSONObject, at: java.util.Calendar): JSONArray {
        val day = at.get(java.util.Calendar.DAY_OF_WEEK)
        return s.getJSONArray(if (day == java.util.Calendar.SATURDAY || day == java.util.Calendar.SUNDAY) "weekend" else "weekday")
    }

    /** 1 час, 2 часа, 5 часов. */
    private fun plural(n: Long, one: String, few: String, many: String) = "$n " + when {
        n % 100 in 11..14 -> many
        n % 10 == 1L -> one
        n % 10 in 2..4 -> few
        else -> many
    }

    private fun span(min: Long): String {
        val h = if (min >= 60) plural(min / 60, "час", "часа", "часов") else ""
        val m = if (min % 60 > 0) plural(min % 60, "минута", "минуты", "минут") else ""
        return "$h $m".trim()
    }

    /** Ближайший будущий момент «ЧЧ:ММ» из расписания (which: 0 — начало, 1 — конец), в минутах от текущего. */
    private fun minutesTo(s: JSONObject, which: Int): Long? {
        val now = java.util.Calendar.getInstance()
        for (add in 0..1) {
            val at = java.util.Calendar.getInstance().apply { add(java.util.Calendar.DAY_OF_MONTH, add) }
            val (h, m) = hours(s, at).getString(which).split(":").map { it.toInt() }
            at.set(java.util.Calendar.HOUR_OF_DAY, h); at.set(java.util.Calendar.MINUTE, m); at.set(java.util.Calendar.SECOND, 0)
            val left = (at.timeInMillis - now.timeInMillis + 59_999) / 60_000
            if (left > 0) return left
        }
        return null
    }

    private fun kidHint(me: JSONObject?, resting: Boolean): String {
        val s = schedule(me)
        if (s == null || !s.optBoolean("on")) return ""
        val left = minutesTo(s, if (resting) 0 else 1) ?: return ""
        if (resting) return "Интернет вернётся\nчерез " + span(left).replace("минута", "минуту")
        // «остался 1 час», «осталась 1 минута», «осталось 3 часа»
        val first = if (left >= 60) left / 60 else left
        val verb = if (first % 10 == 1L && first % 100 != 11L) (if (left >= 60) "остался" else "осталась") else "осталось"
        return "У тебя $verb ${span(left)}\nинтернета"
    }

    private fun date(sec: Long) = SimpleDateFormat("d MMMM yyyy", Locale("ru")).format(Date(sec * 1000))

    // ---------- дети: настройки только для просмотра ----------

    private fun showKidSettings() {
        val me = Session.me
        val c = col()
        c.addView(center("Настройки", 24f, C.TEXT, true))
        val own = me?.optJSONObject("rules")
        // при любой закрытой категории фильтр плохих сайтов работает, даже если сам переключатель выключен
        val filter = own?.optBoolean("filter", true) != false || own.optJSONObject("block").let { b ->
            b != null && (b.optString("video", "all") != "all" || listOf("social", "messengers", "games").any { b.optBoolean(it) })
        }
        val s = schedule(me)
        c.addView(row("Безопасный интернет", if (filter) "Плохие сайты закрыты" else "Выключено родителем", null, R.drawable.ic_shield) { toast("Это меняют мама или папа") })
        val block = me?.optJSONObject("rules")?.optJSONObject("block")
        val closed = listOf("social" to "соцсети", "messengers" to "мессенджеры", "games" to "игры")
            .filter { block?.optBoolean(it.first) == true }.map { it.second }.toMutableList()
        val video = block?.optString("video") ?: "all"
        if (video == "off") closed.add("видео")
        val videoHint = when (video) { "kids" -> "\nВидео: YouTube Kids"; "safe" -> "\nYouTube в безопасном режиме"; else -> "" }
        c.addView(row("Что закрыто", (if (closed.isEmpty()) "Всё открыто, кроме плохих сайтов" else closed.joinToString(", ")) + videoHint, null, R.drawable.ic_key) {
            toast("Это меняют мама или папа")
        })
        c.addView(row("Время в интернете", if (s?.optBoolean("on") == true) "По расписанию" else "Без расписания", null, R.drawable.ic_globe) {
            if (s?.optBoolean("on") == true) toast("Будни ${range(s, "weekday")}\nВыходные ${range(s, "weekend")}") else toast("Расписание не задано")
        })
        c.addView(row("Защита телефона", "Для мамы или папы", "›", R.drawable.ic_key) { showProtect() })
        c.addView(row("О приложении", "GlikaVPN Kids " + version(), "›", R.drawable.ic_info) { toast("Вопросы: $SUPPORT_MAIL") })
        setScreen(page(c))
    }

    private fun range(s: JSONObject, k: String) = s.getJSONArray(k).let { "${it.getString(0)} – ${it.getString(1)}" }
    private fun version() = try { packageManager.getPackageInfo(packageName, 0).versionName ?: "" } catch (e: Exception) { "" }

    // ---------- родитель: семья ----------

    private fun showFamily() {
        back = { showTab(0) }
        val c = col()
        c.addView(center("Семья", 22f, C.TEXT, true))
        val info = center("Загрузка…", 13f, C.DIM); c.addView(info, match())
        setScreen(page(c, false))
        Api.call("GET", "/family", fail = { e -> info.text = e.message }) { f ->
            val list: JSONArray = f.getJSONArray("members")
            info.text = "${f.optString("plan")}: занято ${list.length()} из ${f.optInt("devices")} устройств"
            for (i in 0 until list.length()) {
                val m = list.getJSONObject(i)
                val child = m.optString("role") == "child"
                val me = m.optInt("id") == Session.me?.optInt("id")
                val name = m.optString("name") + (if (me) " (я)" else "") + (if (child && !m.isNull("age")) " · ${m.optInt("age")} лет" else "")
                val state = if (!m.optBoolean("connected_device")) "Ждёт ввода кода" + (m.optString("code").let { if (it.isEmpty()) "" else ": $it" })
                else if (child) (if (m.optBoolean("allowed_now", true)) "Детский профиль" else "Сейчас отдыхает по расписанию") else "Родитель"
                c.addView(row(name, state, if (me) "★" else "›", if (child) R.drawable.ic_shield else R.drawable.ic_key) { if (!me) showMember(m) })
            }
            if (list.length() < f.optInt("devices")) {
                c.addView(neonButton("＋ Добавить ребёнка") { addDialog("child") })
                c.addView(neonButton("＋ Добавить родителя") { addDialog("parent") })
            }
        }
    }

    private fun field(hintText: String, number: Boolean = false) = EditText(this).apply {
        hint = hintText; setTextColor(C.TEXT); setHintTextColor(C.DIM)
        filters = arrayOf(InputFilter.LengthFilter(if (number) 2 else 30))
        if (number) inputType = InputType.TYPE_CLASS_NUMBER
    }

    private fun addDialog(role: String) {
        val box = col().apply { setPadding(dp(22), dp(8), dp(22), 0) }
        val name = field("Имя")
        val age = field("Возраст", true)
        box.addView(name); if (role == "child") box.addView(age)
        dialog().setTitle(if (role == "child") "Новый ребёнок" else "Новый родитель").setView(box)
            .setPositiveButton(if (role == "child") "Далее" else "Добавить") { _, _ ->
                val n = name.text.toString().trim()
                val a = age.text.toString().toIntOrNull()
                when {
                    n.isEmpty() -> toast("Напишите имя")
                    role != "child" -> addMember(JSONObject().put("role", role).put("name", n), role)
                    a == null || a !in 1..17 -> toast("Возраст ребёнка — от 1 до 17")
                    // набор ограничений по возрасту предлагает сервер, родитель правит до выдачи кода
                    else -> Api.call("GET", "/preset?age=$a", fail = { e -> toast(e.message ?: "") }) { r -> showNewChild(n, a, r.getJSONObject("rules")) }
                }
            }
            .setNegativeButton("Отмена", null).show()
    }

    private fun addMember(body: JSONObject, role: String) {
        Api.call("POST", "/members", body, fail = { e -> toast(e.message ?: "") }) { r -> showCode(r.getString("code"), role) }
    }

    private fun showNewChild(name: String, age: Int, rules: JSONObject) {
        val c = col()
        c.addView(center("Что будет доступно, ${years(age)}", 15f, C.TEXT, true))
        c.addView(center("Подобрано по возрасту. Измените что нужно — потом это тоже можно поменять.", 13f, C.DIM))
        rulesEditor(c, rules) { keepScroll { showNewChild(name, age, rules) } }
        c.addView(neonButton("Добавить и получить код") {
            addMember(JSONObject().put("role", "child").put("name", name).put("age", age).put("rules", rules), "child")
        })
        sub(name, { showTab(1) }, c)
    }

    private fun years(age: Int) = plural(age.toLong(), "год", "года", "лет")

    private fun videoName(mode: String) = when (mode) {
        "safe" -> "Безопасный режим YouTube"
        "kids" -> "Только YouTube Kids"
        "off" -> "Закрыто"
        else -> "Всё открыто"
    }

    private fun switchRow(c: LinearLayout, title: String, sub: String, on: Boolean, enabled: Boolean = true, set: (Boolean) -> Unit) {
        val r = row(title, sub)
        r.addView(SwitchCompat(this).apply { isChecked = on; isEnabled = enabled; setOnCheckedChangeListener { _, v -> set(v) } })
        c.addView(r)
    }

    /** Общий редактор ограничений: при добавлении ребёнка и в его карточке. */
    private fun rulesEditor(c: LinearLayout, rules: JSONObject, changed: () -> Unit) {
        val block = rules.optJSONObject("block") ?: JSONObject().also { rules.put("block", it) }
        val video = block.optString("video", "all")
        val anyClosed = video != "all" || listOf("social", "messengers", "games").any { block.optBoolean(it) }
        // пока что-то закрыто, ребёнок идёт через фильтрующий DNS, и взрослые сайты закрыты вместе с этим
        switchRow(c, "Безопасный интернет", if (anyClosed) "Взрослые, опасные и азартные сайты. Работает, пока закрыто что-то ниже"
            else "Закрывает взрослые, опасные и азартные сайты", anyClosed || rules.optBoolean("filter", true), !anyClosed) {
            rules.put("filter", it); changed()
        }
        for ((k, title, what) in listOf(
            Triple("social", "Закрыть соцсети", "ВКонтакте, TikTok, Instagram, Snapchat"),
            Triple("messengers", "Закрыть мессенджеры", "Telegram, WhatsApp, Discord, MAX"),
            Triple("games", "Закрыть игры", "Roblox, Steam, Fortnite, Brawl Stars"))) {
            switchRow(c, title, what, block.optBoolean(k)) { block.put(k, it); changed() }
        }
        c.addView(row("Видео и YouTube", videoName(video), "›") {
            val modes = arrayOf("all", "safe", "kids", "off")
            dialog().setTitle("Видео и YouTube")
                .setSingleChoiceItems(modes.map { videoName(it) }.toTypedArray(), modes.indexOf(video)) { d, i ->
                    d.dismiss(); block.put("video", modes[i]); changed()
                }
                .setNegativeButton("Отмена", null).show()
        })
        if (video == "kids") c.addView(center("Установите на телефон ребёнка приложение YouTube Kids, а обычный YouTube отключите: по сети их не всегда можно различить.", 12.5f, C.AMBER))
        val s = rules.getJSONObject("schedule")
        switchRow(c, "Интернет по расписанию", "Вне этих часов интернет отключается", s.getBoolean("on")) { s.put("on", it); changed() }
        if (s.getBoolean("on")) for ((k, title) in listOf("weekday" to "Будни", "weekend" to "Выходные")) {
            c.addView(row(title, range(s, k), "›") { pickRange(s.getJSONArray(k)) { changed() } })
        }
    }

    private fun scroller(v: View): ScrollView? = v as? ScrollView
        ?: (v as? ViewGroup)?.let { g -> (0 until g.childCount).firstNotNullOfOrNull { scroller(g.getChildAt(it)) } }

    /** Экран перерисовывается целиком — возвращаем прокрутку на место. */
    private fun keepScroll(render: () -> Unit) {
        val y = scroller(content)?.scrollY ?: 0
        render()
        scroller(content)?.let { v -> v.post { v.scrollTo(0, y) } }
    }

    private fun showCode(code: String, role: String) {
        val app = if (role == "child") "GlikaVPN Kids" else "GlikaVPN Family"
        val c = col().apply { gravity = Gravity.CENTER_HORIZONTAL }
        c.addView(center("Установите $app на другой телефон и введите код", 15f), match(20))
        c.addView(center(code, 40f, C.GREEN, true).apply { letterSpacing = 0.12f }, match(16))
        c.addView(center("Код действует 24 часа и подходит один раз", 13f, C.DIM))
        c.addView(neonButton("Отправить код") {
            startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, "Код для $app: $code") }, "Отправить"))
        })
        c.addView(neonButton("Скопировать") {
            (getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager).setPrimaryClip(ClipData.newPlainText("glika", code)); toast("Скопировано")
        })
        sub("Код приглашения", { showTab(1) }, c)
    }

    private fun showMember(m: JSONObject) {
        val id = m.getInt("id")
        val c = col()
        if (m.optString("role") == "child") {
            val rules = m.getJSONObject("rules")
            fun save(body: JSONObject) {
                Api.call("POST", "/members/$id/rules", body, fail = { e -> toast(e.message ?: ""); showTab(1) }) { r ->
                    m.put("rules", r.getJSONObject("rules")); m.put("age", r.opt("age"))
                    keepScroll { showMember(m) }
                }
            }
            c.addView(row("Возраст", if (m.isNull("age")) "Не указан" else years(m.optInt("age")), "›") {
                val age = field("Возраст", true)
                val box = col().apply { setPadding(dp(22), dp(8), dp(22), 0); addView(age) }
                dialog().setTitle("Возраст ребёнка").setMessage("Ограничения подберутся заново по возрасту.").setView(box)
                    .setPositiveButton("Сохранить") { _, _ ->
                        val a = age.text.toString().toIntOrNull()
                        if (a == null || a !in 1..17) toast("Возраст ребёнка — от 1 до 17") else save(JSONObject().put("age", a))
                    }
                    .setNegativeButton("Отмена", null).show()
            })
            rulesEditor(c, rules) { save(rules) }
        }
        c.addView(neonButton("Новый код (сменили телефон)") {
            confirm("Старый телефон отключится." + offHint(m) + "\n\nВыдать новый код?") {
                Api.call("POST", "/members/$id/code", JSONObject(), fail = { e -> toast(e.message ?: "") }) { r -> showCode(r.getString("code"), m.optString("role")) }
            }
        })
        c.addView(neonButton("Удалить из семьи") {
            confirm("Удалить «${m.optString("name")}» из семьи?" + offHint(m)) {
                Api.call("DELETE", "/members/$id", fail = { e -> toast(e.message ?: "") }) { showTab(1) }
            }
        })
        sub(m.optString("name"), { showTab(1) }, c)
    }

    private fun offHint(m: JSONObject) = if (m.optString("role") == "child" && m.optBoolean("connected_device"))
        "\n\nСначала выключите на телефоне ребёнка «Постоянная VPN», иначе он останется без интернета." else ""

    private fun confirm(text: String, yes: () -> Unit) {
        dialog().setMessage(text).setPositiveButton("Да") { _, _ -> yes() }.setNegativeButton("Отмена", null).show()
    }

    /** Выбор «с» и «до». */
    private fun pickRange(range: JSONArray, done: () -> Unit) {
        fun pick(i: Int, title: String, next: () -> Unit) {
            val (h, m) = range.getString(i).split(":").map { it.toInt() }
            TimePickerDialog(this, { _, hh, mm -> range.put(i, String.format(Locale.US, "%02d:%02d", hh, mm)); next() }, h, m, true)
                .apply { setTitle(title) }.show()
        }
        pick(0, "Интернет с") { pick(1, "Интернет до") { done() } }
    }

    // ---------- родитель: подписка ----------

    private fun openUrl(url: String) {
        try { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) } catch (e: Exception) { toast("Откройте в браузере: $url") }
    }

    /** Ссылка на оплату именно этой семьи; выдаётся сервером на час. */
    private fun pay(where: String) {
        Api.call("POST", "/pay/link", JSONObject(), fail = { e -> toast(e.message ?: "") }) { r -> openUrl(r.getString(where)) }
    }

    private fun showSubscription(parent: () -> Unit) {
        val me = Session.me
        val c = col()
        c.addView(center(me?.let { "Сейчас: ${it.optString("plan")}\nоплачено до ${date(it.optLong("expires_at"))}" } ?: "", 16f, C.TEXT, true))
        c.addView(row("Family 3", "До 3 устройств · 30 дней", "399 ₽"))
        c.addView(row("Family 5  ·  Рекомендую", "До 5 устройств · 30 дней", "549 ₽"))
        c.addView(row("Family 10", "До 10 устройств · 30 дней", "699 ₽"))
        c.addView(center("Тариф выбирается при оплате. Если сменить тариф, остаток пересчитается по цене.", 13f, C.DIM), match(8))
        c.addView(neonButton("Оплатить на сайте") { pay("site") })
        c.addView(neonButton("Оплатить в боте NetbezGranic") { pay("bot") })
        sub("Подписка", parent, c)
    }

    // ---------- родитель: настройки ----------

    private fun showSettings() {
        val me = Session.me
        val c = col()
        c.addView(center("Настройки", 22f, C.TEXT, true))
        c.addView(row("Подписка", me?.let { "${it.optString("plan")} · до ${date(it.optLong("expires_at"))}" } ?: "Нет данных", "›", R.drawable.ic_cart) {
            showSubscription { showTab(2) }
        })
        c.addView(row("Наш сайт", "glika.ru — о сервисе, тарифы и помощь", "›", R.drawable.ic_globe) { openUrl(SITE_URL) })
        c.addView(row("Всегда включённый VPN", "Настройки Android: чтобы VPN включался сам", "›", R.drawable.ic_shield) { openVpnSettings() })
        c.addView(row("Поддержка", "$SUPPORT_MAIL\nВ теме письма просим писать «VPN».", "⧉", R.drawable.ic_help) {
            (getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager).setPrimaryClip(ClipData.newPlainText("glika", SUPPORT_MAIL)); toast("Почта скопирована")
        })
        c.addView(row("Выйти", "Отключить этот телефон от семьи", "›", R.drawable.ic_key) {
            confirm("Выйти? Чтобы войти снова, понадобится новый код.") { logout() }
        })
        c.addView(center("GlikaVPN Family " + version(), 12f, C.DIM), match(10))
        setScreen(page(c))
    }
}
