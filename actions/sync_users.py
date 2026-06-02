from core.connect import connect
import socket
import time

REQUIRED_XML_GROUP = "base.group_user"


# =====================================================
# 🔹 GRUPOS → XML IDS
# =====================================================
def get_group_xml_ids(models, db, uid, pwd, group_ids):
    imds = models.execute_kw(
        db,
        uid,
        pwd,
        "ir.model.data",
        "search_read",
        [[("model", "=", "res.groups"), ("res_id", "in", group_ids)]],
        {"fields": ["module", "name"]},
    )
    return {f"{i['module']}.{i['name']}" for i in imds}


# =====================================================
# 🔹 XML IDS → GROUP IDS (OPTIMIZADO)
# =====================================================
def get_group_ids_from_xml(models, db, uid, pwd, xml_ids):
    modules = [x.split(".")[0] for x in xml_ids]
    names = [x.split(".")[1] for x in xml_ids]

    data = models.execute_kw(
        db,
        uid,
        pwd,
        "ir.model.data",
        "search_read",
        [[
            ("model", "=", "res.groups"),
            ("module", "in", modules),
            ("name", "in", names),
        ]],
        {"fields": ["module", "name", "res_id"]},
    )

    return [d["res_id"] for d in data]


# =====================================================
# 🔹 FUNCIÓN SEGURA (WRAPPER)
# =====================================================
def sync_user(master_instance, target_instance, login):
    start = time.time()

    try:
        result = _sync_user_logic(master_instance, target_instance, login)
        latency = round(time.time() - start, 2)

        return {
            "instance": target_instance["name"],
            "status": result,
            "latency": latency
        }

    except socket.timeout:
        return {
            "instance": target_instance["name"],
            "status": "TIMEOUT"
        }

    except Exception as e:
        return {
            "instance": target_instance["name"],
            "status": f"ERROR: {str(e)}"
        }


# =====================================================
# 🔹 LÓGICA PRINCIPAL
# =====================================================
def _sync_user_logic(master_instance, target_instance, login):

    # =====================================================
    # CONEXIONES
    # =====================================================
    m_models, m_uid, m_pwd = connect(master_instance)
    t_models, t_uid, t_pwd = connect(target_instance)

    # =====================================================
    # USUARIO MASTER (OPTIMIZADO)
    # =====================================================
    master_user = m_models.execute_kw(
        master_instance["db"],
        m_uid,
        m_pwd,
        "res.users",
        "search_read",
        [[("login", "=", login)]],
        {"fields": ["name", "login", "email", "groups_id", "active"], "limit": 1},
    )

    if not master_user:
        return "NO_MASTER"

    master_user = master_user[0]

    # =====================================================
    # GRUPOS MASTER → XML
    # =====================================================
    xml_groups = get_group_xml_ids(
        m_models,
        master_instance["db"],
        m_uid,
        m_pwd,
        master_user["groups_id"],
    )

    xml_groups.add(REQUIRED_XML_GROUP)

    # =====================================================
    # XML → IDS DESTINO
    # =====================================================
    target_group_ids = get_group_ids_from_xml(
        t_models,
        target_instance["db"],
        t_uid,
        t_pwd,
        xml_groups,
    )

    # =====================================================
    # USUARIO DESTINO
    # =====================================================
    target_user = t_models.execute_kw(
        target_instance["db"],
        t_uid,
        t_pwd,
        "res.users",
        "search_read",
        [[("login", "=", login)]],
        {"fields": ["id"], "limit": 1},
    )

    if not target_user:
        target_user_id = t_models.execute_kw(
            target_instance["db"],
            t_uid,
            t_pwd,
            "res.users",
            "create",
            [{
                "name": master_user["name"],
                "login": master_user["login"],
                "email": master_user["email"],
                "active": master_user["active"],
            }],
        )
    else:
        target_user_id = target_user[0]["id"]

    # =====================================================
    # WRITE FINAL
    # =====================================================
    if target_group_ids:
        t_models.execute_kw(
            target_instance["db"],
            t_uid,
            t_pwd,
            "res.users",
            "write",
            [[target_user_id], {
                "groups_id": [(6, 0, target_group_ids)]
            }],
            {"context": {"no_reset_password": True}},
        )

    return "OK"
