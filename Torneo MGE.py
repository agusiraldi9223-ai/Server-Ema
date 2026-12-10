import os
import json
import re
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.io as pio
import copy
# --- 1. CONFIGURACIÓN Y ESTILOS MODERNOS (F1/Motorsport TV Style) ---
st.set_page_config(page_title="Campeonato TC", layout="wide")

pio.templates.default = "plotly_dark"

st.markdown("""
    <style>
    /* Fondo general de la página blanco */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 95% !important;
    }
    
    .stApp {
        background-color: #ffffff;
        color: #111827;
    }
    
    /* Títulos principales fuera de contenedores en tono oscuro */
    h1, h2, h3 {
        color: #111827 !important;
    }
    
    [data-testid="stSidebar"] { 
        background-color: #121620; 
        border-right: 1px solid #1f293d;
    }
    
    /* Textos del sidebar en blanco brillante */
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3, [data-testid="stSidebar"] span, [data-testid="stSidebar"] p {
        color: #ffffff !important;
    }

    /* Botonera moderna estilo tarjeta en sidebar */
    div.stButton > button {
        width: 100%;
        background-color: #1a2233;
        color: #ffffff;
        border: 1px solid #2d3b55;
        border-radius: 8px;
        padding: 12px;
        font-weight: 600;
        text-align: left;
        transition: all 0.3s ease;
        margin-bottom: 6px;
    }
    div.stButton > button:hover {
        background-color: #e10600;
        border-color: #e10600;
        color: #ffffff;
        box-shadow: 0 4px 12px rgba(225, 6, 0, 0.4);
    }
    
    /* Selectores y campos de entrada en la barra lateral */
    section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] {
        background-color: #1a2233;
        color: #ffffff;
        border-color: #2d3b55;
    }
    
    /* Subida de archivos (Uploader) en la sidebar */
    section[data-testid="stSidebar"] [data-testid="stFileUploader"] {
        background-color: #1a2233;
        border: 1px dashed #2d3b55;
        border-radius: 8px;
        padding: 10px;
    }
    </style>
""", unsafe_allow_html=True)

st.title("📊 Campeonato TC")

# ==========================================
# 2. MENÚ LATERAL CON BOTONES NATIVOS
# ==========================================
st.sidebar.markdown("## 🏁 Campeonato TC")
st.sidebar.markdown("##### Campeonato Interno")
st.sidebar.markdown("---")

if 'pagina_activa' not in st.session_state:
    st.session_state['pagina_activa'] = "Resumen General"

if st.sidebar.button("📊 Resumen General", use_container_width=True):
    st.session_state['pagina_activa'] = "Resumen General"
    st.rerun()
if st.sidebar.button("⏱️ Comparativa de Tiempos", use_container_width=True):
    st.session_state['pagina_activa'] = "Comparativa de Tiempos"
    st.rerun()
if st.sidebar.button("⚖️ Lastre", use_container_width=True):
    st.session_state['pagina_activa'] = "Lastre"
    st.rerun()
if st.sidebar.button("⚔️ Duelo H2H", use_container_width=True):
    st.session_state['pagina_activa'] = "Duelo H2H"
    st.rerun()
if st.sidebar.button("🎮 Simulador de Campeonato", use_container_width=True):
    st.session_state['pagina_activa'] = "Simulador de Campeonato"
    st.rerun()
if st.sidebar.button("📈 Estadísticas", use_container_width=True):
    st.session_state['pagina_activa'] = "Estadísticas"
    st.rerun()
if st.sidebar.button("📈 Perfil de Circuitos", use_container_width=True):
    st.session_state['pagina_activa'] = "Perfil de Circuitos"
    st.rerun()
if st.sidebar.button("⚔️ Premios Especiales", use_container_width=True):
    st.session_state['pagina_activa'] = "⚔️ Premios Especiales"
    st.rerun()
seccion_menu = st.session_state['pagina_activa']

# Obtiene la ruta absoluta de la carpeta donde se encuentra este archivo de script
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Apunta directamente a la raíz de tu proyecto donde ya subiste los archivos
CARPETA_DATOS = BASE_DIR
CARPETA_VUELTAS = BASE_DIR # O dejar CARPETA_DATOS si están todos juntos

if not os.path.exists(CARPETA_VUELTAS):
    os.makedirs(CARPETA_VUELTAS)

def convertir_ms_a_minutos(ms):
    if not ms or ms <= 0:
        return "-"
    total_segundos = ms // 1000
    milisegundos = ms % 1000
    minutos = total_segundos // 60
    segundos = total_segundos % 60
    return f"{minutos:02d}:{segundos:02d},{milisegundos:03d}"

def limpiar_nombre_circuito(nombre_archivo):
    nombre = nombre_archivo.rsplit('.', 1)[0]
    # Remueve números iniciales y espacios/guiones (ej: "01", "02 - ")
    nombre = re.sub(r'^\d+[\s\-_]*', '', nombre)
    nombre = nombre.replace("_", " ").replace("-", " ")
    palabras_a_remover = ["clasificacion", "clasificación", "quali", "sprint", "carrera", "race", "vueltas"]
    for palabra in palabras_a_remover:
        nombre = re.sub(rf'\b{palabra}\b', '', nombre, flags=re.IGNORECASE)
    nombre = re.sub(r'\b[qsr]\b', '', nombre, flags=re.IGNORECASE)
    return nombre.strip() if nombre.strip() else nombre_archivo.rsplit('.', 1)[0]

PUNTOS_CARRERA = {1: 30, 2: 24, 3: 19, 4: 15, 5: 12, 6: 10, 7: 8, 8: 6, 9: 5, 10: 4, 11: 2, 12: 1}
PUNTOS_SPRINT = {1: 8, 2: 7, 3: 6, 4: 5, 5: 4, 6: 3, 7: 2, 8: 1}
PTS_POLE = 3
PTS_FL = 1

CAR_MODEL_MAPPING = {
    "tc2026_bmw_argsig": "BMW",
    "asm_m42026": "BMW",
    "bmw": "BMW",
    "m4": "BMW",
    "tc2026_chevrolet_argsig": "Chevrolet",
    "asm_camaro2026": "Camaro",
    "camaro": "Camaro",
    "chevrolet": "Chevrolet",
    "tc2026_ford_argsig": "Ford",
    "asm_mustang2026": "Mustang",
    "mustang": "Mustang",
    "ford": "Ford",
    "tc2026_dodge_argsig": "Dodge",
    "asm_challenger2026": "Challenger",
    "challenger": "Challenger",
    "dodge": "Dodge",
    "tc2026_torino_argsig": "Torino",
    "asm_torino2026": "Torino",
    "torino": "Torino",
    "tc2026_mercedes_argsig": "Mercedes",
    "asm_mercedes2026": "Mercedes",
    "mercedes": "Mercedes",
    "cle53": "Mercedes",
    "tc2026_toyota_argsig": "Toyota",
    "asm_camry2026": "Camry",
    "camry": "Camry",
    "toyota": "Toyota",
}

def obtener_modelo_legible(raw_model, nombre_piloto=""):
    if not raw_model:
        return "Sin auto"
    texto = str(raw_model).strip().lower()
    if texto in CAR_MODEL_MAPPING:
        return CAR_MODEL_MAPPING[texto]
    for clave, marca in CAR_MODEL_MAPPING.items():
        if clave in texto:
            return marca
    return str(raw_model).strip()
    
# --- UNIFICACIÓN MANUAL Y EXPLÍCITA DE PILOTOS ---
# Izquierda (clave): variante exacta en minúsculas (sin tildes ni espacios extra)
# Derecha (valor): nombre oficial que querés ver en TODAS las tablas y gráficos
# ⚠️ Agregá solo casos 100% confirmados. Si hay distintos "Fede", separalos acá.
MAPA_PILOTOS_MANUAL = {
    "alan245": "Alan Lasserre",
    "alan lasserre": "Alan Lasserre",
    "player": "juanchii",
    "rubdri": "Rubdri",
    # "variante exacta": "Nombre Oficial",
}

def unificar_piloto_manual(nombre_raw):
    if not nombre_raw:
        return ""
    limpio = str(nombre_raw).strip()
    clave = " ".join(limpio.lower().split())
    return MAPA_PILOTOS_MANUAL.get(clave, limpio)
# ==========================================
# 3. PANEL DE ADMINISTRACIÓN Y CARGA PROTEGIDA
# ==========================================
st.sidebar.divider()
st.sidebar.subheader("🔒 Panel de Administración")

if "admin_autenticado" not in st.session_state:
    st.session_state["admin_autenticado"] = False

if not st.session_state["admin_autenticado"]:
    password_input = st.sidebar.text_input("Contraseña de Admin", type="password")
    if st.sidebar.button("Ingresar"):
        clave_correcta = st.secrets.get("ADMIN_PASSWORD", "1234")
        if password_input == clave_correcta:
            st.session_state["admin_autenticado"] = True
            st.sidebar.success("¡Acceso concedido!")
            st.rerun()
        else:
            st.sidebar.error("Contraseña incorrecta")
else:
    st.sidebar.success("Modo Administrador Activo")
    if st.sidebar.button("Cerrar Sesión"):
        st.session_state["admin_autenticado"] = False
        st.rerun()

    st.sidebar.subheader("📁 Subir Nuevos Archivos")
    archivos_subidos = st.sidebar.file_uploader(
        "Sube archivos JSON (Clasificacion, Sprint, Carrera, Vueltas)",
        type=["json"],
        accept_multiple_files=True
    )

    if archivos_subidos:
        for archivo in archivos_subidos:
            nombre_lower = archivo.name.lower()
            if "vueltas" in nombre_lower:
                ruta_archivo = os.path.join(CARPETA_VUELTAS, archivo.name)
            else:
                ruta_archivo = os.path.join(CARPETA_DATOS, archivo.name)
                
            with open(ruta_archivo, "wb") as f:
                f.write(archivo.getbuffer())
                
        st.sidebar.success("¡Archivos guardados correctamente!")
        st.rerun()

archivos_datos = [os.path.join(CARPETA_DATOS, f) for f in os.listdir(CARPETA_DATOS) if f.endswith(".json")]
archivos_v = [os.path.join(CARPETA_VUELTAS, f) for f in os.listdir(CARPETA_VUELTAS) if f.endswith(".json")]

archivos_existentes = [os.path.basename(f) for f in archivos_datos + archivos_v]

if st.session_state["admin_autenticado"] and archivos_existentes:
    st.sidebar.markdown("---")
    st.sidebar.subheader("🗑️ Eliminar Archivos Previos")
    archivo_a_borrar = st.sidebar.selectbox("Selecciona archivo a borrar:", archivos_existentes, key="borrar_file")
    if st.sidebar.button("Eliminar archivo seleccionado"):
        ruta_a_borrar_datos = os.path.join(CARPETA_DATOS, archivo_a_borrar)
        ruta_a_borrar_vueltas = os.path.join(CARPETA_VUELTAS, archivo_a_borrar)
        
        if os.path.exists(ruta_a_borrar_datos):
            os.remove(ruta_a_borrar_datos)
        elif os.path.exists(ruta_a_borrar_vueltas):
            os.remove(ruta_a_borrar_vueltas)
            
        st.sidebar.success(f"Eliminado: {archivo_a_borrar}")
        st.rerun()

# Inicializamos df_global vacío o con las columnas correctas por defecto
df_global = pd.DataFrame(columns=["Fecha", "Circuito", "Piloto", "Auto", "Vueltas", "_Tiempo_ms", "Posición", "Puntos", "Tipo"])


archivos_json = [f for f in os.listdir(CARPETA_DATOS) if f.endswith(".json")]
archivos_json.sort()

if archivos_json:
    circuitos = {}
    for arj in archivos_json:
        circuito = limpiar_nombre_circuito(arj)
        if circuito not in circuitos:
            circuitos[circuito] = []
        circuitos[circuito].append(os.path.join(CARPETA_DATOS, arj))
        
    todos_los_resultados = []
    datos_comparativa_tiempos = {}
    datos_h2h_sesiones = {}
    pilotos_detectados = set()

    for circuito, rutas in circuitos.items():
        archivo_quali = None
        archivo_sprint = None
        archivo_carrera = None
        
        for ruta in rutas:
            nombre_archivo_lower = os.path.basename(ruta).lower()
            
            # Detección precisa adaptada a tus nombres de archivos actuales
            if "clasificacion" in nombre_archivo_lower or "clasificación" in nombre_archivo_lower or "quali" in nombre_archivo_lower:
                archivo_quali = ruta
            elif "sprint" in nombre_archivo_lower:
                archivo_sprint = ruta
            else:
                # Todo lo que no sea quali o sprint (como 'Balcarce.json' o 'San Luis.json') se asigna a carrera
                archivo_carrera = ruta

        if circuito not in datos_comparativa_tiempos:
            datos_comparativa_tiempos[circuito] = {}
        if circuito not in datos_h2h_sesiones:
            datos_h2h_sesiones[circuito] = {}

        poleman = None
        lista_q = []
        if archivo_quali:
            try:
                with open(archivo_quali, "r", encoding="utf-8") as f:
                    datos_q = json.load(f)
                car_models_by_id = {car.get('CarId'): car.get('Model') for car in datos_q.get('Cars', []) if 'CarId' in car and 'Model' in car}
                res_q = datos_q.get("Result", []) or datos_q.get("Leaderboard", []) or datos_q.get("Cars", [])
                for item in res_q:
                    driver_info = item.get("Driver", {})
                    p_nombre = driver_info.get("Name", "").strip() if isinstance(driver_info, dict) else ""
                    if not p_nombre:
                        p_nombre = item.get("DriverName", "").strip()
                    car_id = item.get("CarId")
                    raw_modelo = item.get("Model", "") or item.get("CarModel", "") or car_models_by_id.get(car_id, "")
                    modelo = obtener_modelo_legible(raw_modelo, p_nombre)
                    if not p_nombre or "pacecar" in modelo.lower():
                        continue
                    if p_nombre:
                        p_nombre = unificar_piloto_manual(p_nombre)
                    pilotos_detectados.add(p_nombre)
                    best_l = item.get("BestLap", 0)
                    if best_l > 0:
                        lista_q.append({"Piloto": p_nombre, "_BestLap": int(best_l)})
            except Exception as e:
                st.error(f"Error al leer quali de {circuito}: {e}")

        if lista_q:
            df_q = pd.DataFrame(lista_q).sort_values(by="_BestLap", ascending=True).reset_index(drop=True)
            df_q["Posición"] = range(1, len(df_q) + 1)
            lider_tiempo_q = df_q.loc[0, "_BestLap"]
            poleman = df_q.loc[0, "Piloto"]
            
            items_q_comp = []
            dict_q_h2h = {}
            for idx, row in df_q.iterrows():
                dif = row["_BestLap"] - lider_tiempo_q
                dif_txt = "Líder" if idx == 0 else f"+{dif/1000:.3f}s"
                items_q_comp.append({
                    "Pos": f"#{row['Posición']} — {row['Piloto']}",
                    "Tiempo": convertir_ms_a_minutos(row["_BestLap"]),
                    "Dif": dif_txt
                })
                dict_q_h2h[row["Piloto"]] = row["Posición"]
            datos_comparativa_tiempos[circuito]["Clasificación"] = items_q_comp
            datos_h2h_sesiones[circuito]["Clasificación"] = dict_q_h2h

        if poleman:
            todos_los_resultados.append({
                "Fecha": circuito, "Circuito": circuito, "Piloto": poleman, "Auto": "BMW", "Vueltas": 0, "_Tiempo_ms": 0, 
                "Posición": 0, "Puntos": PTS_POLE, "Tipo": "Pole"
            })

        for tipo_tipo, archivo_path in [("Sprint", archivo_sprint), ("Carrera", archivo_carrera)]:
            if not archivo_path:
                continue
            try:
                with open(archivo_path, "r", encoding="utf-8") as f:
                    datos_c = json.load(f)
                car_models_by_id = {car.get('CarId'): car.get('Model') for car in datos_c.get('Cars', []) if 'CarId' in car and 'Model' in car}
                resultados_carrera = datos_c.get("Result", []) or datos_c.get("Leaderboard", []) or datos_c.get("Cars", [])
                
                lista_carrera = []
                for item in resultados_carrera:
                    driver_info = item.get("Driver", {})
                    nombre_piloto = driver_info.get("Name", "").strip() if isinstance(driver_info, dict) else ""
                    if not nombre_piloto:
                        nombre_piloto = item.get("DriverName", "").strip()
                    
                    car_id = item.get("CarId")
                    raw_modelo_auto = item.get("Model", "") or item.get("CarModel", "") or car_models_by_id.get(car_id, "")
                    modelo_auto = obtener_modelo_legible(raw_modelo_auto, nombre_piloto)
                    if not nombre_piloto or "pacecar" in modelo_auto.lower():
                        continue
                    
                    if nombre_piloto:
                        nombre_piloto = unificar_piloto_manual(nombre_piloto)
                    pilotos_detectados.add(nombre_piloto)                
                    num_laps = item.get("NumLaps", 0) or item.get("LapsCount", 0) or item.get("Laps", 0)
                    if isinstance(num_laps, list):
                        num_laps = len(num_laps)
                    
                    total_time = item.get("TotalTime", 0) or item.get("TotalRaceTime", 0) or item.get("Total", 0)
                    best_lap = item.get("BestLap", 0)

                    lista_carrera.append({
                        "Piloto": nombre_piloto,
                        "Auto": modelo_auto,
                        "Vueltas": int(num_laps),
                        "_Tiempo_ms": int(total_time),
                        "_BestLap": int(best_lap)
                    })
                
                if lista_carrera:
                    df_c = pd.DataFrame(lista_carrera)
                    df_c["_tiempo_orden"] = df_c["_Tiempo_ms"].apply(lambda x: x if x > 0 else float('inf'))
                    df_c = df_c.sort_values(by=["Vueltas", "_tiempo_orden"], ascending=[False, True]).drop(columns=["_tiempo_orden"]).reset_index(drop=True)
                    df_c["Posición"] = range(1, len(df_c) + 1)

                    # --- APLICACIÓN DE LA REGLA DEL 75% ---
                    vueltas_ganador = df_c.loc[0, "Vueltas"] if not df_c.empty else 0
                    vueltas_minimas_requeridas = vueltas_ganador * 0.75
                    # --------------------------------------

                    dict_sesion_h2h = {}
                    for idx, row in df_c.iterrows():
                        dict_sesion_h2h[row["Piloto"]] = row["Posición"]
                    datos_h2h_sesiones[circuito][tipo_tipo] = dict_sesion_h2h

                    valid_fl = df_c[df_c["_BestLap"] > 0]
                    piloto_fl = valid_fl.sort_values(by="_BestLap", ascending=True).iloc[0]["Piloto"] if not valid_fl.empty else None
                    
                    dict_vr_h2h = {}
                    if not valid_fl.empty:
                        df_vr_sorted = valid_fl.sort_values(by="_BestLap", ascending=True).reset_index(drop=True)
                        for idx_vr, row_vr in df_vr_sorted.iterrows():
                            dict_vr_h2h[row_vr["Piloto"]] = idx_vr + 1
                        datos_h2h_sesiones[circuito][f"VR {tipo_tipo}"] = dict_vr_h2h

                    df_c_comp = df_c[df_c["_BestLap"] > 0].sort_values(by="_BestLap", ascending=True).reset_index(drop=True)
                    items_c_comp = []
                    if not df_c_comp.empty:
                        lider_best_lap = df_c_comp.loc[0, "_BestLap"]
                        for idx, row in df_c_comp.iterrows():
                            dif = row["_BestLap"] - lider_best_lap
                            dif_txt = "Líder" if idx == 0 else f"+{dif/1000:.3f}s"
                            items_c_comp.append({
                                "Pos": f"#{idx + 1} — {row['Piloto']}",
                                "Tiempo": convertir_ms_a_minutos(row["_BestLap"]),
                                "Dif": dif_txt
                            })
                    datos_comparativa_tiempos[circuito][tipo_tipo] = items_c_comp

                    tabla_pts = PUNTOS_SPRINT if tipo_tipo == "Sprint" else PUNTOS_CARRERA
                    for idx, row in df_c.iterrows():
                        pos = row["Posición"]
                        vueltas_piloto = row["Vueltas"]
                        
                        # --- VALIDACIÓN DE PUNTOS SEGÚN SESIÓN Y VUELTAS ---
                        if tipo_tipo == "Carrera":
                            if vueltas_piloto >= vueltas_minimas_requeridas:
                                pts = tabla_pts.get(pos, 0)
                            else:
                                pts = 0  # Cero puntos si no completó el 75% (ej. dieron 1 sola vuelta)
                        else:
                            pts = tabla_pts.get(pos, 0)  # Para el Sprint queda igual
                        # ---------------------------------------------------

                        todos_los_resultados.append({
                            "Fecha": circuito,
                            "Circuito": circuito,
                            "Piloto": row["Piloto"],
                            "Auto": row["Auto"],
                            "Vueltas": vueltas_piloto,
                            "_Tiempo_ms": row["_Tiempo_ms"],
                            "Posición": pos,
                            "Puntos": pts,
                            "Tipo": tipo_tipo
                        })
                    
                    if piloto_fl:
                        todos_los_resultados.append({
                            "Fecha": circuito, "Circuito": circuito, "Piloto": piloto_fl, "Auto": "BMW", "Vueltas": 0, "_Tiempo_ms": 0,
                            "Posición": 0, "Puntos": PTS_FL, "Tipo": f"Vuelta Rápida ({tipo_tipo})"
                        })

            except Exception as e:
                st.error(f"Error al leer {tipo_tipo} de {circuito}: {e}")

    if todos_los_resultados:
        df_global = pd.DataFrame(todos_los_resultados)
    else:
        df_global = pd.DataFrame(columns=["Fecha", "Circuito", "Piloto", "Auto", "Vueltas", "_Tiempo_ms", "Posición", "Puntos", "Tipo"])

    fechas_reales = list(circuitos.keys())
    todos_pilotos = sorted(list(pilotos_detectados))

    lastre_por_piloto_por_fecha = {}
    lastre_actual_sim = {p: 0 for p in todos_pilotos}
    for idx_f, f_real in enumerate(fechas_reales):
        lastre_por_piloto_por_fecha[(idx_f + 1)] = lastre_actual_sim.copy()
        df_f = df_global[(df_global["Fecha"] == f_real) & (df_global["Tipo"] == "Carrera")]
        if not df_f.empty and "Posición" in df_f.columns:
            ganadores = df_f[df_f["Posición"] == 1]
            for _, g_row in ganadores.iterrows():
                p_g = g_row["Piloto"]
                if p_g in lastre_actual_sim:
                    lastre_actual_sim[p_g] = min(50, lastre_actual_sim[p_g] + 10)

# --- LECTURA ROBUSTA DE VUELTAS (FORMATO PLANO DE LISTA) ---
datos_vueltas_detalle = []
archivos_vueltas_dir = [f for f in os.listdir(CARPETA_VUELTAS) if f.endswith(".json")]

if archivos_vueltas_dir:
    for archivo_v_name in archivos_vueltas_dir:
        ruta_archivo_vueltas = os.path.join(CARPETA_VUELTAS, archivo_v_name)
        circuito_vueltas = limpiar_nombre_circuito(archivo_v_name)
        
        if os.path.exists(ruta_archivo_vueltas):
            try:
                with open(ruta_archivo_vueltas, "r", encoding="utf-8") as f:
                    contenido_v = json.load(f)
                
                tipo_v_detectado = "Sprint" if "sprint" in archivo_v_name.lower() else "Carrera"
                
                # Normalizamos para asegurar que procesamos una lista de registros
                registros_vueltas = []
                if isinstance(contenido_v, list):
                    registros_vueltas = contenido_v
                elif isinstance(contenido_v, dict):
                    for k, v in contenido_v.items():
                        if isinstance(v, list):
                            registros_vueltas.extend(v)
                    if not registros_vueltas and ("Piloto" in contenido_v or "Driver" in contenido_v):
                        registros_vueltas = [contenido_v]

                for item in registros_vueltas:
                    if isinstance(item, dict):
                        # Extraer piloto
                        p_nombre = None
                        for k_p in ["Piloto", "Driver", "nombre", "DriverName", "Name", "Nick", "Player"]:
                            val = item.get(k_p)
                            if val:
                                if isinstance(val, dict):
                                    p_nombre = val.get("Name") or val.get("name") or val.get("Nick")
                                elif isinstance(val, str):
                                    p_nombre = val.strip()
                                break
                        
                        # Extraer número de vuelta
                        n_vuelta = None
                        for k_v in ["Vuelta", "LapNumber", "Lap", "vuelta", "Index", "LapIndex", "LapNo"]:
                            if k_v in item:
                                n_vuelta = item.get(k_v)
                                break
                                
                        # Extraer tiempo en milisegundos
                        t_milis = None
                        for k_t in ["TiempoMs", "TimeMs", "LapTime", "tiempo_ms", "Time", "LapTimeMs", "ms"]:
                            if k_t in item:
                                t_milis = item.get(k_t)
                                break
                        if p_nombre:
                            p_nombre = unificar_piloto_manual(p_nombre)
                        
                        if p_nombre and t_milis is not None:
                            try:
                                t_int = int(t_milis)
                                if t_int > 0:
                                    v_int = int(n_vuelta) if n_vuelta is not None else 1
                                    datos_vueltas_detalle.append({
                                        "Circuito": circuito_vueltas,
                                        "Piloto": str(p_nombre).strip(),
                                        "Vuelta": v_int,
                                        "TiempoMs": t_int,
                                        "Tipo": tipo_v_detectado
                                    })
                            except:
                                pass

            except Exception as e:
                st.sidebar.error(f"Error al leer archivo de vueltas {archivo_v_name}: {e}")

# --- CONVERSIÓN A DATAFRAME GLOBAL ---
if datos_vueltas_detalle:
    df_vueltas_global = pd.DataFrame(datos_vueltas_detalle)
else:
    df_vueltas_global = pd.DataFrame(columns=["Circuito", "Piloto", "Vuelta", "TiempoMs", "Tipo"])

# --- ESTADO PARA EL BOTÓN DE DESCARTE ---
if seccion_menu == "Resumen General":
    if "descontar_peor" not in st.session_state:
        st.session_state.descontar_peor = False

    col_tit, col_space, col_btn = st.columns([0.5, 0.25, 0.25])
    with col_tit:
        st.subheader("🏆 Resumen del Campeonato General")
    
    with col_btn:
        tipo_btn = "primary" if st.session_state.descontar_peor else "secondary"
        label_btn = "🔄 Descontar Peor Fecha" if st.session_state.descontar_peor else "📉 Descontar Peor Fecha"
        
        if st.button(label_btn, type=tipo_btn, use_container_width=True):
            st.session_state.descontar_peor = not st.session_state.descontar_peor
            st.rerun()

    aplicar_descarte = st.session_state.descontar_peor
    col_fecha = "Fecha" if "Fecha" in df_global.columns else "Circuito"

    # --- CÁLCULO DE LASTRES POR FECHA Y ACUMULADO ---
    lastre_por_piloto_por_fecha = {}
    lastre_actual_sim = {p: 0 for p in todos_pilotos} if 'todos_pilotos' in locals() else {}

    if 'fechas_reales' in locals() and fechas_reales and 'df_global' in locals() and not df_global.empty:
        for idx_f, f_real in enumerate(fechas_reales):
            lastre_por_piloto_por_fecha[(idx_f + 1)] = lastre_actual_sim.copy()
            df_f = df_global[(df_global["Fecha"] == f_real) & (df_global["Tipo"] == "Carrera")]
            if not df_f.empty and "Posición" in df_f.columns:
                ganadores = df_f[df_f["Posición"] == 1]
                for _, g_row in ganadores.iterrows():
                    p_g = g_row["Piloto"]
                    if p_g in lastre_actual_sim:
                        lastre_actual_sim[p_g] = min(50, lastre_actual_sim[p_g] + 10)

    # --- TABLA CAMPEONATO (EVALUACIÓN PRECISA: FECHA 10 NO DESCARTABLE) ---
    if 'todos_pilotos' in locals() and todos_pilotos and 'fechas_reales' in locals() and fechas_reales:
        registros_completos_tabla = []
        
        for f_idx, f_real in enumerate(fechas_reales):
            num_fecha = f_idx + 1  # Número real de la fecha en el campeonato (1 al 10)
            df_f = df_global[df_global["Fecha"] == f_real] if "Fecha" in df_global.columns else pd.DataFrame()
            
            # Vueltas del ganador de la carrera para calcular el 75%
            df_carrera_f = df_f[df_f["Tipo"] == "Carrera"]
            ganador_f = df_carrera_f[df_carrera_f["Posición"] == 1]
            vueltas_ganador_f = ganador_f["Vueltas"].values[0] if not ganador_f.empty else 0
            vueltas_min_f = vueltas_ganador_f * 0.75

            for piloto in todos_pilotos:
                df_piloto_f = df_f[df_f["Piloto"] == piloto] if not df_f.empty else pd.DataFrame()
                pts_f = float(df_piloto_f["Puntos"].sum()) if not df_piloto_f.empty else 0.0
                
                # REGLA DE ELEGIBILIDAD PARA EL DESCARTE
                if num_fecha == 10:
                    descartable = False  # ⚠️ La Fecha 10 (última oficial) NUNCA se puede descartar
                elif df_piloto_f.empty:
                    descartable = True   # Ausencia -> SÍ descartable
                else:
                    df_carrera_p = df_piloto_f[df_piloto_f["Tipo"] == "Carrera"]
                    if df_carrera_p.empty:
                        descartable = True  # No corrió la carrera principal -> SÍ descartable
                    else:
                        vueltas_p = df_carrera_p["Vueltas"].values[0]
                        # Si dio al menos 1 vuelta pero NO llegó al 75% -> NO SE PUEDE DESCARTAR (Protegido)
                        if pts_f == 0 and vueltas_p > 0 and vueltas_p < vueltas_min_f:
                            descartable = False 
                        else:
                            descartable = True   # Sumó puntos, ausente, o llegó al 75% -> SÍ descartable

                registros_completos_tabla.append({
                    "Piloto": piloto,
                    "Fecha": f_real,
                    "Puntos": pts_f,
                    "Descartable": descartable
                })
        
        df_campeonato_completo = pd.DataFrame(registros_completos_tabla)
    else:
        df_campeonato_completo = df_global.copy()

    col_fecha = "Fecha" if "Fecha" in df_campeonato_completo.columns else "Circuito"

    if aplicar_descarte and "Descartable" in df_campeonato_completo.columns:
        tabla_campeonato_list = []
        for piloto, grupo in df_campeonato_completo.groupby("Piloto"):
            suma_total = grupo["Puntos"].sum()
            
            if len(grupo) >= 2:
                fechas_descartables = grupo[grupo["Descartable"] == True]
                if not fechas_descartables.empty:
                    peor_val = fechas_descartables["Puntos"].min()
                    puntos_netos = suma_total - peor_val
                else:
                    puntos_netos = suma_total
            else:
                puntos_netos = suma_total
                
            tabla_campeonato_list.append({"Piloto": piloto, "Puntos": puntos_netos})
        
        tabla_campeonato = pd.DataFrame(tabla_campeonato_list)
    else:
        tabla_campeonato = df_campeonato_completo.groupby("Piloto")["Puntos"].sum().reset_index()

    # Mapeo de modelos de auto
    mapa_autos = df_global.groupby("Piloto")["Auto"].agg(lambda x: x.iloc[0] if not x.empty else "-").to_dict() if "Auto" in df_global.columns else {}
    if "Auto" not in tabla_campeonato.columns:
        tabla_campeonato["Auto"] = tabla_campeonato["Piloto"].map(lambda p: mapa_autos.get(p, "-"))

    tabla_campeonato = tabla_campeonato.sort_values(by="Puntos", ascending=False).reset_index(drop=True)
    tabla_campeonato["Lastre Acumulado"] = tabla_campeonato["Piloto"].map(lambda p: f"{lastre_actual_sim.get(p, 0)} Kg")
    tabla_campeonato.insert(0, "Pos", range(1, len(tabla_campeonato) + 1))
    
    # --- TABLA HTML ORIGINAL EXACTA ---
    if not tabla_campeonato.empty:
        filas_html = ""
        for idx, row in tabla_campeonato.iterrows():
            bg_color = "#111827" if idx % 2 == 0 else "#1a2332"
            filas_html += f"""<tr style="border-bottom: 1px solid #1f2937; background-color: {bg_color};">
<td style="padding: 12px;">#{row["Pos"]}</td>
<td style="padding: 12px; font-weight: 500;">{row["Piloto"]}</td>
<td style="padding: 12px; color: #94a3b8;">{row["Auto"]}</td>
<td style="padding: 12px; font-weight: bold; color: #3b82f6;">{row["Puntos"]}</td>
<td style="padding: 12px;">{row["Lastre Acumulado"]}</td>
</tr>"""

        html_table = f"""<div style="overflow-x: auto; background-color: #111827; padding: 20px; border-radius: 12px; border: 1px solid #1f2937;">
<table style="width: 100%; border-collapse: collapse; color: #ffffff; font-family: sans-serif; font-size: 14px;">
<thead>
<tr style="border-bottom: 2px solid #374151; text-align: left; background-color: #1f2937;">
<th style="padding: 12px; font-weight: 600;">Pos</th>
<th style="padding: 12px; font-weight: 600;">Piloto</th>
<th style="padding: 12px; font-weight: 600;">Modelo</th>
<th style="padding: 12px; font-weight: 600;">Puntos</th>
<th style="padding: 12px; font-weight: 600;">Lastre Acumulado</th>
</tr>
</thead>
<tbody>
{filas_html}
</tbody>
</table>
</div>"""
        st.markdown(html_table, unsafe_allow_html=True)
    else:
        st.info("Sube archivos de resultados para ver el campeonato.")

    # --- EVOLUCIÓN DEL CAMPEONATO (GRÁFICO CON REGLAS DE DESCARTE Y FECHA 10 PROTEGIDA) ---
    if 'todos_pilotos' in locals() and todos_pilotos and 'fechas_reales' in locals() and fechas_reales:
        st.markdown("---")
        with st.container():
            st.subheader("📈 Evolución del Campeonato")
            
            datos_evolucion_limpios = []
            max_puntaje_detectado = 50.0
            mapa_autos_df = df_global.groupby("Piloto")["Auto"].agg(lambda x: x.iloc[0] if not x.empty else "-").to_dict() if "Auto" in df_global.columns else {}

            puntos_por_piloto_fecha = {}
            descartable_por_piloto_fecha = {}
            resultados_info = {}
            
            for f_idx, f_real in enumerate(fechas_reales):
                num_fecha = f_idx + 1
                df_f = df_global[df_global["Fecha"] == f_real] if "Fecha" in df_global.columns else pd.DataFrame()
                
                df_carrera_f = df_f[df_f["Tipo"] == "Carrera"]
                ganador_f = df_carrera_f[df_carrera_f["Posición"] == 1]
                vueltas_ganador_f = ganador_f["Vueltas"].values[0] if not ganador_f.empty else 0
                vueltas_min_f = vueltas_ganador_f * 0.75

                for piloto in todos_pilotos:
                    df_piloto_f = df_f[df_f["Piloto"] == piloto] if not df_f.empty else pd.DataFrame()
                    if not df_piloto_f.empty:
                        puntos_fecha = float(df_piloto_f["Puntos"].sum())
                        res_carrera = df_piloto_f[df_piloto_f["Tipo"] == "Carrera"]
                        
                        if not res_carrera.empty:
                            pos_c = res_carrera['Posición'].values[0]
                            vueltas_p = res_carrera['Vueltas'].values[0]
                            
                            if num_fecha == 10:
                                resultado_txt = f"P{int(pos_c)}"
                                descartable = False  # ⚠️ La Fecha 10 no es descartable
                            elif puntos_fecha == 0 and vueltas_p > 0 and vueltas_p < vueltas_min_f:
                                resultado_txt = f"P{int(pos_c)} (No puntúa < 75%)"
                                descartable = False  # Abandono temprano -> No descartable
                            else:
                                resultado_txt = f"P{int(pos_c)}"
                                descartable = True
                        else:
                            resultado_txt = "Puntos extra"
                            descartable = False if num_fecha == 10 else True
                    else:
                        puntos_fecha = 0.0
                        resultado_txt = "-"
                        descartable = False if num_fecha == 10 else True
                    
                    puntos_por_piloto_fecha.setdefault(piloto, {})[num_fecha] = puntos_fecha
                    descartable_por_piloto_fecha.setdefault(piloto, {})[num_fecha] = descartable
                    resultados_info.setdefault(piloto, {})[num_fecha] = resultado_txt

            # 1. Punto de partida en 0 para todos
            for p in todos_pilotos:
                auto_p = mapa_autos_df.get(p, "-")
                datos_evolucion_limpios.append({
                    "Piloto": p, "FechaNum": 0, "Gran Premio": "0. Inicio",
                    "Puntos Acumulados": 0.0, "Circuito": "Inicio", "Resultado": "-", 
                    "LastreInicial": "0 Kg", "Auto": auto_p, "TextoPuntos": ""
                })

            cantidad_fechas_disputadas = len(fechas_reales)

            # 2. Acumular fecha a fecha aplicando la regla de descarte
            for idx, f_real in enumerate(fechas_reales):
                num_fecha = idx + 1
                nombre_fecha_eje_x = f"Fecha {num_fecha}"
                
                for piloto in todos_pilotos:
                    fechas_hasta_aqui = []
                    for f_n in range(1, num_fecha + 1):
                        pts = puntos_por_piloto_fecha.get(piloto, {}).get(f_n, 0.0)
                        desc = descartable_por_piloto_fecha.get(piloto, {}).get(f_n, True)
                        fechas_hasta_aqui.append({"puntos": pts, "descartable": desc})
                    
                    suma_hasta_aqui = sum(item["puntos"] for item in fechas_hasta_aqui)

                    if aplicar_descarte:
                        if len(fechas_hasta_aqui) >= 2:
                            descartables_validas = [item for item in fechas_hasta_aqui if item["descartable"]]
                            if descartables_validas:
                                peor_val = min(item["puntos"] for item in descartables_validas)
                                total_actual = suma_hasta_aqui - peor_val
                            else:
                                total_actual = suma_hasta_aqui
                        else:
                            total_actual = suma_hasta_aqui
                    else:
                        total_actual = suma_hasta_aqui

                    if total_actual > max_puntaje_detectado:
                        max_puntaje_detectado = total_actual
                    
                    resultado_txt = resultados_info.get(piloto, {}).get(num_fecha, "-")
                    lastre_val = lastre_por_piloto_por_fecha.get(num_fecha, {}).get(piloto, 0) if 'lastre_por_piloto_por_fecha' in locals() else 0
                    auto_p = mapa_autos_df.get(piloto, "-")
                    
                    datos_evolucion_limpios.append({
                        "Piloto": piloto, "FechaNum": num_fecha, "Gran Premio": nombre_fecha_eje_x, 
                        "Puntos Acumulados": total_actual, "Circuito": f_real, "Resultado": resultado_txt, 
                        "LastreInicial": f"{lastre_val} Kg", "Auto": auto_p,
                        "TextoPuntos": str(int(total_actual)) if total_actual > 0 else ""
                    })

            # 3. Rellenar fechas futuras
            for i in range(cantidad_fechas_disputadas + 1, 11):
                nombre_fecha_eje_x = f"Fecha {i}"
                for piloto in todos_pilotos:
                    auto_p = mapa_autos_df.get(piloto, "-")
                    datos_evolucion_limpios.append({
                        "Piloto": piloto, "FechaNum": i, "Gran Premio": nombre_fecha_eje_x, 
                        "Puntos Acumulados": None, "Circuito": "Pendiente", "Resultado": "-", 
                        "LastreInicial": "0 Kg", "Auto": auto_p, "TextoPuntos": ""
                    })

            df_melted_evolucion = pd.DataFrame(datos_evolucion_limpios)
            
            tickvals_x = list(range(0, 11))
            ticktext_x = ["0. Inicio"] + [f"Fecha {i}" for i in range(1, 11)]
            
            if not df_melted_evolucion.empty:
                fig_evolucion = px.line(
                    df_melted_evolucion, x="FechaNum", y="Puntos Acumulados", color="Piloto",
                    template="plotly_dark", markers=True, 
                    text="TextoPuntos",
                    custom_data=["Circuito", "Resultado", "LastreInicial", "Piloto", "Auto"]
                )
                
                fig_evolucion.update_traces(
                    mode="lines+markers+text",
                    textposition="top center",
                    textfont=dict(size=10, color="white"),
                    line=dict(width=1.0), 
                    marker=dict(size=5),
                    hovertemplate="<br><b>Piloto:</b> %{customdata[3]}<br>🚗 <b>Modelo:</b> %{customdata[4]}<br>📍 <b>Circuito:</b> %{customdata[0]}<br>🏁 <b>Resultado:</b> %{customdata[1]}<br>⚖️ <b>Lastre:</b> %{customdata[2]} <br>🏆 <b>Puntos Acumulados:</b> %{y} pts<extra></extra>"
                )
                
                fig_evolucion.update_layout(
                    hovermode="closest", 
                    plot_bgcolor="#111827", 
                    paper_bgcolor="#111827", 
                    margin=dict(l=20, r=140, t=30, b=20), 
                    height=500,
                    xaxis=dict(
                        tickmode="array",
                        tickvals=tickvals_x,
                        ticktext=ticktext_x,
                        range=[-0.1, 10.2], 
                        showgrid=True,
                        gridcolor='rgba(255, 255, 255, 0.08)'
                    ),
                    yaxis=dict(
                        range=[0, max(50, int(max_puntaje_detectado * 1.15))], 
                        autorange=False,
                        showgrid=True,
                        gridcolor='rgba(255, 255, 255, 0.08)'
                    ),
                    legend=dict(
                        title=dict(text="<b>Pilotos</b>", font=dict(size=13, color="white")),
                        font=dict(size=12, color="white"),
                        bgcolor="rgba(17, 24, 39, 0.8)",
                        bordercolor="rgba(255, 255, 255, 0.2)",
                        borderwidth=1,
                        x=1.02, y=1, xanchor="left", yanchor="top"
                    )
                )
                st.plotly_chart(fig_evolucion, use_container_width=True)
            else:
                st.info("No hay datos disponibles para mostrar en el gráfico de evolución del campeonato.")

            # 3. Rellenar fechas futuras
            for i in range(cantidad_fechas_disputadas + 1, 11):
                nombre_fecha_eje_x = f"Fecha {i}"
                for piloto in todos_pilotos:
                    auto_p = mapa_autos_df.get(piloto, "-")
                    datos_evolucion_limpios.append({
                        "Piloto": piloto, 
                        "FechaNum": i,
                        "Gran Premio": nombre_fecha_eje_x, 
                        "Puntos Acumulados": None, 
                        "Circuito": "Pendiente", 
                        "Resultado": "-", 
                        "LastreInicial": "0 Kg", 
                        "Auto": auto_p,
                        "TextoPuntos": ""
                    })

            df_melted_evolucion = pd.DataFrame(datos_evolucion_limpios)
            
            tickvals_x = list(range(0, 11))
            ticktext_x = ["0. Inicio"] + [f"Fecha {i}" for i in range(1, 11)]
            
            if not df_melted_evolucion.empty:
                fig_evolucion = px.line(
                    df_melted_evolucion, x="FechaNum", y="Puntos Acumulados", color="Piloto",
                    template="plotly_dark", markers=True, 
                    text="TextoPuntos",
                    custom_data=["Circuito", "Resultado", "LastreInicial", "Piloto", "Auto"]
                )
                
                fig_evolucion.update_traces(
                    mode="lines+markers+text",
                    textposition="top center",
                    textfont=dict(size=10, color="white"),
                    line=dict(width=1.0), 
                    marker=dict(size=5),
                    hovertemplate="<br><b>Piloto:</b> %{customdata[3]}<br>🚗 <b>Modelo:</b> %{customdata[4]}<br>📍 <b>Circuito:</b> %{customdata[0]}<br>🏁 <b>Resultado:</b> %{customdata[1]}<br>⚖️ <b>Lastre:</b> %{customdata[2]} <br>🏆 <b>Puntos Acumulados:</b> %{y} pts<extra></extra>"
                )
                
    # --- DESGLOSE POR FECHA / CIRCUITO (ORDENADO CRONOLÓGICAMENTE) ---
    if 'df_global' in locals() and not df_global.empty:
        st.markdown("---")
        st.subheader("📅 Desglose por Fecha / Circuito")
        
        if 'fechas_reales' in locals() and fechas_reales:
            circuitos_disponibles = [f for f in fechas_reales if f in df_global["Circuito"].unique()]
            restantes = [c for c in df_global["Circuito"].unique() if c not in circuitos_disponibles]
            circuitos_disponibles.extend(sorted(restantes))
        else:
            circuitos_disponibles = sorted(circuitos) if 'circuitos' in locals() and circuitos else sorted(df_global["Circuito"].unique())
        
        if circuitos_disponibles:
            circuito_elegido_fecha = st.selectbox("🏁 Seleccionar Fecha / Circuito para ver detalles:", circuitos_disponibles, key="select_circuito_desglose_general")
            
            col_sprint, col_carrera = st.columns(2)
            
            def consolidar_sesion_fecha(df_sub, es_carrera_principal=False):
                if df_sub.empty:
                    return pd.DataFrame()
                
                agrupados = []
                pilotos_en_sesion = df_sub["Piloto"].unique()
                
                for pil in pilotos_en_sesion:
                    df_p = df_sub[df_sub["Piloto"] == pil]
                    
                    reg_pos = df_p[~df_p["Tipo"].astype(str).str.lower().str.contains("pole|vuelta|vr", na=False)]
                    if not reg_pos.empty:
                        pos_val = reg_pos["Posición"].values[0]
                        auto_val = reg_pos["Auto"].values[0] if "Auto" in reg_pos.columns else "-"
                    else:
                        pos_val = 999
                        auto_val = df_p["Auto"].values[0] if "Auto" in df_p.columns else "-"

                    pos_salida_val = "-"
                    if es_carrera_principal and 'df_global' in locals():
                        df_clasif_piloto = df_global[
                            (df_global["Circuito"] == circuito_elegido_fecha) & 
                            (df_global["Piloto"] == pil) & 
                            (
                                df_global["Tipo"].astype(str).str.lower().str.contains("clasif|quali|q1|q2|q3", na=False) |
                                (df_global["Sesion"].astype(str).str.lower().str.contains("clasif|quali", na=False) if "Sesion" in df_global.columns else False)
                            )
                        ]
                        if not df_clasif_piloto.empty:
                            p_sal = df_clasif_piloto["Posición"].min()
                            if not pd.isna(p_sal):
                                pos_salida_val = f"P{int(p_sal)}"

                    extras_txt = []
                    for _, row_r in df_p.iterrows():
                        tipo_str = str(row_r.get("Tipo", "")).lower()
                        pts_r = float(row_r.get("Puntos", 0))
                        
                        if "pole" in tipo_str or "clasif" in tipo_str:
                            if pts_r > 0 and "pole" in tipo_str:
                                extras_txt.append(f"P: +{int(pts_r) if pts_r.is_integer() else pts_r}")
                        if "vuelta" in tipo_str or "vr" in tipo_str:
                            if pts_r > 0:
                                extras_txt.append(f"Vr: +{int(pts_r) if pts_r.is_integer() else pts_r}")

                    puntos_totales_sesion = df_p["Puntos"].sum()
                    detalles_extras_str = f" ({', '.join(extras_txt)})" if extras_txt else ""
                    
                    try:
                        pos_int = int(pos_val)
                    except:
                        pos_int = 999

                    # --- DETECCIÓN VISUAL DE NO PUNTUAR POR 75% ---
                    # Si quedó en posición de carrera pero sus puntos de posición son 0 y no entró al podio/zona de puntos habitual
                    aviso_no_puntua = ""
                    if es_carrera_principal and pos_int <= 20 and puntos_totales_sesion == 0 and not extras_txt:
                        aviso_no_puntua = " (No puntúa < 75%)"
                    # ---------------------------------------------

                    item_dict = {
                        "Pos_Sort": pos_int,
                        "Posición": pos_int if pos_int != 999 else "-",
                        "Piloto": pil,
                        "Auto": auto_val,
                    }
                    if es_carrera_principal:
                        item_dict["Clasificación (Salida)"] = pos_salida_val
                    
                    item_dict["Puntos"] = f"{int(puntos_totales_sesion) if puntos_totales_sesion.is_integer() else puntos_totales_sesion}{detalles_extras_str}{aviso_no_puntua}"
                    agrupados.append(item_dict)
                
                df_res = pd.DataFrame(agrupados)
                if not df_res.empty:
                    df_res = df_res.sort_values(by="Pos_Sort", ascending=True).drop(columns=["Pos_Sort"]).reset_index(drop=True)
                return df_res

            with col_sprint:
                st.markdown("#### ⚡ Sprint")
                try:
                    df_sprint_fecha = df_global[(df_global["Circuito"] == circuito_elegido_fecha) & (df_global["Tipo"].str.lower().str.contains("sprint", na=False))]
                    df_sprint_cons = consolidar_sesion_fecha(df_sprint_fecha, es_carrera_principal=False)
                    if not df_sprint_cons.empty:
                        st.dataframe(df_sprint_cons, use_container_width=True, hide_index=True)
                    else:
                        st.caption("No hay registros de Sprint para este circuito.")
                except Exception as e_sprint:
                    st.caption(f"Error al cargar Sprint: {e_sprint}")
                    
            with col_carrera:
                st.markdown("#### 🏎️ Carrera")
                try:
                    df_carrera_fecha = df_global[(df_global["Circuito"] == circuito_elegido_fecha) & (~df_global["Tipo"].str.lower().str.contains("sprint|clasif|quali", na=False))]
                    df_carrera_cons = consolidar_sesion_fecha(df_carrera_fecha, es_carrera_principal=True)
                    if not df_carrera_cons.empty:
                        st.dataframe(df_carrera_cons, use_container_width=True, hide_index=True)
                    else:
                        st.caption("No hay registros de Carrera para este circuito.")
                except Exception as e_carrera:
                    st.caption(f"Error al cargar Carrera: {e_carrera}")
# --- EVOLUCIÓN DE POSICIONES DE CLASIFICACIÓN (SALIDA - 10 FECHAS) ---
    if 'datos_comparativa_tiempos' in locals() and datos_comparativa_tiempos and 'todos_pilotos' in locals() and todos_pilotos:
        st.markdown("---")
        with st.container():
            st.subheader("📈 Evolución de Posiciones de Clasificación (Salida - 10 Fechas)")
            
            datos_clasif_evolucion = []
            
            # Definimos la posición base inferior común para que todas arranquen juntas abajo (ej. P13)
            posicion_vertice_inferior = len(todos_pilotos) if len(todos_pilotos) > 0 else 13
            
            circuitos_disponibles = list(datos_comparativa_tiempos.keys())
            
            # 1. Creamos el punto "0. Inicio": TODOS nacen exactamente en la misma esquina inferior
            for piloto in todos_pilotos:
                auto_p = mapa_autos_df.get(piloto, "-") if 'mapa_autos_df' in locals() else "-"
                datos_clasif_evolucion.append({
                    "Piloto": piloto,
                    "Gran Premio": "0. Inicio",
                    "Posición Salida": posicion_vertice_inferior, # <--- Todas nacen abajo del todo
                    "Circuito": "Inicio",
                    "Auto": auto_p,
                    "TextoPos": "" # Sin texto en el inicio para mantenerlo limpio
                })
            
            # 2. Recorremos hasta 10 fechas/circuitos
            for i in range(1, 11):
                nombre_fecha_eje_x = f"Fecha {i}"
                
                circuito_actual = None
                if len(circuitos_disponibles) >= i:
                    circuito_actual = circuitos_disponibles[i - 1]
                
                registros_clasif = []
                circuito_nombre = f"Fecha {i} (Pendiente)"
                
                if circuito_actual is not None:
                    circuito_nombre = circuito_actual
                    registros_clasif = datos_comparativa_tiempos[circuito_actual].get("Clasificación", [])
                
                # Mapeamos las posiciones de este circuito para cada piloto
                posiciones_circuito = {}
                for reg in registros_clasif:
                    texto_pos = str(reg.get("Pos", ""))
                    if "—" in texto_pos:
                        partes = texto_pos.split("—")
                        nombre_p = unificar_piloto_manual(partes[-1].strip())
                        import re
                        nums = re.findall(r'\d+', partes[0])
                        if nums:
                            p_num = int(nums[0])
                            posiciones_circuito[nombre_p.lower()] = p_num

                for piloto in todos_pilotos:
                    pos_val = None
                    for p_key, p_val in posiciones_circuito.items():
                        if p_key == unificar_piloto_manual(piloto).lower():
                            pos_val = p_val
                            break
                    
                    auto_p = mapa_autos_df.get(piloto, "-") if 'mapa_autos_df' in locals() else "-"
                    
                    datos_clasif_evolucion.append({
                        "Piloto": piloto,
                        "Gran Premio": nombre_fecha_eje_x,
                        "Posición Salida": pos_val,
                        "Circuito": circuito_nombre,
                        "Auto": auto_p,
                        "TextoPos": str(pos_val) if pos_val is not None else ""
                    })

            df_melted_clasif = pd.DataFrame(datos_clasif_evolucion)
            lista_10_fechas_clasif = ["0. Inicio"] + [f"Fecha {i}" for i in range(1, 11)]
            
            if not df_melted_clasif.empty:
                fig_clasif_ev = px.line(
                    df_melted_clasif, x="Gran Premio", y="Posición Salida", color="Piloto",
                    template="plotly_dark", markers=True,
                    text="TextoPos",
                    custom_data=["Circuito", "Piloto", "Auto", "Posición Salida"],
                    category_orders={"Gran Premio": lista_10_fechas_clasif}
                )
                
                fig_clasif_ev.update_traces(
                    mode="lines+markers+text",
                    textposition="top center",
                    textfont=dict(size=10, color="white"),
                    line=dict(width=1.0), 
                    marker=dict(size=5),
                    hovertemplate="<br><b>Piloto:</b> %{customdata[1]}<br>🚗 <b>Modelo:</b> %{customdata[2]}<br>📍 <b>Circuito:</b> %{customdata[0]}<br>🏁 <b>Posición de Salida:</b> P%{y}<extra></extra>"
                )
                
                fig_clasif_ev.update_layout(
                    hovermode="closest",
                    plot_bgcolor="#111827",
                    paper_bgcolor="#111827",
                    margin=dict(l=20, r=140, t=30, b=20),
                    height=500,
                    xaxis=dict(categoryorder="array", categoryarray=lista_10_fechas_clasif),
                    yaxis=dict(
                        autorange="reversed",
                        dtick=1,
                        showgrid=True,
                        gridcolor='rgba(255, 255, 255, 0.08)'
                    ),
                    legend=dict(
                        title=dict(text="<b>Pilotos</b>", font=dict(size=13, color="white")),
                        font=dict(size=12, color="white"),
                        bgcolor="rgba(17, 24, 39, 0.8)",
                        bordercolor="rgba(255, 255, 255, 0.2)",
                        borderwidth=1,
                        x=1.02, y=1, xanchor="left", yanchor="top"
                    )
                )
                st.plotly_chart(fig_clasif_ev, use_container_width=True)
            else:
                st.info("No hay datos disponibles para mostrar en el gráfico de clasificación.")
# --- VISTA: COMPARATIVA DE TIEMPOS ---
elif seccion_menu == "Comparativa de Tiempos":
    import math
    st.subheader("📊 Comparativa Global de Tiempos por Evento")
    
    if datos_comparativa_tiempos:
        opciones_circuitos = ["Campeonato Completo"] + list(datos_comparativa_tiempos.keys())
        circuito_sel = st.selectbox("Seleccionar Circuito / Evento:", opciones_circuitos)
        
        eventos_data = {"Clasificación": [], "Sprint": [], "Carrera": []}
        eventos_excluidos_70 = {"Clasificación": [], "Sprint": [], "Carrera": []}
        
        if circuito_sel == "Campeonato Completo":
            st.markdown("### 📈 Resumen Global (Brecha Relativa Porcentual)")
            st.caption("ℹ️ Ranking oficial filtrado con un mínimo del **70% de fechas disputadas** en cada sesión.")
            
            # --- 1. PROCESAMIENTO ESTÁNDAR PARA CLASIFICACIÓN ---
            def procesar_campeonato_porcentual(tipo_sesion):
                stats = {}
                vuelta_base_referencia = None
                fechas_validas = 0
                
                for circ, sesiones in datos_comparativa_tiempos.items():
                    if tipo_sesion in sesiones and sesiones[tipo_sesion]:
                        items = sesiones[tipo_sesion]
                        lider_fecha_ms = None
                        
                        for idx, reg in enumerate(items):
                            match_piloto = re.search(r'[—\-]\s*(.+)$', reg['Pos'])
                            p_nombre_raw = match_piloto.group(1).strip() if match_piloto else reg['Pos']
                            p_nombre = unificar_piloto_manual(p_nombre_raw)
                            
                            t_str = reg['Tiempo']
                            try:
                                partes_min = t_str.split(':')
                                minutos = int(partes_min[0])
                                partes_seg = partes_min[1].split(',')
                                segundos = int(partes_seg[0])
                                milisegundos = int(partes_seg[1])
                                t_ms = (minutos * 60 * 1000) + (segundos * 1000) + milisegundos
                            except:
                                t_ms = None
                            
                            if t_ms and t_ms > 0:
                                if idx == 0:
                                    lider_fecha_ms = t_ms
                                    fechas_validas += 1
                                    if vuelta_base_referencia is None:
                                        vuelta_base_referencia = t_ms
                                
                                if lider_fecha_ms:
                                    pct_lider = (t_ms / lider_fecha_ms) * 100
                                    
                                    if p_nombre not in stats:
                                        stats[p_nombre] = {"suma_pct": 0, "apariciones": 0, "mejor_t": t_ms}
                                    
                                    stats[p_nombre]["suma_pct"] += pct_lider
                                    stats[p_nombre]["apariciones"] += 1
                                    if t_ms < stats[p_nombre]["mejor_t"]:
                                        stats[p_nombre]["mejor_t"] = t_ms

                if not stats or not vuelta_base_referencia or fechas_validas == 0:
                    return None

                min_fechas_req = max(1, math.ceil(fechas_validas * 0.70))
                ranking_habilitados = []
                ranking_menos_70 = []

                for p, data in stats.items():
                    promedio_pct = data["suma_pct"] / data["apariciones"]
                    item_p = {
                        "Piloto": p,
                        "PromedioPct": promedio_pct,
                        "MejorTiempo": data["mejor_t"],
                        "Apariciones": data["apariciones"],
                        "TotalFechas": fechas_validas
                    }
                    if data["apariciones"] >= min_fechas_req:
                        ranking_habilitados.append(item_p)
                    else:
                        ranking_menos_70.append(item_p)
                
                ranking_habilitados = sorted(ranking_habilitados, key=lambda x: x["PromedioPct"])
                ranking_menos_70 = sorted(ranking_menos_70, key=lambda x: x["PromedioPct"])
                return ranking_habilitados, ranking_menos_70, vuelta_base_referencia

            # --- 2. PROCESAMIENTO ESPECÍFICO PARA CARRERA (VUELTA RÁPIDA) ---
            def procesar_campeonato_vuelta_rapida_carrera():
                stats = {}
                vuelta_base_referencia = None
                fechas_validas = 0
                
                for circ, sesiones in datos_comparativa_tiempos.items():
                    if "Carrera" in sesiones and sesiones["Carrera"]:
                        items = sesiones["Carrera"]
                        lider_fecha_ms = None
                        mejor_vuelta_fecha_piloto = {}
                        
                        for idx, reg in enumerate(items):
                            match_piloto = re.search(r'[—\-]\s*(.+)$', reg['Pos'])
                            p_nombre_raw = match_piloto.group(1).strip() if match_piloto else reg['Pos']
                            p_nombre = unificar_piloto_manual(p_nombre_raw)
                            
                            t_str = reg['Tiempo']
                            try:
                                partes_min = t_str.split(':')
                                minutos = int(partes_min[0])
                                partes_seg = partes_min[1].split(',')
                                segundos = int(partes_seg[0])
                                milisegundos = int(partes_seg[1])
                                t_ms = (minutos * 60 * 1000) + (segundos * 1000) + milisegundos
                            except:
                                t_ms = None
                            
                            if t_ms and t_ms > 0:
                                if idx == 0:
                                    lider_fecha_ms = t_ms
                                    if vuelta_base_referencia is None:
                                        vuelta_base_referencia = t_ms
                                
                                if p_nombre not in mejor_vuelta_fecha_piloto or t_ms < mejor_vuelta_fecha_piloto[p_nombre]:
                                    mejor_vuelta_fecha_piloto[p_nombre] = t_ms
                        
                        if lider_fecha_ms and mejor_vuelta_fecha_piloto:
                            fechas_validas += 1
                            for p_nombre, t_ms in mejor_vuelta_fecha_piloto.items():
                                pct_lider = (t_ms / lider_fecha_ms) * 100
                                
                                if p_nombre not in stats:
                                    stats[p_nombre] = {"suma_pct": 0, "apariciones": 0, "mejor_t": t_ms}
                                
                                stats[p_nombre]["suma_pct"] += pct_lider
                                stats[p_nombre]["apariciones"] += 1
                                if t_ms < stats[p_nombre]["mejor_t"]:
                                    stats[p_nombre]["mejor_t"] = t_ms

                if not stats or not vuelta_base_referencia or fechas_validas == 0:
                    return None

                min_fechas_req = max(1, math.ceil(fechas_validas * 0.70))
                ranking_habilitados = []
                ranking_menos_70 = []

                for p, data in stats.items():
                    promedio_pct = data["suma_pct"] / data["apariciones"]
                    item_p = {
                        "Piloto": p,
                        "PromedioPct": promedio_pct,
                        "MejorTiempo": data["mejor_t"],
                        "Apariciones": data["apariciones"],
                        "TotalFechas": fechas_validas
                    }
                    if data["apariciones"] >= min_fechas_req:
                        ranking_habilitados.append(item_p)
                    else:
                        ranking_menos_70.append(item_p)
                
                ranking_habilitados = sorted(ranking_habilitados, key=lambda x: x["PromedioPct"])
                ranking_menos_70 = sorted(ranking_menos_70, key=lambda x: x["PromedioPct"])
                return ranking_habilitados, ranking_menos_70, vuelta_base_referencia

            # Llenar Clasificación
            res_clasif = procesar_campeonato_porcentual("Clasificación")
            if res_clasif:
                ranking_clasif_global, excluidos_q, base_q = res_clasif
                if ranking_clasif_global:
                    lider_pct_q = ranking_clasif_global[0]["PromedioPct"]
                    for idx, item in enumerate(ranking_clasif_global):
                        pos_num = idx + 1
                        p_nombre = item["Piloto"]
                        prom_pct = item["PromedioPct"]
                        part_txt = f"({item['Apariciones']}/{item['TotalFechas']} fechas)"
                        
                        if pos_num == 1:
                            dif_txt = f"Líder · {part_txt}"
                            t_est = base_q
                        else:
                            dif_pct_neta = prom_pct - lider_pct_q
                            t_est = base_q + (base_q * (dif_pct_neta / 100))
                            dif_txt = f"+{(t_est - base_q)/1000:.3f}s (Promedio) · {part_txt}"
                        
                        eventos_data["Clasificación"].append({
                            "Pos": f"#{pos_num} — {p_nombre}",
                            "Tiempo": convertir_ms_a_minutos(int(t_est)),
                            "Dif": dif_txt
                        })
                    
                    for item in excluidos_q:
                        dif_pct_neta = item["PromedioPct"] - lider_pct_q
                        t_est = base_q + (base_q * (dif_pct_neta / 100))
                        part_txt = f"({item['Apariciones']}/{item['TotalFechas']} fechas)"
                        eventos_excluidos_70["Clasificación"].append({
                            "Pos": item["Piloto"],
                            "Tiempo": convertir_ms_a_minutos(int(t_est)),
                            "Dif": f"{(t_est - base_q)/1000:+.3f}s · {part_txt}"
                        })

            # Llenar Carrera
            res_carrera = procesar_campeonato_vuelta_rapida_carrera()
            if res_carrera:
                ranking_carrera_global, excluidos_c, base_c = res_carrera
                if ranking_carrera_global:
                    lider_pct_c = ranking_carrera_global[0]["PromedioPct"]
                    for idx, item in enumerate(ranking_carrera_global):
                        pos_num = idx + 1
                        p_nombre = item["Piloto"]
                        prom_pct_c = item["PromedioPct"]
                        part_txt = f"({item['Apariciones']}/{item['TotalFechas']} fechas)"
                        
                        if pos_num == 1:
                            dif_txt = f"Líder (Récord) · {part_txt}"
                            t_est = base_c
                        else:
                            dif_pct_neta_c = prom_pct_c - lider_pct_c
                            t_est = base_c + (base_c * (dif_pct_neta_c / 100))
                            dif_txt = f"+{(t_est - base_c)/1000:.3f}s (Promedio Global) · {part_txt}"
                        
                        eventos_data["Carrera"].append({
                            "Pos": f"#{pos_num} — {p_nombre}",
                            "Tiempo": convertir_ms_a_minutos(int(t_est)),
                            "Dif": dif_txt
                        })

                    for item in excluidos_c:
                        dif_pct_neta_c = item["PromedioPct"] - lider_pct_c
                        t_est = base_c + (base_c * (dif_pct_neta_c / 100))
                        part_txt = f"({item['Apariciones']}/{item['TotalFechas']} fechas)"
                        eventos_excluidos_70["Carrera"].append({
                            "Pos": item["Piloto"],
                            "Tiempo": convertir_ms_a_minutos(int(t_est)),
                            "Dif": f"{(t_est - base_c)/1000:+.3f}s · {part_txt}"
                        })
        else:
            eventos_data = copy.deepcopy(datos_comparativa_tiempos.get(circuito_sel, {"Clasificación": [], "Sprint": [], "Carrera": []}))
            
        cols = st.columns(3)
        tipos_sesion = ["Clasificación", "Sprint", "Carrera"]
        for i, tipo in enumerate(tipos_sesion):
            with cols[i]:
                st.markdown(f"### 📄 {tipo}")
                if tipo == "Carrera":
                    st.caption("*(Valores en referencia al récord de vuelta)*")
                registros = eventos_data.get(tipo, [])
                if registros:
                    for reg in registros:
                        st.info(f"**{reg['Pos']}**\n\n⏱️ `{reg['Tiempo']}` | 🕒 {reg['Dif']}")
                else:
                    st.info(f"No hay datos de {tipo} cargados.")
                
                excluidos = eventos_excluidos_70.get(tipo, [])
                if circuito_sel == "Campeonato Completo" and excluidos:
                    with st.expander(f"👀 Pilotos con <70% de fechas ({len(excluidos)})"):
                        for reg_ex in excluidos:
                            st.caption(f"**{reg_ex['Pos']}** — `{reg_ex['Tiempo']}` ({reg_ex['Dif']})")
    else:
        st.info("Sube archivos de Clasificación, Sprint o Carrera para ver la comparativa.")


    # --- VISTA: LASTRE ---
elif seccion_menu == "Lastre":
        st.subheader("⚖️ Lastre Actual para la Siguiente Fecha")
        if fechas_reales and not df_global.empty:
            df_lastre_view = pd.DataFrame(list(lastre_actual_sim.items()), columns=["Piloto", "Lastre (Kg)"])
            df_lastre_view = df_lastre_view.sort_values(by="Lastre (Kg)", ascending=False).reset_index(drop=True)
            
            html_lastre = '<div style="overflow-x: auto; background-color: #111827; padding: 20px; border-radius: 12px; border: 1px solid #1f2937;">'
            html_lastre += '<table style="width: 100%; border-collapse: collapse; color: #ffffff; font-family: sans-serif; font-size: 14px;">'
            html_lastre += '<thead><tr style="border-bottom: 2px solid #374151; text-align: left; background-color: #1f2937;">'
            html_lastre += '<th style="padding: 12px; font-weight: 600;">Piloto</th>'
            html_lastre += '<th style="padding: 12px; font-weight: 600;">Lastre (Kg)</th>'
            html_lastre += '</tr></thead><tbody>'
            
            for idx, row in df_lastre_view.iterrows():
                bg_color = "#111827" if idx % 2 == 0 else "#1a2332"
                html_lastre += f'<tr style="border-bottom: 1px solid #1f2937; background-color: {bg_color};">'
                html_lastre += f'<td style="padding: 12px; font-weight: 500;">{row["Piloto"]}</td>'
                html_lastre += f'<td style="padding: 12px; color: #10b981; font-weight: bold;">{row["Lastre (Kg)"]} Kg</td>'
                html_lastre += '</tr>'
            
            html_lastre += '</tbody></table></div>'
            st.markdown(html_lastre, unsafe_allow_html=True)
        else:
            st.info("No hay suficientes datos para calcular el lastre.")

    # --- VISTA: DUELO H2H ---
elif seccion_menu == "Duelo H2H":
        st.subheader("⚔️ Duelo Head-to-Head (H2H)")
        st.write("Comparativa directa y cara a cara entre dos pilotos del torneo")
        
        if len(todos_pilotos) >= 2:
            col_p1, col_p2 = st.columns(2)
            with col_p1:
                p1 = st.selectbox("Selecciona Piloto 1:", todos_pilotos, index=0)
            with col_p2:
                p2 = st.selectbox("Selecciona Piloto de Referencia (Piloto 2):", todos_pilotos, index=1 if len(todos_pilotos) > 1 else 0)
            
            st.markdown("---")
            st.markdown("### 🏆 Puntos en el Campeonato")
            
            puntos_totales_p1 = float(df_global[df_global["Piloto"] == p1]["Puntos"].sum()) if not df_global.empty else 0.0
            puntos_totales_p2 = float(df_global[df_global["Piloto"] == p2]["Puntos"].sum()) if not df_global.empty else 0.0
            brecha = abs(puntos_totales_p1 - puntos_totales_p2)
            
            col_pts1, col_brecha, col_pts2 = st.columns(3)
            with col_pts1:
                st.write(f"Puntos {p1}")
                st.markdown(f"### {puntos_totales_p1:.2f} pts")
            with col_brecha:
                st.write("Brecha")
                st.markdown(f"### {brecha:.2f} pts")
                if puntos_totales_p1 > puntos_totales_p2:
                    st.caption(f"🟢 Lider {p1}")
                elif puntos_totales_p2 > puntos_totales_p1:
                    st.caption(f"🟢 Lider {p2}")
                else:
                    st.caption("Empate")
            with col_pts2:
                st.write(f"Puntos {p2}")
                st.markdown(f"### {puntos_totales_p2:.2f} pts")

            st.markdown("---")
            st.markdown("### 🏁 Historial de Duelos Directos en Pista")
            st.write("Frecuencia acumulada de quién superó a quién en cada sesión:")

            conteo_sesiones = {}
            for circ, sesiones in datos_h2h_sesiones.items():
                for nombre_sesion, pos_dict in sesiones.items():
                    if p1 in pos_dict and p2 in pos_dict:
                        if nombre_sesion not in conteo_sesiones:
                            conteo_sesiones[nombre_sesion] = {p1: 0, p2: 0}
                        if pos_dict[p1] < pos_dict[p2]:
                            conteo_sesiones[nombre_sesion][p1] += 1
                        elif pos_dict[p2] < pos_dict[p1]:
                            conteo_sesiones[nombre_sesion][p2] += 1

            if conteo_sesiones:
                items_sesiones = list(conteo_sesiones.items())
                for i in range(0, len(items_sesiones), 3):
                    cols_sesiones = st.columns(3)
                    for j in range(3):
                        if i + j < len(items_sesiones):
                            sesion_nombre, marcador = items_sesiones[i + j]
                            with cols_sesiones[j]:
                                v1 = marcador[p1]
                                v2 = marcador[p2]
                                st.info(f"**{sesion_nombre}**\n\n### {v1} — {v2}")
            else:
                st.info("No hay suficientes eventos comunes en pista para comparar entre estos dos pilotos.")
        else:
            st.info("Se necesitan al menos 2 pilotos para realizar el duelo H2H.")

# --- VISTA: SIMULADOR DE CAMPEONATO ---
elif seccion_menu == "Simulador de Campeonato":
    st.subheader("🔮 Simulador y Proyecciones del Campeonato")
    st.caption("Calculadora matemática de título multi-fecha y evolución del lastre en vivo.")

    # =====================================================================
    # CONFIGURACIÓN DEL TORNEO Y MULTIPLICADOR (EDITABLE FÁCILMENTE)
    # =====================================================================
    TOTAL_FECHAS_TORNEO = 10
    FECHA_HABILITACION_SIM = 8
    FECHA_ESPECIAL = 10
    MULTIPLICADOR_FECHA_ESPECIAL = 2.0  # Multiplicador activo para la última fecha
    TOPE_LASTRE_KG = 50
    KG_GANADOR_CARRERA = 10

    cant_fechas_actuales = len(fechas_reales) if 'fechas_reales' in locals() and fechas_reales else 0

    if cant_fechas_actuales < FECHA_HABILITACION_SIM or 'df_global' not in locals() or df_global.empty or not todos_pilotos:
        st.info(
            f"🔒 El **Simulador de Campeonato** se habilita recién cuando estén cargados los datos de la **Fecha {FECHA_HABILITACION_SIM}** "
            f"(actualmente hay **{cant_fechas_actuales}** fecha(s) cargada(s) de {TOTAL_FECHAS_TORNEO})."
        )
    else:
        fechas_restantes_max = max(0, TOTAL_FECHAS_TORNEO - cant_fechas_actuales)
        st.info(
            f"📌 Campeonato procesado hasta la **Fecha {cant_fechas_actuales}** · "
            f"Multiplicador Fecha {FECHA_ESPECIAL}: **`x{MULTIPLICADOR_FECHA_ESPECIAL}`**"
        )

        if fechas_restantes_max <= 0:
            st.success("🏁 El campeonato ya completó las 10 fechas.")
        else:
            if "sim_descontar_peor" not in st.session_state:
                st.session_state.sim_descontar_peor = False

            col_s_tit, col_s_btn = st.columns([0.72, 0.28])
            with col_s_tit:
                st.markdown("### ⚙️ Configuración de la Proyección Futura")
            with col_s_btn:
                st.write("")
                aplicar_descarte_sim = st.checkbox(
                    "Descontar peor fecha",
                    value=st.session_state.sim_descontar_peor,
                    key="chk_descarte_simulador",
                    help="Descuenta la peor fecha elegible por piloto (Fecha 10 protegida y abandonos <75% con 0 pts protegidos)."
                )
                st.session_state.sim_descontar_peor = aplicar_descarte_sim

            if aplicar_descarte_sim:
                st.caption("📉 **Descarte aplicado:** se descuenta la peor fecha elegible (Fecha 10 protegida y <75% con 0 pts protegido).")
            else:
                st.caption("📊 **Descarte no aplicado:** se suman todos los puntos acumulados sin quitar la peor fecha.")

            # --- 1. RECALCULAR LASTRE REAL ACTUAL (IDÉNTICO A PESTAÑA LASTRE) ---
            lastre_base_actuales = {p: 0.0 for p in todos_pilotos}
            for f_real in fechas_reales:
                df_f = df_global[(df_global["Fecha"] == f_real) & (df_global["Tipo"] == "Carrera")]
                if not df_f.empty and "Posición" in df_f.columns:
                    ganadores = df_f[df_f["Posición"] == 1]
                    for _, g_row in ganadores.iterrows():
                        p_g = g_row["Piloto"]
                        if p_g in lastre_base_actuales:
                            lastre_base_actuales[p_g] = min(float(TOPE_LASTRE_KG), lastre_base_actuales[p_g] + KG_GANADOR_CARRERA)

            # --- 2. PUNTOS POR FECHA REAL Y PUNTOS BASE ACTUALES ---
            historial_fechas_piloto = {p: [] for p in todos_pilotos}
            for f_idx, f_real in enumerate(fechas_reales):
                num_fecha = f_idx + 1
                df_f = df_global[df_global["Fecha"] == f_real] if "Fecha" in df_global.columns else pd.DataFrame()
                df_carrera_f = df_f[df_f["Tipo"] == "Carrera"] if not df_f.empty and "Tipo" in df_f.columns else pd.DataFrame()
                ganador_f = df_carrera_f[df_carrera_f["Posición"] == 1] if not df_carrera_f.empty and "Posición" in df_carrera_f.columns else pd.DataFrame()
                vueltas_ganador_f = ganador_f["Vueltas"].values[0] if not ganador_f.empty and "Vueltas" in ganador_f.columns else 0
                vueltas_min_f = vueltas_ganador_f * 0.75

                for pil in todos_pilotos:
                    df_piloto_f = df_f[df_f["Piloto"] == pil] if not df_f.empty and "Piloto" in df_f.columns else pd.DataFrame()
                    pts_f = float(df_piloto_f["Puntos"].sum()) if not df_piloto_f.empty and "Puntos" in df_piloto_f.columns else 0.0

                    if num_fecha == FECHA_ESPECIAL:
                        descartable = False
                    elif df_piloto_f.empty:
                        descartable = True
                    else:
                        df_carrera_p = df_piloto_f[df_piloto_f["Tipo"] == "Carrera"] if "Tipo" in df_piloto_f.columns else pd.DataFrame()
                        if df_carrera_p.empty:
                            descartable = True
                        else:
                            vueltas_p = df_carrera_p["Vueltas"].values[0] if "Vueltas" in df_carrera_p.columns else 0
                            if pts_f == 0 and vueltas_p > 0 and vueltas_p < vueltas_min_f:
                                descartable = False
                            else:
                                descartable = True

                    historial_fechas_piloto[pil].append({
                        "num_fecha": num_fecha,
                        "puntos": pts_f,
                        "descartable": descartable
                    })

            def calcular_total_con_regla(lista_fechas, usar_descarte):
                suma_total = sum(item["puntos"] for item in lista_fechas)
                if usar_descarte and len(lista_fechas) >= 2:
                    elegibles = [item for item in lista_fechas if item.get("descartable", True)]
                    if elegibles:
                        peor_val = min(item["puntos"] for item in elegibles)
                        return suma_total - peor_val
                return suma_total

            puntos_base_actuales = {
                p: calcular_total_con_regla(historial_fechas_piloto[p], aplicar_descarte_sim)
                for p in todos_pilotos
            }

            # --- 3. OPCIONES DE PROYECCIÓN ---
            col_cfg1, col_cfg2, col_cfg3 = st.columns([1.2, 1.2, 1.4])

            with col_cfg1:
                if fechas_restantes_max == 1:
                    fechas_a_proyectar = 1
                    st.caption("Queda **1 fecha** por disputar (Fecha 10).")
                else:
                    fechas_a_proyectar = st.number_input(
                        f"¿Cuántas fechas querés proyectar hacia adelante? (Quedan {fechas_restantes_max} para llegar a la {TOTAL_FECHAS_TORNEO})",
                        min_value=1,
                        max_value=fechas_restantes_max,
                        value=fechas_restantes_max,
                        step=1,
                        key="sim_cant_fechas"
                    )

            with col_cfg2:
                incluir_sprint_sim = st.checkbox(
                    "Incluir sesión Sprint en simulación",
                    value=False,
                    key="sim_incluir_sprint",
                    help="Dejalo desactivado si en este torneo solo hay Clasificación y Carrera; activalo si querés sumar puntos de Sprint."
                )

            with col_cfg3:
                reset_lastre_final = st.checkbox(
                    f"Resetear lastre a 0 Kg en Fecha {FECHA_ESPECIAL}",
                    value=False,
                    key="sim_reset_lastre_final"
                )

            def calcular_max_puntos_restantes(fechas_futuras_nums, mult_especial):
                max_pts_por_carrera = max(PUNTOS_CARRERA.values()) if PUNTOS_CARRERA else 0
                max_pts_sprint = max(PUNTOS_SPRINT.values()) if (incluir_sprint_sim and PUNTOS_SPRINT) else 0
                total_max = 0.0
                for f_num in fechas_futuras_nums:
                    pts_fecha = max_pts_por_carrera + max_pts_sprint + PTS_POLE + PTS_FL
                    if f_num == FECHA_ESPECIAL:
                        pts_fecha *= mult_especial
                    total_max += pts_fecha
                return total_max

            def evaluar_chances_matematicas(pts_dict, fechas_futuras_nums, mult_especial):
                if not pts_dict:
                    return [], []
                max_pts_actual = max(pts_dict.values())
                max_restante = calcular_max_puntos_restantes(fechas_futuras_nums, mult_especial)
                en_pelea = []
                sin_chances = []
                for p, pts_p in sorted(pts_dict.items(), key=lambda x: x[1], reverse=True):
                    if pts_p + max_restante >= max_pts_actual:
                        en_pelea.append(p)
                    else:
                        sin_chances.append(p)
                if not en_pelea:
                    en_pelea = [sorted(pts_dict.items(), key=lambda x: x[1], reverse=True)[0][0]]
                return en_pelea, sin_chances

            # --- 4. FILTRO INICIAL DE CONTENDIENTES ANTES DE SIMULAR ---
            todas_fechas_restantes = list(range(cant_fechas_actuales + 1, TOTAL_FECHAS_TORNEO + 1))
            candidatos_iniciales, eliminados_iniciales = evaluar_chances_matematicas(
                puntos_base_actuales, todas_fechas_restantes, MULTIPLICADOR_FECHA_ESPECIAL
            )
            max_pts_torneo_restante = calcular_max_puntos_restantes(todas_fechas_restantes, MULTIPLICADOR_FECHA_ESPECIAL)
            lider_real_actual = max(puntos_base_actuales.items(), key=lambda x: x[1])[0]

            with st.expander(
                f"🎯 Contendientes habilitados al inicio de Fecha {cant_fechas_actuales + 1}: "
                f"{len(candidatos_iniciales)} con chances · {len(eliminados_iniciales)} sin chances matemáticas",
                expanded=True
            ):
                col_ini1, col_ini2 = st.columns(2)
                with col_ini1:
                    st.markdown("🟢 **Entran al simulador (con chances):**")
                    for p_c in candidatos_iniciales:
                        brecha_i = puntos_base_actuales[lider_real_actual] - puntos_base_actuales[p_c]
                        txt_b = "Líder actual" if brecha_i == 0 else f"-{brecha_i:.2f} pts"
                        st.markdown(f"- 🏎️ **{p_c}** — `{puntos_base_actuales[p_c]:.2f} pts` ({txt_b}) · ⚖️ `{lastre_base_actuales[p_c]:.0f} Kg`")
                with col_ini2:
                    st.markdown(f"🔴 **Ya sin posibilidades (máx. en juego: {max_pts_torneo_restante:.2f} pts):**")
                    if eliminados_iniciales:
                        for p_e in eliminados_iniciales:
                            st.markdown(f"- ❌ **{p_e}** — `{puntos_base_actuales[p_e]:.2f} pts` (máx. posible: `{puntos_base_actuales[p_e] + max_pts_torneo_restante:.2f} pts`)")
                    else:
                        st.caption("Todos mantienen chances matemáticas.")

            historial_sim = {p: list(historial_fechas_piloto[p]) for p in todos_pilotos}
            lastre_sim = lastre_base_actuales.copy()
            candidatos_activos = list(candidatos_iniciales)
            fechas_simuladas_nums = [cant_fechas_actuales + i for i in range(1, int(fechas_a_proyectar) + 1)]

            # --- 5. SIMULACIÓN FECHA POR FECHA ---
            for idx_step, num_fecha_sim in enumerate(fechas_simuladas_nums):
                st.markdown("---")
                es_especial = (num_fecha_sim == FECHA_ESPECIAL)
                mult_fecha = MULTIPLICADOR_FECHA_ESPECIAL if es_especial else 1.0
                etiqueta_especial = f" · 🌟 Puntaje Especial x{mult_fecha}" if es_especial else ""
                st.markdown(f"### 📅 Simular Fecha {num_fecha_sim}{etiqueta_especial}")

                puntos_antes_fecha = {
                    p: calcular_total_con_regla(historial_sim[p], aplicar_descarte_sim)
                    for p in todos_pilotos
                }

                if idx_step > 0:
                    fechas_posteriores = list(range(num_fecha_sim, TOTAL_FECHAS_TORNEO + 1))
                    candidatos_filtrados, _ = evaluar_chances_matematicas(
                        puntos_antes_fecha, fechas_posteriores, MULTIPLICADOR_FECHA_ESPECIAL
                    )
                    if len(candidatos_filtrados) < len(candidatos_activos):
                        candidatos_activos = candidatos_filtrados
                        st.caption(
                            f"🎯 Filtro matemático aplicado para Fecha {num_fecha_sim}: solo entran quienes mantienen chances "
                            f"({', '.join(candidatos_activos)})."
                        )

                if num_fecha_sim == FECHA_ESPECIAL and reset_lastre_final:
                    for p in candidatos_activos:
                        lastre_sim[p] = 0.0

                st.caption("⚖️ Lastre inicial y puntos acumulados antes de esta fecha:")
                cols_tele = st.columns(min(4, max(1, len(candidatos_activos))))
                for i_p, pil in enumerate(candidatos_activos):
                    with cols_tele[i_p % len(cols_tele)]:
                        st.metric(
                            label=f"Auto de {pil}",
                            value=f"{lastre_sim.get(pil, 0.0):.1f} Kg",
                            delta=f"{puntos_antes_fecha.get(pil, 0.0):.2f} pts iniciales"
                        )

                max_pos_carrera = max(PUNTOS_CARRERA.keys()) if PUNTOS_CARRERA else 12
                max_pos_sprint = max(PUNTOS_SPRINT.keys()) if PUNTOS_SPRINT else 8
                opciones_pos_carrera = list(range(1, max_pos_carrera + 1)) + ["Sin puntos (0 pts)"]
                opciones_pos_sprint = list(range(1, max_pos_sprint + 1)) + ["Sin puntos (0 pts)"]

                col_p1, col_p2, col_p3 = st.columns(3)
                with col_p1:
                    pole_sim = st.selectbox(
                        f"🥇 Poleman Fecha {num_fecha_sim} (+{PTS_POLE * mult_fecha:g} pts):",
                        options=candidatos_activos,
                        key=f"sim_pole_f{num_fecha_sim}"
                    )
                with col_p2:
                    fl_sim = st.selectbox(
                        f"⚡ Vuelta Rápida Fecha {num_fecha_sim} (+{PTS_FL * mult_fecha:g} pts):",
                        options=candidatos_activos,
                        key=f"sim_fl_f{num_fecha_sim}"
                    )
                with col_p3:
                    st.write("")
                    st.caption(f"Multiplicador aplicado: **x{mult_fecha}**")

                pos_carrera_sim = {}
                pos_sprint_sim = {}

                if incluir_sprint_sim:
                    c_sp, c_ca = st.columns(2)
                    with c_sp:
                        st.markdown(f"#### ⚡ Sprint - Fecha {num_fecha_sim}")
                        for idx_c, pil in enumerate(candidatos_activos):
                            default_idx = min(idx_c, len(opciones_pos_sprint) - 1)
                            pos_sprint_sim[pil] = st.selectbox(
                                f"{pil} - Puesto Sprint:",
                                options=opciones_pos_sprint,
                                index=default_idx,
                                key=f"sim_sp_f{num_fecha_sim}_{pil}"
                            )
                    with c_ca:
                        st.markdown(f"#### 🏎️ Carrera - Fecha {num_fecha_sim}")
                        for idx_c, pil in enumerate(candidatos_activos):
                            default_idx = min(idx_c, len(opciones_pos_carrera) - 1)
                            pos_carrera_sim[pil] = st.selectbox(
                                f"{pil} - Puesto Carrera:",
                                options=opciones_pos_carrera,
                                index=default_idx,
                                key=f"sim_ca_f{num_fecha_sim}_{pil}"
                            )
                else:
                    st.markdown(f"#### 🏎️ Carrera - Fecha {num_fecha_sim}")
                    cols_pos = st.columns(2)
                    for idx_c, pil in enumerate(candidatos_activos):
                        default_idx = min(idx_c, len(opciones_pos_carrera) - 1)
                        with cols_pos[idx_c % 2]:
                            pos_carrera_sim[pil] = st.selectbox(
                                f"{pil} - Puesto Carrera:",
                                options=opciones_pos_carrera,
                                index=default_idx,
                                key=f"sim_ca_f{num_fecha_sim}_{pil}"
                            )

                # --- APLICAR PUNTOS Y LASTRE DE LA FECHA SIMULADA ---
                for pil in todos_pilotos:
                    if pil in candidatos_activos:
                        pts_ganados = 0.0
                        p_car = pos_carrera_sim.get(pil)
                        if isinstance(p_car, int):
                            pts_ganados += float(PUNTOS_CARRERA.get(p_car, 0))

                        if incluir_sprint_sim:
                            p_sp = pos_sprint_sim.get(pil)
                            if isinstance(p_sp, int):
                                pts_ganados += float(PUNTOS_SPRINT.get(p_sp, 0))

                        if pil == pole_sim:
                            pts_ganados += float(PTS_POLE)
                        if pil == fl_sim:
                            pts_ganados += float(PTS_FL)

                        pts_final_fecha = pts_ganados * mult_fecha
                        if p_car == 1:
                            lastre_sim[pil] = min(float(TOPE_LASTRE_KG), float(lastre_sim.get(pil, 0.0)) + KG_GANADOR_CARRERA)
                    else:
                        pts_final_fecha = 0.0

                    historial_sim[pil].append({
                        "num_fecha": num_fecha_sim,
                        "puntos": pts_final_fecha,
                        "descartable": False if num_fecha_sim == FECHA_ESPECIAL else True
                    })

            # --- 6. RESULTADO DE LA PROYECCIÓN GENERAL ---
            puntos_sim = {
                p: calcular_total_con_regla(historial_sim[p], aplicar_descarte_sim)
                for p in todos_pilotos
            }
            puntos_sumados_sim = {
                p: puntos_sim[p] - puntos_base_actuales[p]
                for p in todos_pilotos
            }

            st.markdown("---")
            st.markdown(f"### 🏆 Resultado de la Proyección General (Luego de {int(fechas_a_proyectar)} Fecha(s) Simulada(s))")

            ranking_proyectado = sorted(
                todos_pilotos,
                key=lambda p: (puntos_sim.get(p, 0.0), puntos_base_actuales.get(p, 0.0)),
                reverse=True
            )
            lider_proy = ranking_proyectado[0]
            st.success(
                f"👑 Proyección actual: **{lider_proy}** lidera con un total proyectado de **{puntos_sim[lider_proy]:.2f} pts** "
                f"(+{puntos_sumados_sim[lider_proy]:.2f} pts netos en simulación)."
            )

            # --- 7. ANÁLISIS DE DEFINICIÓN DE CAMPEONATO ---
            st.markdown("### 🎯 Análisis de Definición de Campeonato")
            fechas_aun_por_correr = [
                f for f in range(cant_fechas_actuales + int(fechas_a_proyectar) + 1, TOTAL_FECHAS_TORNEO + 1)
            ]

            if fechas_aun_por_correr:
                max_pts_en_juego = calcular_max_puntos_restantes(fechas_aun_por_correr, MULTIPLICADOR_FECHA_ESPECIAL)
                en_pelea, sin_chances = evaluar_chances_matematicas(
                    puntos_sim, fechas_aun_por_correr, MULTIPLICADOR_FECHA_ESPECIAL
                )
                pts_lider_actual = puntos_sim[lider_proy]

                col_ch1, col_ch2 = st.columns(2)
                with col_ch1:
                    st.markdown("🟢 **Siguen en la Pelea Matemática:**")
                    for p_en in en_pelea:
                        dif_lider = pts_lider_actual - puntos_sim[p_en]
                        etiqueta_dif = "(Líder proyectado)" if dif_lider == 0 else f"(A {dif_lider:.2f} pts del líder)"
                        st.markdown(f"- 🏎️ **{p_en}** {etiqueta_dif}")
                with col_ch2:
                    st.markdown("🔴 **Matemáticamente Sin Chances:**")
                    if sin_chances:
                        for p_sin in sin_chances:
                            st.markdown(f"- ❌ {p_sin}")
                    else:
                        st.caption("Todos los pilotos mantienen chances matemáticas.")

                st.info(
                    f"ℹ️ Fechas restantes tras la simulación: **{fechas_aun_por_correr}** · "
                    f"Máximo a repartir en lo que queda: **{max_pts_en_juego:.2f} pts** (Multiplicador Fecha {FECHA_ESPECIAL}: x{MULTIPLICADOR_FECHA_ESPECIAL})."
                )

                for pil in ranking_proyectado:
                    pts_p = puntos_sim[pil]
                    brecha_p = pts_lider_actual - pts_p
                    tiene_chance = pil in en_pelea
                    estado_txt = "CON CHANCES" if tiene_chance else "SIN CHANCES MATEMÁTICAS"
                    with st.expander(f"📋 Situación de {pil} — {estado_txt}"):
                        st.write(f"- **Puntos proyectados:** {pts_p:.2f} pts")
                        st.write(f"- **Diferencia vs. líder proyectado:** {brecha_p:.2f} pts")
                        st.write(f"- **Máximo alcanzable en fechas restantes:** {pts_p + max_pts_en_juego:.2f} pts")
            else:
                st.success(f"🏅 Con las fechas proyectadas se completa el torneo: **{lider_proy}** sería el campeón proyectado con **{puntos_sim[lider_proy]:.2f} pts**.")

            # --- 8. POSICIONES FINALES PROYECTADAS ---
            st.markdown("### 📊 Posiciones Finales Proyectadas")
            filas_sim_html = ""
            for idx_r, pil in enumerate(ranking_proyectado):
                pos_r = idx_r + 1
                bg_r = "#111827" if idx_r % 2 == 0 else "#1a2332"
                borde_izq = "4px solid #10b981" if pos_r == 1 else ("4px solid #3b82f6" if pos_r <= 3 else "4px solid #374151")
                sumado_p = puntos_sumados_sim.get(pil, 0.0)
                total_p = puntos_sim.get(pil, 0.0)
                lastre_p = lastre_sim.get(pil, 0.0)
                filas_sim_html += f"""<tr style="border-bottom: 1px solid #1f2937; background-color: {bg_r}; border-left: {borde_izq};">
<td style="padding: 12px; font-weight: bold;">#{pos_r}</td>
<td style="padding: 12px;">
  <div style="font-weight: 600; font-size: 15px;">{pil}</div>
  <div style="color: #94a3b8; font-size: 12px;">+{sumado_p:.2f} pts en simulación</div>
</td>
<td style="padding: 12px; text-align: right;">
  <div style="color: #94a3b8; font-size: 11px;">PUNTAJE FINAL</div>
  <div style="font-weight: bold; color: #3b82f6; font-size: 15px;">{total_p:.2f} pts</div>
</td>
<td style="padding: 12px; text-align: right;">
  <div style="color: #94a3b8; font-size: 11px;">PRÓXIMO LASTRE</div>
  <div style="font-weight: bold; color: #f59e0b; font-size: 15px;">{lastre_p:.1f} Kg</div>
</td>
</tr>"""

            html_sim = f"""<div style="overflow-x: auto; background-color: #111827; padding: 20px; border-radius: 12px; border: 1px solid #1f2937;">
<table style="width: 100%; border-collapse: collapse; color: #ffffff; font-family: sans-serif; font-size: 14px;">
<tbody>
{filas_sim_html}
</tbody>
</table>
</div>"""
            st.markdown(html_sim, unsafe_allow_html=True)
# --- VISTA: ESTADÍSTICAS ---

elif seccion_menu == "Estadísticas":
    st.subheader("☑️ Live Timing Pro — Análisis de Ritmo y Posiciones")
    
    tiene_datos_comp = 'datos_comparativa_tiempos' in locals() and datos_comparativa_tiempos
    df_analisis_global = df_vueltas_global if 'df_vueltas_global' in locals() and not df_vueltas_global.empty else pd.DataFrame()
    
    if tiene_datos_comp or (not df_analisis_global.empty and "Piloto" in df_analisis_global.columns):
        
        # --- 1. SELECTOR DE CIRCUITO ---
        if tiene_datos_comp:
            circuitos_disponibles = list(datos_comparativa_tiempos.keys())
        elif not df_analisis_global.empty and "Circuito" in df_analisis_global.columns:
            circuitos_disponibles = df_analisis_global["Circuito"].dropna().unique().tolist()
        else:
            circuitos_disponibles = ["General"]
            
        circuito_seleccionado = st.selectbox("🏁 Seleccionar Circuito:", circuitos_disponibles, key="select_circuito_stats")    
        
        # --- 2. SELECTOR DE TIPO DE SESIÓN (SOLO CARRERA Y SPRINT) ---
        tipos_disponibles = []
        if tiene_datos_comp and circuito_seleccionado in datos_comparativa_tiempos:
            eventos_data = datos_comparativa_tiempos[circuito_seleccionado]
            for t in ["Sprint", "Carrera"]:
                if t in eventos_data and eventos_data[t]:
                    tipos_disponibles.append(t)
        
        if not tipos_disponibles:
            tipos_disponibles = ["Carrera", "Sprint"]

        if len(tipos_disponibles) > 1:
            sesion_elegida_ui = st.radio("📋 Seleccionar Sesión:", tipos_disponibles, horizontal=True, key="radio_sesion_stats")
        elif len(tipos_disponibles) == 1:
            sesion_elegida_ui = tipos_disponibles[0]
            st.caption(f"ℹ️ Sesión única detectada para este circuito: **{sesion_elegida_ui}**")
        else:
            sesion_elegida_ui = "Carrera"

        # --- OBTENCIÓN Y FILTRADO INTELIGENTE Y TOLERANTE DEL DATAFRAME ---
        df_analisis = pd.DataFrame()
        if not df_analisis_global.empty:
            if "Circuito" in df_analisis_global.columns:
                c_sel_clean = str(circuito_seleccionado).strip().lower()
                
                # 1. Intentamos coincidencia exacta primero
                df_analisis = df_analisis_global[
                    df_analisis_global["Circuito"].astype(str).str.strip().str.lower() == c_sel_clean
                ].copy()
                
                # 2. Si da vacío (por diferencia de nombres como "9 de Julio" vs "Nueve de Julio"), filtramos por aproximación
                if df_analisis.empty:
                    # Extraemos palabras clave (ej: "julio", "rafaela", "termas")
                    palabras_clave = [p for p in c_sel_clean.split() if len(p) > 2]
                    if palabras_clave:
                        condicion = df_analisis_global["Circuito"].astype(str).str.lower()
                        for palabra in palabras_clave:
                            mask = condicion.str.contains(palabra, na=False)
                            df_temp = df_analisis_global[mask]
                            if not df_temp.empty:
                                df_analisis = df_temp.copy()
                                break
            else:
                df_analisis = df_analisis_global.copy()
            
            # FILTRADO EXCLUSIVO PARA CARRERA O SPRINT
            if "Tipo" in df_analisis.columns and not df_analisis.empty:
                if sesion_elegida_ui == "Sprint":
                    df_filtrado_tipo = df_analisis[df_analisis["Tipo"].astype(str).str.lower().str.contains("sprint", na=False)]
                else:
                    df_filtrado_tipo = df_analisis[~df_analisis["Tipo"].astype(str).str.lower().str.contains("clasif|qualy|q1|q2|q3|sprint", na=False)]
                
                if not df_filtrado_tipo.empty:
                    df_analisis = df_filtrado_tipo

        pilotos_disponibles = sorted(df_analisis["Piloto"].unique()) if not df_analisis.empty and "Piloto" in df_analisis.columns else []
        
        if len(pilotos_disponibles) >= 1 and "TiempoMs" in df_analisis.columns:
            def convertir_a_min_seg(ms):
                if pd.isna(ms):
                    return "-"
                m = int(ms // 60000)
                s = int((ms % 60000) // 1000)
                ms_resto = int(ms % 1000)
                return f"{m:02d}:{s:02d},{ms_resto:03d}"
            
            # --- DETECCIÓN DE PACE CAR ---
            vueltas_pace_car = []
            mediana_general = df_analisis["TiempoMs"].median()
            umbral_lento = mediana_general * 1.35  
            total_pilotos = df_analisis["Piloto"].nunique()
            conteo_lentos_por_vuelta = df_analisis[df_analisis["TiempoMs"] > umbral_lento].groupby("Vuelta")["Piloto"].nunique()
            vueltas_pace_car = conteo_lentos_por_vuelta[conteo_lentos_por_vuelta > (total_pilotos / 2)].index.tolist()

            # --- REGLA DEL 75%: Filtrar pilotos que no completaron la distancia mínima ---
            vueltas_ganador = df_analisis["Vueltas"].max() if "Vueltas" in df_analisis.columns else (df_analisis["Vuelta"].max() if "Vuelta" in df_analisis.columns else 0)
            vueltas_minimas_75 = vueltas_ganador * 0.75

            resumen_pilotos = []
            for p in pilotos_disponibles:
                df_p = df_analisis[df_analisis["Piloto"] == p]
                vueltas_piloto = df_p["Vueltas"].max() if "Vueltas" in df_p.columns else (df_p["Vuelta"].max() if "Vuelta" in df_p.columns else 0)
                
                if vueltas_ganador > 0 and vueltas_piloto < vueltas_minimas_75:
                    continue
                    
                df_limpias_p = df_p[(df_p["Vuelta"] > 2) & (~df_p["Vuelta"].isin(vueltas_pace_car))]
                
                mejor_p = df_p["TiempoMs"].min() if not df_p.empty else float('inf')
                prom_p = df_limpias_p["TiempoMs"].mean() if not df_limpias_p.empty else (df_p["TiempoMs"].mean() if not df_p.empty else float('inf'))
                reg_p = df_limpias_p["TiempoMs"].std() if not df_limpias_p.empty and len(df_limpias_p) > 1 else 0.0
                if pd.isna(reg_p): reg_p = 0.0
                                
                resumen_pilotos.append({
                    "Piloto": p,
                    "MejorMs": mejor_p,
                    "PromMs": prom_p,
                    "RegMs": reg_p
                })
            
            df_resumen = pd.DataFrame(resumen_pilotos)
            
            df_resumen_ritmo = df_resumen[df_resumen["PromMs"] != float('inf')].sort_values(by="PromMs", ascending=True).reset_index(drop=True) if not df_resumen.empty else pd.DataFrame()
            df_resumen_reg = df_resumen[df_resumen["RegMs"] != float('inf')].sort_values(by="RegMs", ascending=True).reset_index(drop=True) if not df_resumen.empty else pd.DataFrame()

            ganador_record = df_resumen.loc[df_resumen["MejorMs"].idxmin()] if not df_resumen.empty and df_resumen["MejorMs"].min() != float('inf') else None
            ganador_ritmo = df_resumen_ritmo.iloc[0] if not df_resumen_ritmo.empty else None
            ganador_reg = df_resumen_reg.iloc[0] if not df_resumen_reg.empty else None

            # --- TRES TARJETAS PRINCIPALES ---
            col_t1, col_t2, col_t3 = st.columns(3)
            
            piloto_rec = ganador_record['Piloto'] if ganador_record is not None else '-'
            tiempo_rec = convertir_a_min_seg(ganador_record['MejorMs']) if ganador_record is not None else '-'

            piloto_rit = ganador_ritmo['Piloto'] if ganador_ritmo is not None else '-'
            tiempo_rit = convertir_a_min_seg(ganador_ritmo['PromMs']) if ganador_ritmo is not None else '-'

            piloto_reg = ganador_reg['Piloto'] if ganador_reg is not None else '-'
            val_reg = f"±{ganador_reg['RegMs']/1000:.3f}s" if ganador_reg is not None else "N/A"
            ref_reg = convertir_a_min_seg(ganador_reg['PromMs']) if ganador_reg is not None else '-'

            with col_t1:
                st.markdown(f"""
                    <div style="background-color: #1e1e2f; padding: 18px; border-radius: 10px; border-left: 5px solid #ffc107; text-align: center;">
                        <span style="font-size: 13px; color: #ffecb3; font-weight: bold;">🏁 RÉCORD DE VUELTA</span>
                        <div style="color: #ffffff; font-size: 22px; font-weight: bold; margin: 12px 0 6px 0;">{piloto_rec}</div>
                        <div style="color: #ffc107; font-size: 18px; font-weight: bold;">{tiempo_rec}</div>
                        <div style="color: #94a3b8; font-size: 11px; margin-top: 6px; line-height: 1.2;">Vuelta más rápida absoluta de la sesión.</div>
                    </div>
                """, unsafe_allow_html=True)
                
            with col_t2:
                st.markdown(f"""
                    <div style="background-color: #1e1e2f; padding: 18px; border-radius: 10px; border-left: 5px solid #28a745; text-align: center;">
                        <span style="font-size: 13px; color: #d4edda; font-weight: bold;">⏱️ MEJOR RITMO (VELOCIDAD)</span>
                        <div style="color: #ffffff; font-size: 22px; font-weight: bold; margin: 12px 0 6px 0;">{piloto_rit}</div>
                        <div style="color: #28a745; font-size: 18px; font-weight: bold;">{tiempo_rit}</div>
                        <div style="color: #94a3b8; font-size: 11px; margin-top: 6px; line-height: 1.2;">Mide la <b>velocidad pura (promedio de todos los tiempos de vuelta validos)</b>.</div>
                    </div>
                """, unsafe_allow_html=True)
                
            with col_t3:
                st.markdown(f"""
                    <div style="background-color: #1e1e2f; padding: 18px; border-radius: 10px; border-left: 5px solid #17a2b8; text-align: center;">
                        <span style="font-size: 13px; color: #d1ecf1; font-weight: bold;">📊 MEJOR REGULARIDAD (CONSISTENCIA)</span>
                        <div style="color: #ffffff; font-size: 22px; font-weight: bold; margin: 12px 0 6px 0;">{piloto_reg}</div>
                        <div style="color: #17a2b8; font-size: 18px; font-weight: bold;">{val_reg}</div>
                        <div style="color: #94a3b8; font-size: 11px; margin-top: 4px;">Ref: {ref_reg}</div>
                        <div style="color: #94a3b8; font-size: 11px; margin-top: 4px; line-height: 1.2;">Mide la <b>estabilidad (menor variacion/desvío entre vueltas)</b>.</div>
                    </div>
                """, unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)

            # --- DESPLEGABLES DEBAJO DE LAS TARJETAS ---
            col_d1, col_d2, col_d3 = st.columns(3)
            
            with col_d2:
                with st.expander("📋 Ver tabla completa de Ritmo"):
                    if not df_resumen_ritmo.empty:
                        ref_ritmo_ms = df_resumen_ritmo.iloc[0]["PromMs"]
                        for idx, row in df_resumen_ritmo.iterrows():
                            dif_ms = row["PromMs"] - ref_ritmo_ms
                            dif_str = f"+{dif_ms/1000:.3f}s" if idx > 0 else "Líder"
                            st.markdown(f"**{idx+1}. {row['Piloto']}** — {convertir_a_min_seg(row['PromMs'])} <span style='color: #94a3b8; font-size: 12px;'>({dif_str})</span>", unsafe_allow_html=True)
                    else:
                        st.caption("No hay pilotos que cumplan con el 75% en esta sesión.")
                        
            with col_d3:
                with st.expander("📋 Ver tabla de Regularidad"):
                    if not df_resumen_reg.empty:
                        for idx, row in df_resumen_reg.iterrows():
                            st.markdown(f"**{idx+1}. {row['Piloto']}** — ±{row['RegMs']/1000:.3f}s <span style='color: #94a3b8; font-size: 12px;'>(Ref: {convertir_a_min_seg(row['PromMs'])})</span>", unsafe_allow_html=True)
                    else:
                        st.caption("No hay pilotos que cumplan con el 75% en esta sesión.")

            st.markdown("<br>", unsafe_allow_html=True)

            # --- GRÁFICO DE EVOLUCIÓN DE RITMO ---
            import plotly.express as px

            st.markdown("### 📈 Gráfico de Evolución de Ritmo")
            
            fil_pc = st.checkbox("🧹 Filtrar vueltas de Pace Car", value=True, key="filtro_pace_car_stats")
            st.caption("💡 Detecta y oculta las vueltas neutralizadas por Pace Car.")

            df_grafico = df_analisis.copy()
            if fil_pc and vueltas_pace_car:
                df_grafico = df_grafico[~df_grafico["Vuelta"].isin(vueltas_pace_car)]

            df_grafico["Tiempo_Formateado"] = df_grafico["TiempoMs"].apply(convertir_a_min_seg)

            q_max = df_grafico["TiempoMs"].quantile(0.95) * 1.15 if not df_grafico.empty else 100000
            q_min = df_grafico["TiempoMs"].min() * 0.95

            fig = px.line(
                df_grafico, 
                x="Vuelta", 
                y="TiempoMs", 
                color="Piloto",
                markers=True,
                hover_data={"TiempoMs": False, "Tiempo_Formateado": True, "Vuelta": True}
            )

            paso_ms = 5000  
            inicio_ticks = int((q_min // paso_ms) * paso_ms)
            fin_ticks = int((q_max // paso_ms + 1) * paso_ms)
            valores_ticks = list(range(inicio_ticks, fin_ticks + paso_ms, paso_ms))
            labels_ticks = [f"{t//60000:02d}:{(t%60000)//1000:02d},000" for t in valores_ticks]

            fig.update_layout(
                xaxis_title="Número de Vuelta",
                yaxis_title="Tiempo de Vuelta",
                legend_title="Pilotos",
                hovermode="x unified",
                template="plotly_dark",
                height=550,
                xaxis=dict(dtick=1, showgrid=True, gridcolor='rgba(255, 255, 255, 0.1)'),
                yaxis=dict(
                    showgrid=True, 
                    gridcolor='rgba(255, 255, 255, 0.1)', 
                    range=[q_min, q_max],
                    tickmode='array',
                    tickvals=valores_ticks,
                    ticktext=labels_ticks
                )
            )
            fig.update_traces(
                line=dict(width=2.5), 
                marker=dict(size=6),
                hovertemplate="<b>%{customdata[1]}</b><br>Vuelta %{x}<br>Tiempo: <b>%{customdata[0]}</b><extra></extra>"
            )

            st.plotly_chart(fig, use_container_width=True, key="plotly_evolucion_ritmo_stats")
        else:
            st.warning("⚠️ No hay suficientes datos o pilotos cargados para esta sesión en este circuito (o falta la columna 'TiempoMs').")
    else:
        st.info("No hay datos de comparativa ni de vueltas cargados.")

    # =========================================================================
    # 🕸️ PERFIL COMPARATIVO MULTIVARIABLE (GRÁFICO DE ARAÑA)
    # =========================================================================
    st.markdown("---")
    st.subheader("🕸️ Perfil Comparativo Multivariable")
    st.caption("Haz clic en los nombres de los pilotos en la leyenda para activar o desactivar su perfil.")

    # Desplegable integrado en la app con la explicación de cada arista
    with st.expander("ℹ️ ¿Cómo leer este gráfico? (Explicación de las métricas)"):
        st.markdown("""
        * **% Podios**: Mide la constancia en los puestos de vanguardia (porcentaje de fechas finalizadas entre los tres primeros).
        * **% Victorias**: Representa la efectividad de triunfo puro (porcentaje de fechas ganadas).
        * **Promedio de Puntos**: Evalúa la cosecha global a lo largo del campeonato (puntos promedio sumados por fecha).
        * **Ganancia de Posiciones**: Destaca la capacidad combativa y de avance en pista a lo largo de las competencias.
        * **% Ritmo Carrera**: Analiza la velocidad y el posicionamiento sostenido en base a la posición final promedio.
        """)

    try:
        if 'df_global' in locals() and not df_global.empty and 'todos_pilotos' in locals() and todos_pilotos:
            
            datos_radar = []
            total_fechas_torneo = len(fechas_reales) if 'fechas_reales' in locals() and len(fechas_reales) > 0 else 1

            for piloto in todos_pilotos:
                df_p = df_global[df_global["Piloto"] == piloto]
                df_p_carreras = df_p[df_p["Tipo"] == "Carrera"] if "Tipo" in df_p.columns else df_p

                posiciones = []
                puntos_totales_piloto = 0.0
                if "Posición" in df_p_carreras.columns:
                    for p_val in df_p_carreras["Posición"]:
                        try:
                            posiciones.append(int(p_val))
                        except (ValueError, TypeError):
                            pass
                
                if "Puntos" in df_p.columns:
                    puntos_totales_piloto = float(df_p["Puntos"].sum())

                cant_podios = sum(1 for p in posiciones if p in [1, 2, 3])
                cant_victorias = sum(1 for p in posiciones if p == 1)
                
                promedio_puntos = (puntos_totales_piloto / total_fechas_torneo) if total_fechas_torneo > 0 else 0.0
                pct_promedio_puntos = min(100.0, (promedio_puntos / 30.0) * 100.0)

                pos_prom = (sum(posiciones) / len(posiciones)) if posiciones else 15.0
                pct_ritmo = max(0.0, min(100.0, ((15.0 - pos_prom) / 14.0) * 100.0))
                ganancia_neta_pos = max(0.0, min(100.0, 50.0 + (15.0 - pos_prom) * 2.5)) 

                pct_podios = (cant_podios / total_fechas_torneo) * 100.0
                pct_victorias = (cant_victorias / total_fechas_torneo) * 100.0

                datos_radar.append({
                    "Piloto": piloto,
                    "pct_podios": pct_podios,
                    "cant_podios": cant_podios,
                    "pct_victorias": pct_victorias,
                    "cant_victorias": cant_victorias,
                    "pct_promedio_puntos": pct_promedio_puntos,
                    "promedio_puntos": promedio_puntos,
                    "ganancia_neta_pos": ganancia_neta_pos,
                    "pct_ritmo": pct_ritmo,
                    "pos_prom": pos_prom,
                    "total_fechas": total_fechas_torneo
                })

            filas_plotly = []
            for d in datos_radar:
                piloto_name = d["Piloto"]
                metricas = [
                    ("% Podios", d["pct_podios"], f"{d['pct_podios']:.1f}% ({d['cant_podios']}/{d['total_fechas']} fechas)"),
                    ("% Victorias", d["pct_victorias"], f"{d['pct_victorias']:.1f}% ({d['cant_victorias']}/{d['total_fechas']} fechas)"),
                    ("Promedio de Puntos", d["pct_promedio_puntos"], f"{d['promedio_puntos']:.1f} pts/fecha"),
                    ("Ganancia de Posiciones", d["ganancia_neta_pos"], f"Ritmo competitivo global"),
                    ("% Ritmo Carrera", d["pct_ritmo"], f"P{d['pos_prom']:.1f} Promedio")
                ]
                for eje, val_real_pct, txt_hover in metricas:
                    filas_plotly.append({
                        "Piloto": piloto_name,
                        "Métrica": eje,
                        "Valor_Norm": max(0.0, min(100.0, float(val_real_pct))),
                        "Valor_Real": txt_hover
                    })

            df_radar = pd.DataFrame(filas_plotly)

            listas_cerradas = []
            for piloto_name in todos_pilotos:
                df_p_radar = df_radar[df_radar["Piloto"] == piloto_name].copy()
                if not df_p_radar.empty:
                    primera_fila = df_p_radar.iloc[[0]].copy()
                    df_p_radar = pd.concat([df_p_radar, primera_fila], ignore_index=True)
                    listas_cerradas.append(df_p_radar)

            if listas_cerradas:
                df_radar = pd.concat(listas_cerradas, ignore_index=True)

            col_izq_r, col_centro_r, col_der_r = st.columns([0.2, 3, 0.2])

            with col_centro_r:
                fig_radar = px.line_polar(
                    df_radar,
                    r="Valor_Norm",
                    theta="Métrica",
                    color="Piloto",
                    line_close=True,
                    template="plotly_dark",
                    custom_data=["Valor_Real", "Piloto"]
                )

                fig_radar.update_traces(
                    fill='toself',
                    opacity=0.35,
                    line=dict(width=3),
                    marker=dict(size=8),
                    hoveron='points+fills', 
                    hovertemplate="🏎️ <b>%{customdata[1]}</b><br>📌 <b>%{theta}:</b> %{customdata[0]}<extra></extra>"
                )

                fig_radar.update_layout(
                    paper_bgcolor="#111827",
                    plot_bgcolor="#111827",
                    hovermode="closest",
                    polar=dict(
                        bgcolor="#111827",
                        radialaxis=dict(
                            visible=True,
                            range=[0, 105],
                            showticklabels=False,
                            linecolor="#374151",
                            gridcolor="#374151"
                        ),
                        angularaxis=dict(
                            gridcolor="#374151",
                            linecolor="#374151",
                            tickfont=dict(size=12, color="#ffffff")
                        )
                    ),
                    margin=dict(l=40, r=40, t=20, b=30),
                    height=450,
                    showlegend=True,
                    legend=dict(
                        orientation="h",
                        yanchor="bottom",
                        y=-0.25,
                        xanchor="center",
                        x=0.5,
                        font=dict(size=12, color="#ffffff")
                    )
                )

                st.plotly_chart(fig_radar, use_container_width=True, key="radar_actualizado_campeonato_con_expander")
        else:
            st.info("ℹ️ Sube archivos de resultados para habilitar el perfil comparativo multivariable.")

    except Exception as e_radar:
        st.warning(f"Error generando el gráfico de radar: {e_radar}")

# --- VISTA: PERFIL POR TIPO DE CIRCUITO (RÁPIDO VS TÉCNICO) ---
elif seccion_menu == "Perfil de Circuitos":
    st.subheader("🗺️ Rendimiento por Tipo de Circuito (Basado en Clasificaciones)")
    st.markdown(
        "> *Analiza el comportamiento y la adaptación de los pilotos según el ADN del trazado, evaluando exclusivamente las sesiones de Clasificación (sin imprevistos de carrera).*"
    )
    
    # 📌 EXPLICACIÓN METODOLÓGICA CLARA PARA LA COMUNIDAD
    with st.expander("ℹ️ ¿Cómo se calculan estos valores y el perfil del piloto? (Click para leer)"):
        st.markdown("""
        ### Metodología de Análisis de Circuitos
        Para evitar que los imprevistos de carrera (toques, abandonos o despistes involuntarios) distorsionen el rendimiento real, este análisis se basa **exclusivamente en las sesiones de Clasificación** (la vuelta rápida cronometrada del sábado con pista limpia).
        
        **Paso a paso del cálculo:**
        1. **Clasificación del Trazado:** Cada circuito del torneo se categoriza automáticamente en una de tres familias según su ADN:
           - ⚡ **Veloces** (Pistas de velocidad pura / autovías / óvalos).
           - ⚖️ **Mixtos / Equilibrados** (Trazados de intermedia exigencia técnica y velocidad).
           - 🎯 **Trabados** (Circuitos lentos, técnicos y de máxima exigencia de adherencia).
        2. **Índice de Rendimiento Relativo (0 a 100):** Por cada sesión de clasificación, se evalúa la posición final obtenida por el piloto en relación al total de inscriptos de esa sesión. Al poleman se le asignan `100 puntos` y la escala desciende proporcionalmente hacia atrás. De esta forma, cada piloto compite contra su propio estándar de rendimiento.
        3. **Promedio por Categoría de Pista:** El sistema agrupa los puntajes obtenidos por cada piloto según el tipo de circuito donde se consiguieron y calcula un promedio independiente para *Veloces*, *Mixtos* y *Trabados*.
        4. **Determinación de la Especialidad:** Se compara el puntaje promedio obtenido en cada familia de circuitos. Aquella categoría donde el piloto obtenga su **puntuación más alta** se convierte en su perfil principal (ej. *Especialista en Velocidad Pura*, *Ritmo Equilibrado* o *Especialista en Pistas Trabadas*). Si no hay registros en alguna categoría, el sistema indica limpiamente *"Sin datos"* para mantener la equidad.
        """)

    if datos_comparativa_tiempos:
        import unicodedata
        
        def normalizar_texto(texto):
            if not texto:
                return ""
            nfkd_form = unicodedata.normalize('NFKD', str(texto))
            return "".join([c for c in nfkd_form if not unicodedata.combining(c)]).lower().strip()

        BASE_DATOS_CIRCUITOS = {
            # Veloces
            "Autódromo Oscar y Juan Gálvez": "Veloces", "Buenos Aires": "Veloces",
            "Autódromo de Rafaela": "Veloces", "Rafaela": "Veloces",
            "Autódromo de Rafaela (Variante Óvalo Puro sin chicanas)": "Veloces",
            "Autódromo Toay / Ciudad de Santa Rosa": "Veloces", "Toay": "Veloces",
            "Autódromo Termas": "Veloces", "Termas": "Veloces",
            "Autódromo de San Nicolás": "Veloces", "San Nicolás": "Veloces",
            "Autódromo Rubén Luis Di Palma": "Veloces", "Mar de Ajó": "Veloces",
            "Autódromo Ciudad de 9 de Julio": "Veloces", "9 de Julio": "Veloces",
            "Autódromo Juan Manuel Fangio": "Veloces", "Balcarce": "Veloces",
            "Autódromo Ciudad de Viedma": "Veloces", "Viedma": "Veloces",
            "Autódromo Parque Centenario": "Veloces", "Neuquén": "Veloces",
            "Autódromo General San Martín": "Veloces", "Comodoro Rivadavia": "Veloces",
            "Autódromo Ciudad de Concordia": "Veloces", "Concordia": "Veloces",
            "Autódromo Hermanos Emiliozzi": "Veloces", "Olavarría": "Veloces",
            "Autódromo Parque Ciudad de Río Cuarto": "Veloces", "Río Cuarto": "Veloces",
            "Autódromo El Calafate (Tierra Querida)": "Veloces", "El Calafate": "Veloces",
            "Autódromo de Las Flores": "Veloces", "Las Flores": "Veloces",
            "Autódromo Rosendo Hernández": "Veloces", "San Luis": "Veloces",

            # Mixtos / Equilibrados
            "Autódromo San Juan Villicum": "Mixtos / Equilibrados", "San Juan Villicum": "Mixtos / Equilibrados",
            "Autódromo Roberto Mouras": "Mixtos / Equilibrados", "La Plata": "Mixtos / Equilibrados",
            "Autódromo Jorge Ángel Pena": "Mixtos / Equilibrados", "San Martín (Mendoza)": "Mixtos / Equilibrados",
            "Autódromo Ciudad de Paraná": "Mixtos / Equilibrados", "Paraná": "Mixtos / Equilibrados",
            "Autódromo de Concepción del Uruguay": "Mixtos / Equilibrados", "Concepción del Uruguay": "Mixtos / Equilibrados",
            "Autódromo Eusebio Marcilla": "Mixtos / Equilibrados", "Junín": "Mixtos / Equilibrados",
            "Autódromo Oscar Cabalen": "Mixtos / Equilibrados", "Alta Gracia": "Mixtos / Equilibrados",
            "Autódromo Ciudad de Oberá": "Mixtos / Equilibrados", "Oberá": "Mixtos / Equilibrados",
            "Circuito Urbano La Pedrera": "Mixtos / Equilibrados", "Villa Mercedes": "Mixtos / Equilibrados",

            # Trabados
            "Autódromo Parque de la Velocidad": "Trabados", "San Jorge": "Trabados",
            "Autódromo Rosamonte": "Trabados", "Posadas": "Trabados",
            "Autódromo Eduardo Copello (El Zonda)": "Trabados", "Zonda (San Juan)": "Trabados",
            "Circuito Semipermanente Potrero de los Funes": "Trabados", "Potrero de los Funes": "Trabados",
            "Autódromo Ciudad de Pigüé": "Trabados", "Pigüé": "Trabados",
            "Autódromo El Triángulo": "Trabados", "General Roca": "Trabados",
            "Autódromo Municipal Juan Manuel Fangio": "Trabados", "Rosario": "Trabados",
            "Autódromo Parque Independencia (Histórico)": "Trabados",
            "Autódromo Juan Oria": "Trabados", "Marcos Juárez": "Trabados"
        }
        
        base_normalizada = {normalizar_texto(k): v for k, v in BASE_DATOS_CIRCUITOS.items()}
        
        st.sidebar.markdown("---")
        st.sidebar.subheader("⚙️ Configuración de Pistas")
        tipos_pista_disponibles = ["Todos", "Veloces", "Mixtos / Equilibrados", "Trabados"]
        tipo_filtro_pista = st.sidebar.radio("Filtrar análisis por tipo:", tipos_pista_disponibles)
        
        perfiles_pilotos = {}
        circuitos_no_encontrados = set()
        
        for circ, sesiones in datos_comparativa_tiempos.items():
            circ_norm = normalizar_texto(circ)
            
            if circ_norm not in base_normalizada:
                circuitos_no_encontrados.add(circ)
                continue
                
            tipo_pista = base_normalizada[circ_norm]
            
            if tipo_filtro_pista != "Todos" and tipo_filtro_pista != tipo_pista:
                continue
                
            # EXCLUSIVO: Solo procesamos la sesión de Clasificación
            if "Clasificación" in sesiones:
                items = sesiones["Clasificación"]
                total_autos = len(items)
                
                for idx, reg in enumerate(items):
                    match_piloto = re.search(r'[—\-]\s*(.+)$', reg['Pos'])
                    p_nombre_raw = match_piloto.group(1).strip() if match_piloto else reg['Pos']
                    
                    # 🔑 UNIFICAMOS EL NOMBRE ACÁ
                    p_nombre_oficial = unificar_piloto_manual(p_nombre_raw)
                    
                    t_str = reg['Tiempo']
                    try:
                        partes_min = t_str.split(':')
                        minutos = int(partes_min[0])
                        partes_seg = partes_min[1].split(',')
                        segundos = int(partes_seg[0])
                        milisegundos = int(partes_seg[1])
                        t_ms = (minutos * 60 * 1000) + (segundos * 1000) + milisegundos
                    except:
                        t_ms = None
                        
                    if t_ms and t_ms > 0:
                        rendimiento_clasificacion = max(0, 100 * (1 - (idx / max(1, total_autos))))
                        
                        if p_nombre_oficial not in perfiles_pilotos:
                            perfiles_pilotos[p_nombre_oficial] = {
                                "Veloces": {"suma": 0, "cant": 0},
                                "Mixtos / Equilibrados": {"suma": 0, "cant": 0},
                                "Trabados": {"suma": 0, "cant": 0}
                            }
                        
                        if tipo_pista in perfiles_pilotos[p_nombre_oficial]:
                            perfiles_pilotos[p_nombre_oficial][tipo_pista]["suma"] += rendimiento_clasificacion
                            perfiles_pilotos[p_nombre_oficial][tipo_pista]["cant"] += 1

        if circuitos_no_encontrados:
            st.error(f"⚠️ **Atención:** Los siguientes circuitos no tienen cargado el tipo de trazado en la base de datos maestra: `{', '.join(circuitos_no_encontrados)}`.")

        if perfiles_pilotos:
            st.markdown("### 📊 Índice de Velocidad Pura y Clasificación por ADN de Pista")
            st.caption("*(Evaluación estricta a una vuelta cronometrada)*")
            
            datos_tabla = []
            for piloto, tipos in perfiles_pilotos.items():
                prom_vel = (tipos["Veloces"]["suma"] / tipos["Veloces"]["cant"]) if tipos["Veloces"]["cant"] > 0 else None
                prom_mix = (tipos["Mixtos / Equilibrados"]["suma"] / tipos["Mixtos / Equilibrados"]["cant"]) if tipos["Mixtos / Equilibrados"]["cant"] > 0 else None
                prom_trab = (tipos["Trabados"]["suma"] / tipos["Trabados"]["cant"]) if tipos["Trabados"]["cant"] > 0 else None
                
                proms_validos = {
                    "⚡ Velocista Puro (Clasificación)": prom_vel,
                    "⚖ Ritmo Equilibrado (Clasificación)": prom_mix,
                    "🎯 Especialista en Pistas Trabadas (Clasificación)": prom_trab
                }
                proms_validos = {k: v for k, v in proms_validos.items() if v is not None}
                
                if proms_validos:
                    mejor_especialidad = max(proms_validos, key=proms_validos.get)
                else:
                    mejor_especialidad = "Sin datos suficientes"
                
                datos_tabla.append({
                    "Piloto": piloto,
                    "Veloces": f"{round(prom_vel, 1)} pts" if prom_vel is not None else "Sin datos",
                    "Mixtos": f"{round(prom_mix, 1)} pts" if prom_mix is not None else "Sin datos",
                    "Trabados": f"{round(prom_trab, 1)} pts" if prom_trab is not None else "Sin datos",
                    "Especialidad Sábados": mejor_especialidad,
                    "_sort_val": prom_vel if prom_vel is not None else 0
                })
            
            df_perfiles = pd.DataFrame(datos_tabla)
            df_perfiles = df_perfiles.sort_values(by="_sort_val", ascending=False).drop(columns=["_sort_val"]).reset_index(drop=True)
            
            st.dataframe(df_perfiles, use_container_width=True)
            
            st.markdown("### 📝 Perfiles de Clasificación Destacados")
            for _, row in df_perfiles.iterrows():
                st.info(f"👤 **{row['Piloto']}** — Especialidad sábados: **{row['Especialidad Sábados']}** (Veloces: `{row['Veloces']}` | Mixtos: `{row['Mixtos']}` | Trabados: `{row['Trabados']}`)")
        else:
            if not circuitos_no_encontrados:
                st.warning("No hay suficientes datos de clasificación para generar los perfiles con el filtro seleccionado.")
    else:
        st.info("Sube los datos del campeonato para habilitar el análisis de perfiles de circuito.")

elif seccion_menu == "⚔️ Premios Especiales":
    st.subheader("⚔️ Premios Especiales: Galardones de la Temporada")
    st.markdown(
        "> *Reconocimientos estadísticos al rendimiento puro, la inteligencia en carrera y las remontadas memorables.*"
    )

    # -------------------------------------------------------------
    # 1. EL KÁISER DE LA LARGADA
    # -------------------------------------------------------------
    kaiser_largada = pd.DataFrame()
    if 'df_vueltas_global' in locals() and not df_vueltas_global.empty:
        df_carrera_vueltas = df_vueltas_global[df_vueltas_global["Tipo"] == "Carrera"].copy()
        
        if not df_carrera_vueltas.empty:
            largada_stats_list = []
            for circuito, df_circ in df_carrera_vueltas.groupby("Circuito"):
                df_circ = df_circ.sort_values(by=["Piloto", "Vuelta"])
                df_circ["Tiempo_Acumulado"] = df_circ.groupby("Piloto")["TiempoMs"].cumsum()
                
                df_v1 = df_circ[df_circ["Vuelta"] == 1].sort_values(by="Tiempo_Acumulado").reset_index(drop=True)
                df_v1["Pos_V1"] = df_v1.index + 1
                
                df_v2 = df_circ[df_circ["Vuelta"] == 2].sort_values(by="Tiempo_Acumulado").reset_index(drop=True)
                df_v2["Pos_V2"] = df_v2.index + 1
                
                if not df_v1.empty and not df_v2.empty:
                    df_larga = pd.merge(df_v1[["Piloto", "Pos_V1"]], df_v2[["Piloto", "Pos_V2"]], on="Piloto", how="inner")
                    df_larga["Puestos_Ganados"] = df_larga["Pos_V1"] - df_larga["Pos_V2"]
                    df_larga["Circuito"] = circuito
                    largada_stats_list.append(df_larga)

            if largada_stats_list:
                df_todas_largadas = pd.concat(largada_stats_list, ignore_index=True)
                if "Piloto" in df_todas_largadas.columns:
                    kaiser_largada = df_todas_largadas.groupby("Piloto")["Puestos_Ganados"].sum().reset_index()
                    kaiser_largada = kaiser_largada.sort_values(by="Puestos_Ganados", ascending=False).reset_index(drop=True)

    # -------------------------------------------------------------
    # 2. EL REY DE LA POLE
    # -------------------------------------------------------------
    df_poles = pd.DataFrame()
    try:
        if 'datos_comparativa_tiempos' in locals() and datos_comparativa_tiempos:
            poles_list = []
            for circuito_name, circuito_data in datos_comparativa_tiempos.items():
                registros_clasif = circuito_data.get("Clasificación", [])
                for reg in registros_clasif:
                    texto_pos = str(reg.get("Pos", ""))
                    if "—" in texto_pos:
                        partes = texto_pos.split("—")
                        nombre_p = partes[-1].strip()
                        nums = re.findall(r'\d+', partes[0])
                        if nums:
                            p_num = int(nums[0])
                            if p_num == 1:
                                poles_list.append({"Piloto": nombre_p})
            
            if poles_list:
                df_p_temp = pd.DataFrame(poles_list)
                df_poles = df_p_temp.groupby("Piloto").size().reset_index(name="Poles")
                df_poles = df_poles.sort_values(by="Poles", ascending=False).reset_index(drop=True)
    except Exception:
        pass

    # -------------------------------------------------------------
    # 3. EL REY DE LA REMONTADA Y PODIOS
    # -------------------------------------------------------------
    df_rem_sum = pd.DataFrame()
    conteo_podios = pd.DataFrame()
    df_detalle_rem = pd.DataFrame()
    
    try:
        if 'df_global' in locals() and not df_global.empty:
            remontadas_list = []
            podios_list = []
            
            grid_salidas = {} 
            if 'datos_comparativa_tiempos' in locals() and datos_comparativa_tiempos:
                for circuito_name, circuito_data in datos_comparativa_tiempos.items():
                    registros_clasif = circuito_data.get("Clasificación", [])
                    for reg in registros_clasif:
                        texto_pos = str(reg.get("Pos", ""))
                        if "—" in texto_pos:
                            partes = texto_pos.split("—")
                            nombre_p = partes[-1].strip()
                            nums = re.findall(r'\d+', partes[0])
                            if nums:
                                p_num = int(nums[0])
                                grid_salidas[(str(circuito_name).strip(), nombre_p)] = p_num

            df_carreras = df_global[
                ~df_global["Tipo"].astype(str).str.lower().str.contains("sprint|pole|vuelta|vr", na=False)
            ].copy()
            
            if not df_carreras.empty:
                for circuito_curr, df_circ in df_carreras.groupby("Circuito"):
                    df_c = df_circ.copy()
                    
                    if "_Tiempo_ms" in df_c.columns:
                        df_c["_tiempo_orden"] = df_c["_Tiempo_ms"].apply(lambda x: float(x) if pd.notnull(x) and float(x) > 0 else float('inf'))
                        if "Vueltas" in df_c.columns:
                            df_c = df_c.sort_values(by=["Vueltas", "_tiempo_orden"], ascending=[False, True])
                        else:
                            df_c = df_c.sort_values(by="_tiempo_orden", ascending=True)
                        df_c = df_c.drop(columns=["_tiempo_orden"], errors="ignore")
                    
                    df_c = df_c.reset_index(drop=True)
                    df_c["Posicion_Real_Llegada"] = range(1, len(df_c) + 1)
                    
                    for _, row_c in df_c.iterrows():
                        pil = str(row_c["Piloto"]).strip()
                        pos_carrera = int(row_c["Posicion_Real_Llegada"])
                        circ_str = str(circuito_curr).strip()
                        
                        if pos_carrera <= 3:
                            podios_list.append({"Piloto": pil})
                        
                        pos_salida = grid_salidas.get((circ_str, pil), None)
                        if pos_salida is None:
                            for (c_k, p_k), p_sal_val in grid_salidas.items():
                                if c_k == circ_str and (p_k.lower() in pil.lower() or pil.lower() in p_k.lower()):
                                    pos_salida = p_sal_val
                                    break
                        
                        if pos_salida is not None:
                            rem = pos_salida - pos_carrera
                            remontadas_list.append({
                                "Circuito": circ_str,
                                "Piloto": pil,
                                "Salida": pos_salida,
                                "Llegada": pos_carrera,
                                "Remontada": rem
                            })

            if remontadas_list:
                df_r_temp = pd.DataFrame(remontadas_list)
                df_rem_sum = df_r_temp.groupby("Piloto")["Remontada"].sum().reset_index()
                df_rem_sum = df_rem_sum.sort_values(by="Remontada", ascending=False).reset_index(drop=True)
                df_rem_sum.columns = ["Piloto", "Balance Puestos"]
                df_detalle_rem = df_r_temp.sort_values(by="Remontada", ascending=False)

            if podios_list:
                df_p_temp = pd.DataFrame(podios_list)
                conteo_podios = df_p_temp.groupby("Piloto").size().reset_index(name="Podios")
                conteo_podios = conteo_podios.sort_values(by="Podios", ascending=False).reset_index(drop=True)

    except Exception as e:
        st.caption(f"Error calculando premios especiales: {e}")

    # -------------------------------------------------------------
    # RENDERIZADO EN PANTALLA (4 Columnas / Tarjetas Organizadas)
    # -------------------------------------------------------------
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 🚀 El Káiser de la Largada")
        st.caption("Saldo neto de posiciones ganadas entre el final de la vuelta 1 y la vuelta 2.")
        if not kaiser_largada.empty:
            df_k_view = kaiser_largada.copy()
            df_k_view.columns = ["Piloto", "Puestos Netos Ganados"]
            st.dataframe(df_k_view, use_container_width=True, hide_index=True)
            top_k = kaiser_largada.iloc[0]
            st.success(f"🏆 **{top_k['Piloto']}** lidera con **+{int(top_k['Puestos_Ganados'])}** puestos ganados.")
        else:
            st.info("Sin datos suficientes para calcular largadas.")

    with col2:
        st.markdown("### 👑 El Rey de la Pole")
        st.caption("Pilotos con mayor cantidad de mejores tiempos en clasificación.")
        if not df_poles.empty:
            st.dataframe(df_poles, use_container_width=True, hide_index=True)
            top_pole = df_poles.iloc[0]
            st.success(f"🏆 **{top_pole['Piloto']}** manda en los sábados con **{int(top_pole['Poles'])}** pole(s).")
        else:
            st.info("No se encontraron registros de poles.")

    st.markdown("---")
    
    col3, col4 = st.columns(2)
    with col3:
        st.markdown("### 🧗 El Rey de la Remontada")
        st.caption("Balance de posiciones (Clasificación vs. Bandera a cuadros en carrera).")
        
        if not df_rem_sum.empty:
            st.dataframe(df_rem_sum, use_container_width=True, hide_index=True)
            top_rem = df_rem_sum.iloc[0]
            val_top = int(top_rem['Balance Puestos'])
            simbolo = "+" if val_top > 0 else ""
            st.success(f"🏆 **{top_rem['Piloto']}** lidera el balance con un total de **{simbolo}{val_top}** puestos netos.")
            
            if not df_detalle_rem.empty:
                max_single = df_detalle_rem.iloc[0]
                if max_single['Remontada'] > 0:
                    st.info(f"🔥 **Mayor avance en una sola fecha:** {max_single['Piloto']} en **{max_single['Circuito']}** (Salió P{max_single['Salida']} ➔ Llegó P{max_single['Llegada']} | **+{max_single['Remontada']} puestos**).")
        else:
            st.info("Datos de posiciones pendientes de sincronización.")

    with col4:
        st.markdown("### 🍾 El Imán de Podios")
        st.caption("Pilotos con mayor cantidad de presencias en el podio (Top 3 de carrera).")
        if not conteo_podios.empty:
            st.dataframe(conteo_podios, use_container_width=True, hide_index=True)
            top_podio = conteo_podios.iloc[0]
            st.success(f"🏆 **{top_podio['Piloto']}** lidera los podios con **{int(top_podio['Podios'])}** visitas al estrado.")
        else:
            st.info("Cargando datos de podios...")