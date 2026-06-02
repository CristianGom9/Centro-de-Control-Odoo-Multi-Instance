import xmlrpc.client
import json
from datetime import datetime, timedelta

STORE_FILE = "temp_permissions.json"


# ==========================================
# GUARDAR HISTORIAL LOCAL
# ==========================================
def load_store():
    try:
        with open(STORE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return []


def save_store(data):
    with open(STORE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


# ==========================================
# CONEXIÓN ODOO
# ==========================================
def connect(inst):
    common = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/common")
    uid = common.authenticate(inst["db"], inst["user"], inst["password"], {})

    models = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/object")

    return uid, models


# ==========================================
# ASIGNAR PERMISO TEMPORAL
# ==========================================
def assign_temporary_permission(instances, login, group_id, minutes):
    logs = []

    expire_date = datetime.now() + timedelta(minutes=minutes)

    store = load_store()

    for inst in instances:
        try:
            uid, models = connect(inst)

            users = models.execute_kw(
                inst["db"], uid, inst["password"],
                "res.users", "search",
                [[("login", "=", login)]]
            )

            if not users:
                logs.append({"instance": inst["name"], "status": "USER_NOT_FOUND"})
                continue

            user_id = users[0]

            # agregar grupo
            models.execute_kw(
                inst["db"], uid, inst["password"],
                "res.users", "write",
                [[user_id], {
                    "groups_id": [(4, group_id)]
                }]
            )

            store.append({
                "instance": inst["name"],
                "login": login,
                "user_id": user_id,
                "group_id": group_id,
                "expires": expire_date.strftime("%Y-%m-%d %H:%M:%S")
            })

            logs.append({
                "instance": inst["name"],
                "status": "GRANTED",
                "expires": expire_date.strftime("%Y-%m-%d %H:%M:%S")
            })

        except Exception as e:
            logs.append({
                "instance": inst["name"],
                "status": str(e)
            })

    save_store(store)

    return logs


# ==========================================
# REVOCAR PERMISOS VENCIDOS
# ==========================================
def revoke_expired_permissions(instances):
    store = load_store()

    now = datetime.now()

    logs = []
    remaining = []

    for row in store:

        expire = datetime.strptime(row["expires"], "%Y-%m-%d %H:%M:%S")

        if now < expire:
            remaining.append(row)
            continue

        # buscar instancia
        inst = next((x for x in instances if x["name"] == row["instance"]), None)

        if not inst:
            continue

        try:
            uid, models = connect(inst)

            models.execute_kw(
                inst["db"], uid, inst["password"],
                "res.users", "write",
                [[row["user_id"]], {
                    "groups_id": [(3, row["group_id"])]
                }]
            )

            logs.append({
                "instance": row["instance"],
                "login": row["login"],
                "status": "REMOVED"
            })

        except Exception as e:
            logs.append({
                "instance": row["instance"],
                "login": row["login"],
                "status": str(e)
            })

            remaining.append(row)

    save_store(remaining)

    return logs