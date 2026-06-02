from core.connect import connect

def get_users_inventory(instance):
    models, uid, password = connect(instance)
    user_ids = models.execute_kw(
        instance["db"], uid, password,
        'res.users', 'search',
        [[]]
    )
    users = models.execute_kw(
        instance["db"], uid, password,
        'res.users', 'read',
        [user_ids],
        {'fields': ['login', 'name', 'active', 'groups_id', 'company_ids']}
    )
    # Formatear salida
    inventory = []
    for u in users:
        inventory.append({
            "login": u["login"],
            "name": u["name"],
            "active": u["active"],
            "groups": len(u.get("groups_id", [])),
            "companies": len(u.get("company_ids", []))
        })
    return inventory

