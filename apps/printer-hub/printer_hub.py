"""
Printer Hub 1.0.1
Windows aplikacija: pronalazi pisače na računalu i ispisuje PDF, slike, TXT i DOCX.
Mobitel može slati ispis:
  - preko WiFi-ja (otvori adresu iz aplikacije u pregledniku na mobitelu)
  - kabelom (USB, mobitel u načinu "Prijenos datoteka", odabir datoteke iz aplikacije)
"""
import http.server
import json
import os
import re
import secrets
import socket
import subprocess
import tempfile
import threading
import time
import tkinter as tk
import urllib.parse
from tkinter import ttk, filedialog, messagebox

APP_NAME = "Printer Hub"
APP_VERSION = "1.0.1"
SUPPORTED_EXT = {".pdf", ".jpg", ".jpeg", ".png", ".txt", ".docx"}
POLL_MS = 3000          # koliko često provjeravamo novo spojene pisače
PHONE_PORT = 8765       # port za WiFi stranicu na mobitelu
MAX_UPLOAD = 100 * 1024 * 1024  # najveća datoteka: 100 MB
PHONE_FOLDERS = {"download", "downloads", "preuzimanja", "documents", "dokumenti"}

try:
    import win32print
    import win32api
    import win32com.client
    WIN_OK = True
except ImportError:
    WIN_OK = False


# ---------- pisači i ispis ----------

def list_printers():
    """Vraća imena svih pisača instaliranih ili spojenih na računalo."""
    flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
    return sorted(p["pPrinterName"] for p in win32print.EnumPrinters(flags, None, 2))


def default_printer():
    try:
        return win32print.GetDefaultPrinter()
    except Exception:
        return None


def print_file(path, printer):
    """Šalje datoteku odabranom pisaču preko aplikacije zadužene za taj tip datoteke."""
    if not os.path.isfile(path):
        raise FileNotFoundError("Datoteka ne postoji.")
    ext = os.path.splitext(path)[1].lower()
    if ext not in SUPPORTED_EXT:
        raise ValueError(f"Format {ext} nije podržan.")
    # Verb "printto" ispisuje datoteku na zadanom pisaču bez otvaranja prozora
    result = win32api.ShellExecute(0, "printto", path, f'"{printer}"', ".", 0)
    if result <= 32:
        raise RuntimeError(
            "Windows nije mogao poslati ispis.\n"
            "Provjeri da na računalu postoji aplikacija za ovu vrstu datoteke "
            "(npr. Adobe Reader ili Edge za PDF, Word za DOCX)."
        )


# ---------- WiFi: stranica za mobitel ----------

PHONE_PAGE = """<!doctype html><html lang="hr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Printer Hub</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;padding:20px;background:#111;color:#eee;font-size:18px}
h1{font-size:24px;margin:0 0 12px}
label{display:block;margin-top:14px;color:#aaa}
select,input,button{width:100%;box-sizing:border-box;font-size:18px;padding:14px;margin-top:6px;border-radius:10px;border:0}
button{background:#2d7ff9;color:#fff;margin-top:20px}
#s{margin-top:16px;color:#ccc;min-height:24px}
</style></head><body>
<h1>Printer Hub</h1>
<label>Pisač</label><select id="p"></select>
<label>Datoteka (PDF, JPG, PNG, TXT, DOCX)</label>
<input id="f" type="file" accept=".pdf,.jpg,.jpeg,.png,.txt,.docx">
<button id="b">Ispiši</button>
<div id="s"></div>
<script>
const T = new URLSearchParams(location.search).get('t') || '';
const $ = id => document.getElementById(id);
fetch('/api/printers?t=' + encodeURIComponent(T))
  .then(r => r.ok ? r.json() : Promise.reject(r.status))
  .then(d => d.printers.forEach(name => {
    const o = document.createElement('option'); o.textContent = name; $('p').appendChild(o);
  }))
  .catch(() => $('s').textContent = 'Nije moguće povezati se s računalom. Provjeri adresu i WiFi.');
$('b').onclick = async () => {
  const f = $('f').files[0];
  if (!f) { $('s').textContent = 'Odaberi datoteku.'; return; }
  if (!$('p').value) { $('s').textContent = 'Nema pisača.'; return; }
  $('s').textContent = 'Šaljem...';
  const q = '/api/print?t=' + encodeURIComponent(T) +
            '&printer=' + encodeURIComponent($('p').value) +
            '&name=' + encodeURIComponent(f.name);
  try {
    const r = await fetch(q, { method: 'POST', body: f });
    $('s').textContent = r.ok ? 'Poslano na pisač.' : 'Greška: ' + await r.text();
  } catch (e) { $('s').textContent = 'Greška veze.'; }
};
</script></body></html>"""


class PhoneHandler(http.server.BaseHTTPRequestHandler):
    token = ""  # postavlja se pri pokretanju poslužitelja

    def log_message(self, *args):
        pass  # bez ispisa u konzolu

    def _send(self, code, body, ctype="text/plain; charset=utf-8"):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _authorized(self, qs):
        got = qs.get("t", [""])[0]
        return secrets.compare_digest(got, self.token)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        if u.path == "/":
            return self._send(200, PHONE_PAGE, "text/html; charset=utf-8")
        if not self._authorized(qs):
            return self._send(403, "Pogrešan ili nedostajući kod.")
        if u.path == "/api/printers":
            return self._send(200, json.dumps({"printers": list_printers()}), "application/json")
        self._send(404, "Nije pronađeno.")

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(u.query)
        if u.path != "/api/print":
            return self._send(404, "Nije pronađeno.")
        if not self._authorized(qs):
            return self._send(403, "Pogrešan ili nedostajući kod.")

        printer = qs.get("printer", [""])[0]
        if printer not in list_printers():
            return self._send(400, "Pisač nije pronađen.")

        length = int(self.headers.get("Content-Length", 0) or 0)
        if length <= 0 or length > MAX_UPLOAD:
            return self._send(413, "Datoteka je prazna ili prevelika.")

        name = qs.get("name", ["datoteka"])[0]
        safe = re.sub(r"[^\w. -]", "_", os.path.basename(name))[:120] or "datoteka"
        if os.path.splitext(safe)[1].lower() not in SUPPORTED_EXT:
            return self._send(400, "Format datoteke nije podržan.")

        data = self.rfile.read(length)
        tmpdir = tempfile.mkdtemp(prefix="phub_")
        path = os.path.join(tmpdir, safe)
        with open(path, "wb") as f:
            f.write(data)
        try:
            print_file(path, printer)
        except Exception as e:
            return self._send(500, str(e))
        self._send(200, "OK")


def local_ip():
    """Adresa računala u lokalnoj mreži (UDP spoj ne šalje podatke)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def start_phone_server(token):
    handler = type("Handler", (PhoneHandler,), {"token": token})
    srv = http.server.ThreadingHTTPServer(("0.0.0.0", PHONE_PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


# ---------- kabel: mobitel u načinu prijenosa datoteka (MTP) ----------

def phone_files():
    """Vraća (naziv, objekt) za podržane datoteke u Download/Documents mapama na spojenim uređajima."""
    shell = win32com.client.Dispatch("Shell.Application")
    this_pc = shell.NameSpace(0x11)  # "Ovo računalo"
    found = []
    for dev in this_pc.Items():
        # preskoči obične diskove (C:\, D:\ ...); mobitel je uređaj bez slova pogona
        if not dev.IsFolder or re.match(r"^[A-Za-z]:\\?$", str(dev.Path)):
            continue
        for storage in dev.GetFolder.Items():
            if not storage.IsFolder:
                continue
            for folder in storage.GetFolder.Items():
                if not folder.IsFolder or folder.Name.lower() not in PHONE_FOLDERS:
                    continue
                for f in folder.GetFolder.Items():
                    if not f.IsFolder and os.path.splitext(f.Name)[1].lower() in SUPPORTED_EXT:
                        found.append((f"{dev.Name} / {folder.Name} / {f.Name}", f))
    return found


def copy_phone_file(item, tmpdir):
    """Kopira datoteku s mobitela u privremenu mapu i čeka da kopiranje završi."""
    shell = win32com.client.Dispatch("Shell.Application")
    dest = shell.NameSpace(tmpdir)
    dest.CopyHere(item, 0x14)  # 0x10: odgovori "da" na sve, 0x04: bez prozora napretka
    target = os.path.join(tmpdir, item.Name)
    deadline = time.time() + 180
    last = -1
    while time.time() < deadline:
        if os.path.exists(target):
            size = os.path.getsize(target)
            if size > 0 and size == last:
                return target  # veličina se više ne mijenja: kopiranje je gotovo
            last = size
        time.sleep(0.7)
    raise TimeoutError("Kopiranje s mobitela nije uspjelo. Provjeri je li mobitel otključan.")


# ---------- sučelje ----------

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} {APP_VERSION}")
        self.geometry("540x520")
        self.minsize(480, 480)

        self.file_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Spremno")
        self.phone_url_var = tk.StringVar(value="Pokrećem WiFi poslužitelj...")
        self._known = []

        self._build_ui()
        self._start_phone_server()
        self.refresh_printers()
        self.after(POLL_MS, self._poll)

    def _build_ui(self):
        pad = {"padx": 10, "pady": 5}

        ttk.Label(self, text="Pisači na računalu:").pack(anchor="w", **pad)
        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True, padx=10)
        self.listbox = tk.Listbox(frame, height=6, exportselection=False)
        self.listbox.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(frame, command=self.listbox.yview)
        sb.pack(side="right", fill="y")
        self.listbox.config(yscrollcommand=sb.set)

        ttk.Label(self, text="Datoteka (PDF, JPG, PNG, TXT, DOCX):").pack(anchor="w", **pad)
        row = ttk.Frame(self)
        row.pack(fill="x", padx=10)
        ttk.Entry(row, textvariable=self.file_var).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Odaberi...", command=self.choose_file).pack(side="left", padx=5)

        btns = ttk.Frame(self)
        btns.pack(fill="x", padx=10, pady=8)
        ttk.Button(btns, text="Osvježi", command=self.refresh_printers).pack(side="left")
        ttk.Button(btns, text="Dodaj pisač...", command=self.add_printer).pack(side="left", padx=5)
        ttk.Button(btns, text="Ispiši", command=self.print_selected).pack(side="right")

        ttk.Separator(self).pack(fill="x", padx=10, pady=6)
        ttk.Label(self, text="Ispis s mobitela:").pack(anchor="w", **pad)
        ttk.Label(self, text="WiFi (otvori adresu na mobitelu):").pack(anchor="w", padx=10)
        ttk.Label(self, textvariable=self.phone_url_var, foreground="#1a5fd0",
                  wraplength=500).pack(anchor="w", padx=10, pady=(0, 6))
        ttk.Button(self, text="Ispiši s mobitela kabelom...",
                   command=self.phone_usb_dialog).pack(anchor="w", padx=10, pady=(0, 8))

        ttk.Label(self, textvariable=self.status_var, foreground="gray").pack(anchor="w", **pad)

    def _start_phone_server(self):
        if not WIN_OK:
            self.phone_url_var.set("Nedostaje pywin32.")
            return
        self.token = secrets.token_urlsafe(5)
        try:
            self.server = start_phone_server(self.token)
            self.phone_url_var.set(f"http://{local_ip()}:{PHONE_PORT}/?t={self.token}")
        except OSError as e:
            self.phone_url_var.set(f"WiFi nije dostupan (port {PHONE_PORT}): {e}")

    def selected_printer(self):
        sel = self.listbox.curselection()
        return self.listbox.get(sel[0]) if sel else None

    def refresh_printers(self):
        if not WIN_OK:
            self.status_var.set("Nedostaje biblioteka pywin32. Vidi README.")
            return
        printers = list_printers()
        if printers == self._known:
            return  # ništa se nije promijenilo
        self._known = printers
        current = self.selected_printer()
        self.listbox.delete(0, tk.END)
        for p in printers:
            self.listbox.insert(tk.END, p)
        target = current if current in printers else default_printer()
        if target in printers:
            i = printers.index(target)
            self.listbox.selection_set(i)
            self.listbox.see(i)
        self.status_var.set(f"Pronađeno pisača: {len(printers)}")

    def _poll(self):
        self.refresh_printers()
        self.after(POLL_MS, self._poll)

    def choose_file(self):
        path = filedialog.askopenfilename(
            filetypes=[
                ("Podržani dokumenti", "*.pdf *.jpg *.jpeg *.png *.txt *.docx"),
                ("Sve datoteke", "*.*"),
            ]
        )
        if path:
            self.file_var.set(path)

    def print_selected(self):
        printer = self.selected_printer()
        path = self.file_var.get().strip()
        if not printer:
            messagebox.showwarning(APP_NAME, "Odaberi pisač s popisa.")
            return
        if not path:
            messagebox.showwarning(APP_NAME, "Odaberi datoteku za ispis.")
            return
        try:
            print_file(path, printer)
            self.status_var.set(f"Poslano na: {printer}")
        except Exception as e:
            self.status_var.set("Greška pri ispisu.")
            messagebox.showerror(APP_NAME, str(e))

    def phone_usb_dialog(self):
        if not WIN_OK:
            return
        try:
            files = phone_files()
        except Exception as e:
            messagebox.showerror(
                APP_NAME,
                "Nisam mogao pročitati mobitel.\n"
                "Spoji mobitel kabelom, otključaj ga i na mobitelu odaberi "
                "'Prijenos datoteka' (MTP).\n\n" + str(e),
            )
            return
        if not files:
            messagebox.showinfo(
                APP_NAME,
                "Nema podržanih datoteka u mapama Download/Preuzimanja ili Documents/Dokumenti na mobitelu.",
            )
            return

        win = tk.Toplevel(self)
        win.title("Datoteke s mobitela")
        win.geometry("560x400")
        lb = tk.Listbox(win)
        lb.pack(fill="both", expand=True, padx=10, pady=10)
        for label, _ in files:
            lb.insert(tk.END, label)

        def do_print():
            sel = lb.curselection()
            printer = self.selected_printer()
            if not printer:
                messagebox.showwarning(APP_NAME, "Odaberi pisač s glavnog popisa.", parent=win)
                return
            if not sel:
                messagebox.showwarning(APP_NAME, "Odaberi datoteku s popisa.", parent=win)
                return
            self.status_var.set("Kopiram s mobitela...")
            win.update()
            try:
                tmpdir = tempfile.mkdtemp(prefix="phub_")
                path = copy_phone_file(files[sel[0]][1], tmpdir)
                print_file(path, printer)
                self.status_var.set(f"Poslano na: {printer}")
                win.destroy()
            except Exception as e:
                self.status_var.set("Greška pri ispisu s mobitela.")
                messagebox.showerror(APP_NAME, str(e), parent=win)

        ttk.Button(win, text="Ispiši odabrano", command=do_print).pack(pady=8)

    def add_printer(self):
        if messagebox.askyesno(
            APP_NAME,
            "Otvorit će se Windows čarobnjak za dodavanje pisača.\nNastaviti?",
        ):
            subprocess.Popen(["rundll32", "printui.dll,PrintUIEntry", "/il"])


if __name__ == "__main__":
    App().mainloop()
