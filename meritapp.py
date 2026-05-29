import streamlit as st
import pandas as pd
import io

# Set page layout and title
st.set_page_config(page_title="Reservation Merit List Generator", layout="wide")

st.title("🎓 Reservation & Merit List Allocation System")
st.markdown("Upload your admission spreadsheet, configure your seat counts, and automatically generate the categorized selection lists.")

# Sidebar - Settings Configuration
st.sidebar.header("🔧 Allocation Configuration")
total_seats = st.sidebar.number_input("Total Number of Seats Available", min_value=1, value=50, step=1)

st.sidebar.subheader("Seat Quotas & Percentages")
st.sidebar.caption("Adjust the seat counts based on institutional guidelines:")

# Default seats for 50 total seats
ur_seats = st.sidebar.number_input("Unreserved (UR) Seats", min_value=0, value=23)
obc_seats = st.sidebar.number_input("OBC / MOBC + TGL Seats", min_value=0, value=9)
sc_seats = st.sidebar.number_input("Scheduled Caste (SC) Seats", min_value=0, value=3)
stp_seats = st.sidebar.number_input("ST - Plains (ST-P) Seats", min_value=0, value=5)
sth_seats = st.sidebar.number_input("ST - Hills (ST-H) Seats", min_value=0, value=3)
ews_seats = st.sidebar.number_input("EWS Seats", min_value=0, value=5)
special_seats = st.sidebar.number_input("Special Quota (NCC/Sports/Cultural/PWD) Seats", min_value=0, value=2)

allocated_sum = ur_seats + obc_seats + sc_seats + stp_seats + sth_seats + ews_seats + special_seats

if allocated_sum != total_seats:
    st.sidebar.warning(f"⚠️ Total allocated seats ({allocated_sum}) do not match total available seats ({total_seats}).")
else:
    st.sidebar.success("✅ Seat distribution matches total seats perfectly!")

# File Uploader
uploaded_file = st.file_uploader("Upload Applicant List (Excel or CSV format)", type=["csv", "xlsx"])

if uploaded_file is not None:
    # Read the file
    try:
        if uploaded_file.name.endswith('.csv'):
            df = pd.read_csv(uploaded_file)
        else:
            df = pd.read_excel(uploaded_file)
    except Exception as e:
        st.error(f"Error loading file: {e}")
        st.stop()
        
    st.success("File uploaded successfully!")
    
    # Column mapping section
    st.subheader("🔍 Verify Column Mapping")
    col1, col2, col3, col4 = st.columns(4)
    
    available_cols = df.columns.tolist()
    
    # Smart helper guessing columns
    def guess_col(options, keywords):
        for opt in options:
            if any(k in opt.upper() for k in keywords):
                return options.index(opt)
        return 0

    with col1:
        name_col = st.selectbox("Applicant Name Column", available_cols, index=guess_col(available_cols, ["NAME", "APPLICANT"]))
    with col2:
        pct_col = st.selectbox("Percentage Column", available_cols, index=guess_col(available_cols, ["PERCENT", "PCT", "MARKS"]))
    with col3:
        cat_col = st.selectbox("Category Column", available_cols, index=guess_col(available_cols, ["CATEGORY", "CASTE"]))
    with col4:
        ec_col = st.selectbox("Extra-Curricular / NCC Column", available_cols, index=guess_col(available_cols, ["EXTRA", "CURRICULAR", "NCC"]))

    # Clean and parse percentages
    df[pct_col] = pd.to_numeric(df[pct_col], errors='coerce')
    df = df.dropna(subset=[pct_col]).sort_values(by=pct_col, ascending=False).reset_index(drop=True)
    
    # Logic Processing
    selected_indices = set()
    
    # 1. Special Quota Selection
    # Select rows where extra curricular column is filled
    ec_candidates = df[df[ec_col].notna() & (df[ec_col].astype(str).str.strip() != "")]
    special_selected = ec_candidates.head(special_seats)
    selected_indices.update(special_selected.index.tolist())
    
    # 2. Unreserved (UR) Selection
    ur_pool = df[~df.index.isin(selected_indices)]
    ur_selected = ur_pool.head(ur_seats)
    selected_indices.update(ur_selected.index.tolist())
    
    # 3. Category Reservations mapping
    # Dynamic fuzzy matching for category names from dataset
    unique_categories = df[cat_col].unique().tolist()
    
    def get_matching_category(keywords):
        for c in unique_categories:
            if any(k in str(c).upper() for k in keywords):
                return c
        return None

    obc_cat_name = get_matching_category(["OBC", "MOBC"])
    sc_cat_name = get_matching_category(["SCHEDULED CASTE", "SC"])
    stp_cat_name = get_matching_category(["PLAINS", "ST(P)", "ST-P"])
    sth_cat_name = get_matching_category(["HILLS", "ST(H)", "ST-H"])
    ews_cat_name = get_matching_category(["EWS", "ECONOMIC"])
    
    # Extract categories
    obc_selected = df[(df[cat_col] == obc_cat_name) & (~df.index.isin(selected_indices))].head(obc_seats) if obc_cat_name else pd.DataFrame()
    selected_indices.update(obc_selected.index.tolist())
    
    sc_selected = df[(df[cat_col] == sc_cat_name) & (~df.index.isin(selected_indices))].head(sc_seats) if sc_cat_name else pd.DataFrame()
    selected_indices.update(sc_selected.index.tolist())
    
    stp_selected = df[(df[cat_col] == stp_cat_name) & (~df.index.isin(selected_indices))].head(stp_seats) if stp_cat_name else pd.DataFrame()
    selected_indices.update(stp_selected.index.tolist())
    
    sth_selected = df[(df[cat_col] == sth_cat_name) & (~df.index.isin(selected_indices))].head(sth_seats) if sth_cat_name else pd.DataFrame()
    selected_indices.update(sth_selected.index.tolist())
    
    ews_selected = df[(df[cat_col] == ews_cat_name) & (~df.index.isin(selected_indices))].head(ews_seats) if ews_cat_name else pd.DataFrame()
    selected_indices.update(ews_selected.index.tolist())

    # Tag each selected subset with its Final Selection Status
    ur_selected = ur_selected.copy(); ur_selected['Selection Category'] = 'Unreserved (UR)'
    obc_selected = obc_selected.copy(); obc_selected['Selection Category'] = 'OBC / MOBC'
    sc_selected = sc_selected.copy(); sc_selected['Selection Category'] = 'Scheduled Caste (SC)'
    stp_selected = stp_selected.copy(); stp_selected['Selection Category'] = 'ST (Plains)'
    sth_selected = sth_selected.copy(); sth_selected['Selection Category'] = 'ST (Hills)'
    ews_selected = ews_selected.copy(); ews_selected['Selection Category'] = 'EWS'
    special_selected = special_selected.copy(); special_selected['Selection Category'] = 'Special Quota (EC/NCC/Sports)'

    # Combine into a final consolidated active roster
    final_roster = pd.concat([ur_selected, obc_selected, sc_selected, stp_selected, sth_selected, ews_selected, special_selected])
    
    # Summary Metrics Dash
    st.subheader("📊 Roster Statistics")
    m1, m2, m3 = st.columns(3)
    m1.metric("Total Seats Filled", len(final_roster))
    m2.metric("Vacant/De-reserved Seats", total_seats - len(final_roster))
    m3.metric("Total Applications Processed", len(df))

    # Display tabs for each roster category
    st.subheader("📋 Generated Merit Lists")
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
        "Consolidated Full Roster", "Unreserved (UR)", "OBC / MOBC", "SC", "ST-Plains", "ST-Hills", "EWS", "Special Quota"
    ])
    
    cols_to_show = [name_col, pct_col, cat_col, ec_col, 'Selection Category']
    # Filter available show columns
    cols_to_show = [c for c in cols_to_show if c in final_roster.columns]

    with tab1:
        st.dataframe(final_roster[cols_to_show], use_container_width=True)
    with tab2:
        st.dataframe(ur_selected[cols_to_show] if not ur_selected.empty else pd.DataFrame(columns=cols_to_show), use_container_width=True)
    with tab3:
        st.dataframe(obc_selected[cols_to_show] if not obc_selected.empty else pd.DataFrame(columns=cols_to_show), use_container_width=True)
    with tab4:
        st.dataframe(sc_selected[cols_to_show] if not sc_selected.empty else pd.DataFrame(columns=cols_to_show), use_container_width=True)
    with tab5:
        st.dataframe(stp_selected[cols_to_show] if not stp_selected.empty else pd.DataFrame(columns=cols_to_show), use_container_width=True)
    with tab6:
        st.dataframe(sth_selected[cols_to_show] if not sth_selected.empty else pd.DataFrame(columns=cols_to_show), use_container_width=True)
    with tab7:
        st.dataframe(ews_selected[cols_to_show] if not ews_selected.empty else pd.DataFrame(columns=cols_to_show), use_container_width=True)
    with tab8:
        st.dataframe(special_selected[cols_to_show] if not special_selected.empty else pd.DataFrame(columns=cols_to_show), use_container_width=True)

    # Download Buttons
    st.subheader("📥 Export Roster")
    
    # Save to Excel in buffer
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        final_roster.to_excel(writer, sheet_name='Consolidated Roster', index=False)
        ur_selected.to_excel(writer, sheet_name='UR Merit List', index=False)
        obc_selected.to_excel(writer, sheet_name='OBC Merit List', index=False)
        sc_selected.to_excel(writer, sheet_name='SC Merit List', index=False)
        stp_selected.to_excel(writer, sheet_name='ST-Plains List', index=False)
        ews_selected.to_excel(writer, sheet_name='EWS List', index=False)
        special_selected.to_excel(writer, sheet_name='Special Quota List', index=False)
    
    st.download_button(
        label="📥 Download Sorted Merit Lists Workbook (.xlsx)",
        data=buffer.getvalue(),
        file_name="Finalized_Botany_Merit_Lists.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
