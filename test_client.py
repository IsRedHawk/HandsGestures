import socket
import json

conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
conn.connect(('127.0.0.1', 5005))

buffer = b""

while True:
    data = conn.recv(4096)
    if not data:
        break

    buffer += data

    while b"\n" in buffer:
        line, buffer = buffer.split(b"\n", 1)
        message = json.loads(line.decode("utf-8"))

        if message["type"] == "hand":
            print("HAND", message["label"], len(message["point_list"]))
        else:
            print("EVENT", message["gesture"], message["label"], message["data"])