# 💬 Multithreaded Python Chat Application

A chat application built with **Python**, **Socket Programming**, and **CustomTkinter**. This project uses TCP sockets to enable real-time communication between multiple clients through a centralized server.

## 📖 Overview

The application allows users to create accounts, log in, communicate through public chat messages, and send private messages to other connected users.

It uses Python's socket and threading modules to handle multiple client connections simultaneously. User credentials are stored locally in a JSON file, with passwords protected using salted PBKDF2-HMAC-SHA256 hashing.

## ✨ Features

- User registration and login
- Password hashing using PBKDF2-HMAC-SHA256 with unique salts
- Password verification during login
- Real-time public messaging
- Private messaging between users
- Display of currently connected users
- Multiple client connections using threading
- Terminal-based chat client
- Graphical user interface built with CustomTkinter
- JSON-based local user data storage

## 🛠️ Technologies Used

- Python 3
- Socket Programming
- TCP/IP
- Threading
- CustomTkinter
- JSON
- Hashlib
- Secrets
- Git and GitHub

## 🚀 Getting Started

### Prerequisites

Make sure you have Python 3 installed.

### Clone the repository

```bash
git clone https://github.com/sreiryheng/Multithreaded-Python-Chat-Application.git
```

### Navigate to the project folder

```bash
cd Multithreaded-Python-Chat-Application
```

### Create a virtual environment (optional)

```bash
python -m venv .venv
```

Activate the virtual environment on Windows:

```bash
.venv\Scripts\activate
```

### Install dependencies

Install the required packages using `requirements.txt`:

```bash
pip install -r requirements.txt
```

### Start the server

Open a terminal and run:

```bash
python server.py
```

### Start a client

Open another terminal and choose one of the following options.

**GUI client:**

```bash
python gui_client.py
```

**Terminal client:**

```bash
python client.py
```

You can open multiple client windows or terminal sessions to test communication between users.

## 📂 Project Structure

```text
Multithreaded-Python-Chat-Application/
│
├── server.py
├── client.py
├── gui_client.py
├── test_password.py
├── requirements.txt
├── .gitignore
│
├── data/
│   └── user_info.json
│
└── README.md
```

**Note:** The `data/user_info.json` file is created locally when users register. It is excluded from GitHub to protect account information.

## 📚 What I Learned

Through this project I practiced:

- Establishing TCP connections between a server and multiple clients
- Using Python sockets to send and receive messages
- Handling multiple client connections with threading
- Implementing real-time public and private messaging
- Using JSON to structure and exchange messages
- Implementing user registration and login authentication
- Hashing and verifying passwords using PBKDF2-HMAC-SHA256
- Managing shared data between threads
- Building a graphical interface with CustomTkinter
- Handling client-server communication and connection errors

## 🔐 Security

- Passwords are not stored as plaintext.
- Each password receives a unique random salt.
- PBKDF2-HMAC-SHA256 is used to derive password hashes.
- User account data is stored locally and excluded from version control.

**Note:** This is a learning project. It currently uses local TCP connections and does not implement production features such as encrypted network communication (TLS).

## 👤 Author

**Terry Heng**

GitHub: [https://github.com/sreiryheng](https://github.com/sreiryheng)

Project Repository: [Multithreaded-Python-Chat-Application](https://github.com/sreiryheng/Multithreaded-Python-Chat-Application)
