from core.connect import connect
import socket
import time


def get_inventory_report(instances):
    results = {}

    for inst in instances:
        start = time.time()

        try:
            # =====================================================
            # 🔌 CONEXIÓN (AQUÍ ESTÁ EL FIX)
            # =====================================================
            models, uid, password = connect(inst)
            db = inst["db"]

            # =====================================================
            # 📦 STOCK QUANTS
            # =====================================================
            quants = models.execute_kw(
                db, uid, password,
                'stock.quant', 'search_read',
                [[
                    ['quantity', '>', 0],
                    ['location_id.usage', '=', 'internal']
                ]],
                {
                    'fields': [
                        'product_id',
                        'location_id',
                        'quantity',
                        'reserved_quantity'
                    ]
                }
            )

            if not quants:
                results[inst["name"]] = []
                continue

            # =====================================================
            # 📦 PRODUCTOS
            # =====================================================
            product_ids = list(set(q['product_id'][0] for q in quants))

            products = models.execute_kw(
                db, uid, password,
                'product.product', 'read',
                [product_ids],
                {'fields': ['id', 'name', 'standard_price']}
            )

            product_map = {p['id']: p for p in products}

            # =====================================================
            # 📊 ESTRUCTURA FINAL
            # =====================================================
            data = []

            for q in quants:
                p = product_map.get(q['product_id'][0], {})

                costo = p.get('standard_price', 0)
                cantidad = q['quantity']

                data.append({
                    "producto": q['product_id'][1],
                    "ubicacion": q['location_id'][1],
                    "cantidad": cantidad,
                    "reservado": q['reserved_quantity'],
                    "costo_unitario": costo,
                    "valor_total": cantidad * costo
                })

            latency = round(time.time() - start, 2)

            results[inst["name"]] = {
                "status": "OK",
                "latency": latency,
                "data": data
            }

        except socket.timeout:
            results[inst["name"]] = {
                "status": "TIMEOUT"
            }

        except Exception as e:
            results[inst["name"]] = {
                "status": "ERROR",
                "error": str(e)
            }

    return results