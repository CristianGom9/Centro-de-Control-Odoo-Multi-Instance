import xmlrpc.client

def transfer_user_permissions(instances, source_login, target_login, mode="replace"):
    results = []

    for inst in instances:
        try:
            common = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/common")
            uid = common.authenticate(inst["db"], inst["user"], inst["password"], {})

            if not uid:
                results.append({"instance": inst["name"], "status": "AUTH_FAILED"})
                continue

            models = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/object")

            # Buscar usuarios
            source_ids = models.execute_kw(
                inst["db"], uid, inst["password"],
                "res.users", "search",
                [[("login", "=", source_login)]], {"limit": 1}
            )

            target_ids = models.execute_kw(
                inst["db"], uid, inst["password"],
                "res.users", "search",
                [[("login", "=", target_login)]], {"limit": 1}
            )

            if not source_ids:
                results.append({"instance": inst["name"], "status": "SOURCE_NOT_FOUND"})
                continue

            if not target_ids:
                results.append({"instance": inst["name"], "status": "TARGET_NOT_FOUND"})
                continue

            # Leer grupos
            source_data = models.execute_kw(
                inst["db"], uid, inst["password"],
                "res.users", "read",
                [source_ids], {"fields": ["groups_id"]}
            )

            target_data = models.execute_kw(
                inst["db"], uid, inst["password"],
                "res.users", "read",
                [target_ids], {"fields": ["groups_id"]}
            )

            source_groups = set(source_data[0]["groups_id"])
            target_groups = set(target_data[0]["groups_id"])

            # Aplicar lógica
            if mode == "replace":
                final_groups = source_groups

            elif mode == "add":
                final_groups = target_groups | source_groups

            elif mode == "remove":
                final_groups = target_groups - source_groups

            else:
                results.append({"instance": inst["name"], "status": "INVALID_MODE"})
                continue

            # Write
            models.execute_kw(
                inst["db"], uid, inst["password"],
                "res.users", "write",
                [target_ids, {"groups_id": [(6, 0, list(final_groups))]}]
            )

            results.append({
                "instance": inst["name"],
                "status": "OK",
                "before": len(target_groups),
                "after": len(final_groups)
            })

        except Exception as e:
            results.append({
                "instance": inst["name"],
                "status": str(e)
            })

    return results

def preview_user_permissions(instances, source_login, target_login):
    import xmlrpc.client

    preview = {}

    for inst in instances:
        try:
            common = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/common")
            uid = common.authenticate(inst["db"], inst["user"], inst["password"], {})

            models = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/object")

            def get_groups(login):
                user_ids = models.execute_kw(
                    inst["db"], uid, inst["password"],
                    "res.users", "search",
                    [[("login", "=", login)]], {"limit": 1}
                )

                if not user_ids:
                    return None

                data = models.execute_kw(
                    inst["db"], uid, inst["password"],
                    "res.users", "read",
                    [user_ids], {"fields": ["groups_id"]}
                )

                group_ids = data[0]["groups_id"]

                names = models.execute_kw(
                    inst["db"], uid, inst["password"],
                    "res.groups", "read",
                    [group_ids], {"fields": ["name"]}
                )

                return [g["name"] for g in names]

            preview[inst["name"]] = {
                "source": get_groups(source_login),
                "target": get_groups(target_login)
            }

        except Exception as e:
            preview[inst["name"]] = {"error": str(e)}

    return preview