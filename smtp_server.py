import socket
import uuid
import os

os.makedirs("MessageData", exist_ok=True)

HOST = "127.0.0.1"
PORT = 5000

def safe_send(conn, message):
    try:
        conn.sendall(message)
        print("Sent message:",message.decode())
    except (ConnectionResetError, BrokenPipeError):
        print("Failed to send message")

def handle_client(conn, addr):
    # Send 220 greeting
    safe_send(conn, f"220 {HOST} SMTP\r\n".encode())

    conn.settimeout(30.0)
    try:
        greeted = False
        sender = None
        recipients = []
        in_data = False
        message = b""
        buffer = b""
        while True:
            crlf_index = buffer.find(b"\r\n")
            limit = 1000 if in_data else 512

            if crlf_index == -1:
                if len(buffer) >= limit:
                    safe_send(conn, b"500 Error: command too long\r\n")
                    break
                print("Waiting for response...")
                client_response = conn.recv(1024)
                print("Client response received:",client_response)
                if client_response == b"":
                    print("Client disconnected.")
                    break
                buffer += client_response
                continue

            line = buffer[0:crlf_index]
            buffer = buffer[crlf_index + 2:]

            if in_data:
                if line == b".":
                    try:
                        with open(f"MessageData/{uuid.uuid4()}.bin", "wb") as file:
                            file.write(message)
                        safe_send(conn, b"250 OK\r\n")
                    except OSError:
                        safe_send(conn, b"451 Error: failed to save message\r\n")
                    finally:
                        in_data = False
                        sender = None
                        recipients = []
                        message = b""
                else:
                    if line.startswith(b".."):
                        line = line[1:]
                    message += line + b"\r\n"

            elif crlf_index + 2 > 512:
                safe_send(conn, b"500 Error: command too long\r\n")
            else:
                try:
                    line = line.decode().strip()
                except UnicodeDecodeError:
                    safe_send(conn, b"500 Error: UnicodeDecodeError\r\n")
                    continue
                # Extract first word (command type)
                verb = line.partition(" ")[0].upper()
                arguments = line.partition(" ")[2]

                # Match to known SMTP command types: ["EHLO", "HELO", "MAIL", "RCPT", "DATA", "RSET", "NOOP", "QUIT"]
                match verb:
                    case "EHLO":
                        if arguments == "":
                            safe_send(conn, b"501 Error: no argument\r\n")
                        else:
                            safe_send(conn, f"250 {HOST} Hello {arguments}\r\n".encode())
                            greeted = True
                        sender = None
                        recipients = []
                        message = b""
                    case "HELO":
                        if arguments == "":
                            safe_send(conn, b"501 Error: no argument\r\n")
                        else:
                            safe_send(conn, f"250 {HOST} Hello {arguments}\r\n".encode())
                            greeted = True
                        sender = None
                        recipients = []
                        message = b""
                    case "MAIL":
                        if not greeted:
                            safe_send(conn, b"503 Error: no EHLO/HELO greeting\r\n")
                        elif sender is not None:
                            safe_send(conn, b"503 Error: sender already set\r\n")
                        elif arguments == "":
                            safe_send(conn, b"501 Error: no argument\r\n")
                        elif not arguments.upper().startswith("FROM:"):
                            safe_send(conn, b"501 Error: no 'FROM:' in command\r\n")
                        elif "<" not in arguments or ">" not in arguments:
                            safe_send(conn, b"501 Error: no brackets around email address\r\n")
                        else:
                            sender = arguments[arguments.find("<") + 1:arguments.find(">")]
                            safe_send(conn, b"250 OK\r\n")
                    case "RCPT":
                        if not greeted:
                            safe_send(conn, b"503 Error: no EHLO/HELO greeting\r\n")
                        elif sender is None:
                            safe_send(conn, b"503 Error: need MAIL command first\r\n")
                        elif arguments == "":
                            safe_send(conn, b"501 Error: no argument\r\n")
                        elif not arguments.upper().startswith("TO:"):
                            safe_send(conn, b"501 Error: no 'TO:' in command\r\n")
                        elif "<" not in arguments or ">" not in arguments:
                            safe_send(conn, b"501 Error: no brackets around email address\r\n")
                        else:
                            email = arguments[arguments.find("<") + 1:arguments.find(">")]
                            if not email.endswith("@patmail.com"):
                                safe_send(conn, f"550 <{email}>: Recipient address rejected: Domain not found\r\n".encode())
                            else:
                                recipients.append(email)
                                safe_send(conn, b"250 OK\r\n")
                    case "DATA":
                        if arguments != "":
                            safe_send(conn, b"501 Error: DATA takes no arguments\r\n")
                        elif not greeted or sender is None or not recipients:
                            safe_send(conn, b"503 Error: at least one state variable (greeted, sender, recipients) is not assigned\r\n")
                        else:
                            safe_send(conn, b"354 Enter data ending with <CR><LF>.<CR><LF>\r\n")
                            in_data = True
                    case "RSET":
                        message = b""
                        recipients = []
                        sender = None
                        safe_send(conn, b"250 OK\r\n")
                    case "NOOP":
                        safe_send(conn, b"250 OK\r\n")
                    case "QUIT":
                        safe_send(conn, f"221 {HOST} Goodbye!\r\n".encode())
                        break
                    case _:
                        safe_send(conn, b"500 Error: command not recognized\r\n")


    except OSError:
        print("Connection error occurred.")
    finally:
        conn.close()


def main():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.settimeout(1.0)

    server_socket.bind((HOST, PORT))

    server_socket.listen()

    print("Server listening...")
    try:
        while True:
            try:
                conn, addr = server_socket.accept()
                print(f"Connection received at address: {addr}")

                handle_client(conn, addr)
                print("Server listening...")
            except TimeoutError:
                pass

    except KeyboardInterrupt:
        print("Program terminated.")
    finally:
        server_socket.close()

if __name__ == "__main__":
    main()