
import socket
import threading
import json
import queue

import customtkinter as ctk


# =========================
# Appearance
# =========================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# =========================
# Chat Client GUI
# =========================

class ChatClientGUI(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("Python Socket Chat")
        self.geometry("850x600")
        self.minsize(700, 500)

        # Socket variables
        self.client_sock = None
        self.username = None

        # Authentication mode: login / register / None
        self.auth_mode = None

        # Thread-safe message queue
        self.message_queue = queue.Queue()

        # Lock for sending messages safely
        self.send_lock = threading.Lock()

        # Connection state
        self.connected = False

        # Show login screen
        self.create_login_screen()

        # Start checking incoming messages
        self.check_messages()

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self.disconnect)

    # =========================
    # Login Screen
    # =========================

    def create_login_screen(self):

        self.login_frame = ctk.CTkFrame(self)
        self.login_frame.pack(
            fill="both",
            expand=True,
            padx=150,
            pady=60
        )

        title = ctk.CTkLabel(
            self.login_frame,
            text="Welcome to Chat",
            font=("Arial", 28, "bold")
        )
        title.pack(pady=(40, 10))

        subtitle = ctk.CTkLabel(
            self.login_frame,
            text="Connect to your Python socket server"
        )
        subtitle.pack(pady=(0, 30))

        self.username_entry = ctk.CTkEntry(
            self.login_frame,
            placeholder_text="Username",
            width=280,
            height=40
        )
        self.username_entry.pack(pady=10)

        self.password_entry = ctk.CTkEntry(
            self.login_frame,
            placeholder_text="Password",
            show="*",
            width=280,
            height=40
        )
        self.password_entry.pack(pady=10)

        # Login button
        self.login_button = ctk.CTkButton(
            self.login_frame,
            text="Login",
            width=280,
            height=40,
            command=self.login
        )
        self.login_button.pack(pady=(25, 10))

        # Register button
        self.register_button = ctk.CTkButton(
            self.login_frame,
            text="Create Account",
            width=280,
            height=40,
            fg_color="#15803d",
            hover_color="#166534",
            command=self.register
        )
        self.register_button.pack(pady=10)

        # Status label
        self.login_status = ctk.CTkLabel(
            self.login_frame,
            text=""
        )
        self.login_status.pack(pady=10)

    # =========================
    # Login / Registration
    # =========================

    def login(self):
        self.authenticate("login")

    def register(self):
        self.authenticate("register")

    def authenticate(self, command):

        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            self.login_status.configure(
                text="Enter your username and password.",
                text_color="orange"
            )
            return

        self.username = username
        self.auth_mode = command

        self.login_button.configure(state="disabled")
        self.register_button.configure(state="disabled")

        self.login_status.configure(
            text="Connecting to server...",
            text_color="gray"
        )

        threading.Thread(
            target=self.connect_to_server,
            args=(username, password, command),
            daemon=True
        ).start()

    def connect_to_server(self, username, password, command):

        try:
            sock = socket.socket(
                socket.AF_INET,
                socket.SOCK_STREAM
            )

            sock.connect(("127.0.0.1", 12345))

            self.client_sock = sock
            self.connected = True

            auth_message = {
                "command": command,
                "username": username,
                "password": password
            }

            self.send_message(auth_message)

            # Start receiving server messages
            threading.Thread(
                target=self.receive_messages,
                args=(sock,),
                daemon=True
            ).start()

        except Exception as e:

            self.message_queue.put({
                "type": "connection_error",
                "message": str(e)
            })

    # =========================
    # Chat Screen
    # =========================

    def show_chat_screen(self):

        if hasattr(self, "login_frame"):
            self.login_frame.destroy()

        self.chat_frame = ctk.CTkFrame(self)
        self.chat_frame.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=15
        )

        # Header
        header = ctk.CTkFrame(
            self.chat_frame,
            fg_color="transparent"
        )
        header.pack(
            fill="x",
            padx=10,
            pady=10
        )

        self.chat_title = ctk.CTkLabel(
            header,
            text=f"Chat - {self.username}",
            font=("Arial", 22, "bold")
        )
        self.chat_title.pack(side="left")

        self.connection_status = ctk.CTkLabel(
            header,
            text="Connected",
            text_color="green"
        )
        self.connection_status.pack(side="right")

        # Main content
        content_frame = ctk.CTkFrame(
            self.chat_frame,
            fg_color="transparent"
        )
        content_frame.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=5
        )

        # Chat history
        self.chat_display = ctk.CTkTextbox(
            content_frame,
            font=("Consolas", 13),
            wrap="word"
        )
        self.chat_display.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, 10)
        )

        self.chat_display.configure(state="disabled")

        # Active users panel
        users_frame = ctk.CTkFrame(
            content_frame,
            width=160
        )
        users_frame.pack(
            side="right",
            fill="y"
        )
        users_frame.pack_propagate(False)

        users_title = ctk.CTkLabel(
            users_frame,
            text="Active Users",
            font=("Arial", 16, "bold")
        )
        users_title.pack(pady=10)

        self.users_display = ctk.CTkTextbox(
            users_frame,
            width=140
        )
        self.users_display.pack(
            fill="both",
            expand=True,
            padx=8,
            pady=8
        )

        self.users_display.configure(state="disabled")

        # Message controls
        controls_frame = ctk.CTkFrame(
            self.chat_frame,
            fg_color="transparent"
        )
        controls_frame.pack(
            fill="x",
            padx=10,
            pady=10
        )

        # Message type
        self.message_type = ctk.CTkOptionMenu(
            controls_frame,
            values=[
                "Public Message",
                "Direct Message"
            ],
            width=150,
            command=self.message_type_changed
        )
        self.message_type.pack(
            side="left",
            padx=(0, 10)
        )

        # Recipient
        self.recipient_entry = ctk.CTkEntry(
            controls_frame,
            placeholder_text="Recipient username",
            width=150
        )
        self.recipient_entry.pack(
            side="left",
            padx=(0, 10)
        )

        self.recipient_entry.configure(state="disabled")

        # Message input
        self.message_entry = ctk.CTkEntry(
            controls_frame,
            placeholder_text="Type a message...",
            height=40
        )
        self.message_entry.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 10)
        )

        self.message_entry.bind(
            "<Return>",
            lambda event: self.send_chat_message()
        )

        # Send button
        self.send_button = ctk.CTkButton(
            controls_frame,
            text="Send",
            width=80,
            height=40,
            command=self.send_chat_message
        )
        self.send_button.pack(side="left")

        # Bottom controls
        bottom_frame = ctk.CTkFrame(
            self.chat_frame,
            fg_color="transparent"
        )
        bottom_frame.pack(
            fill="x",
            padx=10,
            pady=(0, 10)
        )

        self.disconnect_button = ctk.CTkButton(
            bottom_frame,
            text="Disconnect",
            fg_color="#b91c1c",
            hover_color="#991b1b",
            command=self.disconnect
        )
        self.disconnect_button.pack(side="right")

        self.add_chat_message(
            "[INFO] Connected to chat server."
        )

    # =========================
    # Message Type
    # =========================

    def message_type_changed(self, selected_type):

        if selected_type == "Direct Message":

            self.recipient_entry.configure(
                state="normal"
            )

        else:

            self.recipient_entry.configure(
                state="disabled"
            )

    # =========================
    # Send Chat Messages
    # =========================

    def send_chat_message(self):

        if not self.connected or not self.client_sock:
            return

        message_text = self.message_entry.get().strip()

        if not message_text:
            return

        selected_type = self.message_type.get()

        if selected_type == "Public Message":

            message = {
                "command": "PM",
                "message": message_text
            }

            target_user = None

        else:

            target_user = self.recipient_entry.get().strip()

            if not target_user:
                self.add_chat_message(
                    "[WARN] Enter a recipient username."
                )
                return

            message = {
                "command": "DM",
                "target_user": target_user,
                "message": message_text
            }

        success = self.send_message(message)

        if success:

            self.message_entry.delete(0, "end")

            if message["command"] == "PM":

                self.add_chat_message(
                    f"[YOU - PUBLIC] {message_text}"
                )

            else:

                self.add_chat_message(
                    f"[YOU - DM to {target_user}] {message_text}"
                )

    def send_message(self, message):

        if not self.client_sock:
            return False

        try:
            json_data = json.dumps(message) + "\n"

            with self.send_lock:
                self.client_sock.sendall(
                    json_data.encode("utf-8")
                )

            return True

        except OSError as e:

            self.message_queue.put({
                "type": "error",
                "message": str(e)
            })

            return False

    # =========================
    # Receive Messages
    # =========================

    def receive_messages(self, sock):

        buffer = ""

        while True:

            try:
                data = sock.recv(1024).decode("utf-8")

                if not data:

                    self.message_queue.put({
                        "type": "connection_lost"
                    })

                    break

                buffer += data

                while "\n" in buffer:

                    message_str, buffer = buffer.split(
                        "\n",
                        1
                    )

                    if not message_str.strip():
                        continue

                    try:
                        message_data = json.loads(
                            message_str
                        )

                        self.message_queue.put(
                            message_data
                        )

                    except json.JSONDecodeError:

                        self.message_queue.put({
                            "type": "error",
                            "message": "Malformed JSON received."
                        })

            except OSError as e:

                self.message_queue.put({
                    "type": "connection_lost",
                    "message": str(e)
                })

                break

    # =========================
    # Process Message Queue
    # =========================

    def check_messages(self):

        try:
            if not self.winfo_exists():
                return
        except Exception:
            return

        while not self.message_queue.empty():

            message_data = self.message_queue.get()

            msg_type = message_data.get("type")

            # --------------------------------------
            # Authentication response
            # --------------------------------------

            if msg_type == "response":

                response_message = message_data.get(
                    "message",
                    ""
                )

                success = message_data.get("success")

                # Registration response
                if self.auth_mode == "register":

                    self.login_status.configure(
                        text=response_message,
                        text_color="green" if success else "red"
                    )

                    self.login_button.configure(state="normal")
                    self.register_button.configure(state="normal")

                    self.close_auth_connection()

                    self.auth_mode = None

                    continue

                # Login response
                if self.auth_mode == "login":

                    if success:

                        self.auth_mode = None

                        self.show_chat_screen()

                        self.add_chat_message(
                            "[INFO] Login successful!"
                        )

                    else:

                        self.login_status.configure(
                            text=response_message,
                            text_color="red"
                        )

                        self.login_button.configure(state="normal")
                        self.register_button.configure(state="normal")

                        self.close_auth_connection()

                        self.auth_mode = None

                    continue

                text = f"[SERVER] {response_message}"

            # --------------------------------------
            # Public message
            # --------------------------------------

            elif msg_type == "broadcast":

                text = (
                    f"[BROADCAST] "
                    f"{message_data.get('message', '')}"
                )

            # --------------------------------------
            # Direct message
            # --------------------------------------

            elif msg_type == "direct_message":

                sender = message_data.get(
                    "from",
                    "Unknown"
                )

                text = (
                    f"[DM from {sender}] "
                    f"{message_data.get('message', '')}"
                )

            # --------------------------------------
            # Active users
            # --------------------------------------

            elif msg_type == "active_users":

                users = message_data.get(
                    "active_users",
                    []
                )

                self.update_active_users(users)

                text = None

            # --------------------------------------
            # Connection lost
            # --------------------------------------

            elif msg_type == "connection_lost":

                text = "[INFO] Server connection lost."

                self.connected = False

                if hasattr(self, "connection_status"):
                    self.connection_status.configure(
                        text="Disconnected",
                        text_color="red"
                    )

            # --------------------------------------
            # Connection error
            # --------------------------------------

            elif msg_type == "connection_error":

                self.connected = False

                self.login_button.configure(state="normal")
                self.register_button.configure(state="normal")

                self.login_status.configure(
                    text=f"Connection failed: {message_data.get('message', '')}",
                    text_color="red"
                )

                self.close_auth_connection()

                self.auth_mode = None

                continue

            # --------------------------------------
            # General error
            # --------------------------------------

            elif msg_type == "error":

                text = (
                    f"[ERROR] "
                    f"{message_data.get('message', '')}"
                )

            else:

                text = f"[INFO] {message_data}"

            if text:
                self.add_chat_message(text)

        self.after(100, self.check_messages)

    # =========================
    # Close Authentication Socket
    # =========================

    def close_auth_connection(self):

        self.connected = False

        if self.client_sock:

            try:
                self.client_sock.shutdown(
                    socket.SHUT_RDWR
                )
            except OSError:
                pass

            try:
                self.client_sock.close()
            except OSError:
                pass

            self.client_sock = None

    # =========================
    # Update Chat Display
    # =========================

    def add_chat_message(self, message):

        if not hasattr(self, "chat_display"):
            return

        self.chat_display.configure(
            state="normal"
        )

        self.chat_display.insert(
            "end",
            message + "\n"
        )

        self.chat_display.see("end")

        self.chat_display.configure(
            state="disabled"
        )

    # =========================
    # Update Active Users
    # =========================

    def update_active_users(self, users):

        if not hasattr(self, "users_display"):
            return

        self.users_display.configure(
            state="normal"
        )

        self.users_display.delete(
            "1.0",
            "end"
        )

        for user in users:

            self.users_display.insert(
                "end",
                user + "\n"
            )

        self.users_display.configure(
            state="disabled"
        )

    # =========================
    # Disconnect
    # =========================

    def disconnect(self):

        if self.connected:

            try:
                self.send_message({
                    "command": "EX"
                })
            except Exception:
                pass

            self.connected = False

        if self.client_sock:

            try:
                self.client_sock.shutdown(
                    socket.SHUT_RDWR
                )
            except OSError:
                pass

            try:
                self.client_sock.close()
            except OSError:
                pass

            self.client_sock = None

        self.destroy()


# =========================
# Run Application
# =========================

if __name__ == "__main__":

    app = ChatClientGUI()
    app.mainloop()
