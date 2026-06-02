import pandas as pd

def inventory_to_dataframe(report):
    rows = []

    for inst, data in report.items():
        for r in data:
            if "error" in r:
                continue

            rows.append({
                "Instancia": inst,
                "Producto": r["producto"],
                "Ubicación": r["ubicacion"],
                "Cantidad": r["cantidad"],
                "Reservado": r["reservado"],
                "Costo Unitario": r["costo_unitario"],
                "Valor Total": r["valor_total"],
            })

    return pd.DataFrame(rows)
