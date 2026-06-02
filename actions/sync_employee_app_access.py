
import xmlrpc.client


def sync_employee_app_access(
    instances,
    preview=True,
    create_users=False,
    selected_project_id=None,
    allowed_permissions=None
):

    if allowed_permissions is None:
        allowed_permissions = []

    results = {}

    # =====================================================
    # TODOS LOS PERMISOS
    # =====================================================
    all_permissions = [
        "app_novedades",
        "app_adicionales",
        "app_enrolamiento",
        "app_minuta",
        "app_ausencias",
        "app_empleados",
        "app_multi_register",
        "app_forms",
        "app_reports",
        "app_schedule",
        "app_place_roster_job",
        "app_allowed_devices"
    ]

    # =====================================================
    # INSTANCIAS
    # =====================================================
    for inst in instances:

        inst_name = inst["name"]

        results[inst_name] = []

        summary = {
            "employees_found": 0,
            "to_create": 0,
            "to_update": 0,
            "already_ok": 0,
            "errors": 0,
            "skipped_create": 0,
        }

        try:

            # =================================================
            # AUTH
            # =================================================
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

                results[f"{inst_name}_summary"] = summary

                continue

            # =================================================
            # MODELS
            # =================================================
            models = xmlrpc.client.ServerProxy(
                f"{inst['url']}/xmlrpc/2/object"
            )

            # =================================================
            # GRUPO PORTAL
            # =================================================
            portal_group = models.execute_kw(
                inst["db"],
                uid,
                inst["password"],
                "res.groups",
                "search",
                [[("name", "=", "Portal")]],
                {
                    "limit": 1
                }
            )

            portal_group_id = (
                portal_group[0]
                if portal_group
                else False
            )

            # =================================================
            # EMPLEADOS
            # =================================================
            employee_ids = []

            # =================================================
            # FILTRAR POR PROYECTO
            # =================================================
            if selected_project_id:

                # =============================================
                # PROGRAMACIONES DEL PROYECTO
                # =============================================
                prog_domain = [
                    ("cliente_contract_id", "=", selected_project_id)
                ]

                prog_ids = models.execute_kw(
                    inst["db"],
                    uid,
                    inst["password"],
                    "hr.roster.programacion",
                    "search",
                    [prog_domain],
                    {
                        "limit": 100000
                    }
                )

                if prog_ids:

                    # =========================================
                    # TURNOS RELACIONADOS
                    # =========================================
                    turno_domain = [
                        ("programacion_id", "in", prog_ids)
                    ]

                    turno_ids = models.execute_kw(
                        inst["db"],
                        uid,
                        inst["password"],
                        "hr.roster.turno",
                        "search",
                        [turno_domain],
                        {
                            "limit": 100000
                        }
                    )

                    if turno_ids:

                        # =====================================
                        # LEER TURNOS
                        # =====================================
                        turnos = models.execute_kw(
                            inst["db"],
                            uid,
                            inst["password"],
                            "hr.roster.turno",
                            "read",
                            [turno_ids],
                            {
                                "fields": [
                                    "employee_id"
                                ]
                            }
                        )

                        temp_employee_ids = list(set([
                            t["employee_id"][0]
                            for t in turnos
                            if t.get("employee_id")
                        ]))

                        # =====================================
                        # VALIDAR CONTRATOS ABIERTOS
                        # =====================================
                        if temp_employee_ids:

                            domain_contracts = [
                                ("employee_id", "in", temp_employee_ids),
                                ("state", "=", "open")
                            ]

                            contract_ids = models.execute_kw(
                                inst["db"],
                                uid,
                                inst["password"],
                                "hr.contract",
                                "search",
                                [domain_contracts],
                                {
                                    "limit": 100000
                                }
                            )

                            if contract_ids:

                                contracts = models.execute_kw(
                                    inst["db"],
                                    uid,
                                    inst["password"],
                                    "hr.contract",
                                    "read",
                                    [contract_ids],
                                    {
                                        "fields": [
                                            "employee_id"
                                        ]
                                    }
                                )

                                employee_ids = list(set([
                                    c["employee_id"][0]
                                    for c in contracts
                                    if c.get("employee_id")
                                ]))

            # =================================================
            # TODOS OPERATIVOS
            # =================================================
            else:

                employee_ids = models.execute_kw(
                    inst["db"],
                    uid,
                    inst["password"],
                    "hr.employee",
                    "search",
                    [[
                        ("department_id", "=", 3)
                    ]],
                    {
                        "limit": 100000
                    }
                )

            # =================================================
            # SIN EMPLEADOS
            # =================================================
            if not employee_ids:

                results[inst_name].append({
                    "status": "INFO",
                    "message": "NO_EMPLOYEES_FOUND"
                })

                results[f"{inst_name}_summary"] = summary

                continue

            summary["employees_found"] = len(
                employee_ids
            )

            # =================================================
            # LEER EMPLEADOS
            # =================================================
            employees = models.execute_kw(
                inst["db"],
                uid,
                inst["password"],
                "hr.employee",
                "read",
                [employee_ids],
                {
                    "fields": [
                        "id",
                        "name",
                        "user_id",
                        "identification_id",
                        "work_email",
                        "address_home_id"
                    ]
                }
            )

            # =================================================
            # RECORRER EMPLEADOS
            # =================================================
            for emp in employees:

                employee_id = emp["id"]

                employee_name = emp.get("name")

                identification = emp.get(
                    "identification_id"
                )

                work_email = emp.get(
                    "work_email"
                )

                partner_id = False

                if emp.get("address_home_id"):

                    partner_id = emp[
                        "address_home_id"
                    ][0]

                # =============================================
                # VALIDAR IDENTIFICACIÓN
                # =============================================
                if not identification:

                    summary["errors"] += 1

                    results[inst_name].append({
                        "employee": employee_name,
                        "status": "ERROR",
                        "error": "NO_IDENTIFICATION"
                    })

                    continue

                # =============================================
                # USER EXISTENTE
                # =============================================
                user_id = False

                if emp.get("user_id"):

                    user_id = emp[
                        "user_id"
                    ][0]

                # =============================================
                # BUSCAR USER POR LOGIN
                # =============================================
                if not user_id:

                    existing_user = models.execute_kw(
                        inst["db"],
                        uid,
                        inst["password"],
                        "res.users",
                        "search",
                        [[
                            ("login", "=", identification)
                        ]],
                        {
                            "limit": 1
                        }
                    )

                    if existing_user:

                        user_id = existing_user[0]

                        # =====================================
                        # RELACIONAR USER AL EMPLEADO
                        # =====================================
                        models.execute_kw(
                            inst["db"],
                            uid,
                            inst["password"],
                            "hr.employee",
                            "write",
                            [[employee_id], {
                                "user_id": user_id
                            }]
                        )

                # =============================================
                # CREAR USER
                # =============================================
                if not user_id:

                    if not create_users:

                        summary["skipped_create"] += 1

                        results[inst_name].append({
                            "employee": employee_name,
                            "login": identification,
                            "status": "SKIPPED_CREATE_DISABLED"
                        })

                        continue

                    user_values = {
                        "name": employee_name,
                        "login": identification,
                        "active": True,
                        "app_password": identification,
                        "app_profile": "1",
                        "app_security": True,
                        "app_payslips": True,
                    }

                    # =========================================
                    # PARTNER EXISTENTE
                    # =========================================
                    if partner_id:

                        user_values[
                            "partner_id"
                        ] = partner_id

                    # =========================================
                    # EMAIL
                    # =========================================
                    if work_email:

                        user_values[
                            "email"
                        ] = work_email

                    # =========================================
                    # PORTAL
                    # =========================================
                    if portal_group_id:

                        user_values[
                            "groups_id"
                        ] = [
                            (6, 0, [portal_group_id])
                        ]

                    # =========================================
                    # PERMISOS
                    # =========================================
                    for perm in all_permissions:

                        user_values[perm] = (
                            perm in allowed_permissions
                        )

                    # =========================================
                    # PREVIEW CREATE
                    # =========================================
                    if preview:

                        summary["to_create"] += 1

                        results[inst_name].append({
                            "employee": employee_name,
                            "login": identification,
                            "status": "PREVIEW_CREATE"
                        })

                        continue

                    # =========================================
                    # CREATE USER
                    # =========================================
                    new_user_id = models.execute_kw(
                        inst["db"],
                        uid,
                        inst["password"],
                        "res.users",
                        "create",
                        [user_values]
                    )

                    # =========================================
                    # RELACIONAR EMPLEADO
                    # =========================================
                    models.execute_kw(
                        inst["db"],
                        uid,
                        inst["password"],
                        "hr.employee",
                        "write",
                        [[employee_id], {
                            "user_id": new_user_id
                        }]
                    )

                    summary["to_create"] += 1

                    results[inst_name].append({
                        "employee": employee_name,
                        "login": identification,
                        "status": "USER_CREATED"
                    })

                    continue

                # =============================================
                # LEER USER
                # =============================================
                user_data = models.execute_kw(
                    inst["db"],
                    uid,
                    inst["password"],
                    "res.users",
                    "read",
                    [[user_id]],
                    {
                        "fields": (
                            [
                                "active",
                                "app_password",
                                "app_profile",
                                "app_security",
                                "app_payslips"
                            ] + all_permissions
                        )
                    }
                )[0]

                values = {}

                # =============================================
                # ACTIVE
                # =============================================
                if not user_data.get("active"):

                    values["active"] = True

                # =============================================
                # PASSWORD
                # =============================================
                if (
                    user_data.get("app_password")
                    != identification
                ):

                    values[
                        "app_password"
                    ] = identification

                # =============================================
                # PROFILE
                # =============================================
                if (
                    user_data.get("app_profile")
                    != "1"
                ):

                    values[
                        "app_profile"
                    ] = "1"

                # =============================================
                # SECURITY
                # =============================================
                if not user_data.get(
                    "app_security"
                ):

                    values[
                        "app_security"
                    ] = True

                # =============================================
                # PAYSLIPS
                # =============================================
                if not user_data.get(
                    "app_payslips"
                ):

                    values[
                        "app_payslips"
                    ] = True

                # =============================================
                # PERMISOS
                # =============================================
                for perm in all_permissions:

                    expected = (
                        perm in allowed_permissions
                    )

                    if (
                        user_data.get(perm)
                        != expected
                    ):

                        values[perm] = expected

                # =============================================
                # PREVIEW UPDATE
                # =============================================
                if values and preview:

                    summary["to_update"] += 1

                    results[inst_name].append({
                        "employee": employee_name,
                        "login": identification,
                        "status": "PREVIEW_UPDATE",
                        "changes": list(values.keys())
                    })

                    continue

                # =============================================
                # SIN CAMBIOS
                # =============================================
                if not values:

                    summary["already_ok"] += 1

                    results[inst_name].append({
                        "employee": employee_name,
                        "login": identification,
                        "status": "SKIPPED"
                    })

                    continue

                # =============================================
                # UPDATE USER
                # =============================================
                models.execute_kw(
                    inst["db"],
                    uid,
                    inst["password"],
                    "res.users",
                    "write",
                    [[user_id], values]
                )

                summary["to_update"] += 1

                results[inst_name].append({
                    "employee": employee_name,
                    "login": identification,
                    "status": "UPDATED"
                })

        except Exception as e:

            summary["errors"] += 1

            results[inst_name].append({
                "status": "ERROR",
                "error": str(e)
            })

        results[f"{inst_name}_summary"] = summary

    return results