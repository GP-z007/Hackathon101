import customtkinter as ctk
from tkinter import ttk, messagebox
from threading import Thread
from datetime import datetime

from auth_manager import verify_password, get_user_role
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

        shadow = ctk.CTkLabel(self,
                              text="Container Manager",
                              font=ctk.CTkFont(family="Segoe UI", size=36, weight="bold"),
                              text_color="#0B3D91")
        shadow.place(x=52, y=22)
        title = ctk.CTkLabel(self, text="Container Manager",
                             font=ctk.CTkFont(family="Segoe UI", size=34, weight="bold"),
                             text_color="white")
        title.place(x=50, y=20)

        self.tabview = ctk.CTkTabview(self, width=960, height=540, fg_color="#1F2A46", border_width=2, corner_radius=15,
                                      border_color="#2C3E70")
        self.tabview.grid(row=1, column=0, columnspan=2, padx=20, pady=15, sticky="nsew")

        # Add tabs
        self.tabview.add("Containers")
        self.tabview.add("Logs")
        self.tabview.add("Resource Monitor")
        self.tabview.add("Images")

        # Containers Tab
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
        style.configure("Treeview",
                        font=("Consolas", 13),
                        background="#2C3E70",
                        foreground="white",
                        fieldbackground="#2C3E70",
                        bordercolor="#222",
                        borderwidth=0)
        style.configure("Treeview.Heading", font=("Segoe UI", 15, "bold"), foreground="#82B1FF")
        style.map("Treeview", background=[("selected", "#3B5998")])
        self.tree.bind("<<TreeviewSelect>>", self.on_select_container)

        # Logs Tab
        log_frame = ctk.CTkFrame(self.tabview.tab("Logs"), fg_color="#293651", corner_radius=12)
        log_frame.pack(fill="both", expand=True, padx=15, pady=15)
        log_label = ctk.CTkLabel(log_frame, text="Container Logs", font=self.custom_font)
        log_label.pack(pady=(12, 12))
        self.log_textbox = ctk.CTkTextbox(log_frame, corner_radius=12, font=ctk.CTkFont(family="Consolas", size=12))
        self.log_textbox.pack(fill="both", expand=True, padx=10, pady=10)
        self.log_textbox.configure(state="disabled")

        # Resource Monitor Tab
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

        # Images Tab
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

        self.selected_container_id = None

        self.refresh_all()
        self.refresh_images_list()
        self.update_resource_usage()

        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def refresh_all(self):
        self.refresh_containers()
        self.refresh_images()

    def refresh_containers(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        try:
            containers = list_containers()
            for c in containers:
                image_tag = safe_get_first_image_tag(c)
                self.tree.insert("", "end", iid=c.id, values=(c.short_id, c.name, image_tag, c.status))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to refresh containers: {str(e)}")

    def refresh_images(self):
        images = list_images()
        if images:
            image_tags = [img["tags"] for img in images]
            # We don't have image_combo now so just refresh image_tree
            # But can add combo if needed in images tab
        else:
            pass

    def refresh_images_list(self):
        for item in self.image_tree.get_children():
            self.image_tree.delete(item)
        try:
            images = list_images()
            for img in images:
                self.image_tree.insert("", "end", iid=img["id"], values=(img["id"], img["tags"]))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to list images: {str(e)}")

    def pull_image_command(self):
        image_name = self.pull_entry.get().strip()
        if not image_name:
            messagebox.showwarning("Input Required", "Please enter an image name to pull.")
            return
        def run_pull():
            try:
                result = pull_image(image_name)
                self.show_log_message(result)
            except Exception as e:
                self.show_log_message(f"Failed to pull image: {str(e)}")
            finally:
                self.refresh_images_list()
        Thread(target=run_pull, daemon=True).start()

    def remove_image_command(self):
        selected = self.image_tree.selection()
        if not selected:
            messagebox.showwarning("Selection Required", "Please select an image to remove.")
            return
        image_id = selected[0]
        def run_remove():
            try:
                result = remove_image(image_id)
                self.show_log_message(result)
            except Exception as e:
                self.show_log_message(f"Failed to remove image: {str(e)}")
            finally:
                self.refresh_images_list()
        Thread(target=run_remove, daemon=True).start()

    def on_select_container(self, event):
        selection = self.tree.selection()
        if not selection:
            self.selected_container_id = None
            self.clear_logs()
            return
        self.selected_container_id = selection[0]
        self.show_logs(self.selected_container_id)

    def show_logs(self, container_id):
        try:
            raw_logs = get_logs(container_id)
        except Exception as e:
            raw_logs = f"Error fetching logs: {str(e)}"
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("0.0", ctk.END)
        if not raw_logs.strip():
            self.log_textbox.insert(ctk.END, "No logs are available for this container.\n")
        else:
            self.log_textbox.insert(ctk.END, raw_logs)
        self.log_textbox.configure(state="disabled")

    def clear_logs(self):
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("0.0", ctk.END)
        self.log_textbox.insert(ctk.END, "No container selected.\n")
        self.log_textbox.configure(state="disabled")

    def show_log_message(self, message):
        self.log_textbox.configure(state="normal")
        self.log_textbox.delete("0.0", ctk.END)
        self.log_textbox.insert(ctk.END, message + "\n")
        self.log_textbox.configure(state="disabled")

    def update_resource_usage(self):
        # Implementation omitted for brevity; you can fill in as needed.
        pass

    def on_closing(self):
        self.destroy()


if __name__ == "__main__":
    app = SimpleModernApp()
    app.mainloop()
