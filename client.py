import socket
import threading
import json
from getpass import getpass


def receive_messages(sock):
    """Thread for receiving messages from the server."""
    buffer = ""
    while True:
        try:
            data = sock.recv(1024).decode('utf-8')
            if not data:
                print("\n[INFO] Server connection lost.")
                break

            buffer += data
            while "\n" in buffer:
                message_str, buffer = buffer.split("\n", 1)
                if not message_str.strip():
                    continue

                try:
                    message_data = json.loads(message_str)
                except json.JSONDecodeError:
                    print(f"\n[ERROR] Received malformed JSON: {message_str}")
                    continue

                msg_type = message_data.get('type')

                if msg_type == 'broadcast':
                    print(f"\n[BROADCAST] {message_data['message']}")
                elif msg_type == 'direct_message':
                    print(f"\n[DM from {message_data['from']}] {message_data['message']}")
                elif msg_type == 'active_users':
                    print(f"\n[ACTIVE USERS] {', '.join(message_data['active_users'])}")
                elif msg_type == 'response':
                    print(f"\n[SERVER] {message_data['message']}")
                else:
                    print(f"\n[INFO] Unknown message type: {message_data}")

        except ConnectionError:
            print("\n[ERROR] Connection lost.")
            break
        except Exception as e:
            print(f"\n[ERROR] Unexpected error receiving message: {e}")
            break


def send_messages(sock):
    """Thread for sending messages from user input to the server."""
    while True:
        print("\nAvailable commands:")
        print("  PM - Public message (everyone)")
        print("  DM - Direct message (private)")
        print("  EX - Exit chat")
        command = input("Enter command: ").strip().upper()

        if command in ('EX', 'EXIT'):
            send_message(sock, {"command": "EX"})
            print("[INFO] Exiting chat...")
            break

        elif command == 'PM':
            message_text = input("\nEnter your public message: ").strip()
            if message_text:
                send_message(sock, {"command": "PM", "message": message_text})
            else:
                print("[WARN] Empty message not sent.")

        elif command == 'DM':
            target_user = input("\nEnter recipient username: ").strip()
            message_text = input("Enter your direct message: ").strip()
            if target_user and message_text:
                send_message(sock, {
                    "command": "DM",
                    "target_user": target_user,
                    "message": message_text
                })
            else:
                print("[WARN] Missing recipient or empty message. Nothing sent.")

        else:
            print("[WARN] Unknown command. Please type PM, DM, or EX.")


def send_message(sock, message):
    """Send message to the server."""
    try:
        json_data = json.dumps(message)
        sock.send((json_data + "\n").encode('utf-8'))
        print(f"[DEBUG] Sent: {json_data}")
    except ConnectionError:
        print("[ERROR] Could not send message (connection lost).")
    except Exception as e:
        print(f"[ERROR] Unexpected error while sending message: {e}")


def run_client(server_name, server_port):
    """Main function to run the chat client."""
    try:
        client_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_sock.connect((server_name, server_port))
        print(f"[INFO] Connected to server at {server_name}:{server_port}")
    except Exception as e:
        print(f"[ERROR] Could not connect to server: {e}")
        return

    username = input("Enter username: ").strip()
    password = getpass("Enter password: ")

    login_message = {
        "command": "login",
        "username": username,
        "password": password
    }

    send_message(client_sock, login_message)

    # Start a thread to receive messages
    receive_thread = threading.Thread(target=receive_messages, args=(client_sock,), daemon=True)
    receive_thread.start()

    # Handle sending messages in the main thread
    send_messages(client_sock)

    client_sock.close()
    print("[INFO] Disconnected from chat server.")


if __name__ == '__main__':
    run_client('127.0.0.1', 12345)
