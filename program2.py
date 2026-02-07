import socket
import threading
from cryptography.fernet import Fernet
import os

SEPARATOR = "<SEP>"
KEY = b'FEJ3_hs_4wMGgXroGq1ZcbfmjcMQ4mUr43zFkcMoTBc='
fernet = Fernet(KEY)

PORT = 5000
BUFFER = 4096

def send_file(conn, filepath):
    if not os.path.exists(filepath):
        print("File not found")
        return

    filename = os.path.basename(filepath)
    filesize = os.path.getsize(filepath)

    header = f"FILE{SEPARATOR}{filename}{SEPARATOR}{filesize}"
    conn.send(fernet.encrypt(header.encode()))

    with open(filepath, "rb") as f:
        while True:
            chunk = f.read(BUFFER)
            if not chunk:
                break
            conn.send(fernet.encrypt(chunk))

    print(f"Sent file: {filename}")
    

def receive_file(conn, filename, filesize):
    received = 0

    with open(filename, "wb") as f:
        while received < filesize:
            data = conn.recv(BUFFER)
            decrypted = fernet.decrypt(data)
            f.write(decrypted)
            received += len(decrypted)

    print(f"File saved as {filename}")

def receive_messages(conn):
    while True:
        try:
            data = conn.recv(BUFFER)
            if not data:
                print("\n🔌 Connection closed")
                break

            decrypted = fernet.decrypt(data)

            if decrypted.startswith(b"FILE"):
                _, filename, filesize = decrypted.decode().split(SEPARATOR)
                filesize = int(filesize)

                print(f"\n Receiving file: {filename}")
                receive_file(conn, filename, filesize)
            else:
                print(f"\n Other: {decrypted.decode()}")

        except Exception as e:
            print("\n Error receiving data:", e)
            break


def send_messages(conn):
    while True:
        msg = input()

        if msg.startswith("/file "):
            filepath = msg.split(" ", 1)[1]
            send_file(conn, filepath)
        else:
            encrypted = fernet.encrypt(msg.encode())
            conn.send(encrypted)


def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("", PORT))
    server.listen(1)

    print("Waiting for connection...")
    conn, addr = server.accept()
    print(f"Connected from {addr}")

    return conn


def start_client(peer_ip):
    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.connect((peer_ip, PORT))
    print("Connected to peer")

    return client


if __name__ == "__main__":
    mode = input("Start as (s)erver or (c)lient? ").strip().lower()

    if mode == "s":
        connection = start_server()
    else:
        peer_ip = input("Enter peer IP: ").strip()
        connection = start_client(peer_ip)

    recv_thread = threading.Thread(
        target=receive_messages, args=(connection,), daemon=True
    )
    recv_thread.start()

    send_messages(connection)
