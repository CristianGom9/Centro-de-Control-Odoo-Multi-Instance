import xmlrpc.client


def disable_users_with_invalid_contract(instances, audit_data):
    results = {}

    for inst in instances:
        inst_name = inst["name"]
        results[inst_name] = []

        try:
            common = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/common")
            uid = common.authenticate(inst["db"], inst["user"], inst["password"], {})

            if not uid:
                results[inst_name].append({"status": "AUTH_FAILED"})
                continue

            models = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/object")

            for row in audit_data.get(inst_name, []):
                if "error" in row:
                    continue

                try:
                    models.execute_kw(
                        inst["db"], uid, inst["password"],
                        "res.users", "write",
                        [[row["user_id"]], {"active": False}]
                    )

                    results[inst_name].append({
                        "login": row["login"],
                        "status": "DISABLED"
                    })

                except Exception as e:
                    results[inst_name].append({
                        "login": row["login"],
                        "status": "ERROR",
                        "error": str(e)
                    })

        except Exception as e:
            results[inst_name].append({"error": str(e)})

    return results