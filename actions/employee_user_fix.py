import xmlrpc.client


def _get_portal_group_id(inst, uid, models, password):
    data = models.execute_kw(
        inst["db"],
        uid,
        password,
        "ir.model.data",
        "search_read",
        [[
            ("module", "=", "base"),
            ("name", "=", "group_portal")
        ]],
        {"fields": ["res_id"], "limit": 1}
    )
    return data[0]["res_id"] if data else None


def fix_employee_users(instances, audit_report):
    """
    Crea usuarios para empleados operativos sin usuario
    (basado en auditoría previa)
    """

    results = {}

    for inst in instances:
        inst_name = inst["name"]
        results[inst_name] = []

        if inst_name not in audit_report:
            continue

        try:
            common = xmlrpc.client.ServerProxy(
                f"{inst['url']}/xmlrpc/2/common"
            )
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

            portal_gid = _get_portal_group_id(
                inst, uid, models, inst["password"]
            )

            if not portal_gid:
                results[inst_name].append({
                    "status": "ERROR",
                    "error": "PORTAL_GROUP_NOT_FOUND"
                })
                continue

            for emp in audit_report[inst_name]:
                if not emp.get("correctable"):
                    continue

                login = emp.get("ref_num") or f"user_{emp['partner_id']}"

                vals = {
                    "name": emp["name"],
                    "login": login,
                    "password": login,
                    "partner_id": emp["partner_id"],
                    "groups_id": [(6, 0, [portal_gid])],
                }

                try:
                    user_id = models.execute_kw(
                        inst["db"],
                        uid,
                        inst["password"],
                        "res.users",
                        "create",
                        [vals]
                    )

                    results[inst_name].append({
                        "partner_id": emp["partner_id"],
                        "login": login,
                        "status": "CREATED",
                        "user_id": user_id
                    })

                except Exception as e:
                    results[inst_name].append({
                        "partner_id": emp["partner_id"],
                        "login": login,
                        "status": "ERROR",
                        "error": str(e)
                    })

        except Exception as e:
            results[inst_name].append({
                "status": "ERROR",
                "error": str(e)
            })

    return results
