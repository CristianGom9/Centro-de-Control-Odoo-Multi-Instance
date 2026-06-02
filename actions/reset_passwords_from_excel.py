import xmlrpc.client
import pandas as pd


def reset_passwords_from_excel(instances, file, new_password):

    df = pd.read_excel(file)

    if "ref_num" not in df.columns:
        raise Exception("El Excel debe tener columna 'ref_num'")

    # =====================================
    # 🔹 IDENTIFICAR MASTER
    # =====================================
    master_instance = next(
        (i for i in instances if i["name"] == "Seguridad Superior"),
        None
    )

    if not master_instance:
        raise Exception("No se encontró la instancia Seguridad Superior")

    # conexión master
    m_common = xmlrpc.client.ServerProxy(f"{master_instance['url']}/xmlrpc/2/common")
    m_uid = m_common.authenticate(
        master_instance["db"],
        master_instance["user"],
        master_instance["password"],
        {}
    )
    m_models = xmlrpc.client.ServerProxy(f"{master_instance['url']}/xmlrpc/2/object")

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

            for _, row in df.iterrows():
                ref = str(row["ref_num"]).strip().replace(".0", "")

                user_ids = []

                try:
                    # =====================================
                    # 1️⃣ BUSCAR EN PARTNER
                    # =====================================
                    partner_ids = models.execute_kw(
                        inst["db"], uid, inst["password"],
                        "res.partner", "search",
                        [[("ref_num", "=", ref)]],
                        {"limit": 1}
                    )

                    if partner_ids:
                        partner = models.execute_kw(
                            inst["db"], uid, inst["password"],
                            "res.partner", "read",
                            [partner_ids],
                            {"fields": ["name", "user_ids"]}
                        )[0]

                        user_ids = partner["user_ids"]

                    # =====================================
                    # 2️⃣ FALLBACK → SEGURIDAD SUPERIOR
                    # =====================================
                    if not user_ids:

                        # buscar partner en master
                        m_partner_ids = m_models.execute_kw(
                            master_instance["db"], m_uid, master_instance["password"],
                            "res.partner", "search",
                            [[("ref_num", "=", ref)]],
                            {"limit": 1}
                        )

                        if m_partner_ids:
                            m_partner = m_models.execute_kw(
                                master_instance["db"], m_uid, master_instance["password"],
                                "res.partner", "read",
                                [m_partner_ids],
                                {"fields": ["user_ids"]}
                            )[0]

                            if m_partner["user_ids"]:

                                # obtener login del usuario master
                                m_user = m_models.execute_kw(
                                    master_instance["db"], m_uid, master_instance["password"],
                                    "res.users", "read",
                                    [m_partner["user_ids"][0]],
                                    {"fields": ["login"]}
                                )[0]

                                login = m_user["login"]

                                # buscar usuario en instancia destino
                                user_ids = models.execute_kw(
                                    inst["db"], uid, inst["password"],
                                    "res.users", "search",
                                    [[("login", "=", login)]],
                                    {"limit": 1}
                                )

                    # =====================================
                    # 3️⃣ CAMBIAR PASSWORD
                    # =====================================
                    if not user_ids:
                        results.append({
                            "instance": inst["name"],
                            "ref": ref,
                            "status": "USER_NOT_FOUND"
                        })
                        continue

                    models.execute_kw(
                        inst["db"], uid, inst["password"],
                        "res.users", "write",
                        [user_ids, {"password": new_password}]
                    )

                    results.append({
                        "instance": inst["name"],
                        "ref": ref,
                        "status": "OK"
                    })

                except Exception as e:
                    results.append({
                        "instance": inst["name"],
                        "ref": ref,
                        "status": str(e)
                    })

        except Exception as e:
            results.append({
                "instance": inst["name"],
                "status": str(e)
            })

    return results