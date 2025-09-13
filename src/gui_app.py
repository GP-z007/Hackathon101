import subprocess
import sys
import time
import customtkinter as ctk
from tkinter import ttk, messagebox
from threading import Thread
from datetime import datetime

import subprocess
import sys
import platform
import tkinter as tk
from tkinter import messagebox
import time
import os

def is_docker_running():
    try:
        subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return True
    except subprocess.CalledProcessError:
        return False
    except FileNotFoundError:
        return False

def start_docker_linux():
    try:
        subprocess.run(["sudo", "systemctl", "start", "docker"], check=True)
        for _ in range(10):
            if is_docker_running():
                return True
            time.sleep(1)
        return False
    except Exception as e:
        print(f"Error starting Docker: {e}")
        return False

def start_docker_windows():
    # Try to start Docker Desktop on Windows (best effort)
    # You might replace this path with your Docker Desktop install path
    paths = [
        os.path.expandvars(r"%ProgramFiles%\Docker\Docker\Docker Desktop.exe"),
        os.path.expandvars(r"%ProgramFiles(x86)%\Docker\Docker\Docker Desktop.exe"),
    ]
    for path in paths:
        if os.path.exists(path):
            subprocess.Popen([path])
            return True
    return False

def start_docker_mac():
    # Try to start Docker Desktop on macOS via 'open' command
    try:
        subprocess.Popen(["open", "-a", "Docker"])
        return True
    except Exception as e:
        print(f"Error starting Docker on macOS: {e}")
        return False

def prompt_user_start_docker():
    root = tk.Tk()
    root.withdraw()
    answer = messagebox.askyesno(
        "Docker not running",
        "Docker daemon is not running. Would you like to start Docker now?",
        icon='question',
    )
    root.destroy()
    return answer

def prompt_must_start_docker():
    root = tk.Tk()
    root.withdraw()
    messagebox.showwarning(
        "Docker Startup Failed",
        "Docker daemon is still not running.\n"
        "The application will now exit.",
        icon='warning',
    )
    root.destroy()
    sys.exit(1)

def ensure_docker_running():
    if is_docker_running():
        print("Docker daemon is already running.")
        return
    if not prompt_user_start_docker():
        print("User declined to start Docker. Exiting.")
        sys.exit(0)

    system = platform.system()
    if system == "Linux":
        print("Attempting to start Docker daemon...")
        if start_docker_linux():
            print("Docker started successfully.")
            return
        else:
            prompt_must_start_docker()
    elif system == "Windows":
        print("Attempting to start Docker Desktop on Windows...")
        if start_docker_windows():
            print("Docker Desktop launch requested. Waiting for Docker to start...")
            for _ in range(30):
                if is_docker_running():
                    print("Docker daemon is now running.")
                    return
                time.sleep(2)
            prompt_must_start_docker()
        else:
            prompt_must_start_docker()
    elif system == "Darwin":  # macOS
        print("Attempting to start Docker Desktop on macOS...")
        if start_docker_mac():
            print("Docker Desktop launch requested. Waiting for Docker to start...")
            for _ in range(30):
                if is_docker_running():
                    print("Docker daemon is now running.")
                    return
                time.sleep(2)
            prompt_must_start_docker()
        else:
            prompt_must_start_docker()
    else:
        print(f"Unsupported OS: {system}")
        sys.exit(1)

ensure_docker_running()


from auth_manager import verify_password, get_user_role
from alerts import AlertManager
from storage_manager import StorageManager
from container_manager import (
    list_containers,
    list_images,
    start_container,
    stop_container,
    get_logs,
    safe_get_first_image_tag,
    pull_image,
    remove_image,
)
from metrics_fetcher import get_container_stats
from sidecar_manager import list_sidecars, start_sidecar, stop_sidecar, get_sidecar_logs


def is_docker_running():
    try:
        subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return True
    except subprocess.CalledProcessError:
        return False
    except FileNotFoundError:
        print("Docker executable not found. Please install Docker and ensure it's in your PATH.")
        sys.exit(1)

def start_docker_daemon():
    print("Docker is not running. Starting Docker daemon...")
    try:
        subprocess.run(["sudo", "systemctl", "start", "docker"], check=True)
        for _ in range(10):
            if is_docker_running():
                print("Docker started successfully.")
                return
            time.sleep(1)
        print("Warning: Docker did not start within 10 seconds.")
    except Exception as e:
        print(f"Failed to start Docker daemon: {e}")
        sys.exit(1)

if not is_docker_running():
    start_docker_daemon()
else:
    print("Docker daemon is already running.")


class ModernLoginDialog(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Login")
        self.geometry("420x280")
        self.resizable(False, False)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.result = None

        ctk.CTkLabel(self, text="Please Log In", font=ctk.CTkFont(size=26, weight="bold")).pack(pady=(25, 20))

        ctk.CTkLabel(self, text="Username:", anchor="w").pack(padx=40, fill="x")
        self.username_entry = ctk.CTkEntry(self, placeholder_text="Enter username")
        self.username_entry.pack(padx=40, fill="x", pady=(0, 15))
        self.username_entry.focus()

        ctk.CTkLabel(self, text="Password:", anchor="w").pack(padx=40, fill="x")
        self.password_entry = ctk.CTkEntry(self, placeholder_text="Enter password", show="*")
        self.password_entry.pack(padx=40, fill="x", pady=(0, 25))

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=10, padx=40, fill="x")

        login_btn = ctk.CTkButton(btn_frame, text="Login", command=self.on_login)
        login_btn.pack(side="left", expand=True, fill="x", padx=(0, 10))

        cancel_btn = ctk.CTkButton(btn_frame, text="Cancel", command=self.on_close, fg_color="#a83232", hover_color="#d9534f")
        cancel_btn.pack(side="right", expand=True, fill="x")

        self.bind("<Return>", lambda event: self.on_login())

    def on_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        if not username or not password:
            messagebox.showwarning("Input Required", "Please enter both username and password.")
            return
        self.result = (username, password)
        self.grab_release()
        self.destroy()

    def on_close(self):
        self.result = None
        self.grab_release()
        self.destroy()


class SimpleModernApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        login = ModernLoginDialog(self)
        self.wait_window(login)

        if not login.result:
            messagebox.showinfo("Exit", "Login cancelled. Exiting application.")
            self.destroy()
            return

        username, password = login.result
        if not verify_password(username, password):
            messagebox.showerror("Login Failed", "Incorrect username or password.")
            self.destroy()
            return

        self.current_user = username
        self.user_role = get_user_role(username)

        self.title(f"Container Manager - User: {self.current_user} ({self.user_role})")
        self.geometry("1000x830")
        self.minsize(900, 800)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.custom_font = ctk.CTkFont(family="Segoe UI", size=16, weight="normal")

        self.grid_columnconfigure(0, weight=1, uniform="col")
        self.grid_columnconfigure(1, weight=1, uniform="col")
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)
        self.grid_rowconfigure(3, weight=0)

        shadow = ctk.CTkLabel(
            self,
            text="Container Manager",
            font=ctk.CTkFont(family="Segoe UI", size=36, weight="bold"),
            text_color="#0B3D91",
        )
        shadow.place(x=52, y=22)
        title = ctk.CTkLabel(
            self,
            text="Container Manager",
            font=ctk.CTkFont(family="Segoe UI", size=34, weight="bold"),
            text_color="white",
        )
        title.place(x=50, y=20)

        self.tabview = ctk.CTkTabview(
            self,
            width=960,
            height=700,
            fg_color="#1F2A46",
            border_width=2,
            corner_radius=15,
            border_color="#2C3E70",
        )
        self.tabview.grid(row=1, column=0, columnspan=2, padx=20, pady=15, sticky="nsew")

        self.tabview.add("Containers")
        self.tabview.add("Logs")
        self.tabview.add("Resource Monitor")
        self.tabview.add("Images")
        self.tabview.add("Sidecars")

        # Containers tab setup
        container_frame = ctk.CTkFrame(self.tabview.tab("Containers"), fg_color="#293651", corner_radius=12)
        container_frame.pack(fill="both", expand=True, padx=15, pady=15)

        container_label = ctk.CTkLabel(container_frame, text="Containers", font=self.custom_font)
        container_label.pack(pady=(12, 12))

        self.tree = ttk.Treeview(
            container_frame,
            columns=("short_id", "name", "image", "status"),
            show="headings",
            height=18,
        )
        self.tree.heading("short_id", text="ID")
        self.tree.heading("name", text="Name")
        self.tree.heading("image", text="Image")
        self.tree.heading("status", text="Status")
        self.tree.column("short_id", width=120, anchor="w")
        self.tree.column("name", width=220, anchor="w")
        self.tree.column("image", width=320, anchor="w")
        self.tree.column("status", width=120, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            font=("Consolas", 13),
            background="#2C3E70",
            foreground="white",
            fieldbackground="#2C3E70",
            bordercolor="#222",
            borderwidth=0,
        )
        style.configure("Treeview.Heading", font=("Segoe UI", 15, "bold"), foreground="#82B1FF")
        style.map("Treeview", background=[("selected", "#3B5998")])
        self.tree.bind("<<TreeviewSelect>>", self.on_select_container)

        # Logs tab
        log_frame = ctk.CTkFrame(self.tabview.tab("Logs"), fg_color="#293651", corner_radius=12)
        log_frame.pack(fill="both", expand=True, padx=15, pady=15)
        log_label = ctk.CTkLabel(log_frame, text="Container Logs", font=self.custom_font)
        log_label.pack(pady=(12, 12))
        self.log_textbox = ctk.CTkTextbox(log_frame, corner_radius=12, font=ctk.CTkFont(family="Consolas", size=12))
        self.log_textbox.pack(fill="both", expand=True, padx=10, pady=10)
        self.log_textbox.configure(state="disabled")

        # Resource Monitor tab
        resource_frame = ctk.CTkFrame(self.tabview.tab("Resource Monitor"), fg_color="#293651", corner_radius=12)
        resource_frame.pack(fill="both", expand=True, padx=15, pady=15)
        resource_label = ctk.CTkLabel(resource_frame, text="Real-Time Resource Usage", font=self.custom_font)
        resource_label.pack(pady=(12, 15))
        self.cpu_label = ctk.CTkLabel(resource_frame, text="CPU Usage: N/A", font=self.custom_font)
        self.cpu_label.pack(anchor="w", pady=5)
        self.cpu_bar = ctk.CTkProgressBar(resource_frame, width=640)
        self.cpu_bar.pack(pady=5)
        self.mem_label = ctk.CTkLabel(resource_frame, text="Memory Usage: N/A", font=self.custom_font)
        self.mem_label.pack(anchor="w", pady=5)
        self.mem_bar = ctk.CTkProgressBar(resource_frame, width=640)
        self.mem_bar.pack(pady=5)
        self.net_label = ctk.CTkLabel(resource_frame, text="Network I/O: N/A", font=self.custom_font)
        self.net_label.pack(anchor="w", pady=5)

        # Images tab setup
        image_tab = ctk.CTkFrame(self.tabview.tab("Images"), fg_color="#293651", corner_radius=12)
        image_tab.pack(fill="both", expand=True, padx=15, pady=15)

        self.image_tree = ttk.Treeview(
            image_tab,
            columns=("id", "tags"),
            show="headings",
            height=15,
        )
        self.image_tree.heading("id", text="Image ID")
        self.image_tree.heading("tags", text="Tags")
        self.image_tree.column("id", width=150, anchor="w")
        self.image_tree.column("tags", width=500, anchor="w")
        self.image_tree.pack(fill="both", expand=True, padx=10, pady=10)

        pull_frame = ctk.CTkFrame(image_tab, fg_color="transparent")
        pull_frame.pack(fill="x", padx=10, pady=(0, 10))

        self.pull_entry = ctk.CTkEntry(pull_frame, placeholder_text="Enter image name (e.g. nginx:latest)", font=self.custom_font)
        self.pull_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.pull_button = ctk.CTkButton(pull_frame, text="Pull Image", font=self.custom_font, command=self.pull_image_command)
        self.pull_button.pack(side="left")

        self.remove_image_button = ctk.CTkButton(image_tab, text="Remove Selected Image", font=self.custom_font, command=self.remove_image_command)
        self.remove_image_button.pack(fill="x", padx=15, pady=(10, 0))

        # Sidecars tab setup
        sidecar_frame = ctk.CTkFrame(self.tabview.tab("Sidecars"), fg_color="#293651", corner_radius=12)
        sidecar_frame.pack(fill="both", expand=True, padx=15, pady=15)

        sidecar_description = ctk.CTkLabel(
            sidecar_frame,
            text=(
                "The Sidecars tab shows auxiliary containers running alongside the selected main container. "
                "You can start, stop, and view logs of these helper containers here."
            ),
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="normal"),
            wraplength=900,
            justify="left",
            text_color="#A0A0A0"
        )
        sidecar_description.pack(fill="x", padx=15, pady=(10, 5))

        sidecar_label = ctk.CTkLabel(sidecar_frame, text="Sidecar Containers", font=self.custom_font)
        sidecar_label.pack(pady=(12, 12))

        self.sidecar_tree = ttk.Treeview(
            sidecar_frame,
            columns=("id", "name", "status"),
            show="headings",
            height=18,
        )
        self.sidecar_tree.heading("id", text="ID")
        self.sidecar_tree.heading("name", text="Name")
        self.sidecar_tree.heading("status", text="Status")
        self.sidecar_tree.column("id", width=180, anchor="w")
        self.sidecar_tree.column("name", width=320, anchor="w")
        self.sidecar_tree.column("status", width=120, anchor="w")
        self.sidecar_tree.pack(fill="both", expand=True, padx=10, pady=10)

        self.sidecar_tree.bind("<<TreeviewSelect>>", self.on_select_sidecar)

        sidecar_controls = ctk.CTkFrame(sidecar_frame, corner_radius=12, fg_color="#293651")
        sidecar_controls.pack(fill="x", padx=15, pady=(10, 15))

        self.start_sidecar_button = ctk.CTkButton(
            sidecar_controls,
            text="Start Sidecar",
            command=self.start_sidecar_command,
            font=self.custom_font,
            fg_color="#1E40AF",
            hover_color="#60A5FA"
        )
        self.start_sidecar_button.pack(side="left", expand=True, fill="x", padx=10)

        self.stop_sidecar_button = ctk.CTkButton(
            sidecar_controls,
            text="Stop Sidecar",
            command=self.stop_sidecar_command,
            font=self.custom_font,
            fg_color="#DC2626",
            hover_color="#F87171"
        )
        self.stop_sidecar_button.pack(side="left", expand=True, fill="x", padx=10)

        self.sidecar_log_textbox = ctk.CTkTextbox(
            sidecar_frame,
            corner_radius=12,
            font=ctk.CTkFont(family="Consolas", size=12),
            height=150
        )
        self.sidecar_log_textbox.pack(fill="both", expand=False, padx=10, pady=10)
        self.sidecar_log_textbox.configure(state="disabled")

        # Controls frame for main containers
        controls = ctk.CTkFrame(self, corner_radius=12, fg_color="#293651")
        controls.grid(row=2, column=0, columnspan=2, padx=20, pady=15, sticky="ew")
        controls.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.image_combo = ctk.CTkComboBox(
            controls,
            font=self.custom_font,
            width=350,
            values=[],
            state="readonly",
            justify="center",
            fg_color="#283E5E",
            button_color="#1E40AF"
        )
        self.image_combo.grid(row=0, column=0, padx=15, pady=12, sticky="ew")
        self.image_combo.set("Select Docker Image")

        self.start_button = ctk.CTkButton(
            controls,
            text="Start Container",
            command=self.start_container_command,
            font=self.custom_font,
            fg_color="#1E40AF",
            hover_color="#60A5FA"
        )
        self.start_button.grid(row=0, column=1, padx=10, pady=12, sticky="ew")

        self.stop_button = ctk.CTkButton(
            controls,
            text="Stop Selected",
            command=self.stop_container_command,
            font=self.custom_font,
            fg_color="#DC2626",
            hover_color="#F87171"
        )
        self.stop_button.grid(row=0, column=2, padx=10, pady=12, sticky="ew")

        self.refresh_button = ctk.CTkButton(
            controls,
            text="Refresh List",
            command=self.refresh_all,
            font=self.custom_font,
            fg_color="#2563EB",
            hover_color="#60A5FA"
        )
        self.refresh_button.grid(row=0, column=3, padx=15, pady=12, sticky="ew")

        self.alert_log = ctk.CTkTextbox(
            self,
            height=100,
            corner_radius=12,
            font=ctk.CTkFont(family="Segoe UI", size=14),
            fg_color="#1A2A52",
            border_width=1,
            border_color="#2563EB"
        )
        self.alert_log.grid(row=3, column=0, columnspan=2, padx=20, pady=(0, 20), sticky="ew")
        self.alert_log.configure(state="disabled")

        self.selected_container_id = None
        self.selected_sidecar_id = None
        self.storage = StorageManager()

        stored_alerts = self.storage.get_alerts()
        for alert in stored_alerts:
            self.append_alert_log(f"[{alert['timestamp']}] {alert['message']}")

        self.alert_manager = AlertManager(alert_callback=self.receive_alert)
        self.alert_manager.start()

        self.apply_role_permissions()
        self.refresh_all()
        self.refresh_images_list()
        self.update_resource_usage()

        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Override on_select_container to also refresh sidecars
        original_on_select_container = self.on_select_container

        def new_on_select_container(event=None):
            original_on_select_container(event)
            self.refresh_sidecars()

        self.on_select_container = new_on_select_container

    def apply_role_permissions(self):
        if self.user_role == "viewer":
            self.start_button.configure(state="disabled")
            self.stop_button.configure(state="disabled")
            self.pull_button.configure(state="disabled")
            self.remove_image_button.configure(state="disabled")
            self.start_sidecar_button.configure(state="disabled")
            self.stop_sidecar_button.configure(state="disabled")
        elif self.user_role == "operator":
            self.remove_image_button.configure(state="disabled")

    def refresh_containers(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        containers = list_containers()
        for c in containers:
            image_tag = safe_get_first_image_tag(c)
            self.tree.insert("", "end", iid=c.id, values=(c.short_id, c.name, image_tag, c.status))

    def refresh_images(self):
        images = list_images()
        if images:
            image_tags = [img["tags"] for img in images]
            self.image_combo.configure(values=image_tags)
            self.image_combo.set(image_tags[0])
        else:
            self.image_combo.set("No Docker Images Found")

    def refresh_images_list(self):
        for item in self.image_tree.get_children():
            self.image_tree.delete(item)
        try:
            images = list_images()
            for img in images:
                self.image_tree.insert("", "end", iid=img["id"], values=(img["id"], img["tags"]))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to list images: {str(e)}")

    def refresh_all(self):
        self.refresh_containers()
        self.refresh_images()
        self.refresh_sidecars()

    def refresh_sidecars(self):
        try:
            main_container_id = self.selected_container_id
            if not main_container_id:
                # Temporary for testing: show all containers as sidecars
                sidecars = list_containers()
            else:
                sidecars = list_sidecars(main_container_id=main_container_id)
            self.sidecar_tree.delete(*self.sidecar_tree.get_children())
            for c in sidecars:
                self.sidecar_tree.insert("", "end", iid=c.id, values=(c.short_id, c.name, c.status))
        except Exception as e:
            print(f"Error refreshing sidecars: {e}")

    def on_select_container(self, event=None):
        selection = self.tree.selection()
        if not selection:
            self.selected_container_id = None
            self.clear_logs()
            self.refresh_sidecars()
            return
        self.selected_container_id = selection[0]
        self.show_logs(self.selected_container_id)
        self.refresh_sidecars()

    def on_select_sidecar(self, event=None):
        selection = self.sidecar_tree.selection()
        if not selection:
            self.selected_sidecar_id = None
            self.clear_sidecar_logs()
            return
        self.selected_sidecar_id = selection[0]
        self.show_sidecar_logs(self.selected_sidecar_id)

    def show_logs(self, container_id: str):
        try:
            raw_logs = get_logs(container_id)
        except Exception as e:
            self.show_log_message(f"❌ Could not fetch logs: {str(e)}")
            messagebox.showerror("Error", f"Could not fetch logs: {str(e)}")
            raw_logs = ""
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("0.0", ctk.END)
        if not raw_logs.strip():
            self.log_textbox.insert(ctk.END, "No logs are available for this container.\n")
        else:
            max_length = 5000
            display_logs = raw_logs[:max_length] + ("\n\n-- Output truncated --" if len(raw_logs) > max_length else "")
            header = f"--- Logs for Container ID: {container_id} ---\n\n"
            self.log_textbox.insert(ctk.END, header + display_logs)
        self.log_textbox.configure(state="disabled")

    def clear_logs(self):
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("0.0", ctk.END)
        self.log_textbox.insert(ctk.END, "No container selected.\n")
        self.log_textbox.configure(state="disabled")

    def show_log_message(self, message: str):
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("0.0", ctk.END)
        self.log_textbox.insert(ctk.END, message + "\n")
        self.log_textbox.configure(state="disabled")

    def show_sidecar_logs(self, container_id):
        try:
            raw_logs = get_sidecar_logs(container_id)
        except Exception as e:
            raw_logs = f"❌ Could not fetch sidecar logs: {str(e)}"
        self.sidecar_log_textbox.configure(state="normal")
        self.sidecar_log_textbox.delete("0.0", ctk.END)
        if not raw_logs.strip():
            self.sidecar_log_textbox.insert(ctk.END, "No logs are available for this sidecar container.\n")
        else:
            self.sidecar_log_textbox.insert(ctk.END, raw_logs)
        self.sidecar_log_textbox.configure(state="disabled")

    def clear_sidecar_logs(self):
        self.sidecar_log_textbox.configure(state="normal")
        self.sidecar_log_textbox.delete("0.0", ctk.END)
        self.sidecar_log_textbox.insert(ctk.END, "No sidecar selected.\n")
        self.sidecar_log_textbox.configure(state="disabled")

    def start_container_command(self):
        image_name = self.image_combo.get()
        if image_name in ("Select Docker Image", "No Docker Images Found") or not image_name:
            self.show_log_message("⚠️ Please select a valid Docker image to start.")
            return

        def run_start():
            try:
                msg = start_container(image_name)
                self.show_log_message(msg)
            except Exception as e:
                self.show_log_message(f"❌ Failed to start container: {str(e)}")
                messagebox.showerror("Error", f"Failed to start container: {str(e)}")
            finally:
                self.refresh_all()

        Thread(target=run_start, daemon=True).start()

    def stop_container_command(self):
        if not self.selected_container_id:
            self.show_log_message("⚠️ Please select a container to stop.")
            return
        container_id = self.selected_container_id

        def run_stop():
            try:
                msg = stop_container(container_id)
                self.show_log_message(msg)
            except Exception as e:
                self.show_log_message(f"❌ Failed to stop container: {str(e)}")
                messagebox.showerror("Error", f"Failed to stop container: {str(e)}")
            finally:
                self.refresh_all()
                self.show_logs(container_id)

        Thread(target=run_stop, daemon=True).start()

    def start_sidecar_command(self):
        if not self.selected_sidecar_id:
            messagebox.showwarning("Selection Required", "Please select a sidecar container to start.")
            return

        def run_start():
            try:
                msg = start_sidecar(self.selected_sidecar_id)
                self.show_sidecar_log_message(msg)
            except Exception as e:
                self.show_sidecar_log_message(f"❌ Failed to start sidecar: {str(e)}")
                messagebox.showerror("Error", f"Failed to start sidecar: {str(e)}")
            finally:
                self.refresh_sidecars()

        Thread(target=run_start, daemon=True).start()

    def stop_sidecar_command(self):
        if not self.selected_sidecar_id:
            messagebox.showwarning("Selection Required", "Please select a sidecar container to stop.")
            return

        def run_stop():
            try:
                msg = stop_sidecar(self.selected_sidecar_id)
                self.show_sidecar_log_message(msg)
            except Exception as e:
                self.show_sidecar_log_message(f"❌ Failed to stop sidecar: {str(e)}")
                messagebox.showerror("Error", f"Failed to stop sidecar: {str(e)}")
            finally:
                self.refresh_sidecars()

        Thread(target=run_stop, daemon=True).start()

    def show_sidecar_log_message(self, message):
        self.sidecar_log_textbox.configure(state="normal")
        self.sidecar_log_textbox.delete("0.0", ctk.END)
        self.sidecar_log_textbox.insert(ctk.END, message + "\n")
        self.sidecar_log_textbox.configure(state="disabled")

    def pull_image_command(self):
        image_name = self.pull_entry.get().strip()
        if not image_name:
            messagebox.showwarning("Input Required", "Please enter an image name to pull.")
            return

        def run_pull():
            result = pull_image(image_name)
            self.show_log_message(result)
            self.refresh_images_list()

        Thread(target=run_pull, daemon=True).start()

    def remove_image_command(self):
        selected = self.image_tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Please select an image to remove.")
            return

        image_id = selected[0]

        def run_remove():
            result = remove_image(image_id)
            self.show_log_message(result)
            self.refresh_images_list()

        Thread(target=run_remove, daemon=True).start()

    def update_resource_usage(self):
        if self.selected_container_id:
            stats = get_container_stats(self.selected_container_id)
            if "error" in stats:
                self.cpu_label.configure(text="CPU Usage: N/A")
                self.mem_label.configure(text="Memory Usage: N/A")
                self.net_label.configure(text=stats["error"])
                self.cpu_bar.set(0)
                self.mem_bar.set(0)
            else:
                self.cpu_label.configure(text=f"CPU Usage: {stats['cpu_percent']}%")
                self.cpu_bar.set(stats["cpu_percent"] / 100)
                mem_mb_used = stats["mem_usage"] // (1024 * 1024)
                mem_mb_limit = stats["mem_limit"] // (1024 * 1024) if stats["mem_limit"] else 0
                self.mem_label.configure(
                    text=f"Memory Usage: {stats['mem_percent']}% ({mem_mb_used} MB / {mem_mb_limit} MB)"
                )
                self.mem_bar.set(stats["mem_percent"] / 100)
                self.net_label.configure(text=f"Network I/O: {stats['net_io']} bytes")
        else:
            self.cpu_label.configure(text="CPU Usage: N/A")
            self.mem_label.configure(text="Memory Usage: N/A")
            self.net_label.configure(text="Network I/O: N/A")
            self.cpu_bar.set(0)
            self.mem_bar.set(0)

        self.after(2000, self.update_resource_usage)

    def receive_alert(self, alert_message):
        timestamped_msg = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {alert_message}"

        def append_alert():
            self.append_alert_log(timestamped_msg)
            self.storage.add_alert(timestamped_msg)

        self.after(0, append_alert)

    def append_alert_log(self, message):
        self.alert_log.configure(state="normal")
        self.alert_log.insert(ctk.END, message + "\n")
        self.alert_log.configure(state="disabled")
        self.alert_log.see(ctk.END)

    def on_closing(self):
        if hasattr(self, "alert_manager"):
            self.alert_manager.stop()
        self.destroy()


if __name__ == "__main__":
    app = SimpleModernApp()
    if hasattr(app, "current_user") and app.current_user:
        app.mainloop()
