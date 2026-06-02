# =========================================================
# AUDITORIA CLIC2TRACK FACEID
# =========================================================

import os
import base64
import xmlrpc.client

from datetime import datetime
from dotenv import load_dotenv

# cargar .env
load_dotenv()


def audit_clic2track_faceid(instances):

    results = {}

    for inst in instances:

        try:

            # =================================================
            # DATOS INSTANCIA
            # =================================================
            instance_key = inst["key"]

            url = inst["url"]
            db = inst["db"]

            # =================================================
            # CREDENCIALES DESDE .ENV
            # =================================================
            username = os.getenv(
                f"{instance_key.upper()}_USER"
            )

            password = os.getenv(
                f"{instance_key.upper()}_PASSWORD"
            )

            # =================================================
            # VALIDAR
            # =================================================
            if not username or not password:

                raise Exception(
                    f"Credenciales no encontradas para {instance_key}"
                )

            # =================================================
            # XMLRPC COMMON
            # =================================================
            common = xmlrpc.client.ServerProxy(
                f"{url}/xmlrpc/2/common"
            )

            uid = common.authenticate(
                db,
                username,
                password,
                {}
            )

            if not uid:

                raise Exception(
                    "Error autenticando en Odoo"
                )

            # =================================================
            # XMLRPC OBJECT
            # =================================================
            models = xmlrpc.client.ServerProxy(
                f"{url}/xmlrpc/2/object"
            )

            # =================================================
            # CONSULTA ODOO
            # =================================================
            records = models.execute_kw(

                db,
                uid,
                password,

                "app_registros_in_out_avc",

                "search_read",

                [
                    [
                        ["create_date", ">=", str(datetime.now().date())]
                    ]
                ],

                {
                    "fields": [

                        "id",
                        "name",
                        "create_date",
                        "employee_id",
                        "tipo",

                        "image_1",
                        "image_2",
                        "image_3"
                    ],

                    "limit": 30,

                    "order": "create_date desc"
                }
            )

            processed = []

            # =================================================
            # PROCESAR REGISTROS
            # =================================================
            for r in records:

                images = []

                # =============================================
                # EXTRAER IMAGENES
                # =============================================
                for field in [

                    "image_1",
                    "image_2",
                    "image_3"
                ]:

                    if r.get(field):

                        try:

                            decoded = base64.b64decode(
                                r[field]
                            )

                            images.append({

                                "field": field,

                                "binary": decoded
                            })

                        except Exception:
                            pass

                # =============================================
                # VALIDACIONES
                # =============================================
                novedades = []

                if not images:
                    novedades.append("SIN_FACEID")

                if not r.get("tipo"):
                    novedades.append("SIN_TIPO")

                # =============================================
                # EMPLEADO
                # =============================================
                empleado = "SIN EMPLEADO"

                if r.get("employee_id"):

                    empleado = r["employee_id"][1]

                # =============================================
                # RESULTADO
                # =============================================
                processed.append({

                    "id": r.get("id"),

                    "empleado": empleado,

                    "fecha": r.get("create_date"),

                    "tipo": r.get("tipo"),

                    "images": images,

                    "novedades": novedades
                })

            # =================================================
            # RESULTADOS
            # =================================================
            results[inst["name"]] = processed

        except Exception as e:

            results[inst["name"]] = [{

                "error": str(e)
            }]

    return results