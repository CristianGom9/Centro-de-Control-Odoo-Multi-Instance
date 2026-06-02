import os
from dotenv import load_dotenv

load_dotenv()


def normalize_instance_name(name: str) -> str:
    """
    Convierte 'Seguridad Superior' -> 'SEGURIDAD_SUPERIOR'
    """
    return (
        name.strip()
        .replace(" ", "_")
        .replace("-", "_")
        .upper()
    )


def get_credentials(instance: dict):
    """
    Obtiene credenciales por instancia o usa credenciales generales
    """
    instance_name = instance.get("name")
    instance_key = normalize_instance_name(instance_name)

    # 🔐 Credenciales específicas por instancia
    user = os.getenv(f"ODOO_USER_{instance_key}")
    password = os.getenv(f"ODOO_PASSWORD_{instance_key}")

    # 🔁 Fallback a credenciales generales
    if not user or not password:
        user = os.getenv("ODOO_USER")
        password = os.getenv("ODOO_PASSWORD")

    if not user or not password:
        raise RuntimeError(
            f"No hay credenciales configuradas para {instance_name}"
        )

    return user, password


