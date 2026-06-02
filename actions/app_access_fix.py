import xmlrpc.client


def fix_app_access(instances, audit_report):
    """
    Corrección REAL de acceso App:
    - Busca el usuario directamente en Odoo
    - Si app_profile es False → asigna 1
    - Fuerza app_security = True
    """

    results = {}

    for inst in instances:
        inst_name = inst["name"]
        results[inst_name] = []

        if inst_name not in audit_report:
            continue

        try:
            common = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/common")
            uid = common.authenticate(
                inst["db"],
                inst["user"],
                inst["password"],
                {}
            )

            if not uid:
                results[inst_name].append({
                    "status": "ERROR",
                    "error": "AUTH_FAILED"
                })
                continue

            models = xmlrpc.client.ServerProxy(
                f"{inst['url']}/xmlrpc/2/object"
            )

            for audited in audit_report[inst_name]:

                if not audited.get("correctable"):
                    results[inst_name].append({
                        "login": audited.get("login"),
                        "status": "SKIPPED",
                        "reason": "NOT_CORRECTABLE"
                    })
                    continue

                login = audited.get("login")

                # 🔎 BUSCAR USUARIO REAL EN ODOO
                user_ids = models.execute_kw(
                    inst["db"],
                    uid,
                    inst["password"],
                    "res.users",
                    "search",
                    [[("login", "=", login)]],
                    {"limit": 1}
                )

                if not user_ids:
                    results[inst_name].append({
                        "login": login,
                        "status": "ERROR",
                        "error": "USER_NOT_FOUND"
                    })
                    continue

                user_id = user_ids[0]

                # 📥 LEER ESTADO ACTUAL
                user_data = models.execute_kw(
                    inst["db"],
                    uid,
                    inst["password"],
                    "res.users",
                    "read",
                    [[user_id]],
                    {"fields": ["app_profile", "app_security"]}
                )[0]

                values = {}

                # ✅ CORRECCIÓN REAL
                if user_data.get("app_profile") in (False, None, '0'):
                    values["app_profile"] = '1'

                if not user_data.get("app_security"):
                    values["app_security"] = True

                if not values:
                    results[inst_name].append({
                        "login": login,
                        "status": "SKIPPED",
                        "reason": "ALREADY_OK"
                    })
                    continue

                models.execute_kw(
                    inst["db"],
                    uid,
                    inst["password"],
                    "res.users",
                    "write",
                    [[user_id], values]
                )

                results[inst_name].append({
                    "login": login,
                    "status": "FIXED",
                    "applied": values
                })

        except Exception as e:
            results[inst_name].append({
                "status": "ERROR",
                "error": str(e)
            })

    return results
