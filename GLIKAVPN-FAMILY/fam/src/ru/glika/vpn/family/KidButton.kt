package ru.glika.vpn.family

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.ColorMatrix
import android.graphics.ColorMatrixColorFilter
import android.graphics.Paint
import android.graphics.Rect
import android.graphics.RectF
import android.view.View
import kotlin.math.abs
import kotlin.math.sin
import ru.glika.vpn.R

/**
 * Детская кнопка подключения: бабочка в сердечке.
 * 0 — спит со сложенными крыльями, 1 — просыпается и машет, 2 — раскрыла крылья.
 */
class KidButton(ctx: Context) : View(ctx) {
    var mode = 0
        set(v) { if (field != v) { field = v; invalidate() } }

    private fun load(id: Int) = BitmapFactory.decodeResource(resources, id)
    private val frame = load(R.drawable.kid_btn_frame)
    private val wings = load(R.drawable.kid_btn_wings)
    private val body = load(R.drawable.kid_btn_body)
    private val eyesOpen = load(R.drawable.kid_btn_open)
    private val eyesClosed = load(R.drawable.kid_btn_closed)

    private val p = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
    private val text = Paint(Paint.ANTI_ALIAS_FLAG).apply { textAlign = Paint.Align.CENTER; isFakeBoldText = true; color = 0xE6BEC8C3.toInt() }
    private val src = Rect()
    private val dst = RectF()
    private var open = 0.3f

    // спит — серый, просыпается — тёплый жёлтый, под защитой — родной зелёный
    private val grey = ColorMatrixColorFilter(ColorMatrix(floatArrayOf(
        .24f, .44f, .12f, 0f, 0f,
        .24f, .44f, .12f, 0f, 0f,
        .26f, .48f, .13f, 0f, 0f,
        0f, 0f, 0f, 1f, 0f)))
    private val amber = ColorMatrixColorFilter(ColorMatrix(floatArrayOf(
        .2f, 1.05f, 0f, 0f, 0f,
        0f, .8f, 0f, 0f, 0f,
        0f, 0f, .3f, 0f, 0f,
        0f, 0f, 0f, 1f, 0f)))

    init {
        contentDescription = "Включить защиту"
        isClickable = true
    }

    override fun onMeasure(widthMeasureSpec: Int, heightMeasureSpec: Int) {
        val w = MeasureSpec.getSize(widthMeasureSpec)
        setMeasuredDimension(w, w)
    }

    private fun half(c: Canvas, b: Bitmap, left: Boolean, k: Float) {
        val mid = width / 2f
        src.set(if (left) 0 else b.width / 2, 0, if (left) b.width / 2 else b.width, b.height)
        dst.set(if (left) mid - mid * k else mid, 0f, if (left) mid else mid + mid * k, height.toFloat())
        c.drawBitmap(b, src, dst, p)
    }

    private fun layer(c: Canvas, b: Bitmap) {
        dst.set(0f, 0f, width.toFloat(), height.toFloat())
        c.drawBitmap(b, null, dst, p)
    }

    override fun onDraw(c: Canvas) {
        val t = System.currentTimeMillis() % 100000 / 1000f
        val target = when (mode) {
            0 -> 0.3f + 0.02f * sin(t * 2f)                       // дышит во сне
            1 -> 0.68f + 0.32f * sin(t * 9f)                      // машет крыльями
            else -> if (t % 3f > 2.4f) 1f - 0.3f * abs(sin((t % 3f - 2.4f) / 0.6f * 6.283f)) else 1f
        }
        open = if (mode == 1) target else open + (target - open) * 0.25f
        p.colorFilter = when (mode) { 0 -> grey; 1 -> amber; else -> null }
        layer(c, frame)
        half(c, wings, true, open)
        half(c, wings, false, open)
        layer(c, body)
        layer(c, if (mode == 0) eyesClosed else eyesOpen)
        if (mode == 0) {
            for (i in 0..1) {
                text.textSize = width * (0.06f + 0.023f * i)
                c.drawText("z", width * (0.68f + 0.065f * i), height * (0.25f - 0.05f * i) - width * 0.01f * sin(t * 2f + i), text)
            }
        }
        if (isShown) postInvalidateDelayed(40)
    }
}
