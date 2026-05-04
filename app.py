"""
3D Printing - App de gestión
Emprendimiento de Emir Fornillo
Versión con Supabase (base de datos online)
"""

import streamlit as st
from datetime import datetime
from supabase import create_client, Client
import base64

# ============================================================
# CONFIGURACIÓN GENERAL
# ============================================================

st.set_page_config(
    page_title="3D Printing - Emir Fornillo",
    page_icon="🖨️",
    layout="wide",
)

# ============================================================
# CONEXIÓN A SUPABASE
# ============================================================

# Las credenciales se leen desde los "secrets" de Streamlit (más seguro).
# Para correr localmente, también se pueden poner directo acá como fallback.

try:
    SUPABASE_URL = st.secrets["SUPABASE_URL"]
    SUPABASE_KEY = st.secrets["SUPABASE_KEY"]
except (KeyError, FileNotFoundError):
    # Fallback para correr localmente sin secrets configurados
    SUPABASE_URL = "https://exnbsnloarrjkjobfoou.supabase.co"
    SUPABASE_KEY = "sb_publishable_yIff_XceHguZWwS5vrvNqg_rbHNZoh5"


@st.cache_resource
def get_supabase() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_KEY)


sb = get_supabase()


# ============================================================
# FUNCIONES AUXILIARES
# ============================================================

def imagen_a_base64(uploaded_file):
    """Convierte una imagen subida a string base64 (data URL) para guardar en DB."""
    if uploaded_file is None:
        return None
    bytes_data = uploaded_file.read()
    b64 = base64.b64encode(bytes_data).decode()
    mime = uploaded_file.type or "image/png"
    return f"data:{mime};base64,{b64}"


# ============================================================
# SIDEBAR (NAVEGACIÓN)
# ============================================================

st.sidebar.title("🖨️ 3D Printing")
st.sidebar.caption("Emprendimiento de Emir Fornillo")

pagina = st.sidebar.radio(
    "Menú",
    [
        "🏠 Inicio",
        "📋 Resultados de impresión",
        "🔧 Problemas y soluciones",
        "🛒 Tienda",
        "⚙️ Administrar productos",
    ],
)

st.sidebar.markdown("---")
st.sidebar.success("☁️ Conectado a Supabase")


# ============================================================
# PÁGINA: INICIO
# ============================================================

if pagina == "🏠 Inicio":
    st.title("🖨️ 3D Printing")
    st.subheader("Emprendimiento de Emir Fornillo")

    st.markdown("""
    Bienvenido a la plataforma de gestión del emprendimiento.
    Acá podés:
    
    - 📋 **Documentar resultados de impresión**: registrá cada pieza, material, tiempos y resultado.
    - 🔧 **Documentar problemas y soluciones**: armá una base de conocimiento con los errores y cómo se resolvieron.
    - 🛒 **Vender productos 3D**: mostrá tus piezas a la venta con foto, descripción y precio.
    """)

    try:
        total_imp = sb.table("impresiones").select("id", count="exact").execute().count or 0
        total_prob = sb.table("problemas").select("id", count="exact").execute().count or 0
        total_prod = sb.table("productos").select("id", count="exact").eq("disponible", 1).execute().count or 0

        col1, col2, col3 = st.columns(3)
        col1.metric("Impresiones registradas", total_imp)
        col2.metric("Problemas documentados", total_prob)
        col3.metric("Productos a la venta", total_prod)
    except Exception as e:
        st.error(f"Error al conectar con la base de datos: {e}")


# ============================================================
# PÁGINA: RESULTADOS DE IMPRESIÓN
# ============================================================

elif pagina == "📋 Resultados de impresión":
    st.title("📋 Resultados de impresión")

    tab_nuevo, tab_historial = st.tabs(["➕ Nueva impresión", "📚 Historial"])

    with tab_nuevo:
        st.subheader("Registrar una nueva impresión")

        with st.form("form_impresion", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                nombre = st.text_input("Nombre de la pieza *")
                material = st.selectbox("Material", ["PLA", "ABS", "PETG", "TPU", "Resina", "Otro"])
                tiempo = st.number_input("Tiempo (horas)", min_value=0.0, step=0.5)
            with col2:
                temperatura = st.number_input("Temperatura (°C)", min_value=0, max_value=300, value=200)
                velocidad = st.number_input("Velocidad (mm/s)", min_value=0, max_value=300, value=50)
                resultado = st.selectbox("Resultado", ["✅ Exitoso", "⚠️ Con defectos", "❌ Fallido"])

            notas = st.text_area("Notas / observaciones")
            imagen = st.file_uploader("Foto de la pieza (opcional)", type=["jpg", "jpeg", "png"])

            submitted = st.form_submit_button("💾 Guardar impresión")

            if submitted:
                if not nombre.strip():
                    st.error("El nombre de la pieza es obligatorio.")
                else:
                    try:
                        sb.table("impresiones").insert({
                            "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            "nombre": nombre,
                            "material": material,
                            "tiempo_horas": tiempo,
                            "temperatura": temperatura,
                            "velocidad": velocidad,
                            "resultado": resultado,
                            "notas": notas,
                            "imagen_url": imagen_a_base64(imagen),
                        }).execute()
                        st.success(f"✅ Impresión '{nombre}' guardada correctamente.")
                    except Exception as e:
                        st.error(f"Error: {e}")

    with tab_historial:
        st.subheader("Historial de impresiones")

        filtro = st.selectbox("Filtrar por resultado",
                              ["Todos", "✅ Exitoso", "⚠️ Con defectos", "❌ Fallido"])

        try:
            query = sb.table("impresiones").select("*").order("id", desc=True)
            if filtro != "Todos":
                query = query.eq("resultado", filtro)
            rows = query.execute().data
        except Exception as e:
            st.error(f"Error: {e}")
            rows = []

        if not rows:
            st.info("Todavía no hay impresiones registradas.")
        else:
            for row in rows:
                with st.expander(f"{row['resultado']} — {row['nombre']} ({row['fecha']})"):
                    col1, col2 = st.columns([1, 2])
                    with col1:
                        if row.get("imagen_url"):
                            st.image(row["imagen_url"], use_container_width=True)
                        else:
                            st.caption("Sin foto")
                    with col2:
                        st.write(f"**Material:** {row['material']}")
                        st.write(f"**Tiempo:** {row['tiempo_horas']} hs")
                        st.write(f"**Temperatura:** {row['temperatura']} °C")
                        st.write(f"**Velocidad:** {row['velocidad']} mm/s")
                        if row.get("notas"):
                            st.write(f"**Notas:** {row['notas']}")
                        if st.button("🗑️ Eliminar", key=f"del_imp_{row['id']}"):
                            sb.table("impresiones").delete().eq("id", row["id"]).execute()
                            st.rerun()


# ============================================================
# PÁGINA: PROBLEMAS Y SOLUCIONES
# ============================================================

elif pagina == "🔧 Problemas y soluciones":
    st.title("🔧 Problemas y soluciones")

    tab_nuevo, tab_lista = st.tabs(["➕ Nuevo registro", "📚 Base de conocimiento"])

    with tab_nuevo:
        st.subheader("Registrar un problema y su solución")

        with st.form("form_problema", clear_on_submit=True):
            categoria = st.selectbox("Categoría",
                                      ["Adhesión a la cama", "Warping", "Stringing",
                                       "Subextrusión", "Sobreextrusión", "Capas mal pegadas",
                                       "Atasco de filamento", "Calibración", "Software", "Otro"])
            problema = st.text_area("Descripción del problema *")
            causa = st.text_area("Causa identificada")
            solucion = st.text_area("Solución aplicada *")

            submitted = st.form_submit_button("💾 Guardar")

            if submitted:
                if not problema.strip() or not solucion.strip():
                    st.error("El problema y la solución son obligatorios.")
                else:
                    try:
                        sb.table("problemas").insert({
                            "fecha": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            "categoria": categoria,
                            "problema": problema,
                            "causa": causa,
                            "solucion": solucion,
                        }).execute()
                        st.success("✅ Registro guardado.")
                    except Exception as e:
                        st.error(f"Error: {e}")

    with tab_lista:
        st.subheader("Base de conocimiento")

        busqueda = st.text_input("🔎 Buscar palabra clave")

        try:
            if busqueda:
                rows = sb.table("problemas").select("*").or_(
                    f"problema.ilike.%{busqueda}%,solucion.ilike.%{busqueda}%,categoria.ilike.%{busqueda}%"
                ).order("id", desc=True).execute().data
            else:
                rows = sb.table("problemas").select("*").order("id", desc=True).execute().data
        except Exception as e:
            st.error(f"Error: {e}")
            rows = []

        if not rows:
            st.info("Todavía no hay registros.")
        else:
            for row in rows:
                with st.expander(f"🏷️ {row['categoria']} — {row['problema'][:60]}..."):
                    st.caption(f"Registrado el {row['fecha']}")
                    st.markdown(f"**🔴 Problema:** {row['problema']}")
                    if row.get("causa"):
                        st.markdown(f"**🔍 Causa:** {row['causa']}")
                    st.markdown(f"**🟢 Solución:** {row['solucion']}")
                    if st.button("🗑️ Eliminar", key=f"del_prob_{row['id']}"):
                        sb.table("problemas").delete().eq("id", row["id"]).execute()
                        st.rerun()


# ============================================================
# PÁGINA: TIENDA (vista pública)
# ============================================================

elif pagina == "🛒 Tienda":
    st.title("🛒 Tienda — 3D Printing")
    st.caption("Productos hechos a mano por Emir Fornillo")

    try:
        productos = sb.table("productos").select("*").eq("disponible", 1).gt("stock", 0).order("id", desc=True).execute().data
    except Exception as e:
        st.error(f"Error: {e}")
        productos = []

    if not productos:
        st.info("Todavía no hay productos cargados. Andá a 'Administrar productos' para agregar.")
    else:
        cols = st.columns(3)
        for i, prod in enumerate(productos):
            with cols[i % 3]:
                with st.container(border=True):
                    if prod.get("imagen_url"):
                        st.image(prod["imagen_url"], use_container_width=True)
                    st.subheader(prod["nombre"])
                    st.write(prod.get("descripcion", ""))
                    st.markdown(f"### 💲 {prod['precio']:,.2f}")
                    st.caption(f"Stock disponible: {prod['stock']}")
                    if st.button(f"🛒 Quiero comprarlo", key=f"buy_{prod['id']}"):
                        st.success(f"¡Pedido de '{prod['nombre']}' anotado! Contactá a Emir para coordinar la entrega.")


# ============================================================
# PÁGINA: ADMINISTRAR PRODUCTOS
# ============================================================

elif pagina == "⚙️ Administrar productos":
    st.title("⚙️ Administrar productos")

    tab_nuevo, tab_lista = st.tabs(["➕ Nuevo producto", "📦 Productos cargados"])

    with tab_nuevo:
        st.subheader("Agregar un producto a la tienda")

        with st.form("form_producto", clear_on_submit=True):
            nombre = st.text_input("Nombre del producto *")
            descripcion = st.text_area("Descripción")
            col1, col2 = st.columns(2)
            with col1:
                precio = st.number_input("Precio ($)", min_value=0.0, step=100.0)
            with col2:
                stock = st.number_input("Stock", min_value=0, step=1, value=1)
            imagen = st.file_uploader("Foto del producto", type=["jpg", "jpeg", "png"])

            submitted = st.form_submit_button("💾 Guardar producto")

            if submitted:
                if not nombre.strip():
                    st.error("El nombre del producto es obligatorio.")
                else:
                    try:
                        sb.table("productos").insert({
                            "nombre": nombre,
                            "descripcion": descripcion,
                            "precio": precio,
                            "stock": stock,
                            "disponible": 1,
                            "imagen_url": imagen_a_base64(imagen),
                        }).execute()
                        st.success(f"✅ Producto '{nombre}' agregado.")
                    except Exception as e:
                        st.error(f"Error: {e}")

    with tab_lista:
        st.subheader("Productos cargados")

        try:
            rows = sb.table("productos").select("*").order("id", desc=True).execute().data
        except Exception as e:
            st.error(f"Error: {e}")
            rows = []

        if not rows:
            st.info("Todavía no cargaste productos.")
        else:
            for row in rows:
                estado = "🟢 Visible" if row["disponible"] else "🔴 Oculto"
                with st.expander(f"{estado} — {row['nombre']} (${row['precio']:,.2f}) — Stock: {row['stock']}"):
                    col1, col2 = st.columns([1, 2])
                    with col1:
                        if row.get("imagen_url"):
                            st.image(row["imagen_url"], use_container_width=True)
                    with col2:
                        st.write(row.get("descripcion", ""))
                        col_a, col_b, col_c = st.columns(3)
                        with col_a:
                            if row["disponible"]:
                                if st.button("👁️ Ocultar", key=f"hide_{row['id']}"):
                                    sb.table("productos").update({"disponible": 0}).eq("id", row["id"]).execute()
                                    st.rerun()
                            else:
                                if st.button("👁️ Mostrar", key=f"show_{row['id']}"):
                                    sb.table("productos").update({"disponible": 1}).eq("id", row["id"]).execute()
                                    st.rerun()
                        with col_b:
                            nuevo_stock = st.number_input("Stock", min_value=0, value=row["stock"],
                                                           key=f"stock_{row['id']}")
                            if nuevo_stock != row["stock"]:
                                sb.table("productos").update({"stock": nuevo_stock}).eq("id", row["id"]).execute()
                                st.rerun()
                        with col_c:
                            if st.button("🗑️ Eliminar", key=f"del_prod_{row['id']}"):
                                sb.table("productos").delete().eq("id", row["id"]).execute()
                                st.rerun()
