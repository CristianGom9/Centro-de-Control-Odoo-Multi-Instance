import json
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


def load_instances():
    """
    Carga instancias desde JSON + credenciales desde .env
    """

    base_path = Path(__file__).resolve().parent.parent
    instances_file = base_path / "instances" / "instances.json"

    if not instances_file.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo de instancias: {instances_file}"
        )

    with open(instances_file, "r", encoding="utf-8") as f:
        instances = json.load(f)

    # 🔐 Inyectar credenciales
    for inst in instances:
        key = inst["key"].upper()

        user = os.getenv(f"{key}_USER")
        password = os.getenv(f"{key}_PASSWORD")

        if not user or not password:
            raise Exception(f"❌ Credenciales faltantes para {inst['name']}")

        inst["user"] = user
        inst["password"] = password

    return instances
