import socket
import threading
import json
import os

USER_Info_FILE = "user_info.json"
active_users = {}
user_list_lock = threading.Lock()

# Client Handler 
def handle_client(client_sock, client_addr):
    username = None
    try:
        # LOGIN / REGISTRATION
        login_message = client_sock.recv(1024).decode('utf-8')
        if not login_message:
            return

        print(f"[DEBUG] Received login message from {client_addr}: {login_message}")
        login_data = json.loads(login_message)

        username = login_data.get('username')
        password = login_data.get('password')

        if not username or not password:
            send_response(client_sock, "Missing username or password.")
            return

        if login_data.get('command') == "login":
            if validate_user(username, password):
                send_response(client_sock, "Login successful!")
                add_user_to_active_list(username, client_sock)
            else:
                send_response(client_sock, "Invalid credentials. Please register.")
                if register_user(username, password):
                    send_response(client_sock, "Registration successful! You can now log in.")
                    add_user_to_active_list(username, client_sock)
                else:
                    send_response(client_sock, "Registration failed. Username may already be taken.")
                    return

        # MAIN MESSAGE LOOP
        while True:
            try:
                message = client_sock.recv(1024).decode('utf-8')
                if not message:
                    break

                print(f"[DEBUG] Message from {username}: {message}")
                message_data = json.loads(message)

                command = message_data.get('command')
                if command == 'PM':
                    send_public_message(message_data.get('message', ''), username)
                elif command == 'DM':
                    target_user = message_data.get('target_user')
                    msg = message_data.get('message', '')
                    send_direct_message(target_user, msg, username)
                elif command == 'EX':
                    send_response(client_sock, "Goodbye!")
                    break
                else:
                    send_response(client_sock, "Unknown command received.")

            except json.JSONDecodeError:
                send_response(client_sock, "Invalid JSON message received.")
            except ConnectionResetError:
                print(f"[WARN] Connection reset by {username or client_addr}")
                break

    except Exception as e:
        print(f"[ERROR] Error handling client {client_addr}: {e}")
    finally:
        if username:
            remove_user_from_active_list(username)
        client_sock.close()
        print(f"[INFO] Client {client_addr} disconnected.")


# Authentication
def validate_user(username, password):
    if not os.path.exists(USER_Info_FILE):
        return False

    with open(USER_Info_FILE, "r") as file:
        try:
            users = json.load(file)
        except json.JSONDecodeError:
            users = {}

    return users.get(username) == password


def register_user(username, password):
    if os.path.exists(USER_Info_FILE):
        with open(USER_Info_FILE, "r") as file:
            try:
                users = json.load(file)
            except json.JSONDecodeError:
                users = {}
    else:
        users = {}

    if username in users:
        return False  # Username already taken

    users[username] = password
    with open(USER_Info_FILE, "w") as file:
        json.dump(users, file)

    print(f"[INFO] Registered new user: {username}")
    return True


# User Management
def add_user_to_active_list(username, client_sock):
    with user_list_lock:
        active_users[username] = client_sock
    print(f"[INFO] {username} logged in.")
    send_active_users_list()


def remove_user_from_active_list(username):
    with user_list_lock:
        if username in active_users:
            del active_users[username]
            print(f"[INFO] {username} logged out.")
    send_active_users_list()


def send_active_users_list():
    active_users_list = list(active_users.keys())
    message = {
        "type": "active_users",
        "active_users": active_users_list
    }
    send_to_all_clients(message)


# Messaging
def send_public_message(message, from_user):
    message_data = {
        "type": "broadcast",
        "message": f"{from_user}: {message}"
    }
    send_to_all_clients(message_data)


def send_direct_message(target_user, message, from_user):
    with user_list_lock:
        if target_user in active_users:
            target_sock = active_users[target_user]
            response = {
                "type": "direct_message",
                "from": from_user,
                "message": message
            }
            target_sock.send((json.dumps(response) + "\n").encode('utf-8'))
        else:
            if from_user in active_users:
                send_response(active_users[from_user], f"User '{target_user}' not found or offline.")


def send_response(client_sock, response_message):
    response = {
        "type": "response",
        "message": response_message
    }
    try:
        client_sock.send((json.dumps(response) + "\n").encode('utf-8'))
    except socket.error:
        pass


def send_to_all_clients(message):
    with user_list_lock:
        for username, client_sock in list(active_users.items()):
            try:
                client_sock.send((json.dumps(message) + "\n").encode('utf-8'))
            except socket.error:
                print(f"[WARN] Failed to send to {username}. Removing user.")
                del active_users[username]


# Server Setup 
def start_server(host, port):
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.bind((host, port))
    server_sock.listen(5)
    print(f"[INFO] Server listening on {host}:{port}")

    try:
        while True:
            client_sock, client_addr = server_sock.accept()
            print(f"[INFO] Client {client_addr} connected.")
            client_thread = threading.Thread(target=handle_client, args=(client_sock, client_addr))
            client_thread.start()
    except KeyboardInterrupt:
        print("\n[INFO] Server shutting down.")
    finally:
        server_sock.close()


if __name__ == "__main__":
    start_server("127.0.0.1", 12345)
