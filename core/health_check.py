from core.connect import connect


def check_instance(instance):
    name = instance.get("name")

    try:
        uid = connect(instance)

        print(f"🟢 {name} - OK")

        return {
            "name": name,
            "status": "OK",
            "uid": uid
        }

    except Exception as e:
        print(f"❌ {name} - {e}")

        return {
            "name": name,
            "status": "ERROR",
            "error": str(e)
        }


