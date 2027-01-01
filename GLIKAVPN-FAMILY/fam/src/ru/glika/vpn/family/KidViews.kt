package ru.glika.vpn.family

import android.content.Context
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.RectF
import android.view.View
import kotlin.math.sin
import ru.glika.vpn.R

// Рисунки взяты из макета Kids (res/drawable-nodpi/kid_*.png), кодом их только двигаем.

/** Бабочка с глазами на экране приветствия — мягко покачивается. */
class ButterflyFriend(ctx: Context) : View(ctx) {
    private val art = BitmapFactory.decodeResource(resources, R.drawable.kid_butterfly)
    private val p = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)

    override fun onDraw(c: Canvas) {
        val t = System.currentTimeMillis() % 100000 / 1000f
        val w = minOf(width * 0.9f, height * 0.94f * art.width / art.height)
        val h = w * art.height / art.width
        val cx = width / 2f
        val cy = height / 2f + sin(t * 2f) * height * 0.015f
        c.drawBitmap(art, null, RectF(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), p)
        if (isShown) postInvalidateDelayed(50)
    }
}

/** Фон для детей: холмы с замком и облаками внизу и порхающая над ними бабочка. */
class KidScene(ctx: Context) : View(ctx) {
    private val p = Paint(Paint.ANTI_ALIAS_FLAG or Paint.FILTER_BITMAP_FLAG)
    private val land = BitmapFactory.decodeResource(resources, R.drawable.kid_scene)
    private val small = BitmapFactory.decodeResource(resources, R.drawable.kid_small)

    override fun onDraw(c: Canvas) {
        val w = width.toFloat(); val h = height.toFloat()
        val t = System.currentTimeMillis() % 1000000 / 1000f
        val top = h - w * land.height / land.width
        c.drawBitmap(land, null, RectF(0f, top, w, h), p)
        val s = w * 0.13f
        val x = w * (0.5f + 0.09f * sin(t * 0.5f))
        val y = top + w * (0.09f + 0.025f * sin(t * 1.3f))
        val flap = 0.82f + 0.18f * sin(t * 5f)
        c.drawBitmap(small, null, RectF(x - s * flap / 2, y - s / 2, x + s * flap / 2, y + s / 2), p)
        if (isShown) postInvalidateDelayed(50)
    }
}
