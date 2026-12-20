package hr.nifurdi.printerhub

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Matrix
import android.graphics.RectF
import android.graphics.pdf.PdfRenderer
import android.net.Uri
import android.text.Layout
import android.text.StaticLayout
import android.text.TextPaint
import java.io.ByteArrayOutputStream

// Pretvara datoteku u A4 stranice (150 dpi, crno-bijelo) za USB ispis
object PageRenderer {
    const val W = 1240 // A4 pri 150 dpi
    const val H = 1754

    fun render(ctx: Context, uri: Uri, mime: String, pageAction: (Bitmap) -> Unit) {
        when {
            mime == "application/pdf" -> renderPdf(ctx, uri, pageAction)
            mime.startsWith("image/") -> pageAction(renderImage(ctx, uri))
            else -> renderText(ctx, uri, pageAction)
        }
    }

    private fun blank(): Bitmap {
        val b = Bitmap.createBitmap(W, H, Bitmap.Config.ARGB_8888)
        b.eraseColor(Color.WHITE)
        return b
    }

    private fun renderPdf(ctx: Context, uri: Uri, action: (Bitmap) -> Unit) {
        val pfd = ctx.contentResolver.openFileDescriptor(uri, "r")
            ?: throw IllegalStateException("PDF se ne može otvoriti.")
        pfd.use { fd ->
            PdfRenderer(fd).use { renderer ->
                for (i in 0 until renderer.pageCount) {
                    renderer.openPage(i).use { page ->
                        val bmp = blank()
                        val scale = minOf(W.toFloat() / page.width, H.toFloat() / page.height)
                        val m = Matrix().apply { setScale(scale, scale) }
                        page.render(bmp, null, m, PdfRenderer.Page.RENDER_MODE_FOR_PRINT)
                        action(bmp)
                        bmp.recycle()
                    }
                }
            }
        }
    }

    private fun renderImage(ctx: Context, uri: Uri): Bitmap {
        val src = ctx.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it) }
            ?: throw IllegalStateException("Slika se ne može otvoriti.")
        val out = blank()
        val scale = minOf(W.toFloat() / src.width, H.toFloat() / src.height)
        val w = src.width * scale
        val h = src.height * scale
        val l = (W - w) / 2f
        val t = (H - h) / 2f
        Canvas(out).drawBitmap(src, null, RectF(l, t, l + w, t + h), null)
        src.recycle()
        return out
    }

    private fun renderText(ctx: Context, uri: Uri, action: (Bitmap) -> Unit) {
        val text = ctx.contentResolver.openInputStream(uri)
            ?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }
            ?: throw IllegalStateException("Tekst se ne može otvoriti.")
        val margin = 120
        val contentW = W - 2 * margin
        val contentH = H - 2 * margin
        val paint = TextPaint().apply {
            textSize = 24f
            color = Color.BLACK
            isAntiAlias = true
        }
        val layout = StaticLayout.Builder.obtain(text, 0, text.length, paint, contentW)
            .setAlignment(Layout.Alignment.ALIGN_NORMAL)
            .setIncludePad(false)
            .build()
        val pages = maxOf(1, (layout.height + contentH - 1) / contentH)
        for (p in 0 until pages) {
            val bmp = blank()
            val c = Canvas(bmp)
            c.translate(margin.toFloat(), (margin - p * contentH).toFloat())
            c.clipRect(0f, (p * contentH).toFloat(), contentW.toFloat(), ((p + 1) * contentH).toFloat())
            layout.draw(c)
            action(bmp)
            bmp.recycle()
        }
    }
}

// PCL 5 raster: većina USB laserskih pisača (HP, Brother, Canon, Samsung...) to razumije
object PclEncoder {
    private fun esc(s: String): ByteArray = byteArrayOf(0x1B) + s.toByteArray(Charsets.US_ASCII)

    fun page(bmp: Bitmap): ByteArray {
        val w = bmp.width
        val h = bmp.height
        val rowBytes = (w + 7) / 8
        val out = ByteArrayOutputStream(rowBytes * h + 512)
        out.write(esc("&l26A"))   // papir: A4
        out.write(esc("&l0O"))    // uspravno
        out.write(esc("*t150R"))  // rezolucija 150 dpi
        out.write(esc("*r${w}S"))  // širina rastera u pikselima
        out.write(esc("*r${h}T"))  // visina rastera u pikselima
        out.write(esc("*r1A"))     // početak rastera
        out.write(esc("*b0M"))     // bez kompresije
        val pixels = IntArray(w)
        val row = ByteArray(rowBytes)
        for (y in 0 until h) {
            bmp.getPixels(pixels, 0, w, 0, y, w, 1)
            java.util.Arrays.fill(row, 0)
            for (x in 0 until w) {
                val p = pixels[x]
                val lum = (Color.red(p) * 299 + Color.green(p) * 587 + Color.blue(p) * 114) / 1000
                if (lum < 128) {
                    val idx = x shr 3
                    row[idx] = (row[idx].toInt() or (0x80 shr (x and 7))).toByte()
                }
            }
            out.write(esc("*b${rowBytes}W"))
            out.write(row)
        }
        out.write(esc("*rB"))  // kraj rastera
        out.write(0x0C)        // izbaci stranicu
        return out.toByteArray()
    }

    val RESET: ByteArray = esc("E")
}
