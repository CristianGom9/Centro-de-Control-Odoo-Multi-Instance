import xmlrpc.client

DEPARTMENT_OPERATIVO_ID = 3

def audit_full_users(instances, only_correctable=True):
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
            # 1️⃣ TRAER TODO DE UNA
            # ======================
            partners = models.execute_kw(
                inst["db"], uid, inst["password"],
                "res.partner", "search_read",
                [[("employee", "=", True)]],
                {
                    "fields": ["id", "name", "ref_num", "email", "user_ids"]
                }
            )

            users = models.execute_kw(
                inst["db"], uid, inst["password"],
                "res.users", "search_read",
                [[("active", "=", True)]],
                {
                    "fields": [
                        "id", "login", "name",
                        "partner_id",
                        "app_security",
                        "app_profile"
                    ]
                }
            )

            employees = models.execute_kw(
                inst["db"], uid, inst["password"],
                "hr.employee", "search_read",
                [[]],
                {
                    "fields": ["id", "user_id", "address_home_id", "department_id"]
                }
            )

            # ======================
            # 2️⃣ INDEXACIÓN (🔥 CLAVE)
            # ======================
            emp_by_partner = {
                e["address_home_id"][0]: e
                for e in employees if e.get("address_home_id")
            }

            emp_by_user = {
                e["user_id"][0]: e
                for e in employees if e.get("user_id")
            }

            # ======================
            # 3️⃣ AUDITORÍA PARTNERS (sin usuario)
            # ======================
            for p in partners:
                if p.get("user_ids"):
                    continue

                emp = emp_by_partner.get(p["id"])
                if not emp:
                    continue

                dept = emp.get("department_id")
                if not dept or dept[0] != DEPARTMENT_OPERATIVO_ID:
                    continue

                result[inst_name].append({
                    "type": "NO_USER",
                    "name": p["name"],
                    "ref_num": p.get("ref_num"),
                    "email": p.get("email"),
                    "correctable": True
                })

            # ======================
            # 4️⃣ AUDITORÍA USERS
            # ======================
            for u in users:
                issues = []

                if not u.get("app_security"):
                    issues.append("app_security = False")

                if not u.get("app_profile"):
                    issues.append("app_profile vacío")

                if not issues:
                    continue

                partner = u.get("partner_id")
                if not partner:
                    if only_correctable:
                        continue
                    issues.append("Sin partner")
                    continue

                emp = emp_by_user.get(u["id"])

                if not emp:
                    if only_correctable:
                        continue
                    issues.append("Sin employee")
                    continue

                dept = emp.get("department_id")
                if not dept or dept[0] != DEPARTMENT_OPERATIVO_ID:
                    if only_correctable:
                        continue
                    issues.append("Departamento incorrecto")
                    continue

                result[inst_name].append({
                    "type": "APP_ACCESS",
                    "login": u["login"],
                    "name": u["name"],
                    "issues": issues,
                    "correctable": True
                })

        except Exception as e:
            result[inst_name].append({"error": str(e)})

    return result