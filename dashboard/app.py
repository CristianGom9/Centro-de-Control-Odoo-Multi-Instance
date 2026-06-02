# ===============================
# BOOTSTRAP STREAMLIT
# ===============================
import sys
import os
import xmlrpc
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
sys.path.append(BASE_DIR)

# ===============================
# IMPORTS
# ===============================
import matplotlib.pyplot as plt
import streamlit as st
import pandas as pd

from core.instances import load_instances
from actions.compare_users import compare_users
from actions.user_actions import (
    remove_user_permission,
    add_user_permissions,
    create_user_across_instances,
)
from actions.clone_user_permissions import (transfer_user_permissions,preview_user_permissions)
from actions.instance_status import check_instance_status
from actions.reset_passwords import reset_user_password
from actions.app_access_audit import audit_full_users
from actions.export_utils import (
    audit_to_dataframe,
    fix_to_dataframe,
    dataframe_to_excel,
)
from actions.app_access_fix import fix_app_access
from actions.employee_user_fix import fix_employee_users
from actions.Inventory_report import get_inventory_report
from actions.export_uti import inventory_to_dataframe
from actions.reset_passwords_from_excel import reset_passwords_from_excel
from actions.user_contract_audit import (audit_users_with_invalid_contract,
    build_department_summary,
    set_users_portal,
)
from actions.user_contract_fix import disable_users_with_invalid_contract
from actions.sync_employee_app_access import sync_employee_app_access


# ===============================
# HELPERS
# ===============================
def render_status(status, latency=None, version=None):
    if status == "ONLINE":
        st.success(f"🟢 ONLINE | ⏱ {latency}s | Odoo {version}")
    elif status == "TIMEOUT":
        st.warning("🟡 TIMEOUT (sin respuesta)")
    elif status == "OFFLINE":
        st.error("🔴 OFFLINE (servidor caído)")
    else:
        st.warning(f"🟠 {status}")

def handle_result(result):
    if isinstance(result,dict):
        if result.get("status") != "OK":
            return False, result.get("error", result.get("status"))
        return True, result.get("data",[])
    
    elif isinstance(result,list):
        return True, result
    
    return False, "Formato desconocido"

# ===============================
# CARGA DE INSTANCIAS
# ===============================
INSTANCES = load_instances()
MASTER_INSTANCE = INSTANCES[0]

# ===============================
# CONFIGURACIÓN UI
# ===============================
st.set_page_config(
    page_title="Centro de Control Pro",
    layout="wide",
)

st.title("🛡️ Centro de Control Pro")
st.caption("Gestión centralizada de usuarios y permisos en Odoo")

# ===============================
# SIDEBAR
# ===============================
st.sidebar.header("⚙️ Acciones")

action = st.sidebar.radio(
    "Selecciona una acción",
    [
        "Estado de Instancias",
        "Comparar usuarios",
        "Quitar permisos masivos",
        "Agregar permisos masivos",
        "Transferir permisos entre usuarios",
        "Crear / Sincronizar usuario",
        "Cambiar contraseña masiva",
        "Cambiar contraseña por Excel",
        "Auditoría empleados sin usuario",
        "Corrección empleados sin usuario",
        "Inventario por almacen",
        "Usuarios activos con contrato inválido",
        "Permisos temporales",
        "Sincronización acceso APP empleados",

    ],
)

# ===============================
# FILTRO DE INSTANCIAS (PRO)
# ===============================

instance_names = [i["name"] for i in INSTANCES]

# Inicializar estado
if "selected_instances" not in st.session_state:
    st.session_state.selected_instances = instance_names.copy()

# Checkbox "Todas"
select_all = st.checkbox(
    "Seleccionar todas",
    value=len(st.session_state.selected_instances) == len(instance_names)
)

if select_all:
    st.session_state.selected_instances = instance_names.copy()

# Multiselect real
selected_instances = st.multiselect(
    "🏢 Seleccione instancias",
    options=instance_names,
    default=st.session_state.selected_instances
)

# Guardar selección
if selected_instances:
    st.session_state.selected_instances = selected_instances

# Construir instancias activas
active_instances = [
    i for i in INSTANCES if i["name"] in st.session_state.selected_instances
]

# ===============================
# ACCIÓN 0: ESTADO DE INSTANCIAS
# ===============================
if action == "Estado de Instancias":
    st.header("📡 Estado de las instancias Odoo")

    if "refresh_status" not in st.session_state:
        st.session_state.refresh_status = True

    col1, col2 = st.columns([4, 1])
    with col2:
        if st.button("🔄 Refrescar"):
            st.session_state.refresh_status = True

    if st.session_state.refresh_status:
        online = offline = timeout = 0

        with st.spinner("Verificando estado de instancias..."):
            cols = st.columns(3)

            for idx, inst in enumerate(active_instances):
                with cols[idx % 3]:
                    st.markdown(f"### 🏢 {inst['name']}")

                    status = check_instance_status(inst)

                    render_status(
                        status=status.get("status"),
                        latency=status.get("latency"),
                        version=status.get("version"),
                    )

                    if status["status"] == "ONLINE":
                        online += 1
                    elif status["status"] == "OFFLINE":
                        offline += 1
                    else:
                        timeout += 1

        st.divider()
        c1, c2, c3 = st.columns(3)
        c1.metric("🟢 Online", online)
        c2.metric("🔴 Offline", offline)
        c3.metric("🟡 Timeout", timeout)

        st.session_state.refresh_status = False

# ===============================
# ACCIÓN 1: COMPARAR USUARIOS
# ===============================
elif action == "Comparar usuarios":
    st.header("🔍 Comparador de usuarios entre instancias")

    if st.button("▶ Ejecutar comparación"):
        with st.spinner("Analizando instancias..."):
            duplicates = compare_users(active_instances)

        if not duplicates:
            st.success("✅ No se encontraron usuarios repetidos")
        else:
            st.warning("⚠️ Usuarios repetidos encontrados")

            for login, data in duplicates.items():
                st.subheader(login)
                for inst in data:
                    st.write(
                        f"- {inst['instance']} | "
                        f"{'🟢 Activo' if inst['active'] else '🔴 Inactivo'} | "
                        f"Grupos: {inst['groups']} | "
                        f"Empresas: {inst['companies']}"
                    )

# ===============================
# ACCIÓN 2: QUITAR PERMISOS
# ===============================
elif action == "Quitar permisos masivos":
    st.header("🛑 Remoción masiva de permisos")

    login = st.text_input("📧 Login del usuario")
    group_ids_raw = st.text_input("🧩 IDs de grupos a remover (ej: 10,12,45)")

    if st.button("🚨 Ejecutar remoción"):
        if not login or not group_ids_raw:
            st.error("❌ Debes ingresar el login y los IDs de grupo")
        else:
            group_ids = [int(x) for x in group_ids_raw.split(",") if x.strip().isdigit()]

            with st.spinner("Aplicando cambios en instancias..."):
                remove_user_permission(active_instances, login, group_ids)

            st.success("✅ Permisos removidos correctamente")

# ===============================
# ACCIÓN 3: AGREGAR PERMISOS
# ===============================
elif action == "Agregar permisos masivos":
    st.header("➕ Agregar permisos a usuarios")

    login = st.text_input("📧 Login del usuario")
    group_ids_raw = st.text_input("🧩 IDs de grupos a agregar (ej: 10,12,45)")

    if st.button("➕ Agregar permisos"):
        if not login or not group_ids_raw:
            st.error("❌ Debes ingresar el login y los IDs de grupo")
        else:
            group_ids = [int(x) for x in group_ids_raw.split(",") if x.strip().isdigit()]

            with st.spinner("Agregando permisos en instancias..."):
                results = add_user_permissions(active_instances, login, group_ids)

            for r in results:
                if r["status"] == "OK":
                    st.success(f"🟢 {r['instance']} → permisos agregados")
                else:
                    st.warning(f"🟡 {r['instance']} → {r['status']}")

# ===============================
# ACCIÓN : CLONAR PERMISOS
# ===============================
elif action == "Transferir permisos entre usuarios":
    st.header("🔄 Transferencia avanzada de permisos")

    col1, col2 = st.columns(2)

    with col1:
        source_login = st.text_input("👤 Usuario origen")

    with col2:
        target_login = st.text_input("🎯 Usuario destino")

    mode = st.radio(
        "Modo de operación",
        {
            "replace": "🔁 Reemplazar permisos",
            "add": "➕ Agregar permisos",
            "remove": "➖ Quitar permisos"
        },
        format_func=lambda x: {
            "replace": "🔁 Reemplazar",
            "add": "➕ Agregar",
            "remove": "➖ Quitar"
        }[x]
    )

    # ==========================
    # PREVIEW
    # ==========================
    if st.button("👀 Ver preview"):
        if not source_login or not target_login:
            st.error("Faltan datos")
        else:
            with st.spinner("Cargando preview..."):
                preview = preview_user_permissions(
                    active_instances,
                    source_login,
                    target_login
                )

            for inst, data in preview.items():
                st.subheader(f"🏢 {inst}")

                if "error" in data:
                    st.error(data["error"])
                    continue

                col1, col2 = st.columns(2)

                with col1:
                    st.markdown("**Origen**")
                    st.write(data["source"] or "No encontrado")

                with col2:
                    st.markdown("**Destino**")
                    st.write(data["target"] or "No encontrado")

                st.divider()

    # ==========================
    # EJECUCIÓN
    # ==========================
    confirm = st.checkbox("☑️ Confirmo aplicar cambios")

    if st.button("🚀 Ejecutar transferencia"):
        if not confirm:
            st.error("Debes confirmar")
        elif not source_login or not target_login:
            st.error("Faltan datos")
        else:
            with st.spinner("Aplicando cambios..."):
                results = transfer_user_permissions(
                    active_instances,
                    source_login,
                    target_login,
                    mode=mode
                )

            for r in results:
                if r["status"] == "OK":
                    st.success(
                        f"🟢 {r['instance']} → {r['before']} → {r['after']}"
                    )
                else:
                    st.error(f"🔴 {r['instance']} → {r['status']}")

# ===============================
# ACCIÓN 4: SINCRONIZAR USUARIO
# ===============================
elif action == "Crear / Sincronizar usuario":
    st.header("➕ Crear o sincronizar usuario")

    login = st.text_input("📧 Login del usuario")

    if st.button("🔁 Sincronizar en todas las instancias"):
        if not login:
            st.error("❌ Debes ingresar un login")
        else:
            with st.spinner("Sincronizando usuario..."):
                create_user_across_instances(
                    master_instance=MASTER_INSTANCE,
                    login=login,
                    instances=active_instances,
                )

            st.success("✅ Usuario sincronizado correctamente")
# ===============================
# ACCIÓN 5: CAMBIAR CONTRASEÑA
# ===============================
elif action == "Cambiar contraseña masiva":
    st.header("🔑 Cambio masivo de contraseña")

    st.warning(
        "⚠️ Esta acción cambiará la contraseña del usuario "
        "en TODAS las instancias y cerrará sus sesiones activas."
    )

    login = st.text_input("📧 Login del usuario")

    new_password = st.text_input(
        "🔐 Nueva contraseña",
        type="password"
    )

    confirm_password = st.text_input(
        "🔐 Confirmar nueva contraseña",
        type="password"
    )

    confirm = st.checkbox("☑️ Confirmo que deseo cambiar la contraseña")

    if st.button("🚨 Cambiar contraseña en todas las instancias"):
        if not login or not new_password:
            st.error("❌ Debes ingresar login y contraseña")
        elif new_password != confirm_password:
            st.error("❌ Las contraseñas no coinciden")
        elif not confirm:
            st.error("❌ Debes confirmar la acción")
        else:
            with st.spinner("Actualizando contraseñas..."):
                results = reset_user_password(
                    active_instances,
                    login,
                    new_password
                )

            for r in results:
                if r["status"] == "OK":
                    st.success(f"🟢 {r['instance']} → contraseña actualizada")
                elif r["status"] == "USER_NOT_FOUND":
                    st.warning(f"🟡 {r['instance']} → usuario no encontrado")
                else:
                    st.error(f"🔴 {r['instance']} → {r['status']}")

# ===============================
# ACCIÓN : CAMBIAR CONTRASEÑA POR EXCEL
# ===============================

elif action == "Cambiar contraseña por Excel":
    st.header("📂 Cambio masivo por Excel")

    file = st.file_uploader("Subir archivo Excel", type=["xlsx"])
    new_password = st.text_input("Nueva contraseña", type="password")

    if st.button("🚨 Ejecutar cambio masivo"):
        if not file or not new_password:
            st.error("Faltan datos")
        else:
            results = reset_passwords_from_excel(
                active_instances,
                file,
                new_password
            )

            df = pd.DataFrame(results)
            st.dataframe(df, use_container_width=True)



# ===============================
# ACCIÓN 5: AUDITORIA ACCESO APP
# ===============================
elif action == "Auditoría acceso App":
    st.header("🔐 Auditoría de acceso a la App")

    only_correctable = st.checkbox(
        "Mostrar solo usuarios corregibles automáticamente",
        value=True
    )

    if st.button("▶ Ejecutar auditoría"):
        with st.spinner("Analizando usuarios..."):
            report = audit_full_users(
                active_instances,
                only_correctable=only_correctable
            )
            st.session_state["audit_report"]=report

        for instance, users in st.session_state["audit_report"].items():
            st.subheader(f"🏢 {instance}")

            if not users:
                st.success("✅ Sin hallazgos")
                continue

            for u in users:
                if "error" in u:
                    st.error(f"🔴 Error: {u['error']}")
                    continue

                badge = "🟢 CORREGIBLE" if u["correctable"] else "🟡 NO CORREGIBLE"

                st.markdown(
                    f"""
                    **👤 {u['name']} ({u['login']})**  
                    {badge}  
                    🔎 {' | '.join(u['issues'])}
                    """
                )

            st.divider()

# ===============================
# ACCIÓN: CORRECCIÓN UNIFICADA
# ===============================
elif action == "Corrección empleados sin usuario":
    st.header("🛠️ Corrección automática unificada")

    if "employee_audit" not in st.session_state:
        st.warning("⚠️ Debes ejecutar primero la auditoría")
    else:
        report = st.session_state["employee_audit"]

        fix_emp = st.checkbox("👷 Crear usuarios faltantes", value=True)
        fix_app = st.checkbox("🔐 Corregir accesos App", value=True)

        confirm = st.checkbox("☑️ Confirmo ejecutar corrección")

        if st.button("🚀 Ejecutar corrección"):
            if not confirm:
                st.error("❌ Debes confirmar la acción")
            else:
                with st.spinner("Aplicando correcciones..."):

                    results_summary = {}

                    # ==========================
                    # FIX EMPLEADOS
                    # ==========================
                    if fix_emp:
                        emp_data = {
                            inst: [
                                r for r in rows
                                if r.get("type") == "EMPLOYEE_NO_USER"
                            ]
                            for inst, rows in report.items()
                        }

                        emp_fix = fix_employee_users(active_instances, emp_data)
                        results_summary["employees"] = emp_fix

                    # ==========================
                    # FIX APP
                    # ==========================
                    if fix_app:
                        app_data = {
                            inst: [
                                r for r in rows
                                if r.get("type") == "APP_ACCESS"
                                and r.get("correctable")
                            ]
                            for inst, rows in report.items()
                        }

                        # 👇 AQUÍ estaba tu error: ahora validamos antes de ejecutar
                        if any(app_data.values()):
                            app_fix = fix_app_access(active_instances, app_data)
                            results_summary["app"] = app_fix
                        else:
                            results_summary["app"] = {}

                st.success("✅ Corrección ejecutada")

                # ==========================
                # RESULTADOS EMPLEADOS
                # ==========================
                if "employees" in results_summary:
                    st.subheader("👷 Resultados creación de usuarios")

                    for inst, logs in results_summary["employees"].items():
                        created = len([l for l in logs if l.get("status") == "CREATED"])
                        errors = len([l for l in logs if l.get("status") == "ERROR"])

                        st.markdown(
                            f"""
                            **🏢 {inst}**
                            - ✅ Creados: {created}
                            - ❌ Errores: {errors}
                            """
                        )

                # ==========================
                # RESULTADOS APP
                # ==========================
                if "app" in results_summary and results_summary["app"]:
                    st.subheader("🔐 Resultados corrección App")

                    for inst, logs in results_summary["app"].items():
                        fixed = len([l for l in logs if l.get("status") == "FIXED"])
                        skipped = len([l for l in logs if l.get("status") == "SKIPPED"])
                        errors = len([l for l in logs if l.get("status") == "ERROR"])

                        st.markdown(
                            f"""
                            **🏢 {inst}**
                            - ✅ Corregidos: {fixed}
                            - ⏭️ Omitidos: {skipped}
                            - ❌ Errores: {errors}
                            """
                        )

# ===============================
# EXPORTAR AUDITORÍA
# ===============================
if action == "Auditoría acceso App" and "audit_report" in st.session_state:
    df_audit = audit_to_dataframe(st.session_state["audit_report"])
    excel_audit = dataframe_to_excel(df_audit, "Auditoria")

    st.download_button(
        label="📥 Descargar auditoría (Excel)",
        data=excel_audit,
        file_name="auditoria_acceso_app.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

# ===============================
# ACCIÓN: AUDITORÍA EMPLEADOS SIN USUARIO
# ===============================
elif action == "Auditoría empleados sin usuario":
    st.header("👷 Auditoría inteligente de empleados y accesos")

    if st.button("▶ Ejecutar auditoría"):
        with st.spinner("Auditando instancias..."):
            report = audit_full_users(active_instances)
            st.session_state["employee_audit"] = report

    if "employee_audit" in st.session_state:
        report = st.session_state["employee_audit"]

        for inst, rows in report.items():
            st.subheader(f"🏢 {inst}")

            if not rows:
                st.success("✅ Sin hallazgos")
                continue

            # ==========================
            # CONTADORES
            # ==========================
            total_emp = len([r for r in rows if r.get("type") == "EMPLOYEE_NO_USER"])
            total_app = len([r for r in rows if r.get("type") == "APP_ACCESS"])

            col1, col2 = st.columns(2)
            col1.metric("👷 Sin usuario", total_emp)
            col2.metric("🔐 Problemas App", total_app)

            st.divider()

            # ==========================
            # DETALLE
            # ==========================
            for r in rows:
                if "error" in r:
                    st.error(f"🔴 {r['error']}")
                    continue

                # ======================
                # EMPLEADO SIN USUARIO
                # ======================
                if r.get("type") == "EMPLOYEE_NO_USER":
                    st.markdown(
                        f"""
                        🔴 **Empleado sin usuario**  
                        👤 {r['name']}  
                        🆔 `{r.get('ref_num')}`  
                        📧 {r.get('email') or 'Sin email'}  
                        🟢 CORREGIBLE
                        """
                    )

                # ======================
                # PROBLEMA APP
                # ======================
                elif r.get("type") == "APP_ACCESS":
                    badge = "🟢 CORREGIBLE" if r["correctable"] else "🟡 NO CORREGIBLE"

                    st.markdown(
                        f"""
                        🔐 **Usuario con problemas de acceso**  
                        👤 {r['name']} ({r['login']})  
                        {badge}  
                        ⚠️ {' | '.join(r['issues'])}
                        """
                    )

            st.divider()

# ===============================
# ACCIÓN: CORRECCIÓN EMPLEADOS SIN USUARIO
# ===============================
elif action == "Corrección empleados sin usuario":
    st.header("🛠️ Corrección de empleados sin usuario")

    if not st.session_state.get("employee_audit"):
        st.warning("⚠️ Debes ejecutar primero la auditoría")
    else:
        confirm = st.checkbox("☑️ Confirmo que deseo aplicar la corrección")

        if st.button("🚀 Ejecutar corrección",key="fix_unificado_btn"):
            if not confirm:
                st.error("❌ Debes confirmar la acción")
            else:
                with st.spinner("Creando usuarios..."):

                    # 🔥 Filtrar solo los corregibles tipo EMPLOYEE
                    filtered_data = {
                        inst: [
                            r for r in rows
                            if r.get("type") == "EMPLOYEE_NO_USER"
                        ]
                        for inst, rows in st.session_state["employee_audit"].items()
                    }

                    fix = fix_employee_users(
                        active_instances,
                        filtered_data
                    )

                st.success("✅ Corrección ejecutada")

                for inst, logs in fix.items():
                    created = len([l for l in logs if l.get("status") == "CREATED"])
                    errors = len([l for l in logs if l.get("status") == "ERROR"])

                    st.markdown(f"""
                    ### 🏢 {inst}
                    - ✅ Usuarios creados: **{created}**
                    - ❌ Errores: **{errors}**
                    """)


# ===============================
# EXPORTAR POST-FIX ACCESO APP
# ===============================
if action == "Auditoría acceso App" and "fix_results" in st.session_state:
    df_fix = fix_to_dataframe(st.session_state["fix_results"])
    excel_fix = dataframe_to_excel(df_fix, "PostFix")

    st.download_button(
        label="📥 Descargar resultado post-fix (Excel)",
        data=excel_fix,
        file_name="resultado_post_fix_app.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

# ===============================
# ACCION INVENTARIO
# ===============================
elif action == "Inventario por almacen":
    import pandas as pd

    st.header("📦 Inventario por ubicación")

    if st.button("▶ Obtener inventario"):
        with st.spinner("Consultando inventario en instancias..."):
            report = get_inventory_report(active_instances)
            st.session_state["inventory_report"] = report

    # ✅ ESTE IF DEBE ESTAR DENTRO DEL ELIF
    if "inventory_report" in st.session_state:
        report = st.session_state["inventory_report"]

        for inst, result in report.items():
            if isinstance(result,dict):
                # nuevo formato
                if result.get("status") != "OK":
                    st.error(result.get("error",result.get("status")))
                    continue
            
                rows = result.get("data",[])
            elif isinstance(result,list):
                #formatoviejo
                rows= result
            else:
                st.error("Formato desconocido")
                continue
            # ==========================
            # VALIDACION
            # ==========================
            if not rows:
                st.warning("sin datos")
                continue
            # ==========================
            # DATAFRAME
            # ==========================
            df = pd.DataFrame(rows)

            # ==========================
            # MÉTRICAS
            # ==========================
            total_valor = df["valor_total"].sum()
            total_qty = df["cantidad"].sum()
            total_productos = df["producto"].nunique()

            col1, col2, col3 = st.columns(3)
            col1.metric("💰 Valor inventario", f"${total_valor:,.0f}")
            col2.metric("📦 Cantidad total", f"{total_qty:,.0f}")
            col3.metric("🧩 Productos únicos", total_productos)

            # ==========================
            # FILTRO
            # ==========================
            ubicaciones = ["Todas"] + sorted(df["ubicacion"].dropna().unique().tolist())

            selected_ubicacion = st.selectbox(
                f"Filtrar por ubicación - {inst}",
                ubicaciones,
                key=f"ubicacion_{inst}"
            )

            df_filtrado = df.copy()

            if selected_ubicacion != "Todas":
                df_filtrado = df_filtrado[df_filtrado["ubicacion"] == selected_ubicacion]

            # ==========================
            # TABLA
            # ==========================
            st.dataframe(
                df_filtrado,
                width='stretch',
                height=400
            )

            # ==========================
            # RESUMEN
            # ==========================
            with st.expander("📊 Resumen por ubicación"):
                if not df_filtrado.empty:
                    resumen = (
                        df_filtrado.groupby("ubicacion")
                        .agg({
                            "cantidad": "sum",
                            "valor_total": "sum"
                        })
                        .reset_index()
                    )

                    st.dataframe(resumen, width='stretch')
                else:
                    st.info("Sin datos para resumen")

            st.divider()


# ===============================
# EXPORTA EXCEL
# ===============================

if action == "Inventario por almacén" and "inventory_report" in st.session_state:
    df = inventory_to_dataframe(st.session_state["inventory_report"])
    excel = dataframe_to_excel(df, "Inventario")

    st.download_button(
        label="📥 Descargar inventario",
        data=excel,
        file_name="inventario.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


# ===============================
# USUARIOS CON CONTRATO INVALIDO
# ===============================
elif action == "Usuarios activos con contrato inválido":
    st.header("🚫 Usuarios activos con contrato inválido")

    # ==========================
    # INIT
    # ==========================
    if "contract_audit" not in st.session_state:
        st.session_state["contract_audit"] = {}

    report = st.session_state.get("contract_audit", {})

    # ==========================
    # AUDITORÍA
    # ==========================
    if st.button("🔍 Ejecutar auditoría", key="audit_contracts"):
        with st.spinner("Analizando contratos..."):
            report = audit_users_with_invalid_contract(active_instances)
            st.session_state["contract_audit"] = report

    # refrescar
    report = st.session_state.get("contract_audit", {})

    # ==========================
    # VALIDACIÓN
    # ==========================
    if not report:
        st.info("Ejecuta primero la auditoría")
        st.stop()

    # ==========================
    # 📊 RESUMEN VISUAL
    # ==========================
    summary = build_department_summary(report)

    st.subheader("📊 Distribución por departamento")

    total_users = sum(len(v) for v in report.values())
    total_operativo = sum(v["OPERATIVO"] for v in summary.values())
    total_admin = sum(v["ADMINISTRATIVO"] for v in summary.values())

    col1, col2, col3 = st.columns(3)
    col1.metric("👥 Usuarios afectados", total_users)
    col2.metric("👷 Operativos", total_operativo)
    col3.metric("🏢 Administrativos", total_admin)

    df_chart = pd.DataFrame({
        "Departamento": ["Operativo", "Administrativo"],
        "Cantidad": [total_operativo, total_admin]
    })

    st.bar_chart(df_chart.set_index("Departamento"))

    st.divider()

    # ==========================
    # 📋 TABLA COMPACTA
    # ==========================
    flat_data = []

    for inst, rows in report.items():
        for r in rows:
            if "error" in r:
                continue

            flat_data.append({
                "Instancia": inst,
                "Usuario": r["name"],
                "Login": r["login"],
                "Contrato": r["contract_state"],
                "Departamento": r.get("department", "N/A")
            })

    df = pd.DataFrame(flat_data)

    if not df.empty:
        st.subheader("📋 Vista resumida")
        st.dataframe(df, width='stretch', height=300)

    st.divider()
# ==========================
# 🎯 FILTRO POR DEPARTAMENTO
# ==========================
    st.subheader("🎯 Filtro de ejecución")

    dept_filter = st.selectbox(
        "Selecciona el grupo a afectar",
        ["TODOS", "OPERATIVO", "ADMINISTRATIVO"]
    )

    # 🔥 función para filtrar
    def filter_report_by_department(report, dept_filter):
        if dept_filter == "TODOS":
            return report

        filtered = {}

        for inst, rows in report.items():
            filtered_rows = []

            for r in rows:
                if "error" in r:
                    continue

                dept = r.get("department", "").upper()

                if dept_filter == "OPERATIVO" and "OPERATIVO" in dept:
                    filtered_rows.append(r)

                elif dept_filter == "ADMINISTRATIVO" and "ADMIN" in dept:
                    filtered_rows.append(r)

            filtered[inst] = filtered_rows

        return filtered

# aplicar filtro
    filtered_report = filter_report_by_department(report, dept_filter)

# preview rápido
    total_filtered = sum(len(v) for v in filtered_report.values())
    st.info(f"Usuarios que serán afectados: {total_filtered}")

    if total_filtered == 0:
        st.warning("⚠️ No hay usuarios para ejecutar con este filtro")
        st.stop()
    # ==========================
    # ⚡ ACCIONES MASIVAS
    # ==========================
    st.subheader("⚡ Acciones rápidas")

    confirm = st.checkbox("☑️ Confirmo ejecutar acción")

    col1, col2 = st.columns(2)

    # 🔴 DESACTIVAR
    if col1.button("🔴 Desactivar todos", key="disable_all"):
        if not confirm:
            st.error("Debes confirmar")
        else:
            with st.spinner("Desactivando usuarios..."):
                fix = disable_users_with_invalid_contract(
                    active_instances,
                    filtered_report
                )

            st.success("✅ Usuarios desactivados")

            for inst, logs in fix.items():
                disabled = len([l for l in logs if l.get("status") == "DISABLED"])
                errors = len([l for l in logs if l.get("status") == "ERROR"])

                st.markdown(f"""
                **🏢 {inst}**
                - 🔴 Desactivados: {disabled}
                - ❌ Errores: {errors}
                """)

    # 🟡 PORTAL
    if col2.button("🟡 Pasar todos a Portal", key="portal_all"):
        if not confirm:
            st.error("Debes confirmar")
        else:
            with st.spinner("Actualizando permisos..."):
                fix = set_users_portal(
                    active_instances,
                    filtered_report
                )

            st.success("✅ Usuarios convertidos a portal")

    st.divider()

    # ==========================
    # EXPORT
    # ==========================
    df_export = audit_to_dataframe(report)
    excel = dataframe_to_excel(df_export, "UsuariosContrato")

    st.download_button(
        "📥 Descargar auditoría",
        data=excel,
        file_name="usuarios_contrato.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

# =========================================================
# ACCIÓN
# =========================================================
elif action == "Sincronización acceso APP empleados":

    import xmlrpc.client

    st.header("📱 Sincronización APP empleados")

    # =====================================================
    # VALIDAR INSTANCIAS
    # =====================================================
    if not active_instances:

        st.warning(
            "⚠️ Debes seleccionar al menos una instancia"
        )

    else:

        # =================================================
        # CONFIG
        # =================================================
        preview_mode = st.checkbox(
            "👀 Ejecutar preview",
            value=True
        )

        create_new_users = st.checkbox(
            "👤 Crear usuarios faltantes",
            value=False
        )

        st.divider()

        # =================================================
        # PROYECTOS
        # =================================================
        st.subheader("📂 Proyecto")

        selected_project_id = None

        all_projects = []

        # =================================================
        # INSTANCIAS
        # =================================================
        for inst in active_instances:

            try:

                common = xmlrpc.client.ServerProxy(
                    f"{inst['url']}/xmlrpc/2/common"
                )

                uid = common.authenticate(
                    inst["db"],
                    inst["user"],
                    inst["password"],
                    {}
                )

                if not uid:
                    continue

                models = xmlrpc.client.ServerProxy(
                    f"{inst['url']}/xmlrpc/2/object"
                )

                # =========================================
                # PROGRAMACIONES
                # =========================================
                prog_ids = models.execute_kw(
                    inst["db"],
                    uid,
                    inst["password"],
                    "hr.roster.programacion",
                    "search",
                    [[]],
                    {
                        "limit": 100000
                    }
                )

                if not prog_ids:
                    continue

                programaciones = models.execute_kw(
                    inst["db"],
                    uid,
                    inst["password"],
                    "hr.roster.programacion",
                    "read",
                    [prog_ids],
                    {
                        "fields": [
                            "cliente_contract_id"
                        ]
                    }
                )

                # =========================================
                # EXTRAER PROYECTOS
                # =========================================
                for prog in programaciones:

                    if not prog.get(
                        "cliente_contract_id"
                    ):
                        continue

                    project_id = prog[
                        "cliente_contract_id"
                    ][0]

                    project_name = prog[
                        "cliente_contract_id"
                    ][1]

                    all_projects.append({
                        "instance": inst["name"],
                        "id": project_id,
                        "name": project_name
                    })

            except Exception as e:

                st.error(
                    f"""
                    Error cargando proyectos:

                    {e}
                    """
                )

        # =================================================
        # ELIMINAR DUPLICADOS
        # =================================================
        unique_projects = {}

        for p in all_projects:

            key = (
                f"{p['instance']} | "
                f"{p['name']}"
            )

            unique_projects[key] = p

        # =================================================
        # ORDENAR
        # =================================================
        ordered_projects = dict(
            sorted(
                unique_projects.items(),
                key=lambda x: x[0]
            )
        )

        # =================================================
        # OPTIONS
        # =================================================
        project_options = {
            "TODOS": None
        }

        for key, value in ordered_projects.items():

            project_options[key] = value

        # =================================================
        # SELECTBOX
        # =================================================
        selected_label = st.selectbox(
            "Proyecto",
            options=list(project_options.keys())
        )

        # =================================================
        # SELECCIÓN
        # =================================================
        if selected_label != "TODOS":

            selected_project = project_options[
                selected_label
            ]

            selected_project_id = selected_project[
                "id"
            ]

            st.success(
                f"""
                📂 Proyecto:
                {selected_project['name']}

                🏢 Instancia:
                {selected_project['instance']}
                """
            )

        st.divider()

        # =================================================
        # PERMISOS
        # =================================================
        st.subheader("🔐 Permisos APP")

        permissions_map = {
            "app_novedades": "📝 Novedades",
            "app_adicionales": "➕ Adicionales",
            "app_enrolamiento": "📷 Enrolamiento",
            "app_minuta": "📒 Minuta",
            "app_ausencias": "🚫 Ausencias",
            "app_empleados": "👥 Empleados",
            "app_multi_register": "📍 Multi registro",
            "app_forms": "📄 Forms",
            "app_reports": "📊 Reports",
            "app_schedule": "📅 Programación",
            "app_place_roster_job": "🏢 Puestos",
            "app_allowed_devices": "📱 Dispositivos"
        }

        allowed_permissions = []

        cols = st.columns(3)

        idx = 0

        for field, label in permissions_map.items():

            checked = cols[
                idx % 3
            ].checkbox(
                label,
                value=False
            )

            if checked:
                allowed_permissions.append(field)

            idx += 1

        st.divider()

        # =================================================
        # CONFIRM
        # =================================================
        confirm = st.checkbox(
            "☑️ Confirmo ejecutar"
        )

        # =================================================
        # BOTÓN
        # =================================================
        if st.button(
            "🚀 Ejecutar sincronización",
            use_container_width=True
        ):

            if not confirm:

                st.error(
                    "❌ Debes confirmar"
                )

            else:

                with st.spinner(
                    "Sincronizando..."
                ):

                    results = sync_employee_app_access(
                        instances=active_instances,
                        preview=preview_mode,
                        create_users=create_new_users,
                        selected_project_id=selected_project_id,
                        allowed_permissions=allowed_permissions
                    )

                st.success(
                    "✅ Finalizado"
                )

                # =========================================
                # RESUMEN
                # =========================================
                total_found = 0
                total_create = 0
                total_update = 0
                total_ok = 0
                total_errors = 0

                for key, data in results.items():

                    if not key.endswith(
                        "_summary"
                    ):
                        continue

                    total_found += data.get(
                        "employees_found",
                        0
                    )

                    total_create += data.get(
                        "to_create",
                        0
                    )

                    total_update += data.get(
                        "to_update",
                        0
                    )

                    total_ok += data.get(
                        "already_ok",
                        0
                    )

                    total_errors += data.get(
                        "errors",
                        0
                    )

                c1, c2, c3, c4, c5 = st.columns(5)

                c1.metric(
                    "👥 Empleados",
                    total_found
                )

                c2.metric(
                    "👤 Crear",
                    total_create
                )

                c3.metric(
                    "🔄 Actualizar",
                    total_update
                )

                c4.metric(
                    "✅ Correctos",
                    total_ok
                )

                c5.metric(
                    "❌ Errores",
                    total_errors
                )

                st.divider()

                # =========================================
                # LOGS
                # =========================================
                for inst, logs in results.items():

                    if inst.endswith(
                        "_summary"
                    ):
                        continue

                    st.subheader(
                        f"🏢 {inst}"
                    )

                    for log in logs:

                        st.write(log)

                    st.divider()

# ===============================                
# FOOTER
# ===============================
st.divider()
st.caption("Centro de Control Pro · Gestión Odoo Multi-instancia")


