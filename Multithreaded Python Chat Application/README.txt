# Python Chat Application

A simple multithreaded client-server chat system.  
This project supports **user registration, login, public and private messaging**, and displays a list of **active users** in real time.

---

## Server
- Handles multiple clients simultaneously.
- Provides user login and registration (stored in `user_info.json`).
- Broadcasts public messages and supports direct messaging between active users.
- Displays debug and info messages in the console.

---

## Client
- Connects to the server using hostname and port.
- Allows users to log in with a username and password.
- Supports three commands:
  - **PM** — Send a public message to everyone.
  - **DM** — Send a direct/private message to one user.
  - **EX** — Exit the chat.
- Displays messages, server responses, and active user updates in real time.

---

## Requirements
- Python 3.x

---

## How to Run

### 1. Start the Server
Open a terminal and run:
```bash
python server.py
```
You should see:
```
[INFO] Server listening on 127.0.0.1:12345
```

---

### 2. Start the Client
Open another terminal (or multiple terminals) and run:
```bash
python client.py
```

Log in with your username and password.  
If the user doesn’t exist, the server will register it automatically.

Example output:
```
[SERVER] Login successful!
or
[SERVER] Registration successful! You can now log in.
```

---

### 3. Use Chat Commands

**PM – Public Message**
```
Enter command: PM
Enter your public message: Hi, everyone!
```

**DM – Direct Message**
```
Enter command: DM
Enter recipient username: Terry
Enter your direct message: Hi, Terry!
```

**EX – Exit**
```
Enter command: EX
[INFO] Exiting chat...
[INFO] Disconnected from chat server.
```

---

## Notes
- All user accounts are stored in `user_info.json`.
- The server must be running before clients can connect.

---
