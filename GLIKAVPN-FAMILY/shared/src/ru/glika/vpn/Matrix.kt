package ru.glika.vpn

import android.content.Context
import android.graphics.Canvas
import android.graphics.Paint
import android.view.View
import kotlin.random.Random

/** Фон «матрица»: падающие цифры, катакана и иероглифы, как на иконке. */
class MatrixRain(ctx: Context) : View(ctx) {
    private val glyphs = "01234567890101アイウエオカキクケコサシスセソタチツテトナニヌネノ日月火水木金土山川人中大小上下天地"
    private val cell = ctx.dp(15)
    private val tail = 14
    private val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply { textSize = ctx.dp(12).toFloat(); textAlign = Paint.Align.CENTER }

    private var cols = 0
    private var rows = 0
    private var head = FloatArray(0)
    private var speed = FloatArray(0)
    private var chars = CharArray(0)
    private var last = 0L

    override fun onSizeChanged(w: Int, h: Int, oldw: Int, oldh: Int) {
        cols = w / cell + 1
        rows = h / cell + 1
        head = FloatArray(cols) { Random.nextInt(-rows, rows).toFloat() }
        speed = FloatArray(cols) { 4f + Random.nextFloat() * 7f } // клеток в секунду
        chars = CharArray(cols * rows) { glyphs.random() }
        last = 0L
    }

    override fun onDraw(c: Canvas) {
        if (cols == 0 || rows == 0) return
        val now = System.currentTimeMillis()
        val dt = if (last == 0L) 0f else minOf((now - last) / 1000f, 0.2f)
        last = now
        // часть символов меняется на лету
        repeat(cols * rows / 60) { chars[Random.nextInt(chars.size)] = glyphs.random() }
        for (x in 0 until cols) {
            head[x] += speed[x] * dt
            if (head[x] - tail > rows) {
                head[x] = -Random.nextInt(rows).toFloat()
                speed[x] = 4f + Random.nextFloat() * 7f
            }
            val h = head[x].toInt()
            for (i in 0 until tail) {
                val y = h - i
                if (y < 0 || y >= rows) continue
                paint.color = if (i == 0) 0x99CCFFDD.toInt() else ((80 * (tail - i) / tail) shl 24) or 0x00FF66
                c.drawText(chars, y * cols + x, 1, x * cell + cell / 2f, (y + 1) * cell.toFloat(), paint)
            }
        }
        if (isShown) postInvalidateDelayed(66)
    }

    override fun onWindowVisibilityChanged(visibility: Int) {
        super.onWindowVisibilityChanged(visibility)
        if (visibility == VISIBLE) { last = 0L; invalidate() }
    }
}
