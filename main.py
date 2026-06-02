from core.instances import load_instances
from core.health_check import check_instance

if __name__ == "__main__":
    print("🔎 Verificando instancias...\n")

    instances = load_instances()

    for instance in instances:
        result = check_instance(instance)

        if result["status"] == "OK":
            # aquí luego meteremos más lógica
            pass


