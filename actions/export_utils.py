import pandas as pd
from io import BytesIO
def audit_to_dataframe(report):
    rows = []

    for instance, users in report.items():

        # 🔥 VALIDACIÓN: si no es lista, lo tratamos como error
        if not isinstance(users, list):
            rows.append({
                "Instancia": instance,
                "Tipo": "ERROR",
                "Usuario": "",
                "Login": "",
                "Detalle": str(users),
                "Corregible": False
            })
            continue

        for u in users:

            # 🔥 VALIDACIÓN CRÍTICA
            if not isinstance(u, dict):
                rows.append({
                    "Instancia": instance,
                    "Tipo": "ERROR",
                    "Usuario": "",
                    "Login": "",
                    "Detalle": str(u),
                    "Corregible": False
                })
                continue

            # 🔥 ERRORES CONTROLADOS
            if "error" in u:
                rows.append({
                    "Instancia": instance,
                    "Tipo": "ERROR",
                    "Usuario": "",
                    "Login": "",
                    "Detalle": u["error"],
                    "Corregible": False
                })
                continue

            # 🔥 REGISTRO NORMAL
            rows.append({
                "Instancia": instance,
                "Tipo": u.get("type", "UNKNOWN"),
                "Usuario": u.get("name", ""),
                "Login": u.get("login", ""),
                "Detalle": " | ".join(u.get("issues", [])) if isinstance(u.get("issues"), list) else "",
                "Corregible": u.get("correctable", True),
            })

    return pd.DataFrame(rows)


def fix_to_dataframe(fix_results):
    """
    Convierte el resultado del fix a DataFrame
    """
    rows = []

    for instance, logs in fix_results.items():
        for log in logs:
            rows.append({
                "Instancia": instance,
                "Login": log.get("login"),
                "Estado": log.get("status"),
                "Mensaje": log.get("message"),
            })

    return pd.DataFrame(rows)


def dataframe_to_excel(df, sheet_name="Sheet1"):
    """
    Convierte un DataFrame en Excel (BytesIO)
    """
    output = BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    output.seek(0)
    return output

