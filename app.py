import streamlit as st
import pandas as pd
import re
from st_aggrid import AgGrid

# Page configuration
st.set_page_config(page_title="Motech Miami Catalog", layout="wide", page_icon="💻", initial_sidebar_state="expanded")

# Hide Streamlit watermark and padding for better iframe integration
st.markdown("""
    <style>
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header[data-testid="stHeader"] {visibility: visible; background: transparent; pointer-events: none;}
        [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] {visibility: hidden;}
        [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] {visibility: visible !important; pointer-events: auto !important; color: #40134e;}
        [data-testid="stSidebarCollapsedControl"] button, [data-testid="collapsedControl"] button {visibility: visible !important; pointer-events: auto !important; color: #40134e;}
        [data-testid="stSidebarCollapseButton"] {pointer-events: auto !important;}
        .block-container {padding: 0.65rem 1rem 0rem !important; max-width: 100%;}
        [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {gap: 0.55rem;}
        [data-testid="stSidebar"] {width: 200px !important; min-width: 200px !important; max-width: 200px !important;}
        [data-testid="stSidebarContent"] {padding-top: 0.5rem;}
        [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {padding: 1rem 0.65rem;}
        [data-testid="stSidebar"] [role="radiogroup"] label {padding: 0.55rem 0.65rem; border-radius: 6px; width: 100%; cursor: pointer;}
        [data-testid="stSidebar"] [role="radiogroup"] label:hover {background: #eae0ef;}
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background: #40134e; color: white !important;}
        [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {color: white !important;}
        [data-testid="stSidebar"] [role="radiogroup"] label:focus-within {outline: 2px solid #9866ac;}
        [data-testid="stSidebar"] h3 {font-size: 0.9rem; letter-spacing: 0.06em; color: #40134e;}
        [data-testid="stTextInput"] input {font-size: 0.85rem;}
        [data-testid="stExpander"] summary {padding-top: 0.35rem; padding-bottom: 0.35rem;}
        [data-testid="stSidebar"] {background: #f6f3f8; border-right: 1px solid #e5dce9;}
        [data-testid="stSidebar"] [role="radiogroup"] {gap: 0.15rem;}
        [data-testid="stSidebar"] label {color: #40134e;}
        h1 {font-size: 1.65rem !important; color: #40134e !important;}
        /* Visual refinements: keep native radio controls and keyboard navigation. */
        [data-testid="stSidebar"] [data-testid="stSidebarHeader"] {padding-bottom: 0; min-height: 2rem;}
        [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {padding: 0.25rem 0.5rem !important;}
        [data-testid="stSidebar"] [role="radiogroup"] {width: 100%; gap: 3px;}
        [data-testid="stSidebar"] [role="radiogroup"] label {box-sizing: border-box; display: flex; align-items: center; width: 100% !important; min-height: 34px; padding: 5px 8px !important; margin: 0;}
        [data-testid="stSidebar"] [role="radiogroup"] label > div:has(input[type="radio"]) {position: absolute !important; opacity: 0 !important; width: 1px !important; height: 1px !important; overflow: hidden;}
        [data-testid="stSidebar"] [role="radiogroup"] label p {font-size: 0.78rem; white-space: nowrap; margin: 0;}
        [data-testid="stSidebar"] [role="radiogroup"] label > div:last-child {flex: 1; min-width: 0;}
        [data-testid="stMainBlockContainer"] {padding-top: 0.4rem !important;}
        [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] {gap: 0.4rem;}
        [data-testid="stTextInput"] [data-baseweb="input"] {min-height: 34px;}
        h1 {padding: 0 !important; margin: 0 !important;}
    </style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data(file_path):
    xls = pd.ExcelFile(file_path)
    all_data = []
    
    for sheet in xls.sheet_names:
        df = pd.read_excel(file_path, sheet_name=sheet, header=1)
        
        # Limpiar espacios extra en los nombres de las columnas
        df.columns = df.columns.astype(str).str.strip()
        
        # Buscar la columna objetivo (MODEL AND DESCRIPTION)
        target_col = None
        for col in df.columns:
            if col.upper() in ['MODEL AND DESCRIPTION', 'MODEL & DESCRIPTION', 'MODELO Y DESCRIPCION', 'DESCRIPTION']:
                target_col = col
                break
        
        if target_col:
            if target_col != 'MODEL AND DESCRIPTION':
                df = df.rename(columns={target_col: 'MODEL AND DESCRIPTION'})
            
            df = df.dropna(subset=['MODEL AND DESCRIPTION'])
            df['Main Category'] = sheet
            all_data.append(df)
            
    if not all_data:
        st.error("No se encontraron pestañas válidas con la columna 'MODEL AND DESCRIPTION' en el Excel.")
        st.stop()
        
    df_final = pd.concat(all_data, ignore_index=True)
    
    if 'MOQ' not in df_final.columns:
        df_final['MOQ'] = "1"
    if 'ETA' not in df_final.columns:
        df_final['ETA'] = "In Stock"

    def extract_specs(row):
        desc = str(row['MODEL AND DESCRIPTION']).upper()
        
        cpu = "Other"
        if "CORE I3" in desc: cpu = "Intel Core i3"
        elif "CORE I5" in desc: cpu = "Intel Core i5"
        elif "CORE I7" in desc: cpu = "Intel Core i7"
        elif "CORE I9" in desc: cpu = "Intel Core i9"
        elif "CORE ULTRA" in desc: cpu = "Intel Core Ultra"
        elif "RYZEN 3" in desc: cpu = "AMD Ryzen 3"
        elif "RYZEN 5" in desc: cpu = "AMD Ryzen 5"
        elif "RYZEN 7" in desc: cpu = "AMD Ryzen 7"
        elif "RYZEN 9" in desc: cpu = "AMD Ryzen 9"
        elif "APPLE M" in desc: cpu = "Apple Silicon"
        
        ram_match = re.search(r'(\d+)\s*GB(?:\s*RAM)?', desc)
        ram = f"{ram_match.group(1)}GB" if ram_match else "N/A"
        
        storage_match = re.search(r'(\d+)\s*(?:GB|TB)\s*(?:SSD|HDD|NVME)', desc)
        storage = storage_match.group(0) if storage_match else "N/A"
        
        screen_match = re.search(r'(\d{2}(?:\.\d)?)\s*(?:"|”|-INCH|INCH|’)', desc)
        screen = f"{screen_match.group(1)}\"" if screen_match else "N/A"
        
        return pd.Series([cpu, ram, storage, screen])

    df_final[['Processor', 'RAM', 'Storage', 'Screen Size']] = df_final.apply(extract_specs, axis=1)
    return df_final

def get_stock_indicator(qty):
    try:
        if pd.isna(qty): return "⚪ N/A"
        qty_str = str(qty).replace('+', '').strip()
        qty_num = int(qty_str)
        if qty_num >= 50: return f"🟢 {qty} in stock"
        elif qty_num >= 10: return f"🟡 {qty} in stock"
        else: return f"🔴 {qty} in stock"
    except:
        return f"⚪ {qty}"

# --- VENTANA EMERGENTE (DIALOG) ---
@st.dialog("Product Details")
def show_product_details(row, price_display):
    st.markdown(f"#### {row['MODEL AND DESCRIPTION']}")
    st.markdown(f"<h2 style='color: #2e7d32;'>{price_display}</h2>", unsafe_allow_html=True)
    st.markdown(f"**Stock:** {row.get('QTY', 'N/A')} &nbsp; • &nbsp; **MOQ:** {row.get('MOQ', 'N/A')} &nbsp; • &nbsp; **ETA:** {row.get('ETA', 'N/A')} &nbsp; • &nbsp; **Condition:** {row.get('CONDITION', 'N/A')}")
    st.divider()
    
    col_label, col_value = st.columns([1, 2])
    with col_label:
        st.write("**Brand**")
        st.write("**SKU / Item**")
        st.write("**Processor**")
        st.write("**RAM Memory**")
        st.write("**Storage**")
        st.write("**Screen Size**")
        
    with col_value:
        st.write(str(row.get('BRAND', 'N/A')))
        st.code(str(row.get('ITEM', 'N/A')), language=None)
        st.write(str(row.get('Processor', 'N/A')))
        st.write(str(row.get('RAM', 'N/A')))
        st.write(str(row.get('Storage', 'N/A')))
        st.write(str(row.get('Screen Size', 'N/A')))

# --- CARGA DE DATOS ---
excel_file = "PRICE LIST - MOTECH MIAMI.xlsx"
try:
    df = load_data(excel_file)
except FileNotFoundError:
    st.error(f"File not found: {excel_file}")
    st.stop()

# --- CABECERA Y CONTRASEÑA DESTACADA ---
col_title, col_auth = st.columns([2, 1], vertical_alignment="center")

with col_title:
    st.title("Wholesale Catalog - Motech Miami")

with col_auth:
    WHOLESALE_PASSWORD = "MOTECHB2B"
    
    st.markdown("""
        <style>
            div[data-testid="stVerticalBlockBorderWrapper"] {
                border: 1px solid #e3d7eb !important;
                background: #f8f5fa !important;
                border-radius: 14px !important;
                padding: 5px 9px !important;
                box-shadow: none !important;
            }
        </style>
    """, unsafe_allow_html=True)
    
    with st.container(border=True):
        st.markdown("<div style='color: #40134e; font-weight: 800; font-size: 13px; letter-spacing: 1px; margin-bottom: 4px;'>B2B WHOLESALE ACCESS</div>", unsafe_allow_html=True)
        user_password = st.text_input(
            "Enter Wholesale Code to view pricing:", 
            type="password",
            placeholder="Enter access code here...",
            label_visibility="collapsed"
        )

# --- BÚSQUEDA Y NAVEGACIÓN DE CATEGORÍAS EN PESTAÑAS (TABS) ---
search_text = st.text_input("🔍 Search by Item/SKU, model, brand, or specification...", "", placeholder="Search by SKU, model, brand or specifications...", label_visibility="collapsed")

# Crear pestañas visibles para cada categoría
category_list = ["View All"] + list(df['Main Category'].unique())
with st.sidebar:
    st.markdown("### CATEGORIES")
    selected_category = st.radio("Categories", category_list, format_func=lambda cat: {"VIEW ALL": "▦", "HOT DEALS": "🔥", "LAPTOPS": "💻", "REFURBISHED": "↻", "ACCESORIES & OTHERS": "◈", "ACCESSORIES & OTHERS": "◈", "GAMING": "🎮", "DESKTOP": "▣"}.get(cat.strip().upper(), "▪") + "  " + ("Accessories & Others" if cat.strip().upper() in ("ACCESORIES & OTHERS", "ACCESSORIES & OTHERS") else cat.strip().title()), label_visibility="collapsed")
i = category_list.index(selected_category)

# Filtrar por categoría
if selected_category != "View All":
    filtered_df = df[df['Main Category'] == selected_category]
else:
    filtered_df = df.copy()
    
# Aplicar búsqueda global por texto
if search_text:
    item_mask = filtered_df['ITEM'].astype(str).str.contains(search_text, case=False, na=False) if 'ITEM' in filtered_df.columns else False
    model_mask = filtered_df['MODEL AND DESCRIPTION'].astype(str).str.contains(search_text, case=False, na=False) if 'MODEL AND DESCRIPTION' in filtered_df.columns else False
    brand_mask = filtered_df['BRAND'].astype(str).str.contains(search_text, case=False, na=False) if 'BRAND' in filtered_df.columns else False
    filtered_df = filtered_df[item_mask | model_mask | brand_mask]

# Filtros avanzados de especificaciones
if selected_category in ["LAPTOPS ", "GAMING", "DESKTOP", "View All"]:
    with st.expander("🛠️ Advanced Specifications Filters", expanded=False):
        col_a, col_b, col_c, col_d, col_e = st.columns(5)
        with col_a:
            brands = st.multiselect(f"Brand ({selected_category})", filtered_df['BRAND'].dropna().unique(), key=f"brand_{i}") if 'BRAND' in filtered_df.columns else []
            if brands: filtered_df = filtered_df[filtered_df['BRAND'].isin(brands)]
        with col_b:
            cpus = st.multiselect(f"Processor ({selected_category})", filtered_df['Processor'].unique(), key=f"cpu_{i}")
            if cpus: filtered_df = filtered_df[filtered_df['Processor'].isin(cpus)]
        with col_c:
            rams = st.multiselect(f"RAM ({selected_category})", filtered_df['RAM'].unique(), key=f"ram_{i}")
            if rams: filtered_df = filtered_df[filtered_df['RAM'].isin(rams)]
        with col_d:
            storages = st.multiselect(f"Storage ({selected_category})", filtered_df['Storage'].unique(), key=f"storage_{i}")
            if storages: filtered_df = filtered_df[filtered_df['Storage'].isin(storages)]
        with col_e:
            screens = st.multiselect(f"Screen Size ({selected_category})", filtered_df['Screen Size'].unique(), key=f"screen_{i}")
            if screens: filtered_df = filtered_df[filtered_df['Screen Size'].isin(screens)]

# PREPARAR Y MOSTRAR TABLA
st.markdown(f"**Showing {len(filtered_df)} available products in `{selected_category}`.** · *Click on any row to view full details.*")

visible_columns = ['BRAND', 'ITEM', 'MODEL AND DESCRIPTION', 'QTY', 'MOQ', 'ETA', 'PRICE', 'CONDITION']
available_visible_cols = [col for col in visible_columns if col in filtered_df.columns]
display_df = filtered_df[available_visible_cols].copy()

if 'QTY' in display_df.columns:
    display_df['QTY'] = display_df['QTY'].apply(get_stock_indicator)

if user_password == WHOLESALE_PASSWORD:
    if 'PRICE' in display_df.columns:
        display_df['PRICE'] = display_df['PRICE'].apply(lambda x: f"${x:,.2f}" if pd.notnull(x) and isinstance(x, (int, float)) else x)
else:
    if 'PRICE' in display_df.columns:
        display_df['PRICE'] = "🔒 Hidden"

# Tabla de prueba: solo se reemplaza el componente visual.
grid_df = display_df.reset_index(drop=True).copy()
grid_df["_motech_row_id"] = range(len(grid_df))
widths = {"BRAND": 85, "ITEM": 175, "MODEL AND DESCRIPTION": 780,
          "QTY": 125, "MOQ": 65, "ETA": 60, "PRICE": 105, "CONDITION": 115}
grid_options = {
    "columnDefs": [
        {"field": c, "headerName": c, "width": widths.get(c, 100),
         "minWidth": 260 if c == "MODEL AND DESCRIPTION" else widths.get(c, 100),
         **({"flex": 1} if c == "MODEL AND DESCRIPTION" else {})}
        for c in available_visible_cols
    ] + [{"field": "_motech_row_id", "hide": True, "suppressColumnsToolPanel": True}],
    "defaultColDef": {"sortable": True, "resizable": True, "suppressMovable": True},
    "rowSelection": {"mode": "singleRow", "checkboxes": True,
                     "enableClickSelection": True},
    "selectionColumnDef": {"width": 38, "minWidth": 38, "maxWidth": 38,
                           "resizable": False, "headerClass": "motech-selection-header",
                           "cellClass": "motech-selection-cell"},
    "rowHeight": 28,
    "headerHeight": 32,
    "theme": "legacy",
}
custom_css = {
    ".ag-header": {"background-color": "#40134E !important", "color": "#FFFFFF !important"},
    ".ag-header-cell": {"background-color": "#40134E !important", "color": "#FFFFFF !important"},
    ".ag-header-cell-text": {"color": "#FFFFFF !important", "font-weight": "600"},
    ".ag-header .ag-icon": {"color": "#FFFFFF !important"},
    ".ag-header-cell.motech-selection-header": {"background-color": "#FFFFFF !important", "color": "#20242D !important"},
    ".ag-cell.motech-selection-cell": {"background-color": "#FFFFFF !important"},
    ".ag-row": {"background-color": "#FFFFFF"},
    ".ag-cell": {"font-size": "12px", "padding-left": "6px", "padding-right": "6px"},
}
# Cambiar filtros o autorización reinicia la selección, evitando filas obsoletas.
import hashlib
view_key = hashlib.sha256(pd.util.hash_pandas_object(grid_df, index=True).values.tobytes()).hexdigest()[:20]
event = AgGrid(grid_df, gridOptions=grid_options, height=950,
               theme="streamlit", custom_css=custom_css,
               update_on=["selectionChanged"],
               key=f"motech_grid_{i}_{view_key}",
               allow_unsafe_jscode=False, enable_enterprise_modules=False)
selected = event.selected_rows
if isinstance(selected, pd.DataFrame):
    selected = selected.to_dict("records")
if selected is not None and len(selected) > 0:
    selected_index = int(selected[0]["_motech_row_id"])
    if 0 <= selected_index < len(filtered_df):
        selected_row = filtered_df.iloc[selected_index]
        price_val = display_df.iloc[selected_index]['PRICE'] if 'PRICE' in display_df.columns else "🔒 Hidden"
        show_product_details(selected_row, price_val)
