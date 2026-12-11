"""Meteor Control v0.14: optional user-session tray integration."""
import argparse
import json
from pathlib import Path
import queue
import sys
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from meteor_control_v013 import SmartApp, parse_profile
from meteor_core_v013 import BASE, load_layout
from meteor_background import SingleInstance, startup_command, startup_value, set_startup

SETTINGS = BASE / "meteor_background.json"

def read_settings(path=SETTINGS):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return {key: data.get(key) is True for key in ("close_to_tray", "start_rgb")}
    except (OSError, ValueError, TypeError, AttributeError):
        return {"close_to_tray": False, "start_rgb": False}

def icon_image():
    from PIL import Image, ImageDraw
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((2, 2, 61, 61), radius=13, fill="#171923")
    draw.polygon([(12, 46), (24, 16), (32, 33), (40, 16), (52, 46),
                  (43, 46), (38, 32), (32, 44), (26, 32), (21, 46)], fill="#a78bfa")
    return image

class BackgroundApp(SmartApp):
    def __init__(self, root, layout):
        self.actions = queue.SimpleQueue()
        self.tray = None
        self.tray_ready = False
        self.closing = False
        self.action_timer = None
        super().__init__(root, layout)
        self.root.protocol("WM_DELETE_WINDOW", self.close_window)
        self.root.title("Meteor Control v0.14 | Background Service")
        self.action_timer = root.after(100, self.drain_actions)
        self.install_tray()

    def build_smart(self):
        super().build_smart()
        tab = ttk.Frame(self.tabs, padding=16)
        self.tabs.add(tab, text="Background Service")
        settings = read_settings()
        self.close_to_tray = tk.BooleanVar(value=settings["close_to_tray"])
        self.start_rgb = tk.BooleanVar(value=settings["start_rgb"])
        self.autostart = tk.BooleanVar(value=False)
        self.background_status = tk.StringVar(value="Preparando bandeja...")
        ttk.Label(tab, text="Background Service", font=("Segoe UI", 16, "bold")).pack(anchor="w")
        ttk.Checkbutton(tab, text="Ocultar en la bandeja al cerrar la ventana",
                        variable=self.close_to_tray, command=self.save_background).pack(anchor="w", pady=6)
        ttk.Checkbutton(tab, text="Iniciar con Windows (minimizado)",
                        variable=self.autostart, command=self.change_startup).pack(anchor="w", pady=6)
        ttk.Checkbutton(tab, text="Activar RGB al arrancar (sin permisos de captura)",
                        variable=self.start_rgb, command=self.save_background).pack(anchor="w", pady=6)
        ttk.Button(tab, text="Ocultar en la bandeja", command=self.hide_window).pack(anchor="w", pady=6)
        ttk.Button(tab, text="Salir completamente", command=self.exit).pack(anchor="w", pady=6)
        ttk.Label(tab, textvariable=self.background_status, wraplength=800).pack(anchor="w", pady=8)
        try:
            self.autostart.set(startup_value() is not None)
        except OSError as exc:
            self.background_status.set(f"Inicio automático: {exc}")

    def save_background(self):
        try:
            tmp = SETTINGS.with_suffix(".tmp")
            tmp.write_text(json.dumps({"close_to_tray": self.close_to_tray.get(),
                                       "start_rgb": self.start_rgb.get()}, indent=2), encoding="utf-8")
            tmp.replace(SETTINGS)
        except OSError as exc:
            self.background_status.set(f"No se guardó la configuración: {exc}")

    def change_startup(self):
        try:
            set_startup(self.autostart.get())
            self.autostart.set(startup_value() is not None)
            self.background_status.set("Inicio automático actualizado")
        except OSError as exc:
            self.background_status.set(f"Inicio automático: {exc}")
            try:
                self.autostart.set(startup_value() is not None)
            except OSError:
                self.autostart.set(False)

    def install_tray(self):
        try:
            import pystray
            def action(name):
                return lambda icon, item: self.actions.put(name)
            menu = pystray.Menu(
                pystray.MenuItem("Mostrar Meteor Control", action("show"), default=True),
                pystray.MenuItem("Activar RGB", action("start")),
                pystray.MenuItem("Restaurar iluminación original", action("stop")),
                pystray.MenuItem("Cargar perfil JSON", action("profile")),
                pystray.MenuItem("Salir", action("quit")))
            self.tray = pystray.Icon("MeteorControl", icon_image(), "Meteor Control v0.14", menu)
            def setup(icon):
                try:
                    icon.visible = True
                    self.actions.put("ready")
                except Exception as exc:
                    self.actions.put(("error", str(exc)))
            self.tray.run_detached(setup=setup)
        except Exception as exc:
            self.background_status.set(f"Bandeja no disponible: {exc}")
            self.tray = None

    def drain_actions(self):
        self.action_timer = None
        if self.closing:
            return
        try:
            while not self.closing:
                try:
                    action = self.actions.get_nowait()
                except queue.Empty:
                    break
                if action == "ready":
                    self.tray_ready = True
                    self.background_status.set("Bandeja activa")
                    if self.minimized_requested:
                        self.hide_window()
                elif isinstance(action, tuple) and action[0] == "error":
                    self.tray_ready = False
                    self.show_window()
                    self.background_status.set(f"Bandeja: {action[1]}")
                elif action == "show":
                    self.show_window()
                elif action == "start":
                    self.start()
                elif action == "stop":
                    self.stop()
                elif action == "profile":
                    self.load_tray_profile()
                elif action == "quit":
                    self.exit()
        finally:
            if not self.closing:
                self.action_timer = self.root.after(100, self.drain_actions)

    def show_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide_window(self):
        if not self.tray_ready:
            self.background_status.set("Bandeja no disponible; la ventana permanece abierta")
            return
        if self.verifying():
            self.tabs.select(0)
        self.root.withdraw()

    def close_window(self):
        if self.close_to_tray.get() and self.tray_ready:
            self.hide_window()
        else:
            self.exit()

    def load_tray_profile(self):
        self.show_window()
        path = filedialog.askopenfilename(parent=self.root, initialdir=BASE,
                                          filetypes=[("Perfil JSON", "*.json")])
        if not path:
            return
        try:
            values = parse_profile(json.loads(Path(path).read_text(encoding="utf-8-sig")), self.layout)
            self.auto.set(False)
            self.toggle_auto()
            self.apply_values(values, time.monotonic())
            self.tabs.select(0)
        except Exception as exc:
            messagebox.showerror("Perfil incompatible", str(exc), parent=self.root)

    def exit(self):
        if self.closing:
            return
        self.closing = True
        if self.action_timer is not None:
            self.root.after_cancel(self.action_timer)
            self.action_timer = None
        # Release hardware and capture before any persistence dialog.
        self.stop()
        try:
            if self.tray is not None:
                self.tray.stop()
        finally:
            self.save_background()
            super().exit()

    def launch(self, minimized):
        self.minimized_requested = minimized
        if self.start_rgb.get():
            self.start()
        if minimized and self.tray_ready:
            self.hide_window()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--minimized", action="store_true")
    args = parser.parse_args()
    if sys.platform != "win32":
        raise SystemExit("Meteor Control requires Windows.")
    instance = SingleInstance()
    if not instance.acquire():
        ctypes_message("Meteor Control ya está en ejecución. Utiliza el icono de la bandeja.")
        return
    root = None
    app = None
    try:
        root = tk.Tk()
        root.withdraw()
        layout = load_layout(BASE / "meteor_layout_es_normalized.json")
        app = BackgroundApp(root, layout)
        root.deiconify()
        app.launch(args.minimized)
        root.mainloop()
    except Exception as exc:
        messagebox.showerror("Meteor Control", str(exc))
    finally:
        try:
            if app is not None and not app.closing:
                app.exit()
        finally:
            instance.close()

def ctypes_message(text):
    import ctypes
    ctypes.windll.user32.MessageBoxW(None, text, "Meteor Control", 0x40)

if __name__ == "__main__":
    main()
