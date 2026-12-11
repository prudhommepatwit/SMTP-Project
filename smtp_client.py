import socket
import os
import subprocess
import tempfile
from email.utils import formatdate

commands = ["EHLO", "HELO", "MAIL FROM", "RCPT TO", "DATA", "RSET", "NOOP", "QUIT"]

SERVER_IP = "127.0.0.1"
SERVER_PORT = 5000

def main():
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

    try:
        client_socket.connect((SERVER_IP, SERVER_PORT))
        print("Receive data:", client_socket.recv(1024).decode())
    except ConnectionRefusedError:
        print("Connection refused, server may not be running.")
        return

    ip_address, port = client_socket.getsockname()
    email_address = None
    recipients = []

    print("Valid SMTP commands:")
    for c in commands:
        print(c)
    try:
        while True:
            command = input("Enter your SMTP command (LIST to view commands): ")
            match command.strip().upper():
                case "LIST":
                    for c in commands:
                        print(c)
                    continue
                case "EHLO":
                    client_socket.sendall(f"EHLO {ip_address}\r\n".encode())
                case "HELO":
                    client_socket.sendall(f"HELO {ip_address}\r\n".encode())
                case "MAIL FROM":
                    email_address = input("Enter your email: ")
                    client_socket.sendall(f"MAIL FROM:<{email_address}>\r\n".encode())
                case "RCPT TO":
                    recipient = input("Enter recipient email: ")
                    client_socket.sendall(f"RCPT TO:<{recipients[-1]}>\r\n".encode())
                    if client_socket.recv(1024).decode().startswith("250"):
                        recipients.append(recipient)
                    continue
                case "DATA":
                    client_socket.sendall(b"DATA\r\n")
                    response = client_socket.recv(1024).decode()
                    print("Receive data:", response)
                    if not response.startswith("354"):
                        continue

                    email_subject = input("Enter email subject: ")

                    print("Enter your email body in notepad, and then close the window.")

                    try:
                        # Create a temporary file
                        with tempfile.NamedTemporaryFile(suffix=".txt", delete=False, mode="w+") as tf:
                            temp_path = tf.name

                        # Open Notepad on Windows, otherwise use os editor or nano
                        editor = "notepad.exe" if os.name == "nt" else os.environ.get("EDITOR", "nano")
                        subprocess.call([editor, temp_path])

                        # Read the written email and delete the temp file
                        with open(temp_path, "r", encoding="utf-8") as tf:
                            email_body = tf.read()
                    finally:
                        os.remove(temp_path)

                    # Email body formatting and dot stuffing
                    lines = email_body.splitlines()
                    lines = ["." + l if l.startswith(".") else l for l in lines]
                    payload = "\r\n".join(lines) + "\r\n.\r\n"

                    # Add RFC-compliant headers to email
                    headers = (
                        f"Date: {formatdate(localtime=True)}\r\n"
                        f"From: {email_address}\r\n"
                        f"To: {', '.join(recipients)}\r\n"
                        f"Subject: {email_subject}\r\n"
                        "\r\n"  # blank line ends the headers
                    )
                    full_email = headers + payload

                    client_socket.sendall(full_email.encode())
                case "RSET":
                    client_socket.sendall(b"RSET\r\n")
                    recipients = []
                    email_address = None
                case "NOOP":
                    client_socket.sendall(b"NOOP\r\n")
                case "QUIT":
                    client_socket.sendall(b"QUIT\r\n")
                    print("Receive data:", client_socket.recv(1024).decode())
                    break
                case _:
                    print("Please enter valid command from list.")
                    continue
            print("Receive data:",client_socket.recv(1024).decode())
    except KeyboardInterrupt:
        print("Program terminated.")
    finally:
        client_socket.close()

if __name__ == "__main__":
    main()