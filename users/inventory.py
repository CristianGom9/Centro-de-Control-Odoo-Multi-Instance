import xmlrpc.client


def get_users_inventory(instance, uid, password):
    """
    Retorna inventario de usuarios de una instancia Odoo
    """
    url = instance["url"]
    db = instance["db"]

    common = xmlrpc.client.ServerProxy(f"{url}/xmlrpc/2/common")
    models = xmlrpc.client.ServerProxy(
        f"{url}/xmlrpc/2/object",
        allow_none=True
    )

    user_ids = models.execute_kw(
        db, uid, password,
        'res.users',
        'search',
        [[]]
    )

    users = models.execute_kw(
        db, uid, password,
        'res.users',
        'read',
        [user_ids],
        {
            'fields': [
                'id',
                'name',
                'login',
                'email',
                'active',
                'company_ids',
                'groups_id'
            ]
        }
    )

    return users
