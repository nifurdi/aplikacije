package hr.nifurdi.printerhub

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.graphics.BitmapFactory
import android.graphics.Color
import android.graphics.RectF
import android.graphics.pdf.PdfDocument
import android.net.Uri
import android.os.Bundle
import android.os.CancellationSignal
import android.os.ParcelFileDescriptor
import android.print.PageRange
import android.print.PrintAttributes
import android.print.PrintDocumentAdapter
import android.print.PrintDocumentInfo
import android.print.PrintManager
import android.provider.OpenableColumns
import android.text.Layout
import android.text.StaticLayout
import android.text.TextPaint
import android.webkit.MimeTypeMap
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import java.io.File

class MainActivity : Activity() {

    private var pickedUri: Uri? = null
    private lateinit var info: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        info = TextView(this).apply {
            textSize = 16f
            setPadding(0, 24, 0, 24)
            text = "Odaberi PDF, sliku ili TXT datoteku i ispiši je na pisaču u mreži."
        }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(48, 96, 48, 48)
        }
        root.addView(TextView(this).apply { text = "Printer Hub"; textSize = 26f })
        root.addView(info)
        root.addView(Button(this).apply { text = "Odaberi datoteku"; setOnClickListener { pickFile() } })
        root.addView(Button(this).apply { text = "Ispiši (WiFi pisač)"; setOnClickListener { printPicked() } })
        root.addView(Button(this).apply { text = "Ispiši na USB pisač (kabel)"; setOnClickListener { printUsb() } })
        setContentView(root)
        handleIntent(intent)
    }

    override fun onNewIntent(intent: Intent?) {
        super.onNewIntent(intent)
        handleIntent(intent)
    }

    // Dijeljenje iz drugih aplikacija (izbornik Podijeli)
    private fun handleIntent(i: Intent?) {
        if (i == null || i.action != Intent.ACTION_SEND) return
        @Suppress("DEPRECATION")
        val stream = i.getParcelableExtra<Uri>(Intent.EXTRA_STREAM)
        if (stream != null) {
            setPicked(stream)
        } else {
            val text = i.getStringExtra(Intent.EXTRA_TEXT)
            if (text != null) {
                val f = File(cacheDir, "tekst.txt")
                f.writeText(text)
                setPicked(Uri.fromFile(f))
            }
        }
    }

    private fun setPicked(uri: Uri) {
        pickedUri = uri
        info.text = "Odabrano: ${displayName(uri)}"
    }

    private fun pickFile() {
        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = "*/*"
            putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("application/pdf", "image/*", "text/plain"))
        }
        startActivityForResult(intent, REQ_PICK)
    }

    @Suppress("DEPRECATION")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == REQ_PICK && resultCode == RESULT_OK) {
            data?.data?.let { setPicked(it) }
        }
    }

    // Otvara Android sustav za ispis: sam pronalazi pisače u mreži (Mopria / IPP)
    private fun printPicked() {
        val uri = pickedUri
        if (uri == null) {
            toast("Najprije odaberi datoteku.")
            return
        }
        val name = displayName(uri)
        val mime = mimeOf(uri, name)
        if (!(mime == "application/pdf" || mime.startsWith("image/") || mime == "text/plain")) {
            toast("Format nije podržan. Ispis: PDF, slika ili TXT.")
            return
        }
        val pm = getSystemService(Context.PRINT_SERVICE) as PrintManager
        pm.print(
            name,
            FilePrintAdapter(this, uri, name, mime),
            PrintAttributes.Builder().setMediaSize(PrintAttributes.MediaSize.ISO_A4).build(),
        )
    }

    private fun printUsb() {
        val uri = pickedUri
        if (uri == null) {
            toast("Najprije odaberi datoteku.")
            return
        }
        val name = displayName(uri)
        val mime = mimeOf(uri, name)
        if (!(mime == "application/pdf" || mime.startsWith("image/") || mime == "text/plain")) {
            toast("Format nije podržan. Ispis: PDF, slika ili TXT.")
            return
        }
        UsbPrinting.print(this, uri, mime)
    }

    private fun mimeOf(uri: Uri, name: String): String {
        contentResolver.getType(uri)?.let { return it }
        val ext = name.substringAfterLast('.', "").lowercase()
        return MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext) ?: ""
    }

    private fun displayName(uri: Uri): String {
        contentResolver.query(uri, null, null, null, null)?.use { c ->
            val idx = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
            if (idx >= 0 && c.moveToFirst()) return c.getString(idx)
        }
        return uri.lastPathSegment ?: "dokument"
    }

    private fun toast(msg: String) {
        Toast.makeText(this, msg, Toast.LENGTH_LONG).show()
    }

    companion object {
        private const val REQ_PICK = 1
    }
}

// Pretvara odabranu datoteku u ispisivi dokument: PDF se šalje izravno, slika i TXT se prije toga pretvaraju u PDF
class FilePrintAdapter(
    private val context: Context,
    private val uri: Uri,
    private val jobName: String,
    private val mime: String,
) : PrintDocumentAdapter() {

    override fun onLayout(
        oldAttributes: PrintAttributes?,
        newAttributes: PrintAttributes,
        cancellationSignal: CancellationSignal?,
        callback: PrintDocumentAdapter.LayoutResultCallback,
        extras: Bundle?,
    ) {
        if (cancellationSignal?.isCanceled == true) {
            callback.onLayoutCancelled()
            return
        }
        val info = PrintDocumentInfo.Builder(jobName)
            .setContentType(PrintDocumentInfo.CONTENT_TYPE_DOCUMENT)
            .setPageCount(PrintDocumentInfo.PAGE_COUNT_UNKNOWN)
            .build()
        callback.onLayoutFinished(info, true)
    }

    override fun onWrite(
        pages: Array<PageRange>?,
        destination: ParcelFileDescriptor,
        cancellationSignal: CancellationSignal?,
        callback: PrintDocumentAdapter.WriteResultCallback,
    ) {
        try {
            ParcelFileDescriptor.AutoCloseOutputStream(destination).use { out ->
                if (mime == "application/pdf") {
                    context.contentResolver.openInputStream(uri)?.use { it.copyTo(out) }
                        ?: throw IllegalStateException("Datoteka se ne može otvoriti.")
                } else {
                    val doc = PdfDocument()
                    try {
                        if (mime.startsWith("image/")) drawImage(doc) else drawText(doc)
                        doc.writeTo(out)
                    } finally {
                        doc.close()
                    }
                }
            }
            callback.onWriteFinished(arrayOf(PageRange.ALL_PAGES))
        } catch (e: Exception) {
            callback.onWriteFailed(e.message ?: "Greška pri pripremi ispisa.")
        }
    }

    private fun drawImage(doc: PdfDocument) {
        val bitmap = context.contentResolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it) }
            ?: throw IllegalStateException("Slika se ne može otvoriti.")
        val pageW = 595 // A4 u točkama
        val pageH = 842
        val margin = 36f
        val maxW = pageW - 2 * margin
        val maxH = pageH - 2 * margin
        val scale = minOf(maxW / bitmap.width, maxH / bitmap.height)
        val w = bitmap.width * scale
        val h = bitmap.height * scale
        val left = (pageW - w) / 2f
        val top = (pageH - h) / 2f
        val page = doc.startPage(PdfDocument.PageInfo.Builder(pageW, pageH, 1).create())
        page.canvas.drawBitmap(bitmap, null, RectF(left, top, left + w, top + h), null)
        doc.finishPage(page)
        bitmap.recycle()
    }

    private fun drawText(doc: PdfDocument) {
        val text = context.contentResolver.openInputStream(uri)
            ?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }
            ?: throw IllegalStateException("Tekst se ne može otvoriti.")
        val pageW = 595
        val pageH = 842
        val margin = 36
        val contentW = pageW - 2 * margin
        val contentH = pageH - 2 * margin
        val paint = TextPaint().apply {
            textSize = 11f
            color = Color.BLACK
            isAntiAlias = true
        }
        val layout = StaticLayout.Builder.obtain(text, 0, text.length, paint, contentW)
            .setAlignment(Layout.Alignment.ALIGN_NORMAL)
            .setIncludePad(false)
            .build()
        val pageCount = maxOf(1, (layout.height + contentH - 1) / contentH)
        for (p in 0 until pageCount) {
            val page = doc.startPage(PdfDocument.PageInfo.Builder(pageW, pageH, p + 1).create())
            val c = page.canvas
            c.translate(margin.toFloat(), (margin - p * contentH).toFloat())
            c.clipRect(0f, (p * contentH).toFloat(), contentW.toFloat(), ((p + 1) * contentH).toFloat())
            layout.draw(c)
            doc.finishPage(page)
        }
    }
}
