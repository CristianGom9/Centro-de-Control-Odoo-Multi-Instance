import xmlrpc.client
from core.credentials import get_credentials
from core.instances import load_instances


def test_permissions(instance):
    print(f"\n🔐 Test de permisos - {instance['name']}")

    url = instance["url"]
    db = instance["db"]

    user, password = get_credentials(instance)

    # ===============================
    # 1️⃣ LOGIN
    # ===============================
    common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
    uid = common.authenticate(db, user, password, {})

    if not uid:
        print("   ❌ Login fallido")
        return

    print("   ✔ Login OK (UID:", uid, ")")

    models = xmlrpc.client.ServerProxy(
        f"{url}/xmlrpc/2/object",
        allow_none=True
    )

    # ===============================
    # 2️⃣ PERMISOS DE LECTURA
    # ===============================
    def safe_test(label, fn):
        try:
            fn()
            print(f"   ✔ {label}")
        except Exception as e:
            print(f"   ❌ {label} - {e}")

    safe_test("Leer partners", lambda: models.execute_kw(
        db, uid, password,
        "res.partner", "search",
        [[]], {"limit": 1}
    ))

    safe_test("Leer empresas", lambda: models.execute_kw(
        db, uid, password,
        "res.company", "search",
        [[]], {"limit": 1}
    ))

    safe_test("Leer su propio usuario", lambda: models.execute_kw(
        db, uid, password,
        "res.users", "read",
        [[uid]], {"fields": ["login", "name"]}
    ))

    # ===============================
    # 3️⃣ GESTIÓN DE USUARIOS
    # ===============================
    print("   🔐 Gestión de usuarios:")

    user_ids = models.execute_kw(
        db, uid, password,
        "res.users", "search",
        [[("id", "!=", uid), ("login", "!=", "admin")]],
        {"limit": 1}
    )

    if not user_ids:
        print("   ⚠ No hay usuarios para pruebas")
        return

    test_user = user_ids[0]
    print(f"   🧪 Usuario de prueba ID: {test_user}")

    safe_test("Listar usuarios", lambda: models.execute_kw(
        db, uid, password,
        "res.users", "search",
        [[]], {"limit": 5}
    ))

    safe_test("Modificar usuario (write)", lambda: models.execute_kw(
        db, uid, password,
        "res.users", "write",
        [[test_user], {"active": False}]
    ))

    safe_test("Modificar grupos", lambda: models.execute_kw(
        db, uid, password,
        "res.users", "write",
        [[test_user], {"groups_id": [(5, 0, 0)]}]
    ))

    print("   ✅ Test finalizado")


# ===============================
# 🚀 EJECUCIÓN CONTROLADA
# ===============================
if __name__ == "__main__":
    print("🔎 Ejecutando test de permisos global...\n")

    instances = load_instances()

    for instance in instances:
        test_permissions(instance)
