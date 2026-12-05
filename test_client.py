import socket

conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
conn.connect(('127.0.0.1', 5005))

while True:
    byte = conn.recv(1024).decode('utf-8')
    print(byte)
