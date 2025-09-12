import customtkinter as ctk
import tkinter as tk
from tkinter import ttk
import docker
from threading import Thread

# Initialize Docker client safely
try:
    client = docker.from_env()
except Exception as e:
    client = None
    print(f"Failed to initialize Docker client: {e}")

# Helper function: List all containers (including stopped)
def list_containers():
    if client is None:
        return []
    return client.containers.list(all=True)

# Helper function: Start a container from an image
def start_container(image_name: str) -> str:
    if client is None:
        return "Docker is not available. Is the daemon running?"
    try:
        container = client.containers.run(image_name, detach=True, name=None)
        return f"Started container {container.short_id} from image {image_name}"
    except Exception as e:
        return f"Error starting container: {str(e)}"

# Helper function: Stop a container by id
def stop_container(container_id: str) -> str:
    if client is None:
        return "Docker is not available. Is the daemon running?"
    try:
        container = client.containers.get(container_id)
        container.stop()
        return f"Stopped container {container_id}"
    except Exception as e:
        return f"Error stopping container: {str(e)}"

# Helper function: Get last 200 lines of container logs
def get_logs(container_id: str) -> str:
    if client is None:
        return "Docker is not available. Is the daemon running?"
    try:
        container = client.containers.get(container_id)
        return container.logs(tail=200).decode("utf-8", errors="replace")
    except Exception as e:
        return f"Error getting logs: {str(e)}"

# Safely get the first valid image tag or return "untagged"
def safe_get_first_image_tag(container) -> str:
    tags = getattr(container.image, "tags", [])
    if tags and isinstance(tags, list):
        for tag in tags:
            if isinstance(tag, str) and tag:
                return tag
    return "untagged"

# Main GUI Application
class SimpleModernApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        # Window setup
        self.title("Container Manager")
        self.geometry("1000x650")
        self.minsize(950, 620)

        # Appearance and theme
        ctk.set_appearance_mode("dark")  # "light" or "dark"
        ctk.set_default_color_theme("dark-blue")  # built-in themes

        # Custom font for consistent UI
        self.custom_font = ctk.CTkFont(family="Segoe UI", size=16, weight="normal")

        # Configure grid for responsive layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)

        # Title label across both columns
        title = ctk.CTkLabel(
            self,
            text="Simple Modern Container Manager",
            font=ctk.CTkFont(family="Segoe UI", size=28, weight="bold"),
        )
        title.grid(row=0, column=0, columnspan=2, pady=(20, 10))

        # Container list frame and label
        container_frame = ctk.CTkFrame(self, corner_radius=12)
        container_frame.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        container_label = ctk.CTkLabel(container_frame, text="Containers", font=self.custom_font)
        container_label.pack(pady=(12, 8))

        # Use ttk.Treeview for container list with multiple columns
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

        # Bind selection event to load logs for selected container
        self.tree.bind("<<TreeviewSelect>>", self.on_select_container)

        # Logs frame and label
        log_frame = ctk.CTkFrame(self, corner_radius=12)
        log_frame.grid(row=1, column=1, padx=20, pady=10, sticky="nsew")
        log_label = ctk.CTkLabel(log_frame, text="Container Logs", font=self.custom_font)
        log_label.pack(pady=(12, 8))

        # Logs textbox (non-editable)
        self.log_textbox = ctk.CTkTextbox(log_frame, height=460, corner_radius=10, font=self.custom_font)
        self.log_textbox.pack(padx=10, pady=10, fill="both", expand=True)
        self.log_textbox.configure(state="disabled")

        # Controls frame for buttons and entry
        controls = ctk.CTkFrame(self, corner_radius=12)
        controls.grid(row=2, column=0, columnspan=2, padx=20, pady=(10, 20), sticky="ew")
        controls.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="ctrl")

        # Entry widget for image name input
        self.image_entry = ctk.CTkEntry(
            controls,
            placeholder_text="Enter Docker image (e.g. nginx:latest)",
            font=self.custom_font,
        )
        self.image_entry.grid(row=0, column=0, padx=15, pady=12, sticky="ew")

        # Start container button
        self.start_button = ctk.CTkButton(
            controls,
            text="Start Container",
            command=self.start_container_command,
            font=self.custom_font,
        )
        self.start_button.grid(row=0, column=1, padx=10, pady=12, sticky="ew")

        # Stop selected container button
        self.stop_button = ctk.CTkButton(
            controls,
            text="Stop Selected",
            command=self.stop_container_command,
            font=self.custom_font,
        )
        self.stop_button.grid(row=0, column=2, padx=10, pady=12, sticky="ew")

        # Refresh container list button
        self.refresh_button = ctk.CTkButton(
            controls,
            text="Refresh List",
            command=self.refresh_containers,
            font=self.custom_font,
        )
        self.refresh_button.grid(row=0, column=3, padx=15, pady=12, sticky="ew")

        # Selected container id placeholder
        self.selected_container_id = None

        # Populate container list on startup
        self.refresh_containers()

    def refresh_containers(self):
        # Clear existing rows
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Fetch containers and insert in treeview
        containers = list_containers()
        for c in containers:
            image_tag = safe_get_first_image_tag(c)
            # Use container full id as unique tree item id
            self.tree.insert(
                "",
                "end",
                iid=c.id,
                values=(c.short_id, c.name, image_tag, c.status),
            )

    def start_container_command(self):
        # Start container from image entered by user
        image_name = self.image_entry.get().strip()
        if not image_name:
            self.show_log_message("⚠️ Please enter a valid Docker image name.")
            return

        def run_start():
            msg = start_container(image_name)
            self.show_log_message(msg)
            self.refresh_containers()

        Thread(target=run_start, daemon=True).start()

    def stop_container_command(self):
        # Stop container currently selected in treeview
        if not self.selected_container_id:
            self.show_log_message("⚠️ Please select a container to stop.")
            return

        container_id = self.selected_container_id

        def run_stop():
            msg = stop_container(container_id)
            self.show_log_message(msg)
            self.refresh_containers()
            # Show logs after stopping (may include shutdown logs)
            self.show_logs(container_id)

        Thread(target=run_stop, daemon=True).start()

    def on_select_container(self, event=None):
        # Detect selection in tree and update selected container ID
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
        # Fetch logs and update logs textbox
        logs = get_logs(container_id)
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("0.0", ctk.END)
        self.log_textbox.insert(ctk.END, logs)
        self.log_textbox.configure(state="disabled")

    def show_log_message(self, message: str):
        # Show a message in the logs textbox
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("0.0", ctk.END)
        self.log_textbox.insert(ctk.END, message + "\n")
        self.log_textbox.configure(state="disabled")


# Run the app
if __name__ == "__main__":
    app = SimpleModernApp()
    app.mainloop()
