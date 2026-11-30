
import socket
import threading
import json
import hashlib
import secrets
from pathlib import Path
from datetime import datetime

# --------------------------------------------------
# FILE / SERVER SETTINGS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
USER_INFO_FILE = BASE_DIR / "data" / "user_info.json"

HOST = "127.0.0.1"
PORT = 12345

# username -> socket
active_users = {}

# socket -> lock, prevents simultaneous sends from mixing messages
socket_send_locks = {}

user_list_lock = threading.Lock()
file_lock = threading.Lock()


# --------------------------------------------------
# USER FILE FUNCTIONS
# --------------------------------------------------

def load_user_data():
    """Load user information from JSON."""
    USER_INFO_FILE.parent.mkdir(parents=True, exist_ok=True)

    with file_lock:
        if not USER_INFO_FILE.exists():
            save_user_data({"users": {}})
            return {"users": {}}

        try:
            with open(USER_INFO_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)

        except json.JSONDecodeError:
            print("[ERROR] User information file contains invalid JSON.")
            return {"users": {}}

    # Make sure the file has the expected structure
    if "users" not in data or not isinstance(data["users"], dict):
        data = {"users": {}}

    return data


def save_user_data(data):
    """Save user information to JSON."""
    USER_INFO_FILE.parent.mkdir(parents=True, exist_ok=True)

    with file_lock:
        with open(USER_INFO_FILE, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)


# --------------------------------------------------
# PASSWORD HASHING
# --------------------------------------------------

def hash_password(password):
    """Create a salted PBKDF2 password hash."""

    salt = secrets.token_bytes(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600_000
    )

    # Store salt and hash together as hexadecimal strings
    return f"{salt.hex()}${password_hash.hex()}"


def verify_password(password, stored_hash):
    """Check a password against its stored hash."""

    try:
        salt_hex, hash_hex = stored_hash.split("$")

        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)

    except (ValueError, AttributeError):
        return False

    actual_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        600_000
    )

    return secrets.compare_digest(actual_hash, expected_hash)


# --------------------------------------------------
# REGISTRATION / LOGIN
# --------------------------------------------------

def register_user(username, password):
    """Create a new user account."""

    if not username or not password:
        return False, "Username and password are required."

    username = username.strip()

    if len(username) < 3 or len(username) > 20:
        return False, "Username must be 3-20 characters."

    if len(password) < 8:
        return False, "Password must be at least 8 characters."

    with file_lock:
        USER_INFO_FILE.parent.mkdir(parents=True, exist_ok=True)

        if USER_INFO_FILE.exists():
            try:
                with open(USER_INFO_FILE, "r", encoding="utf-8") as file:
                    data = json.load(file)
            except json.JSONDecodeError:
                data = {"users": {}}
        else:
            data = {"users": {}}

        if "users" not in data:
            data["users"] = {}

        users = data["users"]

        if username in users:
            return False, "Username is already taken."

        new_user = {
            "username": username,
            "display_name": username,
            "password_hash": hash_password(password),
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "status": "offline"
        }

        users[username] = new_user

        with open(USER_INFO_FILE, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)

    print(f"[INFO] Registered new user: {username}")

    return True, "Registration successful! You can now log in."


def validate_user(username, password):
    """Check whether the username and password are correct."""

    data = load_user_data()
    users = data.get("users", {})

    user = users.get(username)

    if not user:
        return False

    stored_hash = user.get("password_hash")

    if not stored_hash:
        return False

    return verify_password(password, stored_hash)


# --------------------------------------------------
# JSON COMMUNICATION
# --------------------------------------------------

def send_json(client_sock, message):
    """Send one newline-delimited JSON message."""

    lock = socket_send_locks.get(client_sock)

    if lock is None:
        lock = threading.Lock()
        socket_send_locks[client_sock] = lock

    try:
        encoded_message = (json.dumps(message) + "\n").encode("utf-8")

        with lock:
            client_sock.sendall(encoded_message)

        return True

    except OSError:
        return False


def send_response(client_sock, response_message, success=None):
    response = {
        "type": "response",
        "message": response_message
    }

    if success is not None:
        response["success"] = success

    send_json(client_sock, response)


def receive_json(reader):
    """Read one complete newline-delimited JSON message."""

    line = reader.readline()

    if not line:
        return None

    return json.loads(line)


# --------------------------------------------------
# CLIENT HANDLER
# --------------------------------------------------

def handle_client(client_sock, client_addr):
    username = None

    socket_send_locks[client_sock] = threading.Lock()

    try:
        # makefile.readline() reads one complete JSON line
        reader = client_sock.makefile("r", encoding="utf-8")

        # ------------------------------------------
        # LOGIN OR REGISTRATION
        # ------------------------------------------

        auth_data = receive_json(reader)

        if not auth_data:
            return

        command = auth_data.get("command")
        username = auth_data.get("username", "").strip()
        password = auth_data.get("password", "")

        if not username or not password:
            send_response(
                client_sock,
                "Username and password are required.",
                success=False
            )
            return

        if command == "register":
            success, message = register_user(username, password)

            send_response(client_sock, message, success=success)

            # Registration does not automatically log the user in.
            return

        elif command == "login":
            if not validate_user(username, password):
                send_response(
                    client_sock,
                    "Invalid username or password.",
                    success=False
                )
                return

            if not add_user_to_active_list(username, client_sock):
                send_response(
                    client_sock,
                    "This username is already logged in.",
                    success=False
                )
                return

            send_response(
                client_sock,
                "Login successful!",
                success=True
            )

        else:
            send_response(
                client_sock,
                "Unknown authentication command.",
                success=False
            )
            return

        # ------------------------------------------
        # MAIN MESSAGE LOOP
        # ------------------------------------------

        while True:
            try:
                message_data = receive_json(reader)

                if message_data is None:
                    break

                command = message_data.get("command")

                if command == "PM":
                    message = message_data.get("message", "")
                    send_public_message(message, username)

                elif command == "DM":
                    target_user = message_data.get("target_user")
                    message = message_data.get("message", "")

                    send_direct_message(
                        target_user,
                        message,
                        username
                    )

                elif command == "EX":
                    send_response(client_sock, "Goodbye!")
                    break

                else:
                    send_response(
                        client_sock,
                        "Unknown command received."
                    )

            except json.JSONDecodeError:
                send_response(
                    client_sock,
                    "Invalid JSON message received."
                )

    except (ConnectionResetError, BrokenPipeError):
        print(f"[WARN] Connection lost: {client_addr}")

    except OSError as error:
        print(f"[ERROR] Socket error for {client_addr}: {error}")

    except Exception as error:
        print(f"[ERROR] Error handling client {client_addr}: {error}")

    finally:
        if username:
            remove_user_from_active_list(username, client_sock)

        try:
            client_sock.close()
        except OSError:
            pass

        socket_send_locks.pop(client_sock, None)

        print(f"[INFO] Client {client_addr} disconnected.")


# --------------------------------------------------
# ACTIVE USERS
# --------------------------------------------------

def add_user_to_active_list(username, client_sock):
    """Add user only if username is not already online."""

    with user_list_lock:
        if username in active_users:
            return False

        active_users[username] = client_sock

    print(f"[INFO] {username} logged in.")

    send_active_users_list()

    return True


def remove_user_from_active_list(username, client_sock):
    """Remove user only if this socket belongs to them."""

    removed = False

    with user_list_lock:
        if active_users.get(username) is client_sock:
            del active_users[username]
            removed = True

    if removed:
        print(f"[INFO] {username} logged out.")
        send_active_users_list()


def send_active_users_list():
    with user_list_lock:
        active_users_list = list(active_users.keys())

    message = {
        "type": "active_users",
        "active_users": active_users_list
    }

    send_to_all_clients(message)


# --------------------------------------------------
# PUBLIC / DIRECT MESSAGING
# --------------------------------------------------

def send_public_message(message, from_user):
    message_data = {
        "type": "broadcast",
        "message": f"{from_user}: {message}"
    }

    send_to_all_clients(message_data)


def send_direct_message(target_user, message, from_user):
    with user_list_lock:
        target_sock = active_users.get(target_user)
        sender_sock = active_users.get(from_user)

    if target_sock:
        response = {
            "type": "direct_message",
            "from": from_user,
            "message": message
        }

        if not send_json(target_sock, response):
            if sender_sock:
                send_response(
                    sender_sock,
                    f"Could not send message to {target_user}."
                )

    else:
        if sender_sock:
            send_response(
                sender_sock,
                f"User '{target_user}' not found or offline."
            )


def send_to_all_clients(message):
    """Send message to all currently connected users."""

    with user_list_lock:
        clients = list(active_users.items())

    disconnected_users = []

    for username, client_sock in clients:
        if not send_json(client_sock, message):
            disconnected_users.append((username, client_sock))

    for username, client_sock in disconnected_users:
        remove_user_from_active_list(username, client_sock)


# --------------------------------------------------
# SERVER SETUP
# --------------------------------------------------

def start_server(host, port):
    server_sock = socket.socket(
        socket.AF_INET,
        socket.SOCK_STREAM
    )

    server_sock.setsockopt(
        socket.SOL_SOCKET,
        socket.SO_REUSEADDR,
        1
    )

    server_sock.bind((host, port))
    server_sock.listen(5)

    print(f"[INFO] Server listening on {host}:{port}")

    try:
        while True:
            client_sock, client_addr = server_sock.accept()

            print(f"[INFO] Client {client_addr} connected.")

            client_thread = threading.Thread(
                target=handle_client,
                args=(client_sock, client_addr),
                daemon=True
            )

            client_thread.start()

    except KeyboardInterrupt:
        print("\n[INFO] Server shutting down.")

    finally:
        server_sock.close()


if __name__ == "__main__":
    start_server(HOST, PORT)
