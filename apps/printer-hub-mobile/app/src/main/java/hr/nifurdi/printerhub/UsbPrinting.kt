package hr.nifurdi.printerhub

import android.app.Activity
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.hardware.usb.UsbConstants
import android.hardware.usb.UsbDevice
import android.hardware.usb.UsbDeviceConnection
import android.hardware.usb.UsbEndpoint
import android.hardware.usb.UsbInterface
import android.hardware.usb.UsbManager
import android.net.Uri
import android.os.Build
import android.widget.Toast

// Ispis izravno na USB pisač (kabel + OTG/USB-C), bez WiFi-ja i bez računala
object UsbPrinting {
    private const val ACTION_PERMISSION = "hr.nifurdi.printerhub.USB_PERMISSION"

    private fun findPrinter(usb: UsbManager): Pair<UsbDevice, UsbInterface>? {
        for (dev in usb.deviceList.values) {
            for (i in 0 until dev.interfaceCount) {
                val intf = dev.getInterface(i)
                if (intf.interfaceClass == UsbConstants.USB_CLASS_PRINTER) return dev to intf
            }
        }
        return null
    }

    fun print(activity: Activity, uri: Uri, mime: String) {
        val usb = activity.getSystemService(Context.USB_SERVICE) as UsbManager
        val (dev, intf) = findPrinter(usb) ?: run {
            toast(activity, "Nema USB pisača. Spoji pisač kabelom preko OTG adaptera.")
            return
        }
        if (usb.hasPermission(dev)) {
            Thread { runJob(activity, usb, dev, intf, uri, mime) }.start()
            return
        }
        val receiver = object : BroadcastReceiver() {
            override fun onReceive(context: Context?, intent: Intent?) {
                activity.unregisterReceiver(this)
                if (intent?.action == ACTION_PERMISSION &&
                    intent.getBooleanExtra(UsbManager.EXTRA_PERMISSION_GRANTED, false)
                ) {
                    Thread { runJob(activity, usb, dev, intf, uri, mime) }.start()
                } else {
                    toast(activity, "Dopuštenje za USB pisač nije odobreno.")
                }
            }
        }
        val filter = IntentFilter(ACTION_PERMISSION)
        if (Build.VERSION.SDK_INT >= 33) {
            activity.registerReceiver(receiver, filter, Context.RECEIVER_NOT_EXPORTED)
        } else {
            activity.registerReceiver(receiver, filter)
        }
        val flags = if (Build.VERSION.SDK_INT >= 31) PendingIntent.FLAG_MUTABLE else 0
        val pi = PendingIntent.getBroadcast(
            activity, 0, Intent(ACTION_PERMISSION).setPackage(activity.packageName), flags
        )
        usb.requestPermission(dev, pi)
    }

    private fun runJob(
        activity: Activity, usb: UsbManager, dev: UsbDevice, intf: UsbInterface, uri: Uri, mime: String,
    ) {
        try {
            val conn = usb.openDevice(dev) ?: throw IllegalStateException("Ne mogu otvoriti USB pisač.")
            val ep = findOutEndpoint(intf) ?: throw IllegalStateException("Pisač nema izlazni kanal.")
            if (!conn.claimInterface(intf, true)) throw IllegalStateException("Pisač je zauzet.")
            try {
                send(conn, ep, PclEncoder.RESET)
                PageRenderer.render(activity, uri, mime) { bmp -> send(conn, ep, PclEncoder.page(bmp)) }
                send(conn, ep, PclEncoder.RESET)
            } finally {
                conn.releaseInterface(intf)
                conn.close()
            }
            toast(activity, "Poslano na USB pisač.")
        } catch (e: Exception) {
            toast(activity, e.message ?: "Greška USB ispisa.")
        }
    }

    private fun findOutEndpoint(intf: UsbInterface): UsbEndpoint? {
        for (i in 0 until intf.endpointCount) {
            val ep = intf.getEndpoint(i)
            if (ep.type == UsbConstants.USB_ENDPOINT_XFER_BULK && ep.direction == UsbConstants.USB_DIR_OUT) return ep
        }
        return null
    }

    private fun send(conn: UsbDeviceConnection, ep: UsbEndpoint, data: ByteArray) {
        var off = 0
        while (off < data.size) {
            val n = minOf(16384, data.size - off)
            val chunk = data.copyOfRange(off, off + n)
            val sent = conn.bulkTransfer(ep, chunk, n, 15000)
            if (sent < 0) throw IllegalStateException("Prijenos na pisač nije uspio. Provjeri kabel i pisač.")
            off += n
        }
    }

    private fun toast(activity: Activity, msg: String) {
        activity.runOnUiThread { Toast.makeText(activity, msg, Toast.LENGTH_LONG).show() }
    }
}
