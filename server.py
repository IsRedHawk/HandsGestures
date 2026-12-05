import socket
import json

LOCALHOST = "127.0.0.1"
PORT = 5005

class GestureServer:
    def __init__(self):
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind((LOCALHOST, PORT))
        self.socket.listen(1)
        self.socket.setblocking(False)
        self.client = None

    def accept_client(self):
        if self.client is not None:
            return False

        try:
            conn, address = self.socket.accept()
            if conn:
                conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                self.client = conn
        except BlockingIOError:
            pass

    def send_event(self, gesture_name, label_name, data=None):
        if self.client is None:
            return False

        message = {"type": "magic", "gesture": gesture_name,"label": label_name,"data": data}

        payload = (json.dumps(message) + "\n").encode("utf-8")
        try:
            self.client.sendall(payload)
            return True
        except (ConnectionError, OSError):
            self.client.close()
            self.client = None
            return False

    def send_hand(self, hand, label):
        if self.client is None:
            return False

        point_list = []

        for point in hand:
            x, y, z = round(point.x, 4), round(point.y, 4), round(point.z, 4)
            point_list.append([x, y, z])

        message = {"type": "hand", "label": label, "point_list": point_list}
        payload = (json.dumps(message) + "\n").encode("utf-8")

        try:
            self.client.sendall(payload)
            return True
        except (ConnectionError, OSError):
            self.client.close()
            self.client = None
            return False

    def close(self):
        if self.client is not None:
            self.client.close()
            self.client = None

        self.socket.close()
        self.socket = None