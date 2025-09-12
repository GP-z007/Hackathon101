import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
import docker
from threading import Thread

# Initialize Docker client safely
try:
    client = docker.from_env()
except Exception as e:
    client = None
    print(f"Failed to initialize Docker client: {e}")

def list_containers():
    if client is None:
        return []
    return client.containers.list(all=True)

def list_images():
    if client is None:
        return []
    images = client.images.list()
    # Return list of image tags or IDs if no tag
    image_names = []
    for img in images:
        if img.tags:
            image_names.extend(img.tags)
        else:
            image_names.append(img.short_id)
    return sorted(set(image_names))

def start_container(image_name: str) -> str:
    if client is None:
        return "Docker is not available. Is the daemon running?"
    try:
        container = client.containers.run(image_name, detach=True, name=None)
        return f"Started container {container.short_id} from image {image_name}"
    except Exception as e:
        return f"Error starting container: {str(e)}"

def stop_container(container_id: str) -> str:
    if client is None:
        return "Docker is not available. Is the daemon running?"
    try:
        container = client.containers.get(container_id)
        container.stop()
        return f"Stopped container {container_id}"
    except Exception as e:
        return f"Error stopping container: {str(e)}"

def get_logs(container_id: str) -> str:
    if client is None:
        return "Docker is not available. Is the daemon running?"
    try:
        container = client.containers.get(container_id)
        return container.logs(tail=200).decode("utf-8", errors="replace")
    except Exception as e:
        return f"Error getting logs: {str(e)}"

def safe_get_first_image_tag(container) -> str:
    tags = getattr(container.image, "tags", [])
    if tags and isinstance(tags, list):
        for tag in tags:
            if isinstance(tag, str) and tag:
                return tag
    return "untagged"

class SimpleModernApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        # Window setup
        self.title("Container Manager")
        self.geometry("900x650")
        self.minsize(850, 620)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.custom_font = ctk.CTkFont(family="Segoe UI", size=16, weight="normal")

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)

        # Title
        title = ctk.CTkLabel(
            self,
            text="Container Manager",
            font=ctk.CTkFont(family="Segoe UI", size=28, weight="bold"),
        )
        title.grid(row=0, column=0, columnspan=2, pady=(20, 10))

        # Containers List
        container_frame = ctk.CTkFrame(self, corner_radius=12)
        container_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        container_label = ctk.CTkLabel(container_frame, text="Containers", font=self.custom_font)
        container_label.pack(pady=(12, 8))
        self.tree = ttk.Treeview(
            container_frame,
            columns=("short_id", "name", "image", "status"),
            show="headings",
            height=20,
        )
        self.tree.heading("short_id", text="ID")
        self.tree.heading("name", text="Name")
        self.tree.heading("image", text="Image")
        self.tree.heading("status", text="Status")
        self.tree.column("short_id", width=100, anchor="w")
        self.tree.column("name", width=180, anchor="w")
        self.tree.column("image", width=300, anchor="w")
        self.tree.column("status", width=120, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)
        style = ttk.Style()
        style.configure("Treeview", font=("Consolas", 13))
        style.configure("Treeview.Heading", font=("Consolas", 14, "bold"))
        self.tree.bind("<<TreeviewSelect>>", self.on_select_container)

        # Logs Frame
        log_frame = ctk.CTkFrame(self, corner_radius=12)
        log_frame.grid(row=1, column=1, padx=20, pady=10, sticky="nsew")
        log_label = ctk.CTkLabel(log_frame, text="Container Logs", font=self.custom_font)
        log_label.pack(pady=(12, 8))
        self.log_textbox = ctk.CTkTextbox(log_frame, height=460, corner_radius=10, font=self.custom_font)
        self.log_textbox.pack(padx=10, pady=10, fill="both", expand=True)
        self.log_textbox.configure(state="disabled")

        # Controls Frame with Buttons and Image Selector
        controls = ctk.CTkFrame(self, corner_radius=12)
        controls.grid(row=2, column=0, columnspan=2, padx=20, pady=(10,20), sticky="ew")

        controls.grid_columnconfigure(0, weight=2)
        controls.grid_columnconfigure(1, weight=1)
        controls.grid_columnconfigure(2, weight=1)
        controls.grid_columnconfigure(3, weight=1)

        # Image selection combo box
        self.image_combo = ctk.CTkComboBox(
            controls,
            font=self.custom_font,
            width=350,
            values=[],
            state="readonly",
            justify="center"
        )
        self.image_combo.grid(row=0, column=0, padx=15, pady=12, sticky="ew")
        self.image_combo.set("Select Docker Image")

        # Buttons
        self.start_button = ctk.CTkButton(
            controls,
            text="Start Container",
            font=self.custom_font,
            command=self.start_container_command
        )
        self.start_button.grid(row=0, column=1, padx=10, pady=12, sticky="ew")

        self.stop_button = ctk.CTkButton(
            controls,
            text="Stop Selected",
            font=self.custom_font,
            command=self.stop_container_command
        )
        self.stop_button.grid(row=0, column=2, padx=10, pady=12, sticky="ew")

        self.refresh_button = ctk.CTkButton(
            controls,
            text="Refresh List",
            font=self.custom_font,
            command=self.refresh_containers
        )
        self.refresh_button.grid(row=0, column=3, padx=15, pady=12, sticky="ew")

        self.selected_container_id = None

        # Populate containers and images on startup
        self.refresh_containers()
        self.refresh_images()

    def refresh_containers(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        containers = list_containers()
        for c in containers:
            image_tag = safe_get_first_image_tag(c)
            self.tree.insert(
                "",
                "end",
                iid=c.id,
                values=(c.short_id, c.name, image_tag, c.status),
            )

    def refresh_images(self):
        images = list_images()
        if images:
            self.image_combo.configure(values=images)
            # Set default to first image
            self.image_combo.set(images[0])
        else:
            self.image_combo.set("No Docker Images Found")

    def start_container_command(self):
        image_name = self.image_combo.get()
        if image_name in ("Select Docker Image", "No Docker Images Found") or not image_name:
            self.show_log_message("⚠️ Please select a valid Docker image to start.")
            return

        def run_start():
            msg = start_container(image_name)
            self.show_log_message(msg)
            self.refresh_containers()

        Thread(target=run_start, daemon=True).start()

    def stop_container_command(self):
        if not self.selected_container_id:
            self.show_log_message("⚠️ Please select a container to stop.")
            return

        container_id = self.selected_container_id

        def run_stop():
            msg = stop_container(container_id)
            self.show_log_message(msg)
            self.refresh_containers()
            self.show_logs(container_id)

        Thread(target=run_stop, daemon=True).start()

    def on_select_container(self, event=None):
        selection = self.tree.selection()
        if not selection:
            self.selected_container_id = None
            self.log_textbox.configure(state="normal")
            self.log_textbox.delete("0.0", ctk.END)
            self.log_textbox.insert(ctk.END, "No container selected.\n")
            self.log_textbox.configure(state="disabled")
            return
        self.selected_container_id = selection[0]
        self.show_logs(self.selected_container_id)

    def show_logs(self, container_id: str):
        raw_logs = get_logs(container_id)
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("0.0", ctk.END)

        if not raw_logs.strip():
            self.log_textbox.insert(ctk.END, "No logs are available for this container.\n")
        else:
            max_length = 5000
            if len(raw_logs) > max_length:
                display_logs = raw_logs[:max_length] + "\n\n-- Output truncated --"
            else:
                display_logs = raw_logs
            header = f"--- Logs for Container ID: {container_id} ---\n\n"
            self.log_textbox.insert(ctk.END, header + display_logs)

        self.log_textbox.configure(state="disabled")

    def show_log_message(self, message: str):
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("0.0", ctk.END)
        self.log_textbox.insert(ctk.END, message + "\n")
        self.log_textbox.configure(state="disabled")


if __name__ == "__main__":
    app = SimpleModernApp()
    app.mainloop()
