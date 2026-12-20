"""
Printer Hub 1.0
Windows aplikacija za otkrivanje pisača spojenih na računalo i ispis PDF, slika, TXT i DOCX datoteka.
"""
import os
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_NAME = "Printer Hub"
APP_VERSION = "1.0.0"
SUPPORTED_EXT = {".pdf", ".jpg", ".jpeg", ".png", ".txt", ".docx"}
POLL_MS = 3000  # koliko često provjeravamo novo spojene pisače

try:
    import win32print
    import win32api
    WIN_OK = True
except ImportError:
    WIN_OK = False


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
    """Šalje datoteku odabranom pisaču preko aplikacije koja je zadužena za taj tip datoteke."""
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


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} {APP_VERSION}")
        self.geometry("540x400")
        self.minsize(480, 360)

        self.file_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Spremno")
        self._known = []

        self._build_ui()
        self.refresh_printers()
        self.after(POLL_MS, self._poll)

    def _build_ui(self):
        pad = {"padx": 10, "pady": 5}

        ttk.Label(self, text="Pisači na računalu:").pack(anchor="w", **pad)
        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True, padx=10)
        self.listbox = tk.Listbox(frame, height=8, exportselection=False)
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
        btns.pack(fill="x", padx=10, pady=10)
        ttk.Button(btns, text="Osvježi", command=self.refresh_printers).pack(side="left")
        ttk.Button(btns, text="Dodaj pisač...", command=self.add_printer).pack(side="left", padx=5)
        ttk.Button(btns, text="Ispiši", command=self.print_selected).pack(side="right")

        ttk.Label(self, textvariable=self.status_var, foreground="gray").pack(anchor="w", **pad)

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

    def add_printer(self):
        if messagebox.askyesno(
            APP_NAME,
            "Otvorit će se Windows čarobnjak za dodavanje pisača.\nNastaviti?",
        ):
            subprocess.Popen(["rundll32", "printui.dll,PrintUIEntry", "/il"])


if __name__ == "__main__":
    App().mainloop()
