from core.instances import load_instances
from core.connect import connect
from core.credentials import get_credentials
from users.inventory import get_users_inventory

instances = load_instances()

for instance in instances:
    print(f"\n📦 Inventario - {instance['name']}")

    uid = connect(instance)
    user, password = get_credentials(instance)

    users = get_users_inventory(instance, uid, password)

    for u in users:
        status = "🟢 Activo" if u["active"] else "🔴 Inactivo"
        print(f" - {u['login']} | {u['name']} | {status}")

