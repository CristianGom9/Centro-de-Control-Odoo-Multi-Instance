from core.connect import connect

def revoke_permissions(instance, login, group_ids):
    """
    Remueve grupos a un usuario en una instancia
    """

    models, uid, password = connect(instance)

    user_ids = models.execute_kw(
        instance["db"],
        uid,
        password,
        "res.users",
        "search",
        [[("login", "=", login)]],
    )

    if not user_ids:
        return False

    user_id = user_ids[0]

    models.execute_kw(
        instance["db"],
        uid,
        password,
        "res.users",
        "write",
        [[user_id], {"groups_id": [(3, gid) for gid in group_ids]}],
    )

    return True



