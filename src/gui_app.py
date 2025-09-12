import customtkinter as ctk
from tkinter import ttk
from threading import Thread
from alerts import AlertManager

from container_manager import (
    list_containers,
    list_images,
    start_container,
    stop_container,
    get_logs,
    safe_get_first_image_tag,
)
from metrics_fetcher import get_container_stats


class SimpleModernApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("Container Manager")
        self.geometry("940x780")
        self.minsize(900, 760)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")  # Use a vibrant blue theme for accent colors

        # Font weight must be 'normal' or 'bold'
        self.custom_font = ctk.CTkFont(family="Segoe UI", size=17, weight="normal")

        # Configure grid for layout with spacing
        self.grid_columnconfigure(0, weight=1, uniform="col")
        self.grid_columnconfigure(1, weight=1, uniform="col")
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=0)
        self.grid_rowconfigure(3, weight=0)

        # Title label with simulated shadow effect by layering
        shadow = ctk.CTkLabel(self,
                              text="Container Manager",
                              font=ctk.CTkFont(family="Segoe UI", size=34, weight="bold"))
        shadow.place(x=53, y=23)
        shadow.configure(text_color="#0B3D91")
        title = ctk.CTkLabel(
            self,
            text="Container Manager",
            font=ctk.CTkFont(family="Segoe UI", size=32, weight="bold"),
            text_color="white"
        )
        title.place(x=50, y=20)

        # Tab view
        self.tabview = ctk.CTkTabview(self, width=910, height=520, fg_color="#1F2A47", corner_radius=15, border_width=2, border_color="#2C3E70")
        self.tabview.grid(row=1, column=0, columnspan=2, padx=20, pady=(15, 10), sticky="nsew")

        self.tabview.add("Containers")
        self.tabview.add("Logs")
        self.tabview.add("Resource Monitor")

        # Containers tab setup
        container_frame = ctk.CTkFrame(self.tabview.tab("Containers"), fg_color="#293651", corner_radius=12)
        container_frame.pack(fill="both", expand=True, padx=15, pady=15)

        container_label = ctk.CTkLabel(container_frame, text="Containers", font=self.custom_font)
        container_label.pack(pady=(8, 12))

        self.tree = ttk.Treeview(
            container_frame,
            columns=("short_id", "name", "image", "status"),
            show="headings",
            height=17,
        )
        self.tree.heading("short_id", text="ID")
        self.tree.heading("name", text="Name")
        self.tree.heading("image", text="Image")
        self.tree.heading("status", text="Status")
        self.tree.column("short_id", width=100, anchor="w")
        self.tree.column("name", width=180, anchor="w")
        self.tree.column("image", width=300, anchor="w")
        self.tree.column("status", width=120, anchor="w")
        self.tree.pack(fill="both", expand=True, padx=10, pady=8)

        style = ttk.Style()
        style.theme_use("clam")  # Use a modern ttk theme
        style.configure("Treeview",
                        font=("Consolas", 13),
                        background="#2C3E70",
                        foreground="white",
                        fieldbackground="#2C3E70",
                        bordercolor="#222",
                        borderwidth=0)
        style.configure("Treeview.Heading", font=("Segoe UI", 14, "bold"), foreground="#82B1FF")
        style.map("Treeview", background=[("selected", "#3B5998")])

        self.tree.bind("<<TreeviewSelect>>", self.on_select_container)

        # Logs tab setup
        log_frame = ctk.CTkFrame(self.tabview.tab("Logs"), fg_color="#293651", corner_radius=12)
        log_frame.pack(fill="both", expand=True, padx=15, pady=15)

        log_label = ctk.CTkLabel(log_frame, text="Container Logs", font=self.custom_font)
        log_label.pack(pady=(8, 12))

        self.log_textbox = ctk.CTkTextbox(log_frame, corner_radius=10, font=self.custom_font)
        self.log_textbox.pack(fill="both", expand=True, padx=10, pady=8)
        self.log_textbox.configure(state="disabled")

        # Resource Monitor tab setup
        resource_frame = ctk.CTkFrame(self.tabview.tab("Resource Monitor"), fg_color="#293651", corner_radius=12)
        resource_frame.pack(fill="both", expand=True, padx=15, pady=15)

        resource_label = ctk.CTkLabel(resource_frame, text="Real-Time Resource Usage", font=self.custom_font)
        resource_label.pack(pady=(0, 15))

        # CPU Usage
        self.cpu_label = ctk.CTkLabel(resource_frame, text="CPU Usage: N/A", font=self.custom_font)
        self.cpu_label.pack(anchor="w", pady=5)
        self.cpu_bar = ctk.CTkProgressBar(resource_frame, width=620)
        self.cpu_bar.pack(pady=5)

        # Memory Usage
        self.mem_label = ctk.CTkLabel(resource_frame, text="Memory Usage: N/A", font=self.custom_font)
        self.mem_label.pack(anchor="w", pady=5)
        self.mem_bar = ctk.CTkProgressBar(resource_frame, width=620)
        self.mem_bar.pack(pady=5)

        # Network I/O Usage
        self.net_label = ctk.CTkLabel(resource_frame, text="Network I/O: N/A", font=self.custom_font)
        self.net_label.pack(anchor="w", pady=5)

        # Controls frame for buttons and image selection
        controls = ctk.CTkFrame(self, fg_color="#293651", corner_radius=12, border_width=1, border_color="#3B5998")
        controls.grid(row=2, column=0, columnspan=2, padx=20, pady=(15, 10), sticky="ew")

        controls.grid_columnconfigure(0, weight=2)
        controls.grid_columnconfigure(1, weight=1)
        controls.grid_columnconfigure(2, weight=1)
        controls.grid_columnconfigure(3, weight=1)

        # Image selection combo box - removed unsupported 'hover_color' argument
        self.image_combo = ctk.CTkComboBox(
            controls,
            font=self.custom_font,
            width=350,
            values=[],
            state="readonly",
            justify="center",
            dropdown_font=ctk.CTkFont(family="Segoe UI", size=15),
            button_color="#1E40AF",
            fg_color="#283E5E",
        )
        self.image_combo.grid(row=0, column=0, padx=18, pady=14, sticky="ew")
        self.image_combo.set("Select Docker Image")

        # Buttons style - without unsupported 'hover_color'
        button_style = {
            "font": self.custom_font,
            "corner_radius": 12,
            "fg_color": "#1E40AF",
            "text_color": "white",
            "border_width": 2,
            "border_color": "#1E3A8A",
            "height": 38
        }

        self.start_button = ctk.CTkButton(
            controls,
            text="Start Container",
            command=self.start_container_command,
            **button_style
        )
        self.start_button.grid(row=0, column=1, padx=12, pady=14, sticky="ew")

        self.stop_button = ctk.CTkButton(
            controls,
            text="Stop Selected",
            command=self.stop_container_command,
            **button_style
        )
        self.stop_button.grid(row=0, column=2, padx=12, pady=14, sticky="ew")

        self.refresh_button = ctk.CTkButton(
            controls,
            text="Refresh List",
            command=self.refresh_all,
            **button_style
        )
        self.refresh_button.grid(row=0, column=3, padx=18, pady=14, sticky="ew")

        # Alert log textbox with dark translucent background and rounded corners
        self.alert_log = ctk.CTkTextbox(
            self,
            height=110,
            corner_radius=14,
            font=ctk.CTkFont(family="Segoe UI", size=15),
            fg_color="#1A2A52",
            border_width=0
        )
        self.alert_log.grid(row=3, column=0, columnspan=2, padx=20, pady=(5, 20), sticky="ew")
        self.alert_log.configure(state="disabled")

        # Selected container id placeholder
        self.selected_container_id = None

        # Alert manager for real-time alert notifications
        self.alert_manager = AlertManager(alert_callback=self.receive_alert)
        self.alert_manager.start()

        # Initial data load
        self.refresh_all()

        # Start resource usage monitoring
        self.update_resource_usage()

        # Override close to stop alert thread safely
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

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
            self.image_combo.set(images[0])
        else:
            self.image_combo.set("No Docker Images Found")

    def refresh_all(self):
        self.refresh_containers()
        self.refresh_images()

    def start_container_command(self):
        image_name = self.image_combo.get()
        if image_name in ("Select Docker Image", "No Docker Images Found") or not image_name:
            self.show_log_message("⚠️ Please select a valid Docker image to start.")
            return

        def run_start():
            msg = start_container(image_name)
            self.show_log_message(msg)
            self.refresh_all()

        Thread(target=run_start, daemon=True).start()

    def stop_container_command(self):
        if not self.selected_container_id:
            self.show_log_message("⚠️ Please select a container to stop.")
            return

        container_id = self.selected_container_id

        def run_stop():
            msg = stop_container(container_id)
            self.show_log_message(msg)
            self.refresh_all()
            self.show_logs(container_id)

        Thread(target=run_stop, daemon=True).start()

    def on_select_container(self, event=None):
        selection = self.tree.selection()
        if not selection:
            self.selected_container_id = None
            self.clear_logs()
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
        def append_alert():
            self.alert_log.configure(state="normal")
            self.alert_log.insert(ctk.END, alert_message + "\n")
            self.alert_log.configure(state="disabled")
            self.alert_log.see(ctk.END)

        self.after(0, append_alert)

    def on_closing(self):
        self.alert_manager.stop()  # Stop alert monitoring thread safely
        self.destroy()


if __name__ == "__main__":
    app = SimpleModernApp()
    app.mainloop()
