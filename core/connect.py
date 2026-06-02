# core/connect.py

import os
import xmlrpc.client
import ssl
import socket
from dotenv import load_dotenv

load_dotenv()

_connections = {}

ODOO_USER = os.getenv("ODOO_USER")
ODOO_PASSWORD = os.getenv("ODOO_PASSWORD")

if not ODOO_USER or not ODOO_PASSWORD:
    raise Exception("❌ ODOO_USER u ODOO_PASSWORD no definidos en .env")


# =====================================================
# 🔥 TRANSPORTE CON TIMEOUT
# =====================================================
class TimeoutTransport(xmlrpc.client.SafeTransport):
    def __init__(self, timeout=30):
        super().__init__()
        self.timeout = timeout

    def make_connection(self, host):
        conn = super().make_connection(host)
        conn.timeout = self.timeout
        return conn


def connect(instance, timeout=30):
    """
    Retorna (models, uid, password)
    Cachea conexiones por instancia
    """

    key = instance["key"]

    if key in _connections:
        return _connections[key]

    # 🔐 SSL sin verificación (como ya lo tienes)
    context = ssl._create_unverified_context()

    # ⏱️ timeout global fallback
    socket.setdefaulttimeout(timeout)

    transport = TimeoutTransport(timeout=timeout)

    # =====================================================
    # AUTH
    # =====================================================
    common = xmlrpc.client.ServerProxy(
        f"{instance['url']}/xmlrpc/2/common",
        transport=transport,
        context=context,
        allow_none=True,
    )

    try:
        uid = common.authenticate(
            instance["db"],
            ODOO_USER,
            ODOO_PASSWORD,
            {}
        )
    except socket.timeout:
        raise Exception(f"⏱️ Timeout autenticando en {instance['name']}")
    except Exception as e:
        raise Exception(f"❌ Error en auth {instance['name']}: {str(e)}")

    if not uid:
        raise Exception(f"❌ Login fallido en {instance['name']}")

    # =====================================================
    # MODELS
    # =====================================================
    models = xmlrpc.client.ServerProxy(
        f"{instance['url']}/xmlrpc/2/object",
        transport=transport,
        context=context,
        allow_none=True,
    )

    _connections[key] = (models, uid, ODOO_PASSWORD)
    return _connections[key]
