
import os
import sys
import json
import time
import shutil
import queue
import ctypes
import threading
import subprocess
import urllib.request
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from datetime import datetime

# ==========================================
# MS NEW JERSEY - AUTOMATISCHE UPDATER
# ==========================================

APP_DIR = Path(r"C:\Program Files (x86)\MS New Jersey")
REPO = "scheepsapp/Update_Ms_New_Jersey"
BRANCH = "main"

FILES = [
    "reizen.html",
    "adn.html",
    "index.html",
    "waterstanden.html",
    "mannheim.html"
]

VERSION_FILE = APP_DIR / "installed_version.txt"
START_PAGE = APP_DIR / "index.html"

API_URL = f"https://api.github.com/repos/{REPO}/commits/{BRANCH}"

NAVY = "#071a2a"
PANEL = "#102b40"
TEAL = "#26b9a8"
WHITE = "#f4f8fb"
MUTED = "#a3bac9"
GREEN = "#65d6a5"
GOLD = "#edc879"
RED = "#ff7777"


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def pythonw_path():
    exe = Path(sys.executable)
    candidate = exe.with_name("pythonw.exe")
    return str(candidate if candidate.exists() else exe)


def get_latest_version():
    req = urllib.request.Request(
        API_URL,
        headers={
            "User-Agent": "MS-New-Jersey-Updater",
            "Accept": "application/vnd.github+json"
        }
    )

    with urllib.request.urlopen(req, timeout=25) as response:
        data = json.loads(response.read().decode("utf-8"))

    return data["sha"], data.get("commit", {}).get(
        "message", "Nieuwe update"
    ).splitlines()[0]


def get_installed_version():
    try:
        return VERSION_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def open_chrome():
    if not START_PAGE.exists():
        messagebox.showerror(
            "Fout",
            f"Startpagina niet gevonden:\n{START_PAGE}"
        )
        return

    candidates = [
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files"))
        / "Google/Chrome/Application/chrome.exe",

        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)"))
        / "Google/Chrome/Application/chrome.exe",

        Path(os.environ.get("LOCALAPPDATA", ""))
        / "Google/Chrome/Application/chrome.exe"
    ]

    chrome = next((p for p in candidates if p.exists()), None)

    if chrome:
        subprocess.Popen([str(chrome), START_PAGE.resolve().as_uri()])
    else:
        os.startfile(str(START_PAGE))


class MarineUpdater:

    def __init__(self, root, install_sha=None):

        self.root = root
        self.install_sha = install_sha
        self.latest_sha = ""
        self.events = queue.Queue()
        self.start_time = None
        self.running = False

        self.root.title("MS New Jersey - Software Update")
        self.root.geometry("790x590")
        self.root.minsize(720, 550)
        self.root.configure(bg=NAVY)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.create_style()
        self.create_screen()

        self.root.after(100, self.process_events)

        if install_sha:
            self.start_install()
        else:
            threading.Thread(
                target=self.check_worker,
                daemon=True
            ).start()

    # --------------------------------------
    # STYLING
    # --------------------------------------

    def create_style(self):

        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "Marine.Horizontal.TProgressbar",
            troughcolor="#254257",
            background=TEAL,
            bordercolor="#254257",
            lightcolor=TEAL,
            darkcolor=TEAL,
            thickness=17
        )

    def create_screen(self):

        header = tk.Frame(
            self.root,
            bg=PANEL,
            height=115
        )
        header.pack(fill="x")
        header.pack_propagate(False)

        emblem = tk.Canvas(
            header,
            width=78,
            height=78,
            bg=PANEL,
            highlightthickness=0
        )
        emblem.pack(side="left", padx=23, pady=17)

        emblem.create_oval(
            5, 5, 73, 73,
            outline=TEAL,
            width=2
        )

        emblem.create_text(
            39, 39,
            text="⚓",
            fill="#c4f1eb",
            font=("Segoe UI Symbol", 33)
        )

        brand = tk.Frame(header, bg=PANEL)
        brand.pack(side="left", pady=22)

        tk.Label(
            brand,
            text="MS NEW JERSEY",
            bg=PANEL,
            fg=WHITE,
            font=("Segoe UI", 21, "bold")
        ).pack(anchor="w")

        tk.Label(
            brand,
            text="SCHEEPSAPP  •  SOFTWARE UPDATE",
            bg=PANEL,
            fg=MUTED,
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w")

        self.status = tk.Label(
            header,
            text="● CONTROLEREN",
            bg=PANEL,
            fg=GOLD,
            font=("Segoe UI", 9, "bold")
        )
        self.status.pack(side="right", padx=24)

        body = tk.Frame(
            self.root,
            bg=NAVY,
            padx=30,
            pady=22
        )
        body.pack(fill="both", expand=True)

        self.heading = tk.Label(
            body,
            text="Controleren op updates",
            bg=NAVY,
            fg=WHITE,
            font=("Segoe UI", 20, "bold")
        )
        self.heading.pack(anchor="w")

        self.description = tk.Label(
            body,
            text="We controleren of een nieuwe versie beschikbaar is.",
            bg=NAVY,
            fg=MUTED,
            font=("Segoe UI", 10)
        )
        self.description.pack(anchor="w", pady=(5, 18))

        card = tk.Frame(
            body,
            bg=PANEL,
            padx=20,
            pady=16
        )
        card.pack(fill="x")

        self.current = tk.StringVar(value="Controleren...")
        self.latest = tk.StringVar(value="Controleren...")

        self.version_line(
            card,
            "GEÏNSTALLEERDE VERSIE",
            self.current,
            WHITE
        )

        tk.Frame(
            card,
            bg="#294b61",
            height=1
        ).pack(fill="x", pady=10)

        self.version_line(
            card,
            "NIEUWSTE VERSIE",
            self.latest,
            TEAL
        )

        self.progress_title = tk.Label(
            body,
            text="Verbinding maken met GitHub...",
            bg=NAVY,
            fg=WHITE,
            font=("Segoe UI", 10, "bold")
        )
        self.progress_title.pack(anchor="w", pady=(22, 8))

        self.progress = ttk.Progressbar(
            body,
            style="Marine.Horizontal.TProgressbar",
            maximum=100,
            mode="determinate"
        )
        self.progress.pack(fill="x")

        self.progress_text = tk.Label(
            body,
            text="Totale voortgang",
            bg=NAVY,
            fg=MUTED,
            font=("Segoe UI", 9)
        )
        self.progress_text.pack(anchor="w", pady=(7, 0))

        time_row = tk.Frame(body, bg=NAVY)
        time_row.pack(fill="x", pady=12)

        self.elapsed = tk.Label(
            time_row,
            text="Verstreken tijd: --:--",
            bg=NAVY,
            fg=MUTED,
            font=("Segoe UI", 9)
        )
        self.elapsed.pack(side="left")

        self.remaining = tk.Label(
            time_row,
            text="Resterende tijd: --:--",
            bg=NAVY,
            fg=MUTED,
            font=("Segoe UI", 9)
        )
        self.remaining.pack(side="right")

        self.log_box = tk.Text(
            body,
            height=5,
            bg="#06131f",
            fg="#b9cbd8",
            font=("Consolas", 9),
            relief="flat",
            padx=10,
            pady=8,
            state="disabled"
        )
        self.log_box.pack(fill="both", expand=True, pady=(8, 0))

        footer = tk.Frame(
            self.root,
            bg=PANEL,
            padx=25,
            pady=16
        )
        footer.pack(fill="x")

        self.cancel_button = tk.Button(
            footer,
            text="Annuleren",
            command=self.cancel,
            bg="#29465b",
            fg=WHITE,
            activebackground="#365970",
            relief="flat",
            bd=0,
            font=("Segoe UI", 10),
            padx=21,
            pady=11
        )
        self.cancel_button.pack(side="right", padx=(10, 0))

        self.action_button = tk.Button(
            footer,
            text="Controleren...",
            command=self.action,
            state="disabled",
            bg=TEAL,
            fg="#041c27",
            activebackground="#42cbbb",
            relief="flat",
            bd=0,
            font=("Segoe UI", 10, "bold"),
            padx=24,
            pady=11
        )
        self.action_button.pack(side="right")

    def version_line(self, parent, caption, variable, color):

        tk.Label(
            parent,
            text=caption,
            bg=PANEL,
            fg=MUTED,
            font=("Segoe UI", 8, "bold")
        ).pack(anchor="w")

        tk.Label(
            parent,
            textvariable=variable,
            bg=PANEL,
            fg=color,
            font=("Segoe UI", 14, "bold")
        ).pack(anchor="w", pady=(3, 0))

    # --------------------------------------
    # LOGBOEK
    # --------------------------------------

    def log(self, text):

        stamp = datetime.now().strftime("%H:%M:%S")

        self.log_box.configure(state="normal")
        self.log_box.insert(
            "end",
            f"[{stamp}] {text}\n"
        )
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    # --------------------------------------
    # UPDATE CONTROLEREN
    # --------------------------------------

    def check_worker(self):

        try:
            sha, message = get_latest_version()
            installed = get_installed_version()

            self.events.put((
                "check_ok",
                installed,
                sha,
                message
            ))

        except Exception as error:

            self.events.put((
                "check_error",
                str(error)
            ))

    # --------------------------------------
    # UPDATE UITVOEREN
    # --------------------------------------

    def start_install(self):

        self.running = True
        self.start_time = time.time()

        self.heading.config(
            text="Update wordt uitgevoerd"
        )

        self.description.config(
            text="Downloaden en installeren. Laat dit venster open."
        )

        self.status.config(
            text="● BEZIG",
            fg=GOLD
        )

        self.action_button.config(state="disabled")
        self.cancel_button.config(state="disabled")

        self.progress["value"] = 0

        self.log("Update gestart.")

        threading.Thread(
            target=self.install_worker,
            daemon=True
        ).start()

    def install_worker(self):

        backup_dir = (
            APP_DIR
            / "update_backup"
            / datetime.now().strftime("%Y%m%d_%H%M%S")
        )

        staging_dir = (
            Path(os.environ.get("TEMP", str(Path.home())))
            / "MSNJ_Update_Staging"
        )

        downloaded = []
        replaced = []

        try:

            APP_DIR.mkdir(parents=True, exist_ok=True)
            backup_dir.mkdir(parents=True, exist_ok=True)
            staging_dir.mkdir(parents=True, exist_ok=True)

            # Eerst alle bestanden downloaden.
            # Zo vervangen we niets als een download mislukt.

            for index, filename in enumerate(FILES, start=1):

                url = (
                    f"https://raw.githubusercontent.com/"
                    f"{REPO}/{self.install_sha}/{filename}"
                )

                self.events.put(("log", f"Downloaden: {filename}"))

                request = urllib.request.Request(
                    url,
                    headers={
                        "User-Agent": "MS-New-Jersey-Updater"
                    }
                )

                with urllib.request.urlopen(
                    request,
                    timeout=45
                ) as response:
                    data = response.read()

                if not data:
                    raise RuntimeError(
                        f"{filename} is leeg ontvangen."
                    )

                staged = staging_dir / filename
                staged.write_bytes(data)
                downloaded.append((filename, staged))

                percent = index / len(FILES) * 50

                self.events.put((
                    "progress",
                    percent,
                    index,
                    len(FILES) * 2,
                    filename
                ))

            # Back-up en bestanden installeren.

            for index, (filename, staged) in enumerate(
                downloaded,
                start=1
            ):

                target = APP_DIR / filename

                if target.exists():

                    subprocess.run(
                        ["attrib", "-h", "-s", "-r", str(target)],
                        capture_output=True
                    )

                    shutil.copy2(
                        target,
                        backup_dir / filename
                    )

                os.replace(staged, target)
                replaced.append(filename)

                subprocess.run(
                    ["attrib", "+h", "+s", "+r", str(target)],
                    capture_output=True
                )

                percent = (
                    50 + index / len(FILES) * 50
                )

                self.events.put((
                    "progress",
                    percent,
                    len(FILES) + index,
                    len(FILES) * 2,
                    filename
                ))

                self.events.put((
                    "log",
                    f"{filename} geïnstalleerd."
                ))

            VERSION_FILE.write_text(
                self.install_sha,
                encoding="utf-8"
            )

            self.events.put(("install_done",))

        except Exception as error:

            # Herstel reeds vervangen bestanden vanuit de back-up.
            try:
                for filename in reversed(replaced):
                    old = backup_dir / filename
                    target = APP_DIR / filename

                    if old.exists():
                        subprocess.run(
                            ["attrib", "-h", "-s", "-r", str(target)],
                            capture_output=True
                        )
                        shutil.copy2(old, target)
            except Exception:
                pass

            self.events.put((
                "install_error",
                str(error)
            ))

    # --------------------------------------
    # KNOPPEN
    # --------------------------------------

    def action(self):

        label = self.action_button.cget("text")

        if label == "Opnieuw proberen":

            self.action_button.config(
                text="Controleren...",
                state="disabled"
            )

            threading.Thread(
                target=self.check_worker,
                daemon=True
            ).start()

        elif label == "Updaten":

            if not is_admin():

                answer = messagebox.askyesno(
                    "Windows toestemming",
                    "Windows moet toestemming geven om de scheepsapp "
                    "bij te werken.\n\nWilt u doorgaan?"
                )

                if answer:

                    script = str(Path(__file__).resolve())

                    params = subprocess.list2cmdline([
                        script,
                        "--install",
                        self.latest_sha
                    ])

                    result = ctypes.windll.shell32.ShellExecuteW(
                        None,
                        "runas",
                        pythonw_path(),
                        params,
                        str(Path(script).parent),
                        1
                    )

                    if result > 32:
                        self.root.destroy()
                    else:
                        messagebox.showerror(
                            "Fout",
                            "Administratorrechten konden niet worden aangevraagd."
                        )

                return

            self.install_sha = self.latest_sha
            self.start_install()

        elif label in (
            "Scheepsapp openen",
            "Sluiten en scheepsapp openen"
        ):

            self.root.destroy()
            open_chrome()

        elif label == "Sluiten":

            self.root.destroy()

    def cancel(self):

        if self.running:
            return

        self.root.destroy()
        open_chrome()

    def close(self):

        if self.running:
            return

        self.root.destroy()

    # --------------------------------------
    # EVENT VERWERKING
    # --------------------------------------

    def process_events(self):

        try:

            while True:

                event = self.events.get_nowait()
                kind = event[0]

                if kind == "check_ok":

                    installed, sha, message = event[1:]

                    self.latest_sha = sha

                    self.current.set(
                        installed[:7] if installed
                        else "Niet geregistreerd"
                    )

                    self.latest.set(sha[:7])

                    self.log("GitHub-controle voltooid.")

                    if installed == sha:

                        self.heading.config(
                            text="Je scheepsapp is up-to-date"
                        )

                        self.description.config(
                            text="Er is momenteel geen nieuwe update."
                        )

                        self.status.config(
                            text="● ACTUEEL",
                            fg=GREEN
                        )

                        self.progress["value"] = 100

                        self.progress_title.config(
                            text="Geen update nodig"
                        )

                        self.progress_text.config(
                            text="Je kunt de scheepsapp openen."
                        )

                        self.action_button.config(
                            text="Scheepsapp openen",
                            state="normal"
                        )

                    else:

                        self.heading.config(
                            text="Er is een update beschikbaar!"
                        )

                        self.description.config(
                            text="De nieuwste scheepsapp-versie staat klaar."
                        )

                        self.status.config(
                            text="● UPDATE BESCHIKBAAR",
                            fg=GOLD
                        )

                        self.progress_title.config(
                            text="Klaar om de update uit te voeren"
                        )

                        self.progress["value"] = 0

                        self.progress_text.config(
                            text="Je huidige bestanden worden eerst veiliggesteld."
                        )

                        self.action_button.config(
                            text="Updaten",
                            state="normal"
                        )

                        self.cancel_button.config(
                            text="Annuleren"
                        )

                        self.log(f"Nieuwe versie: {sha[:7]}")

                elif kind == "check_error":

                    self.status.config(
                        text="● CONTROLE MISLUKT",
                        fg=RED
                    )

                    self.heading.config(
                        text="Updatecontrole niet gelukt"
                    )

                    self.description.config(
                        text="Controleer je internetverbinding."
                    )

                    self.progress_title.config(
                        text="Verbinding met GitHub mislukt"
                    )

                    self.progress_text.config(
                        text=event[1]
                    )

                    self.action_button.config(
                        text="Opnieuw proberen",
                        state="normal"
                    )

                    self.cancel_button.config(
                        text="Sluiten"
                    )

                    self.log("Fout: " + event[1])

                elif kind == "progress":

                    percent, completed, total, filename = event[1:]

                    self.progress["value"] = percent

                    self.progress_title.config(
                        text=f"Bijwerken: {filename}"
                    )

                    self.progress_text.config(
                        text=f"{percent:.0f}% totaal • "
                             f"{completed} van {total} stappen"
                    )

                    elapsed = int(
                        time.time() - self.start_time
                    )

                    self.elapsed.config(
                        text=f"Verstreken tijd: {self.format_time(elapsed)}"
                    )

                    if percent > 0:

                        estimate = int(
                            elapsed * (100 - percent) / percent
                        )

                        self.remaining.config(
                            text=f"Resterende tijd: {self.format_time(estimate)}"
                        )

                elif kind == "log":

                    self.log(event[1])

                elif kind == "install_done":

                    self.running = False

                    self.progress["value"] = 100

                    self.status.config(
                        text="● VOLTOOID",
                        fg=GREEN
                    )

                    self.heading.config(
                        text="Update succesvol voltooid!"
                    )

                    self.description.config(
                        text="Alle bestanden zijn bijgewerkt."
                    )

                    self.progress_title.config(
                        text="Installatie voltooid"
                    )

                    self.progress_text.config(
                        text="100% • Alle bestanden succesvol bijgewerkt"
                    )

                    self.remaining.config(
                        text="Resterende tijd: 00:00"
                    )

                    self.action_button.config(
                        text="Sluiten en scheepsapp openen",
                        state="normal"
                    )

                    self.cancel_button.config(
                        state="disabled"
                    )

                    self.log("Update volledig afgerond.")

                elif kind == "install_error":

                    self.running = False

                    self.status.config(
                        text="● FOUT",
                        fg=RED
                    )

                    self.heading.config(
                        text="Update niet voltooid"
                    )

                    self.description.config(
                        text=event[1]
                    )

                    self.progress_title.config(
                        text="Er is een fout opgetreden"
                    )

                    self.action_button.config(
                        text="Sluiten",
                        state="normal"
                    )

                    self.cancel_button.config(
                        state="disabled"
                    )

                    self.log("Installatiefout: " + event[1])

        except queue.Empty:
            pass

        self.root.after(
            100,
            self.process_events
        )

    @staticmethod
    def format_time(seconds):

        return (
            f"{seconds // 60:02d}:"
            f"{seconds % 60:02d}"
        )


# ==========================================
# START
# ==========================================

def main():

    install_sha = None

    if len(sys.argv) >= 3 and sys.argv[1] == "--install":
        install_sha = sys.argv[2]

    root = tk.Tk()

    MarineUpdater(
        root,
        install_sha=install_sha
    )

    root.mainloop()


if __name__ == "__main__":
    main()
