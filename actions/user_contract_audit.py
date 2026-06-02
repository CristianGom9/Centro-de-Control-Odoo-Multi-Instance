import xmlrpc.client

INVALID_STATES = ["close", "close_without_liq", "cancel"]

def audit_users_with_invalid_contract(instances):
    result = {}

    for inst in instances:
        inst_name = inst["name"]
        result[inst_name] = []

        try:
            # ======================
            # CONEXIÓN
            # ======================
            common = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/common")
            uid = common.authenticate(inst["db"], inst["user"], inst["password"], {})

            if not uid:
                result[inst_name].append({"error": "AUTH_FAILED"})
                continue

            models = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/object")

            # ======================
            # 1️⃣ USUARIOS ACTIVOS
            # ======================
            users = models.execute_kw(
                inst["db"], uid, inst["password"],
                "res.users", "search_read",
                [[("active", "=", True)]],
                {"fields": ["id", "name", "login"]}
            )

            if not users:
                continue

            user_ids = [u["id"] for u in users]

            # ======================
            # 2️⃣ EMPLEADOS
            # ======================
            employees = models.execute_kw(
                inst["db"], uid, inst["password"],
                "hr.employee", "search_read",
                [[("user_id", "in", user_ids)]],
                {"fields": ["id", "user_id", "name", "department_id"]}
            )

            if not employees:
                continue

            # user_id → employee data
            user_employee_map = {
                e["user_id"][0]: {
                    "employee_id": e["id"],
                    "department": e["department_id"][1] if e.get("department_id") else "SIN DEPTO"
                }
                for e in employees
                if e.get("user_id")
            }

            # ✅ FIX REAL
            employee_ids = [
                v["employee_id"] for v in user_employee_map.values()
            ]

            if not employee_ids:
                continue

            # ======================
            # 3️⃣ CONTRATOS
            # ======================
            contracts = models.execute_kw(
                inst["db"], uid, inst["password"],
                "hr.contract", "search_read",
                [[
                    ("employee_id", "in", employee_ids),
                    ("state", "in", INVALID_STATES)
                ]],
                {"fields": ["id", "employee_id", "state", "date_end"]}
            )

            if not contracts:
                continue

            # employee_id → contract
            contract_map = {
                c["employee_id"][0]: c
                for c in contracts
                if c.get("employee_id")
            }

            # ======================
            # 4️⃣ MATCH FINAL
            # ======================
            for u in users:
                emp_data = user_employee_map.get(u["id"])
                if not emp_data:
                    continue

                emp_id = emp_data["employee_id"]
                dept_name = emp_data["department"]

                # ✅ FIX
                contract = contract_map.get(emp_id)
                if not contract:
                    continue

                result[inst_name].append({
                    "user_id": u["id"],
                    "name": u["name"],
                    "login": u["login"],
                    "employee_id": emp_id,
                    "contract_id": contract["id"],
                    "contract_state": contract["state"],
                    "date_end": contract.get("date_end"),
                    "department": dept_name,
                    "action": "TO_DISABLE"
                })

        except Exception as e:
            result[inst_name].append({"error": str(e)})

    return result

def build_department_summary(report):
    summary = {}

    for inst, rows in report.items():
        summary[inst] = {
            "OPERATIVO": 0,
            "ADMINISTRATIVO": 0
        }

        for r in rows:
            if not isinstance(r, dict):
                continue

            dept = r.get("department", "").upper()

            if "OPERATIVO" in dept:
                summary[inst]["OPERATIVO"] += 1
            elif "ADMIN" in dept:
                summary[inst]["ADMINISTRATIVO"] += 1

    return summary

def set_users_portal(instances, report):
    results = {}

    for inst in instances:
        inst_name = inst["name"]
        results[inst_name] = []

        try:
            common = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/common")
            uid = common.authenticate(inst["db"], inst["user"], inst["password"], {})

            models = xmlrpc.client.ServerProxy(f"{inst['url']}/xmlrpc/2/object")

            users = report.get(inst_name, [])

            for u in users:
                try:
                    # quitar grupos internos y dejar portal
                    models.execute_kw(
                        inst["db"], uid, inst["password"],
                        "res.users", "write",
                        [[u["user_id"]], {
                            "groups_id": [(6, 0, [9])]  # ⚠️ ID grupo portal (ajustar)
                        }]
                    )

                    results[inst_name].append({
                        "user": u["login"],
                        "status": "PORTAL"
                    })

                except Exception as e:
                    results[inst_name].append({
                        "user": u["login"],
                        "status": "ERROR",
                        "error": str(e)
                    })

        except Exception as e:
            results[inst_name].append({"error": str(e)})

    return results