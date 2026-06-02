from inventory.user_inventory import get_users_inventory

def compare_users(instances):
    """
    Compara usuarios entre instancias Odoo usando el login como identificador único.
    """

    users_by_instance = {}   # key -> set(logins)
    duplicates = {}          # login -> detalles

    for instance in instances:
        instance_key = instance["key"]
        instance_name = instance["name"]

        users = get_users_inventory(instance)

        users_by_instance[instance_key] = set()

        for user in users:
            login = user["login"]

            # Guardamos solo strings en el set (hashable)
            users_by_instance[instance_key].add(login)

            if login not in duplicates:
                duplicates[login] = []

            duplicates[login].append({
                "instance": instance_name,
                "active": user["active"],
                "groups": user["groups"],
                "companies": user["companies"],
            })

    # Solo usuarios presentes en más de una instancia
    duplicated_users = {
        login: info
        for login, info in duplicates.items()
        if len(info) > 1
    }

    return duplicated_users





