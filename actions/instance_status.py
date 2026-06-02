import xmlrpc.client 
import socket
import time

TIMEOUT = 5  # segundos


def check_instance_status(instance):
    """
    Verifica el estado real de una instancia Odoo
    """

    url = f"{instance['url']}/xmlrpc/2/common"

    try:
        socket.setdefaulttimeout(TIMEOUT)
        common = xmlrpc.client.ServerProxy(url)

        start = time.time()
        version = common.version()
        latency = round(time.time() - start, 2)

        if version:
            return {
                "status": "ONLINE",
                "latency": latency,
                "version": version.get("server_version", "unknown"),
            }

    except socket.timeout:
        return {"status": "TIMEOUT"}

    except ConnectionRefusedError:
        return {"status": "OFFLINE"}

    except xmlrpc.client.ProtocolError:
        return {"status": "OFFLINE"}

    except Exception as e:
        return {"status": "ERROR", "detail": str(e)}

    return {"status": "UNKNOWN"}