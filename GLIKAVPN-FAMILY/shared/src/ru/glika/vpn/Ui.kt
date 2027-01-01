package ru.glika.vpn

import android.content.Context
import android.graphics.ColorMatrix
import android.graphics.ColorMatrixColorFilter
import android.view.animation.AlphaAnimation
import android.view.animation.Animation
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.view.Gravity
import android.view.ViewGroup
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView

object C {
    const val BG = 0xFF05100A.toInt()
    const val CARD = 0xFF0B1A12.toInt()
    const val STROKE = 0xFF174B2D.toInt()
    const val GREEN = 0xFF00FF66.toInt()
    const val TEXT = 0xFFE8FFF0.toInt()
    const val DIM = 0xFF8FB5A0.toInt()
    const val RED = 0xFFFF4D4D.toInt()
    const val AMBER = 0xFFFFB020.toInt()
}

fun Context.dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

fun shape(fill: Int, stroke: Int = 0, radiusDp: Int = 14, ctx: Context, strokeDp: Int = 1): GradientDrawable =
    GradientDrawable().apply {
        setColor(fill)
        cornerRadius = ctx.dp(radiusDp).toFloat()
        if (stroke != 0) setStroke(ctx.dp(strokeDp), stroke)
    }

fun Context.tv(text: String, size: Float = 15f, color: Int = C.TEXT, bold: Boolean = false): TextView =
    TextView(this).apply {
        this.text = text; textSize = size; setTextColor(color)
        if (bold) setTypeface(typeface, Typeface.BOLD)
    }

fun Context.card(): LinearLayout = LinearLayout(this).apply {
    orientation = LinearLayout.VERTICAL
    background = shape(C.CARD, C.STROKE, 14, this@card)
    setPadding(dp(14), dp(12), dp(14), dp(12))
    layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        .apply { bottomMargin = dp(10) }
}

fun Context.neonButton(text: String, onClick: () -> Unit): TextView = TextView(this).apply {
    this.text = text; textSize = 15f; setTextColor(C.GREEN); gravity = Gravity.CENTER
    setTypeface(typeface, Typeface.BOLD)
    background = shape(0x2200FF66, C.GREEN, 22, this@neonButton, 2)
    setPadding(dp(16), dp(13), dp(16), dp(13))
    layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
        .apply { topMargin = dp(8); bottomMargin = dp(4) }
    setOnClickListener { onClick() }
}

fun Context.icon(res: Int, color: Int = C.GREEN, sizeDp: Int = 24): ImageView = ImageView(this).apply {
    setImageResource(res)
    setColorFilter(color)
    layoutParams = LinearLayout.LayoutParams(dp(sizeDp), dp(sizeDp))
}

fun Context.row(title: String, sub: String?, right: String? = null, icon: Int = 0, onClick: (() -> Unit)? = null): LinearLayout {
    val c = card()
    c.orientation = LinearLayout.HORIZONTAL
    c.gravity = Gravity.CENTER_VERTICAL
    if (icon != 0) c.addView(icon(icon).apply { (layoutParams as LinearLayout.LayoutParams).marginEnd = dp(14) })
    val col = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
    }
    col.addView(tv(title, 16f, C.TEXT, true))
    if (!sub.isNullOrEmpty()) col.addView(tv(sub, 12.5f, C.DIM))
    c.addView(col)
    if (right != null) c.addView(tv(right, 18f, C.GREEN, true))
    if (onClick != null) c.setOnClickListener { onClick() }
    return c
}

/** Кнопка подключения — бабочка: серая (выключено), жёлтая мигает (подключение), зелёная (включено). */
class PowerButton(ctx: Context) : ImageView(ctx) {
    var mode = -1
        set(v) {
            if (field == v) return
            field = v
            clearAnimation()
            when (v) {
                0 -> {
                    colorFilter = ColorMatrixColorFilter(ColorMatrix().apply { setSaturation(0f) })
                    imageAlpha = 150
                }
                1 -> {
                    // зелёный канал переносим в красный — получается янтарный
                    colorFilter = ColorMatrixColorFilter(ColorMatrix(floatArrayOf(
                        0f, 1f, 0f, 0f, 0f,
                        0f, 0.72f, 0f, 0f, 0f,
                        0f, 0f, 0.3f, 0f, 0f,
                        0f, 0f, 0f, 1f, 0f)))
                    imageAlpha = 255
                    startAnimation(AlphaAnimation(1f, 0.45f).apply {
                        duration = 650; repeatMode = Animation.REVERSE; repeatCount = Animation.INFINITE
                    })
                }
                else -> { colorFilter = null; imageAlpha = 255 }
            }
        }

    init {
        setImageResource(R.drawable.power)
        adjustViewBounds = true
        contentDescription = "Подключить или отключить VPN"
        isClickable = true
        mode = 0
    }
}

fun fmtBytes(b: Long): String = when {
    b < 1024 -> "$b Б"
    b < 1024 * 1024 -> String.format("%.1f КБ", b / 1024.0)
    b < 1024L * 1024 * 1024 -> String.format("%.1f МБ", b / 1048576.0)
    else -> String.format("%.2f ГБ", b / 1073741824.0)
}
