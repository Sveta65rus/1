package ru.glika.vpn

import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.Typeface
import android.net.Uri
import android.net.VpnService
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.OpenableColumns
import android.provider.Settings
import android.text.SpannableString
import android.text.Spanned
import android.text.style.RelativeSizeSpan
import android.text.style.StyleSpan
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.FrameLayout
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.PopupMenu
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
import com.google.zxing.BinaryBitmap
import com.google.zxing.DecodeHintType
import com.google.zxing.MultiFormatReader
import com.google.zxing.RGBLuminanceSource
import com.google.zxing.common.HybridBinarizer
import com.journeyapps.barcodescanner.ScanContract
import com.journeyapps.barcodescanner.ScanOptions
import kotlin.concurrent.thread

class MainActivity : AppCompatActivity() {

    private lateinit var content: FrameLayout
    private lateinit var nav: LinearLayout
    private val ui = Handler(Looper.getMainLooper())
    private var tab = 0
    private var inSub = false

    // живые элементы главного экрана
    private var power: PowerButton? = null
    private var pill: TextView? = null
    private var sub: TextView? = null
    private var upTv: TextView? = null
    private var downTv: TextView? = null
    private var speedTv: TextView? = null
    private var msgTv: TextView? = null
    private var lastRx = 0L
    private var lastTx = 0L
    private var lastT = 0L

    private val vpnPerm = registerForActivityResult(ActivityResultContracts.StartActivityForResult()) { r ->
        if (r.resultCode == Activity.RESULT_OK) Vpn.connect()
        else Toast.makeText(this, "Нужно разрешение на VPN", Toast.LENGTH_SHORT).show()
    }
    private val pickFile = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri -> uri?.let { importFile(it) } }
    private val pickImage = registerForActivityResult(ActivityResultContracts.GetContent()) { uri -> uri?.let { importImage(it) } }
    private val scanQr = registerForActivityResult(ScanContract()) { r -> r.contents?.let { importText(it, "QR") } }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setBackgroundColor(C.BG) }
        content = FrameLayout(this)
        root.addView(content, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f))
        nav = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            setBackgroundColor(0xFF08170F.toInt())
            setPadding(0, dp(6), 0, dp(6))
        }
        root.addView(nav, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        setContentView(root)
        // Android 15 рисует приложение под системными панелями — отступаем от них и от выреза камеры
        ViewCompat.setOnApplyWindowInsetsListener(root) { v, insets ->
            val b = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout() or WindowInsetsCompat.Type.ime())
            v.setPadding(b.left, b.top, b.right, b.bottom)
            WindowInsetsCompat.CONSUMED
        }

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (inSub) showTab(tab) else finish()
            }
        })

        if (Store.firstRunDone) showTab(0) else showSplash()
    }

    override fun onResume() {
        super.onResume()
        Vpn.onChange = { if (tab == 0 && !inSub) refreshHome() }
        ui.post(ticker)
    }

    override fun onPause() {
        super.onPause()
        Vpn.onChange = null
        ui.removeCallbacks(ticker)
    }

    private val ticker = object : Runnable {
        override fun run() { if (tab == 0 && !inSub) refreshHome(); ui.postDelayed(this, 1000) }
    }

    // ---------- каркас ----------

    private fun setScreen(v: View) { content.removeAllViews(); content.addView(v) }

    private fun scroll(inner: LinearLayout): ScrollView {
        inner.setPadding(dp(16), dp(12), dp(16), dp(20))
        return ScrollView(this).apply { isFillViewport = true; addView(inner) }
    }

    private fun col(): LinearLayout = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }

    private fun title(t: String) = tv(t, 22f, C.TEXT, true).apply { setPadding(0, dp(4), 0, dp(12)) }

    private fun buildNav() {
        nav.removeAllViews()
        val items = listOf(R.drawable.ic_home to "Главная", R.drawable.ic_servers to "Серверы", R.drawable.ic_key to "Конфиги", R.drawable.ic_settings to "Настройки")
        items.forEachIndexed { i, (ic, name) ->
            val c = if (i == tab) C.GREEN else C.DIM
            val b = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL; gravity = Gravity.CENTER
                layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
                setOnClickListener { showTab(i) }
            }
            b.addView(icon(ic, c))
            b.addView(tv(name, 11f, c, i == tab).apply { gravity = Gravity.CENTER })
            nav.addView(b)
        }
    }

    private fun showTab(i: Int) {
        tab = i; inSub = false; nav.visibility = View.VISIBLE; buildNav()
        setScreen(when (i) { 0 -> homeView(); 1 -> routesView(); 2 -> configsView(); else -> settingsView() })
        if (i == 0) refreshHome()
    }

    private fun showSub(titleText: String, body: LinearLayout) {
        inSub = true
        val page = col()
        val head = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }
        head.addView(tv("←", 24f, C.TEXT, true).apply { setPadding(0, 0, dp(14), 0); setOnClickListener { showTab(tab) } })
        head.addView(tv(titleText, 20f, C.TEXT, true))
        page.addView(head)
        page.addView(body)
        setScreen(scroll(page))
    }

    // ---------- заставка ----------

    private fun showSplash() {
        nav.visibility = View.GONE
        val c = col().apply { gravity = Gravity.CENTER; setPadding(dp(24), dp(24), dp(24), dp(24)) }
        c.addView(ImageView(this).apply {
            setImageResource(R.drawable.butterfly_splash)
            layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, 0, 1f)
            adjustViewBounds = true
        })
        c.addView(tv("GLIKAVPN", 34f, C.TEXT, true).apply { gravity = Gravity.CENTER })
        c.addView(neonButton("ПРИСТУПИМ") { Store.firstRunDone = true; showTab(0) })
        setScreen(c)
    }

    // ---------- главная ----------

    private fun homeView(): View {
        val c = col().apply { gravity = Gravity.CENTER_HORIZONTAL }
        val head = LinearLayout(this).apply { gravity = Gravity.CENTER; orientation = LinearLayout.HORIZONTAL }
        head.addView(ImageView(this).apply {
            setImageResource(R.drawable.butterfly)
            layoutParams = LinearLayout.LayoutParams(dp(30), dp(30))
        })
        head.addView(tv("  GLIKA", 20f, C.TEXT, true))
        head.addView(tv("VPN", 20f, C.GREEN, true))
        val top = FrameLayout(this)
        top.addView(head, FrameLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.CENTER))
        top.addView(icon(R.drawable.ic_settings, C.TEXT).apply { setOnClickListener { showTab(3) } },
            FrameLayout.LayoutParams(dp(26), dp(26), Gravity.END or Gravity.CENTER_VERTICAL))
        c.addView(top, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))

        pill = tv("", 14f, C.RED, true).apply {
            gravity = Gravity.CENTER; setPadding(dp(18), dp(8), dp(18), dp(8))
        }
        c.addView(pill, LinearLayout.LayoutParams(ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT)
            .apply { topMargin = dp(14); gravity = Gravity.CENTER_HORIZONTAL })

        sub = tv("", 13f, C.GREEN, true).apply { gravity = Gravity.CENTER }
        c.addView(sub)

        power = PowerButton(this).apply { setOnClickListener { onPower() } }
        c.addView(power, LinearLayout.LayoutParams(dp(320), ViewGroup.LayoutParams.WRAP_CONTENT).apply { topMargin = dp(14); bottomMargin = dp(8); gravity = Gravity.CENTER_HORIZONTAL })

        msgTv = tv("", 13f, C.DIM).apply { gravity = Gravity.CENTER }
        c.addView(msgTv)

        val route = card()
        route.setOnClickListener { showTab(1) }
        val cfg = Store.selected()
        route.addView(tv(cfg?.name ?: "Нет конфигурации", 16f, C.TEXT, true).apply { gravity = Gravity.CENTER })
        route.addView(tv(routeLabel(cfg), 12.5f, C.DIM).apply { gravity = Gravity.CENTER })
        c.addView(route, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT).apply { topMargin = dp(10) })

        val stats = card()
        val r = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        upTv = tv("0 Б", 16f, C.TEXT, true).apply { gravity = Gravity.CENTER }
        downTv = tv("0 Б", 16f, C.TEXT, true).apply { gravity = Gravity.CENTER }
        val a = col().apply { layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f) }
        a.addView(upTv); a.addView(tv("↑ Отправлено", 12f, C.GREEN).apply { gravity = Gravity.CENTER })
        val b = col().apply { layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f) }
        b.addView(downTv); b.addView(tv("↓ Получено", 12f, C.GREEN).apply { gravity = Gravity.CENTER })
        r.addView(a); r.addView(b)
        stats.addView(r, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        speedTv = tv("", 13f, C.GREEN).apply { gravity = Gravity.CENTER }
        stats.addView(speedTv, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))
        c.addView(stats)

        c.addView(tv("Не подключается?", 15f, C.GREEN, true).apply {
            setPadding(0, dp(8), 0, dp(8)); gravity = Gravity.CENTER
            paint.isUnderlineText = true
            setOnClickListener { showHelp() }
        })
        val page = FrameLayout(this)
        page.addView(MatrixRain(this), FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT))
        page.addView(scroll(c))
        return page
    }

    private fun routeLabel(cfg: SavedConfig?): String {
        if (cfg == null) return "Добавьте конфигурацию на вкладке «Конфиги»"
        val orig = confPort(cfg.conf) ?: 0
        return when (val r = Store.route) {
            "auto" -> "Авто: порты $orig → " + FALLBACK_PORTS.joinToString(" → ")
            "orig" -> "Порт из конфигурации: $orig"
            else -> "Порт $r"
        }
    }

    private fun refreshHome() {
        val s = Vpn.state
        power?.mode = when (s) { Vpn.S.OFF -> 0; Vpn.S.CONNECTING -> 1; Vpn.S.ON -> 2 }
        pill?.apply {
            when (s) {
                Vpn.S.OFF -> { text = "НЕ ПОДКЛЮЧЕНО"; setTextColor(C.RED); background = shape(0x22FF4D4D, C.RED, 20, this@MainActivity, 2) }
                Vpn.S.CONNECTING -> { text = "ПОДКЛЮЧАЕМСЯ…"; setTextColor(C.AMBER); background = shape(0x22FFB020, C.AMBER, 20, this@MainActivity, 2) }
                Vpn.S.ON -> { text = "ЗАЩИЩЕНО"; setTextColor(C.GREEN); background = shape(0x2200FF66, C.GREEN, 20, this@MainActivity, 2) }
            }
        }
        sub?.text = if (s == Vpn.S.ON) "ПОДКЛЮЧЕНО" else ""
        msgTv?.text = Vpn.message
        if (s == Vpn.S.ON) {
            val t = Vpn.traffic()
            if (t != null) {
                val now = System.currentTimeMillis()
                downTv?.text = fmtBytes(t.first); upTv?.text = fmtBytes(t.second)
                if (lastT != 0L && now > lastT) {
                    val bps = ((t.first - lastRx) + (t.second - lastTx)) * 8.0 / ((now - lastT) / 1000.0)
                    speedTv?.text = String.format("Скорость: %.1f Мбит/с", bps / 1e6)
                }
                lastRx = t.first; lastTx = t.second; lastT = now
            }
        } else { lastT = 0L; if (s == Vpn.S.OFF) { upTv?.text = "0 Б"; downTv?.text = "0 Б"; speedTv?.text = "" } }
    }

    private fun onPower() {
        when (Vpn.state) {
            Vpn.S.OFF -> {
                if (Store.selected() == null) {
                    Toast.makeText(this, "Сначала добавьте конфигурацию", Toast.LENGTH_SHORT).show(); showTab(2); return
                }
                val i = VpnService.prepare(this)
                if (i != null) vpnPerm.launch(i) else Vpn.connect()
            }
            else -> Vpn.disconnect()
        }
    }

    private fun copy(text: String) {
        (getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager).setPrimaryClip(ClipData.newPlainText("glika", text))
        Toast.makeText(this, "Скопировано", Toast.LENGTH_SHORT).show()
    }

    private fun openUrl(url: String) {
        try { startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
        catch (e: Exception) { copy(url) }
    }

    private fun showHelp() {
        val msg = SpannableString(
            "Если VPN не подключается:\n" +
            "1. Откройте вкладку «Серверы» и выберите порт 5000, 500 или 123 (или оставьте «Авто» — приложение переберёт порты само).\n" +
            "2. Проверьте, что подписка активна, и импортируйте актуальный файл конфигурации.\n\n" +
            "Если не помогло, обратитесь к нам — мы вам обязательно поможем.\n" +
            "$SUPPORT_MAIL\n" +
            "В теме письма просим писать «VPN»."
        )
        val s = msg.indexOf("Если не помогло")
        msg.setSpan(StyleSpan(Typeface.BOLD), s, msg.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
        msg.setSpan(RelativeSizeSpan(1.15f), s, msg.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
        AlertDialog.Builder(this, androidx.appcompat.R.style.Theme_AppCompat_Dialog_Alert)
            .setTitle("Не подключается?").setMessage(msg)
            .setPositiveButton("Скопировать почту") { _, _ -> copy(SUPPORT_MAIL) }
            .setNegativeButton("Закрыть", null).show()
    }

    // ---------- маршруты ----------

    private fun routesView(): View {
        val c = col()
        c.addView(title("Серверы и порты"))
        val cfg = Store.selected()
        val orig = cfg?.let { confPort(it.conf) } ?: 443
        data class R(val key: String, val name: String, val sub: String)
        val items = mutableListOf(
            R("auto", "Авто (рекомендуется)", "Перебор портов: $orig → " + FALLBACK_PORTS.joinToString(" → ")),
            R("orig", "Порт из конфигурации ($orig)", "Основной порт сервера")
        )
        FALLBACK_PORTS.forEach { items.add(R(it.toString(), "Порт $it", "Запасной порт")) }
        items.forEach { it0 ->
            val sel = Store.route == it0.key
            val r = row(it0.name, it0.sub, if (sel) "✓" else "○") {
                Store.route = it0.key
                if (Vpn.state != Vpn.S.OFF) Toast.makeText(this, "Применится при следующем подключении", Toast.LENGTH_SHORT).show()
                showTab(1)
            }
            if (sel) r.background = shape(0x2200FF66, C.GREEN, 14, this, 2)
            c.addView(r)
        }
        c.addView(tv("Все порты ведут на один и тот же сервер. Если один порт блокируется вашим провайдером, выберите другой.", 12.5f, C.DIM))
        return scroll(c)
    }

    // ---------- конфигурации ----------

    private fun configsView(): View {
        val c = col()
        c.addView(title("Подключить конфигурацию"))
        val tiles = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        fun tile(t: String, image: Int, f: () -> Unit) = card().apply {
            gravity = Gravity.CENTER
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply { marginEnd = dp(8) }
            addView(icon(image, C.GREEN, 36))
            addView(tv(t, 13f, C.TEXT, true).apply { gravity = Gravity.CENTER })
            setOnClickListener { f() }
        }
        tiles.addView(tile("ГАЛЕРЕЯ", R.drawable.ic_gallery) { pickImage.launch("image/*") })
        tiles.addView(tile("Сканировать QR", R.drawable.ic_qr) {
            scanQr.launch(ScanOptions().setBeepEnabled(false).setPrompt("Наведите камеру на QR-код").setOrientationLocked(false))
        })
        c.addView(tiles)
        c.addView(tv("Импортированные конфигурации", 15f, C.TEXT, true).apply { setPadding(0, dp(8), 0, dp(8)) })

        val list = Store.configs()
        if (list.isEmpty()) c.addView(tv("Пока нет конфигураций. Скачайте файл на glika.ru/vpn или получите его у бота и импортируйте.", 13f, C.DIM))
        c.addView(neonButton("Купить GlikaVPN") { openUrl(BUY_URL) })
        list.forEach { cfg ->
            val sel = cfg.id == Store.selected()?.id
            val r = row((if (sel) "✓ " else "") + cfg.name, "AmneziaWG · " + confHost(cfg.conf) + ":" + (confPort(cfg.conf) ?: ""), "⋮")
            r.setOnClickListener {
                val pm = PopupMenu(this, r)
                pm.menu.add("Выбрать"); pm.menu.add("Переименовать"); pm.menu.add("Удалить")
                pm.setOnMenuItemClickListener { m ->
                    when (m.title.toString()) {
                        "Выбрать" -> { Store.selectedId = cfg.id; showTab(2) }
                        "Переименовать" -> renameDialog(cfg)
                        else -> { Store.remove(cfg.id); showTab(2) }
                    }
                    true
                }
                pm.show()
            }
            c.addView(r)
        }
        c.addView(neonButton("＋ Импортировать из файла") { pickFile.launch(arrayOf("*/*")) })
        c.addView(neonButton("Вставить из буфера обмена") {
            val cm = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            val t = cm.primaryClip?.getItemAt(0)?.coerceToText(this)?.toString() ?: ""
            importText(t, "Конфигурация")
        })
        return scroll(c)
    }

    private fun renameDialog(cfg: SavedConfig) {
        val et = android.widget.EditText(this).apply { setText(cfg.name); setTextColor(C.TEXT) }
        AlertDialog.Builder(this, androidx.appcompat.R.style.Theme_AppCompat_Dialog_Alert)
            .setTitle("Название").setView(et)
            .setPositiveButton("OK") { _, _ -> Store.rename(cfg.id, et.text.toString().ifBlank { cfg.name }); showTab(2) }
            .setNegativeButton("Отмена", null).show()
    }

    private fun importText(text: String, nameHint: String) {
        val t = text.trim()
        if (!validConf(t)) { Toast.makeText(this, "Не удалось разобрать конфигурацию", Toast.LENGTH_LONG).show(); return }
        val n = Store.configs().size + 1
        Store.add(if (nameHint == "QR" || nameHint == "Конфигурация") "GlikaVPN $n" else nameHint, t)
        Toast.makeText(this, "Конфигурация добавлена", Toast.LENGTH_SHORT).show()
        showTab(2)
    }

    private fun importFile(uri: Uri) {
        try {
            val text = contentResolver.openInputStream(uri)!!.bufferedReader().use { it.readText() }
            var name = "GlikaVPN"
            contentResolver.query(uri, null, null, null, null)?.use { cur ->
                val i = cur.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                if (i >= 0 && cur.moveToFirst()) name = cur.getString(i).substringBeforeLast('.')
            }
            importText(text, name)
        } catch (e: Exception) {
            Toast.makeText(this, "Не удалось прочитать файл", Toast.LENGTH_LONG).show()
        }
    }

    private fun importImage(uri: Uri) {
        try {
            val opts = BitmapFactory.Options().apply { inSampleSize = 2 }
            val bmp = contentResolver.openInputStream(uri).use { BitmapFactory.decodeStream(it, null, opts) }!!
            val px = IntArray(bmp.width * bmp.height)
            bmp.getPixels(px, 0, bmp.width, 0, 0, bmp.width, bmp.height)
            val src = RGBLuminanceSource(bmp.width, bmp.height, px)
            val res = MultiFormatReader().decode(BinaryBitmap(HybridBinarizer(src)), mapOf(DecodeHintType.TRY_HARDER to true))
            importText(res.text, "QR")
        } catch (e: Exception) {
            Toast.makeText(this, "QR-код на картинке не найден", Toast.LENGTH_LONG).show()
        }
    }

    // ---------- настройки ----------

    private fun settingsView(): View {
        val c = col()
        c.addView(title("Настройки"))
        c.addView(row("Купить GlikaVPN", "Подписка и личный кабинет на glika.ru/vpn", "›", R.drawable.ic_cart) { openUrl(BUY_URL) })
        c.addView(row("Подключение", "Протокол, порты, автоперебор", "›", R.drawable.ic_link) { connectionSettings() })
        c.addView(row("Безопасность и туннелирование", "Kill Switch, DNS, раздельное туннелирование", "›", R.drawable.ic_shield) { securityScreen() })
        c.addView(row("Резервная копия", "Экспорт и импорт конфигураций", "›", R.drawable.ic_backup) { backupScreen() })
        c.addView(row("Язык", "Русский", "›", R.drawable.ic_globe) { Toast.makeText(this, "Пока доступен только русский", Toast.LENGTH_SHORT).show() })
        c.addView(row("Не подключается?", "Помощь и связь с поддержкой", "›", R.drawable.ic_help) { showHelp() })
        c.addView(row("Информация", "О приложении и услугах GLIKA IT", "›", R.drawable.ic_info) { aboutScreen() })
        return scroll(c)
    }

    private fun connectionSettings() {
        val c = col()
        c.addView(row("Протокол", "AmneziaWG (быстрый и устойчивый)", "✓"))
        val sw = SwitchCompat(this).apply { isChecked = Store.autoConnectAllowed; setOnCheckedChangeListener { _, v -> Store.autoConnectAllowed = v } }
        val r = row("Автоперебор портов", "Если порт не отвечает, пробовать 5000, 500, 123")
        r.addView(sw)
        c.addView(r)
        showSub("Подключение", c)
    }

    private fun securityScreen() {
        val c = col()
        c.addView(row("Kill Switch", "Блокировать интернет при обрыве VPN. Включается в настройках Android → VPN → «Всегда включённый VPN» и «Блокировать подключения без VPN».", "›") {
            try { startActivity(Intent(Settings.ACTION_VPN_SETTINGS)) } catch (e: Exception) {
                Toast.makeText(this, "Откройте Настройки → VPN", Toast.LENGTH_LONG).show()
            }
        })
        c.addView(row("Защита DNS", "Запросы имён идут через DNS сервера GlikaVPN (из конфигурации)"))
        c.addView(tv("Раздельное туннелирование", 15f, C.TEXT, true).apply { setPadding(0, dp(10), 0, dp(8)) })
        val modes = listOf("all" to "Все приложения через VPN", "include" to "Только выбранные приложения", "exclude" to "Исключить выбранные приложения")
        modes.forEach { (k, name) ->
            c.addView(row(name, null, if (Store.splitMode == k) "●" else "○") { Store.splitMode = k; securityScreen() })
        }
        if (Store.splitMode != "all") {
            c.addView(tv("Приложения (${Store.splitApps.size})", 15f, C.TEXT, true).apply { setPadding(0, dp(10), 0, dp(8)) })
            val holder = col()
            holder.addView(tv("Загрузка списка…", 13f, C.DIM))
            c.addView(holder)
            thread {
                val pm = packageManager
                val intent = Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
                val apps = pm.queryIntentActivities(intent, 0)
                    .map { it.activityInfo.packageName to it }
                    .filter { it.first != packageName }
                    .distinctBy { it.first }
                    .sortedBy { it.second.loadLabel(pm).toString().lowercase() }
                runOnUiThread {
                    holder.removeAllViews()
                    apps.forEach { (pkg, ri) ->
                        val r = row(ri.loadLabel(pm).toString(), null)
                        r.addView(SwitchCompat(this).apply {
                            isChecked = pkg in Store.splitApps
                            setOnCheckedChangeListener { _, on ->
                                Store.splitApps = if (on) Store.splitApps + pkg else Store.splitApps - pkg
                            }
                        })
                        holder.addView(r)
                    }
                }
            }
        }
        c.addView(tv("Изменения применяются при следующем подключении.", 12.5f, C.DIM))
        showSub("Безопасность и туннелирование", c)
    }

    private fun backupScreen() {
        val c = col()
        c.addView(neonButton("Экспорт конфигураций (поделиться)") {
            val i = Intent(Intent.ACTION_SEND).apply { type = "text/plain"; putExtra(Intent.EXTRA_TEXT, Store.exportJson()) }
            startActivity(Intent.createChooser(i, "Экспорт"))
        })
        c.addView(neonButton("Импорт из буфера обмена") {
            val cm = getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
            val t = cm.primaryClip?.getItemAt(0)?.coerceToText(this)?.toString() ?: ""
            try { val n = Store.importJson(t); Toast.makeText(this, "Импортировано: $n", Toast.LENGTH_SHORT).show() }
            catch (e: Exception) { Toast.makeText(this, "В буфере нет копии конфигураций", Toast.LENGTH_LONG).show() }
        })
        c.addView(tv("Копия содержит приватные ключи. Не передавайте её посторонним.", 12.5f, C.DIM))
        showSub("Резервная копия", c)
    }

    private fun aboutScreen() {
        val c = col()
        val v = try { packageManager.getPackageInfo(packageName, 0).versionName } catch (e: Exception) { "" }
        c.addView(ImageView(this).apply { setImageResource(R.drawable.butterfly); layoutParams = LinearLayout.LayoutParams(dp(110), dp(110)).apply { gravity = Gravity.CENTER_HORIZONTAL } })
        c.addView(tv("GlikaVPN $v", 18f, C.TEXT, true).apply { gravity = Gravity.CENTER })
        c.addView(tv("Протокол AmneziaWG", 13f, C.DIM).apply { gravity = Gravity.CENTER })
        c.addView(row("Купить GlikaVPN", "glika.ru/vpn", "›", R.drawable.ic_cart) { openUrl(BUY_URL) })
        c.addView(row("GLIKA IT", "IT-обслуживание, ремонт компьютерной техники, сети и Wi-Fi, цифровая безопасность, Telegram-боты для бизнеса. Южно-Сахалинск.\nglika.ru/it", "›", R.drawable.ic_globe) { openUrl(IT_URL) })
        c.addView(row("Поддержка", SUPPORT_MAIL + "\nВ теме письма просим писать «VPN».", "⧉") { copy(SUPPORT_MAIL) })
        showSub("Информация", c)
    }
}
