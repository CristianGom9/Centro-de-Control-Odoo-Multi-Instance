from actions.revoke_permissions import revoke_permissions
from actions.sync_users import sync_user
from actions.grant_permissions import grant_permissions

def remove_user_permission(instances, login, group_ids):
    """
    Quita permisos en TODAS las instancias
    """

    results = []

    for instance in instances:
        try:
            success = revoke_permissions(instance, login, group_ids)
            results.append((instance["name"], success))
        except Exception as e:
            results.append((instance["name"], str(e)))

    return results


def create_user_across_instances(master_instance, login, instances):
    """
    Replica usuario desde instancia maestra
    """

    for instance in instances:
        if instance["key"] == master_instance["key"]:
            continue

        sync_user(master_instance, instance, login)


def add_user_permissions(instances, login, group_ids):
    """
    Agrega grupos a un usuario en todas las instancias
    """
    results = []

    for instance in instances:
        try:
            ok = grant_permissions(instance, login, group_ids)
            results.append({
                "instance": instance["name"],
                "status": "OK" if ok else "NO USER"
            })
        except Exception as e:
            results.append({
                "instance": instance["name"],
                "status": f"ERROR: {e}"
            })

    return results
    