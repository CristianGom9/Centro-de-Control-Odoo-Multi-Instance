import xmlrpc.client

def reset_user_password(instances, login, new_password):
    """
    Cambia la contraseña de un usuario en todas las instancias
    """
    results = []

    for inst in instances:
        try:
            common = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/common")
            uid = common.authenticate(
                inst["db"],
                inst["user"],
                inst["password"],
                {}
            )

            if not uid:
                results.append({
                    "instance": inst["name"],
                    "status": "AUTH_FAILED"
                })
                continue

            models = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/object")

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
                results.append({
                    "instance": inst["name"],
                    "status": "USER_NOT_FOUND"
                })
                continue

            models.execute_kw(
                inst["db"],
                uid,
                inst["password"],
                "res.users",
                "write",
                [user_ids, {"password": new_password}]
            )

            results.append({
                "instance": inst["name"],
                "status": "OK"
            })

        except Exception as e:
            results.append({
                "instance": inst["name"],
                "status": str(e)
            })

    return results
