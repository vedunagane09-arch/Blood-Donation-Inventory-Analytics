# ============================================================
# BLOOD DONATION AND INVENTORY ANALYTICS DASHBOARD
# Streamlit + Python + Pandas + SQLite + Plotly
# Database: SQLite file "blood_bank.db" (read with sqlite3)
# ============================================================

import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px

from pathlib import Path
from datetime import date


# ============================================================
# 1. PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "blood_bank.db"


# ============================================================
# 2. PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Blood Donation and Inventory Analytics",
    page_icon="🩸",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# 3. DESIGN TOKENS AND CUSTOM CSS
# ============================================================

CRIMSON = "#b3202f"   # low stock, primary brand colour
TEAL = "#2a7f78"      # sufficient stock, donations
AMBER = "#c98b2b"     # blood issued
SLATE = "#3d5a80"     # hospitals
INK = "#25303f"       # text
GRID = "#e8e4e0"

STATUS_COLORS = {"Low Stock": CRIMSON, "Sufficient": TEAL}

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&display=swap');

html, body, .stApp, .stMarkdown, p, label, button, input,
h1, h2, h3, h4, h5 {{
    font-family: 'Manrope', sans-serif;
}}

.stApp {{
    background-color: #f6f4f2;
    color: {INK};
}}

.block-container {{
    padding-top: 2.2rem;
    padding-bottom: 3rem;
    max-width: 1280px;
}}

/* Headings */
h1 {{
    color: {CRIMSON};
    font-weight: 800;
    letter-spacing: -0.02em;
}}
h2, h3 {{
    color: {INK};
    font-weight: 700;
    letter-spacing: -0.01em;
}}

/* Sidebar */
[data-testid="stSidebar"] {{
    background-color: #ffffff;
    border-right: 1px solid {GRID};
}}

/* KPI cards */
[data-testid="stMetric"] {{
    background-color: #ffffff;
    padding: 18px 20px;
    border-radius: 12px;
    border: 1px solid {GRID};
    border-left: 4px solid {CRIMSON};
}}
[data-testid="stMetricLabel"] p {{
    font-weight: 600;
    color: #5b6573;
}}
[data-testid="stMetricValue"] {{
    font-weight: 800;
    color: {INK};
}}

/* Chart and table containers */
[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: #ffffff;
    border-radius: 12px;
}}

/* Buttons */
.stButton > button, .stDownloadButton > button {{
    border-radius: 10px;
    font-weight: 600;
    border: 1px solid {GRID};
}}
.stDownloadButton > button:hover, .stButton > button:hover {{
    border-color: {CRIMSON};
    color: {CRIMSON};
}}

/* Blood group stock tiles */
.stock-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(128px, 1fr));
    gap: 12px;
    margin: 0.25rem 0 1.5rem 0;
}}
.stock-tile {{
    background: #ffffff;
    border: 1px solid {GRID};
    border-radius: 12px;
    padding: 14px 16px 16px 16px;
}}
.stock-tile .group {{
    font-size: 1.5rem;
    font-weight: 800;
    color: {INK};
    line-height: 1.1;
}}
.stock-tile .units {{
    font-size: 0.95rem;
    color: #5b6573;
    margin-top: 2px;
}}
.stock-tile .bar {{
    height: 8px;
    background: #efebe8;
    border-radius: 4px;
    margin: 12px 0 8px 0;
    overflow: hidden;
}}
.stock-tile .fill {{
    height: 100%;
    border-radius: 4px;
}}
.stock-tile .state {{
    font-size: 0.8rem;
    font-weight: 700;
}}
.stock-tile.low {{
    border-color: #e7b9be;
}}

/* Keyboard focus */
button:focus-visible, input:focus-visible {{
    outline: 2px solid {CRIMSON};
    outline-offset: 2px;
}}
</style>
""", unsafe_allow_html=True)


# ============================================================
# 4. HELPERS
# ============================================================

def style_fig(fig, height=380):
    """Apply one consistent look to every Plotly chart."""
    fig.update_layout(
        template="plotly_white",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Manrope, sans-serif", color=INK),
        margin=dict(l=10, r=10, t=55, b=10),
        title=dict(font=dict(size=16)),
        legend_title_text="",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0)
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor=GRID)
    return fig


def show_chart(fig, height=380):
    """Draw a chart inside a bordered card."""
    with st.container(border=True):
        st.plotly_chart(
            style_fig(fig, height),
            use_container_width=True
        )


def stock_tiles(df):
    """One tile per blood group with a stock level bar.

    The bar is full at twice the reorder level, so the
    halfway mark is the point where stock becomes low.
    """
    tiles = []

    for _, row in df.iterrows():

        available = int(row["available_stock"])
        reorder = max(float(row["reorder_level"]), 1)
        is_low = row["Status"] == "Low Stock"

        percent = min(available / (reorder * 2), 1) * 100
        color = CRIMSON if is_low else TEAL
        label = "Reorder now" if is_low else "Sufficient"
        css = "stock-tile low" if is_low else "stock-tile"

        tiles.append(
            f'<div class="{css}">'
            f'<div class="group">{row["blood_group"]}</div>'
            f'<div class="units">{available:,} units</div>'
            f'<div class="bar"><div class="fill" '
            f'style="width:{percent:.0f}%;background:{color}"></div></div>'
            f'<div class="state" style="color:{color}">{label}</div>'
            f'</div>'
        )

    st.markdown(
        '<div class="stock-grid">' + "".join(tiles) + "</div>",
        unsafe_allow_html=True
    )


# ============================================================
# 5. LOAD DATA FROM SQLITE DATABASE
# ============================================================

@st.cache_data
def load_database(db_path, modified_time):

    with sqlite3.connect(db_path) as conn:

        stock = pd.read_sql_query(
            "SELECT * FROM blood_stock", conn
        )

        donations = pd.read_sql_query(
            "SELECT * FROM donations", conn
        )

        distribution = pd.read_sql_query(
            "SELECT * FROM distribution", conn
        )

        inventory = pd.read_sql_query("""
            SELECT *
            FROM blood_inventory_summary
            ORDER BY blood_group
        """, conn)

    # Convert date columns

    donations["donation_date"] = pd.to_datetime(
        donations["donation_date"], errors="coerce"
    )
    donations["expiry_date"] = pd.to_datetime(
        donations["expiry_date"], errors="coerce"
    )
    distribution["issue_date"] = pd.to_datetime(
        distribution["issue_date"], errors="coerce"
    )

    # Convert numeric columns

    donations["units"] = pd.to_numeric(
        donations["units"], errors="coerce"
    ).fillna(0)

    distribution["units_issued"] = pd.to_numeric(
        distribution["units_issued"], errors="coerce"
    ).fillna(0)

    for column in [
        "opening_stock",
        "total_donated",
        "total_issued",
        "calculated_stock",
        "reorder_level"
    ]:
        inventory[column] = pd.to_numeric(
            inventory[column], errors="coerce"
        ).fillna(0)

    return stock, donations, distribution, inventory


# ============================================================
# 6. CHECK DATABASE
# ============================================================

st.sidebar.title("🩸 Blood Bank")

if not DB_PATH.exists():

    st.error("Database not found.")
    st.write("Expected database location:")
    st.code(str(DB_PATH))
    st.info(
        "Download blood_bank.db from Google Colab "
        "and save it in the same folder as app.py."
    )
    st.stop()

try:

    stock, donations, distribution, inventory = load_database(
        str(DB_PATH),
        DB_PATH.stat().st_mtime
    )

except Exception as e:

    st.error(f"Could not load database: {e}")
    st.info(
        "Check that the database contains the blood_stock, "
        "donations and distribution tables and the "
        "blood_inventory_summary view."
    )
    st.stop()


# ============================================================
# 7. DATA PROCESSING
# ============================================================

today = pd.Timestamp(date.today())

approved = donations[
    donations["screening_status"].astype(str).str.strip().str.lower()
    == "approved"
].copy()

approved["is_expired"] = (
    approved["expiry_date"].notna()
    & (approved["expiry_date"] < today)
)

expired_by_group = (
    approved[approved["is_expired"]]
    .groupby("blood_group")["units"]
    .sum()
)

inventory["expired_units"] = (
    inventory["blood_group"].map(expired_by_group).fillna(0)
)

inventory["available_stock"] = (
    inventory["calculated_stock"] - inventory["expired_units"]
).clip(lower=0)

inventory["Status"] = inventory.apply(
    lambda row: (
        "Low Stock"
        if row["available_stock"] <= row["reorder_level"]
        else "Sufficient"
    ),
    axis=1
)


# ============================================================
# 8. SIDEBAR NAVIGATION AND FILTERS
# ============================================================

with st.sidebar:

    st.title("Navigation")

    page = st.radio(
        "Select section",
        [
            "Dashboard Overview",
            "Blood Inventory",
            "Donation Analytics",
            "Distribution Analytics",
            "Expiry Monitoring",
            "Reports"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.subheader("Filters")

    groups = ["All"] + sorted(
        inventory["blood_group"].dropna().unique().tolist()
    )

    selected_group = st.selectbox("Blood group", groups)

    valid_dates = pd.concat([
        donations["donation_date"],
        distribution["issue_date"]
    ]).dropna()

    if not valid_dates.empty:
        min_date = valid_dates.min().date()
        max_date = max(date.today(), valid_dates.max().date())
    else:
        min_date = date.today()
        max_date = date.today()

    start_date = st.date_input(
        "From date",
        value=min_date,
        min_value=min_date,
        max_value=max_date
    )

    end_date = st.date_input(
        "To date",
        value=max_date,
        min_value=min_date,
        max_value=max_date
    )

    st.divider()

    if st.button("🔄 Refresh data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.caption("Data source: SQLite database (blood_bank.db)")


# ============================================================
# 9. FILTER DATA
# ============================================================

if start_date > end_date:
    st.error("The start date cannot be after the end date.")
    st.stop()

filtered_donations = donations[
    donations["donation_date"].dt.date.between(start_date, end_date)
].copy()

filtered_distribution = distribution[
    distribution["issue_date"].dt.date.between(start_date, end_date)
].copy()

if selected_group != "All":

    filtered_donations = filtered_donations[
        filtered_donations["blood_group"] == selected_group
    ]
    filtered_distribution = filtered_distribution[
        filtered_distribution["blood_group"] == selected_group
    ]
    inventory_view = inventory[
        inventory["blood_group"] == selected_group
    ].copy()

else:

    inventory_view = inventory.copy()

approved_filtered = filtered_donations[
    filtered_donations["screening_status"].astype(str)
    .str.strip().str.lower() == "approved"
].copy()


# ============================================================
# 10. PAGE TITLE
# ============================================================

st.title("🩸 Blood Donation and Inventory Analytics")

st.caption(
    "Track blood availability, donations, hospital "
    "distribution and expiry in one place."
)


# ============================================================
# 11. DASHBOARD OVERVIEW
# ============================================================

if page == "Dashboard Overview":

    total_available = int(inventory_view["available_stock"].sum())
    total_donated = int(approved_filtered["units"].sum())
    total_issued = int(filtered_distribution["units_issued"].sum())
    low_count = int((inventory_view["Status"] == "Low Stock").sum())

    st.subheader("Stock by blood group")
    stock_tiles(inventory_view)

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Available blood units", f"{total_available:,}")
    c2.metric("Approved donations", f"{total_donated:,}")
    c3.metric("Blood units issued", f"{total_issued:,}")
    c4.metric("Low stock groups", low_count)

    st.write("")

    left, right = st.columns(2)

    with left:

        fig1 = px.bar(
            inventory_view,
            x="blood_group",
            y="available_stock",
            color="Status",
            color_discrete_map=STATUS_COLORS,
            text="available_stock",
            title="Available units by blood group",
            labels={
                "blood_group": "Blood group",
                "available_stock": "Available units"
            }
        )
        fig1.update_traces(textposition="outside")
        show_chart(fig1)

    with right:

        movement = inventory_view[
            ["blood_group", "total_donated", "total_issued"]
        ].melt(
            id_vars="blood_group",
            var_name="Movement",
            value_name="Units"
        )
        movement["Movement"] = movement["Movement"].map({
            "total_donated": "Donated",
            "total_issued": "Issued"
        })

        fig2 = px.bar(
            movement,
            x="blood_group",
            y="Units",
            color="Movement",
            barmode="group",
            color_discrete_map={"Donated": TEAL, "Issued": AMBER},
            title="Donated vs issued",
            labels={"blood_group": "Blood group"}
        )
        show_chart(fig2)

    # Monthly donation trend

    if not approved_filtered.empty:

        trend = approved_filtered.copy()
        trend["Month"] = (
            trend["donation_date"].dt.to_period("M").astype(str)
        )
        monthly = trend.groupby("Month", as_index=False)["units"].sum()

        fig3 = px.line(
            monthly,
            x="Month",
            y="units",
            markers=True,
            title="Approved donations per month",
            labels={"units": "Donated units"}
        )
        fig3.update_traces(line_color=CRIMSON, marker_color=CRIMSON)
        show_chart(fig3, 340)

    else:

        st.info("No approved donations in this date range.")

    # Hospital distribution

    if not filtered_distribution.empty:

        hospital_summary = (
            filtered_distribution
            .groupby("hospital", as_index=False)["units_issued"]
            .sum()
        )

        fig4 = px.bar(
            hospital_summary,
            x="hospital",
            y="units_issued",
            text="units_issued",
            title="Blood units distributed to hospitals",
            labels={"hospital": "Hospital", "units_issued": "Units issued"}
        )
        fig4.update_traces(marker_color=SLATE, textposition="outside")
        show_chart(fig4, 340)

    else:

        st.info("No hospital distribution records found.")

    # Inventory alerts

    st.subheader("Inventory alerts")

    low_stock = inventory_view[inventory_view["Status"] == "Low Stock"]

    if not low_stock.empty:

        st.warning(
            "Low stock: " + ", ".join(low_stock["blood_group"].tolist())
        )

        st.dataframe(
            low_stock[
                ["blood_group", "available_stock", "reorder_level"]
            ].rename(columns={
                "blood_group": "Blood Group",
                "available_stock": "Available Stock",
                "reorder_level": "Reorder Level"
            }),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.success("All selected blood groups have sufficient stock.")


# ============================================================
# 12. BLOOD INVENTORY PAGE
# ============================================================

elif page == "Blood Inventory":

    st.header("Blood inventory")

    st.write(
        "Opening stock, approved donations, issued units "
        "and the blood currently available."
    )

    display = inventory_view[
        [
            "blood_group",
            "opening_stock",
            "total_donated",
            "total_issued",
            "expired_units",
            "available_stock",
            "reorder_level",
            "Status"
        ]
    ].rename(columns={
        "blood_group": "Blood Group",
        "opening_stock": "Opening Stock",
        "total_donated": "Total Donated",
        "total_issued": "Total Issued",
        "expired_units": "Expired Units",
        "available_stock": "Available Stock",
        "reorder_level": "Reorder Level"
    })

    def highlight_status(row):
        if row["Status"] == "Low Stock":
            return ["background-color: #fbe4e6; color: #7a1420"] * len(row)
        return [""] * len(row)

    st.dataframe(
        display.style.apply(highlight_status, axis=1),
        use_container_width=True,
        hide_index=True
    )

    fig = px.bar(
        inventory_view,
        x="blood_group",
        y="available_stock",
        color="Status",
        color_discrete_map=STATUS_COLORS,
        text="available_stock",
        title="Available blood units",
        labels={
            "blood_group": "Blood group",
            "available_stock": "Available units"
        }
    )
    fig.update_traces(textposition="outside")
    show_chart(fig)

    low_stock = inventory_view[inventory_view["Status"] == "Low Stock"]

    if not low_stock.empty:

        st.error("Replenishment required for: "
                 + ", ".join(low_stock["blood_group"].tolist()))

        st.dataframe(
            low_stock[
                ["blood_group", "available_stock", "reorder_level"]
            ].rename(columns={
                "blood_group": "Blood Group",
                "available_stock": "Available Stock",
                "reorder_level": "Reorder Level"
            }),
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# 13. DONATION ANALYTICS PAGE
# ============================================================

elif page == "Donation Analytics":

    st.header("Donation analytics")

    c1, c2, c3 = st.columns(3)

    c1.metric("Donation records", len(filtered_donations))
    c2.metric("Approved donations", len(approved_filtered))
    c3.metric("Approved units", int(approved_filtered["units"].sum()))

    st.write("")

    if not approved_filtered.empty:

        trend = approved_filtered.copy()
        trend["Month"] = (
            trend["donation_date"].dt.to_period("M").astype(str)
        )
        monthly = trend.groupby("Month", as_index=False)["units"].sum()

        fig = px.line(
            monthly,
            x="Month",
            y="units",
            markers=True,
            title="Approved donations per month",
            labels={"units": "Donated units"}
        )
        fig.update_traces(line_color=CRIMSON, marker_color=CRIMSON)
        show_chart(fig, 340)

    else:

        st.info("No approved donations in this date range.")

    st.subheader("Donation records")

    st.dataframe(
        filtered_donations,
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# 14. DISTRIBUTION ANALYTICS PAGE
# ============================================================

elif page == "Distribution Analytics":

    st.header("Hospital distribution")

    c1, c2 = st.columns(2)

    c1.metric(
        "Units distributed",
        int(filtered_distribution["units_issued"].sum())
    )
    c2.metric(
        "Hospitals served",
        int(filtered_distribution["hospital"].nunique())
    )

    st.write("")

    if not filtered_distribution.empty:

        hospital_summary = (
            filtered_distribution
            .groupby("hospital", as_index=False)["units_issued"]
            .sum()
        )

        fig = px.bar(
            hospital_summary,
            x="hospital",
            y="units_issued",
            text="units_issued",
            title="Blood units distributed to hospitals",
            labels={"hospital": "Hospital", "units_issued": "Units issued"}
        )
        fig.update_traces(marker_color=SLATE, textposition="outside")
        show_chart(fig, 340)

        st.subheader("Distribution records")

        st.dataframe(
            filtered_distribution,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No distribution records found.")


# ============================================================
# 15. EXPIRY MONITORING PAGE
# ============================================================

elif page == "Expiry Monitoring":

    st.header("Expiry monitoring")

    expiry_days = st.slider(
        "Show batches expiring within this many days",
        min_value=1,
        max_value=60,
        value=30
    )

    expiry_limit = today + pd.Timedelta(days=expiry_days)

    expiry_view = approved[
        (approved["expiry_date"] >= today)
        & (approved["expiry_date"] <= expiry_limit)
    ].copy()

    expired_view = approved[approved["is_expired"]].copy()

    if selected_group != "All":
        expiry_view = expiry_view[
            expiry_view["blood_group"] == selected_group
        ]
        expired_view = expired_view[
            expired_view["blood_group"] == selected_group
        ]

    c1, c2 = st.columns(2)

    c1.metric("Expired batches", len(expired_view))
    c2.metric("Expiring soon", len(expiry_view))

    batch_columns = [
        "donation_id", "donor_id", "blood_group", "units", "expiry_date"
    ]

    st.subheader("Batches expiring soon")

    if not expiry_view.empty:
        st.dataframe(
            expiry_view[batch_columns].sort_values("expiry_date"),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.success("No approved batches expire in this period.")

    st.subheader("Expired batches")

    if not expired_view.empty:
        st.dataframe(
            expired_view[batch_columns].sort_values("expiry_date"),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.success("No expired approved batches found.")

    # Fast and slow moving groups

    st.subheader("Fast- and slow-moving blood groups")

    usage = inventory[["blood_group", "total_issued"]].copy()
    average_issued = usage["total_issued"].mean()

    usage["Movement"] = usage["total_issued"].apply(
        lambda x: "Fast-moving" if x > average_issued else "Slow-moving"
    )

    if selected_group != "All":
        usage = usage[usage["blood_group"] == selected_group]

    st.dataframe(
        usage.rename(columns={
            "blood_group": "Blood Group",
            "total_issued": "Total Units Issued"
        }),
        use_container_width=True,
        hide_index=True
    )


# ============================================================
# 16. REPORTS PAGE
# ============================================================

elif page == "Reports":

    st.header("Download reports")

    st.write(
        "Download the blood inventory, donation and hospital "
        "distribution reports as CSV files. Donation and "
        "distribution reports follow the filters in the sidebar."
    )

    reports = [
        (
            "Blood stock report",
            inventory,
            "blood_stock_report.csv"
        ),
        (
            "Donation report",
            filtered_donations,
            "donation_report.csv"
        ),
        (
            "Distribution report",
            filtered_distribution,
            "distribution_report.csv"
        ),
    ]

    for title, frame, file_name in reports:

        with st.container(border=True):

            left, right = st.columns([3, 1])

            left.markdown(f"**{title}**")
            left.caption(f"{len(frame):,} rows")

            right.download_button(
                "Download CSV",
                frame.to_csv(index=False).encode("utf-8"),
                file_name=file_name,
                mime="text/csv",
                use_container_width=True,
                key=file_name
            )


# ============================================================
# 17. FOOTER
# ============================================================

st.divider()

st.caption(
    "Blood Donation and Inventory Analytics Dashboard · "
    "Python, Pandas, SQLite, Streamlit, Plotly"
)    