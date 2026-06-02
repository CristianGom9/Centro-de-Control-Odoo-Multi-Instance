def get_group_id_by_xml(models, uid, password, db, xml_id):
    """
    Devuelve el ID real de un grupo a partir de su xml_id (base.group_user)
    """
    module, name = xml_id.split(".")

    data = models.execute_kw(
        db,
        uid,
        password,
        "ir.model.data",
        "search_read",
        [[("module", "=", module), ("name", "=", name)]],
        {"fields": ["res_id"], "limit": 1},
    )

    return data[0]["res_id"] if data else None


def get_user_type_group_ids(models, uid, password, db):
    """
    Retorna los IDs de los grupos User Type
    (Interno, Portal, Público)
    """
    xml_ids = [
        "base.group_user",
        "base.group_portal",
        "base.group_public",
    ]

    ids = []
    for xml_id in xml_ids:
        gid = get_group_id_by_xml(models, uid, password, db, xml_id)
        if gid:
            ids.append(gid)

    return ids


def get_assignable_groups(models, uid, pwd, db):
    """
    Retorna solo grupos seguros para asignar a usuarios
    """
    group_ids = models.execute_kw(
        db,
        uid,
        pwd,
        "res.groups",
        "search",
        [[
            ("share", "=", False),        # no portal
            ("category_id", "!=", False) # evita técnicos puros
        ]],
    )

    groups = models.execute_kw(
        db,
        uid,
        pwd,
        "res.groups",
        "read",
        [group_ids],
        {"fields": ["id", "name"]},
    )

    return {g["id"] for g in groups}
