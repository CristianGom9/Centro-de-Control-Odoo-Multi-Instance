import socket
import xmlrpc.client


class TimeoutTransport(xmlrpc.client.SafeTransport):
    def __init__(self, timeout=30):
        super().__init__()
        self.timeout = timeout

    def make_connection(self, host):
        conn = super().make_connection(host)
        conn.timeout = self.timeout
        return conn
