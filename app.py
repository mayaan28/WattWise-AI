import streamlit as st
import plotly.express as px
import pandas as pd
import html

from calculations import analyze_bill, summarize_history, bill_changes
from ai_advisor import generate_advice, extract_bill_details
from database import create_database, save_bill, get_all_bills, delete_bill
from bill_reader import read_pdf_bill


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="WattWise AI | Energy Management",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

create_database()


# ==================================================
# CUSTOM CSS - LIGHT AND DARK MODE
# ==================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

.stApp {
    font-family: 'Inter', sans-serif;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1450px;
}

section[data-testid="stSidebar"] {
    border-right: 1px solid rgba(128,128,128,0.2);
}

.sidebar-brand {
    color: #20B875;
    font-size: 25px;
    font-weight: 800;
    margin-bottom: 2px;
}

.sidebar-caption {
    color: var(--text-color);
    opacity: 0.7;
    font-size: 12px;
    margin-bottom: 25px;
}

.main-title {
    color: var(--text-color);
    font-size: 30px;
    font-weight: 800;
    margin-bottom: 5px;
}

.subtitle {
    color: var(--text-color);
    opacity: 0.7;
    font-size: 14px;
    margin-bottom: 25px;
}

.section-title {
    color: var(--text-color);
    font-size: 21px;
    font-weight: 700;
    margin-top: 15px;
    margin-bottom: 15px;
}

.metric-card {
    background: var(--secondary-background-color);
    border: 1px solid rgba(128,128,128,0.25);
    border-radius: 14px;
    padding: 22px;
    min-height: 125px;
}

.metric-label {
    color: var(--text-color);
    opacity: 0.75;
    font-size: 13px;
    font-weight: 600;
}

.metric-value {
    color: #20B875 !important;
    font-size: 27px;
    font-weight: 800;
    margin-top: 8px;
}

.metric-note {
    color: var(--text-color);
    opacity: 0.7;
    font-size: 12px;
    margin-top: 5px;
}

div[data-testid="stForm"] {
    background: var(--secondary-background-color);
    border: 1px solid rgba(128,128,128,0.25);
    border-radius: 14px;
    padding: 24px;
}

.stButton > button,
.stDownloadButton > button {
    border-radius: 9px;
    font-weight: 600;
    min-height: 42px;
}

div[data-testid="stDataFrame"] {
    border: 1px solid rgba(128,128,128,0.2);
    border-radius: 10px;
}

.advice-card {
    background: var(--secondary-background-color);
    color: var(--text-color);
    border: 1px solid rgba(128,128,128,0.25);
    border-left: 4px solid #20B875;
    border-radius: 10px;
    padding: 16px;
    margin-bottom: 12px;
}

.footer {
    color: var(--text-color);
    opacity: 0.65;
    text-align: center;
    font-size: 12px;
    padding: 25px 0 10px 0;
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# SESSION STATE
# ==================================================

if "bill_result" not in st.session_state:
    st.session_state.bill_result = None

if "bill_advice" not in st.session_state:
    st.session_state.bill_advice = []

if "selected_page" not in st.session_state:
    st.session_state.selected_page = "Dashboard"

# Apply a page change requested by navigate_to() before the menu is created
if "pending_page" in st.session_state:
    st.session_state.selected_page = st.session_state.pop("pending_page")

if "extracted_bill_text" not in st.session_state:
    st.session_state.extracted_bill_text = ""

if "extracted_bill_details" not in st.session_state:
    st.session_state.extracted_bill_details = {}

if "billing_month_input" not in st.session_state:
    st.session_state.billing_month_input = "January"

if "units_input" not in st.session_state:
    st.session_state.units_input = 0

if "total_bill_input" not in st.session_state:
    st.session_state.total_bill_input = 0.0

if "previous_units_input" not in st.session_state:
    st.session_state.previous_units_input = 0


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def get_records():

    records = get_all_bills()

    if not records:
        return pd.DataFrame(
            columns=[
                "id",
                "billing_month",
                "units",
                "total_bill",
                "previous_units"
            ]
        )

    return pd.DataFrame(
        records,
        columns=[
            "id",
            "billing_month",
            "units",
            "total_bill",
            "previous_units"
        ]
    )


def section_heading(title, subtitle=None):

    st.markdown(
        f'<div class="section-title">{title}</div>',
        unsafe_allow_html=True
    )

    if subtitle:
        st.caption(subtitle)


def metric_card(label, value, note=""):

    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def show_advice(advice_list):

    if not advice_list:
        st.info("No recommendations available yet.")
        return

    for advice in advice_list:

        st.markdown(
            f"""
            <div class="advice-card">
                {advice}
            </div>
            """,
            unsafe_allow_html=True
        )


def navigate_to(page):

    # Store the target; it is applied before the sidebar menu is created
    st.session_state.pending_page = page
    st.rerun()


def number_value(value, default=0):

    try:

        if value is None:
            return default

        cleaned = (
            str(value)
            .replace(",", "")
            .replace("Rs.", "")
            .replace("Rs", "")
            .strip()
        )

        if not cleaned:
            return default

        return float(cleaned)

    except (ValueError, TypeError):

        return default


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

with st.sidebar:

    st.markdown(
        '<div class="sidebar-brand">⚡ WattWise AI</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="sidebar-caption">Smart Electricity Management</div>',
        unsafe_allow_html=True
    )

    pages = [
        "Dashboard",
        "Analyze Bill",
        "AI Energy Advisor",
        "Bill History",
        "About WattWise"
    ]

    selected_page = st.radio(
        "NAVIGATION",
        pages,
        key="selected_page"
    )

    st.divider()

    st.caption("AI-powered electricity insights")
    st.caption("Made for smarter energy usage")


# ==================================================
# LOAD DATABASE
# ==================================================

df = get_records()


# ==================================================
# DASHBOARD
# ==================================================

if selected_page == "Dashboard":

    st.markdown(
        '<div class="main-title">Dashboard</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Your electricity usage overview and insights.</div>',
        unsafe_allow_html=True
    )

    if not df.empty:

        total_bills = len(df)
        total_units = int(df["units"].sum())
        total_amount = float(df["total_bill"].sum())

        latest_bill = df.iloc[-1]

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            metric_card(
                "TOTAL BILLS",
                total_bills,
                "Bills analyzed"
            )

        with col2:
            metric_card(
                "TOTAL UNITS",
                f"{total_units:,}",
                "Units recorded"
            )

        with col3:
            metric_card(
                "TOTAL BILL AMOUNT",
                f"Rs. {total_amount:,.0f}",
                "Combined bill amounts"
            )

        with col4:
            metric_card(
                "LATEST USAGE",
                f"{int(latest_bill['units']):,} kWh",
                str(latest_bill["billing_month"])
            )

        st.write("")

        section_heading("Electricity Consumption")

        fig = px.bar(
            df,
            x="billing_month",
            y="units",
            labels={
                "billing_month": "Billing Month",
                "units": "Units Consumed"
            },
            text="units"
        )

        fig.update_traces(
            marker_color="#20B875",
            textposition="outside"
        )

        fig.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font_color=st.get_option("theme.textColor"),
            margin=dict(l=10, r=10, t=20, b=10),
            xaxis_title=None,
            yaxis_title="Units",
            showlegend=False
        )

        st.plotly_chart(fig, use_container_width=True)

        section_heading("Recent Bill History")

        recent_df = df.tail(5).iloc[::-1]

        st.dataframe(
            recent_df[
                ["billing_month", "units", "total_bill"]
            ].rename(
                columns={
                    "billing_month": "Billing Month",
                    "units": "Units",
                    "total_bill": "Bill Amount (Rs.)"
                }
            ),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "Welcome to WattWise AI! You have not analyzed any electricity bills yet."
        )

        st.write("Analyze your first electricity bill to get started.")

        if st.button("Analyze Your First Bill", type="primary"):
            navigate_to("Analyze Bill")

    st.write("")

    section_heading("Quick Actions")

    q1, q2 = st.columns(2)

    with q1:

        if st.button(
            "⚡ Analyze Electricity Bill",
            use_container_width=True
        ):
            navigate_to("Analyze Bill")

    with q2:

        if st.button(
            "🤖 Get AI Energy Advice",
            use_container_width=True
        ):
            navigate_to("AI Energy Advisor")


# ==================================================
# ANALYZE BILL
# ==================================================

elif selected_page == "Analyze Bill":

    st.markdown(
        '<div class="main-title">Analyze Your Electricity Bill</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Upload your bill or enter details manually to analyze electricity usage.</div>',
        unsafe_allow_html=True
    )

    # ----------------------------------------------
    # PDF UPLOAD
    # ----------------------------------------------

    section_heading("Upload Your Electricity Bill")

    uploaded_file = st.file_uploader(
        "Drag and drop your electricity bill here",
        type=["pdf"],
        help="Upload your electricity bill in PDF format.",
        key="bill_pdf_upload"
    )

    if uploaded_file is not None:

        st.success(f"Uploaded successfully: {uploaded_file.name}")

        if st.button("Extract Bill Information", type="primary"):

            with st.spinner(
                "Reading PDF and extracting bill details using Gemini..."
            ):

                extracted_text = read_pdf_bill(uploaded_file)

                st.session_state.extracted_bill_text = extracted_text

                if extracted_text and not extracted_text.startswith("Error"):

                    details = extract_bill_details(extracted_text)

                    if "error" in details:

                        st.error(details["error"])

                    else:

                        months = [
                            "January", "February", "March", "April",
                            "May", "June", "July", "August",
                            "September", "October", "November", "December"
                        ]

                        extracted_month = str(
                            details.get("billing_month") or ""
                        )

                        matching_month = next(
                            (
                                month for month in months
                                if month.lower() in extracted_month.lower()
                            ),
                            None
                        )

                        extracted_units = int(
                            number_value(details.get("units"))
                        )

                        extracted_previous = int(
                            number_value(details.get("previous_units"))
                        )

                        extracted_total = number_value(
                            details.get("total_bill")
                        )

                        # Store values for the form widgets
                        if matching_month:

                            st.session_state["billing_month_input"] = matching_month

                        st.session_state["units_input"] = extracted_units

                        st.session_state["previous_units_input"] = extracted_previous

                        st.session_state["total_bill_input"] = extracted_total

                        st.session_state.extracted_bill_details = details

                        st.success(
                            "Bill information extracted successfully!"
                        )

                        # Refresh the page to show extracted values
                        st.rerun()

    if st.session_state.extracted_bill_text:

        st.text_area(
            "Extracted PDF Text",
            value=st.session_state.extracted_bill_text,
            height=250,
            disabled=True
        )

        st.caption(
            "Review the extracted information and enter the correct values in the form below."
        )

    st.divider()

    # ----------------------------------------------
    # MANUAL BILL DETAILS FORM
    # ----------------------------------------------

    section_heading("Enter Bill Information")

    months = [
        "January", "February", "March", "April",
        "May", "June", "July", "August",
        "September", "October", "November", "December"
    ]

    # Hint: the latest saved bill, to help fill in Previous Month Units
    if not df.empty:

        latest_saved = df.iloc[-1]

        st.caption(
            f"Your latest saved bill: {latest_saved['billing_month']} "
            f"({int(latest_saved['units']):,} kWh, "
            f"Rs. {latest_saved['total_bill']:,.0f}). If that was last month, "
            "use its units as Previous Month Units and the bill will be "
            "compared with it."
        )

    with st.form("bill_analysis_form"):

        col1, col2 = st.columns(2)

        with col1:

            billing_month = st.selectbox(
                "Billing Month",
                months,
                key="billing_month_input"
            )

            units = st.number_input(
                "Electricity Units Consumed (kWh)",
                min_value=0,
                step=1,
                key="units_input"
            )

        with col2:

            total_bill = st.number_input(
                "Total Bill Amount (Rs.)",
                min_value=0.0,
                step=100.0,
                key="total_bill_input"
            )

            previous_units = st.number_input(
                "Previous Month Units",
                min_value=0,
                step=1,
                key="previous_units_input"
            )

        submitted = st.form_submit_button(
            "Analyze My Bill",
            type="primary",
            use_container_width=True
        )

    # ----------------------------------------------
    # BILL ANALYSIS
    # ----------------------------------------------

    if submitted:

        if units <= 0:

            st.error(
                "Please enter electricity units greater than zero."
            )

        elif total_bill <= 0:

            st.error(
                "Please enter a valid bill amount."
            )

        else:

            try:

                # Compare with the last saved bill when its units match
                # the Previous Month Units entered in the form
                previous_bill = None

                if not df.empty:

                    last_saved = df.iloc[-1]

                    if int(last_saved["units"]) == int(previous_units):
                        previous_bill = float(last_saved["total_bill"])

                result = analyze_bill(
                    units,
                    total_bill,
                    previous_units,
                    previous_bill
                )

                st.session_state.bill_result = result

                with st.spinner(
                    "Generating AI energy-saving advice..."
                ):

                    advice = generate_advice(
                        units,
                        total_bill,
                        previous_units
                    )

                st.session_state.bill_advice = advice

                save_bill(
                    billing_month,
                    units,
                    total_bill,
                    previous_units
                )

                st.success(
                    "Your electricity bill has been analyzed successfully!"
                )

                df = get_records()

            except Exception as error:

                st.error(
                    f"Something went wrong: {error}"
                )

    # ----------------------------------------------
    # ANALYSIS RESULTS
    # ----------------------------------------------

    if st.session_state.bill_result:

        result = st.session_state.bill_result

        st.divider()

        section_heading("Bill Analysis Results")

        c1, c2, c3 = st.columns(3)

        with c1:

            metric_card(
                "UNITS CONSUMED",
                f"{result['units']:,} kWh"
            )

        with c2:

            metric_card(
                "TOTAL BILL",
                f"Rs. {result['total_bill']:,.0f}"
            )

        with c3:

            metric_card(
                "AVERAGE COST PER UNIT",
                f"Rs. {result['average_cost']:.2f}",
                "Calculated from total bill divided by units; not an official tariff."
            )

        if result["usage_change"] is not None:

            change = result["usage_change"]

            if change > 0:

                st.warning(
                    f"Your electricity usage increased by {change}% compared with the previous month."
                )

            elif change < 0:

                st.success(
                    f"Your electricity usage decreased by {abs(change)}% compared with the previous month."
                )

            else:

                st.info(
                    "Your electricity usage is unchanged."
                )

        if result.get("bill_change") is not None:

            bill_change = result["bill_change"]
            bill_difference = result["bill_difference"]

            if bill_change > 0:

                st.warning(
                    f"Your bill increased by {bill_change}% "
                    f"(Rs. {bill_difference:,.0f} more) compared with "
                    "your last saved bill."
                )

            elif bill_change < 0:

                st.success(
                    f"Your bill decreased by {abs(bill_change)}% "
                    f"(Rs. {abs(bill_difference):,.0f} less) compared with "
                    "your last saved bill."
                )

            else:

                st.info(
                    "Your bill amount is unchanged compared with "
                    "your last saved bill."
                )

        st.write("")

        section_heading("AI Energy-Saving Recommendations")

        show_advice(st.session_state.bill_advice)


# ==================================================
# AI ENERGY ADVISOR
# ==================================================

elif selected_page == "AI Energy Advisor":

    st.markdown(
        '<div class="main-title">AI Energy Advisor</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Get practical electricity-saving recommendations powered by Gemini AI.</div>',
        unsafe_allow_html=True
    )

    section_heading("Your Latest AI Recommendations")

    if st.session_state.bill_advice:

        show_advice(st.session_state.bill_advice)

    else:

        st.info(
            "No AI recommendations available yet. Analyze an electricity bill first."
        )

        if st.button("Analyze a Bill", type="primary"):
            navigate_to("Analyze Bill")

    st.divider()

    section_heading("Everyday Energy-Saving Tips")

    tips = [
        (
            "💡 Lighting",
            "Switch off lights when leaving a room and use LED bulbs."
        ),
        (
            "❄️ Air Conditioning",
            "Set your AC to a moderate temperature and clean its filters regularly."
        ),
        (
            "🔌 Standby Power",
            "Unplug devices and chargers when they are not in use."
        ),
        (
            "🧺 Appliances",
            "Use washing machines and other appliances with full loads when practical."
        ),
        (
            "☀️ Daylight",
            "Use natural daylight whenever possible."
        )
    ]

    for title, description in tips:

        with st.expander(title):
            st.write(description)


# ==================================================
# BILL HISTORY
# ==================================================

elif selected_page == "Bill History":

    st.markdown(
        '<div class="main-title">Bill History</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Review your previously analyzed electricity bills.</div>',
        unsafe_allow_html=True
    )

    section_heading("Saved Electricity Bills")

    if not df.empty:

        display_df = df[
            [
                "billing_month",
                "units",
                "total_bill",
                "previous_units"
            ]
        ].copy()

        display_df.columns = [
            "Billing Month",
            "Units Consumed",
            "Bill Amount (Rs.)",
            "Previous Units"
        ]

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )

        csv = display_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            "Download Bill History (CSV)",
            data=csv,
            file_name="wattwise_bill_history.csv",
            mime="text/csv"
        )

        # ------------------------------------------
        # HISTORY SUMMARY
        # ------------------------------------------

        history_records = df.to_dict("records")
        summary = summarize_history(history_records)

        st.write("")

        section_heading("History Summary")

        h1, h2, h3, h4 = st.columns(4)

        with h1:
            metric_card(
                "BILLS SAVED",
                summary["count"],
                "In your history"
            )

        with h2:
            metric_card(
                "AVERAGE UNITS",
                f"{summary['average_units']:,.0f} kWh",
                "Per bill"
            )

        with h3:
            metric_card(
                "AVERAGE BILL",
                f"Rs. {summary['average_bill']:,.0f}",
                f"Rs. {summary['average_cost']:.2f} per unit overall"
            )

        with h4:
            metric_card(
                "HIGHEST BILL",
                f"Rs. {summary['highest_bill_amount']:,.0f}",
                html.escape(str(summary["highest_bill_month"]))
            )

        # ------------------------------------------
        # CHANGE COMPARED WITH THE PREVIOUS SAVED BILL
        # ------------------------------------------

        st.write("")

        section_heading(
            "Change Between Saved Bills",
            "Each bill compared with the bill saved just before it."
        )

        changes = bill_changes(history_records)

        changes_df = pd.DataFrame({
            "Billing Month": df["billing_month"],
            "Avg Cost / Unit (Rs.)": (
                (df["total_bill"] / df["units"]).round(2)
            ),
            "Usage Change (%)": [c["usage_change"] for c in changes],
            "Bill Change (%)": [c["bill_change"] for c in changes]
        })

        st.dataframe(
            changes_df.iloc[::-1],
            use_container_width=True,
            hide_index=True
        )

        # ------------------------------------------
        # TREND CHART
        # ------------------------------------------

        if len(df) >= 2:

            st.write("")

            section_heading("Bill Trend")

            trend_df = df.copy()

            trend_df["Saved Bill"] = [
                f"{number}. {month}"
                for number, month in enumerate(
                    trend_df["billing_month"], start=1
                )
            ]

            trend_fig = px.line(
                trend_df,
                x="Saved Bill",
                y="total_bill",
                markers=True,
                labels={
                    "Saved Bill": "Saved Bill",
                    "total_bill": "Bill Amount (Rs.)"
                }
            )

            trend_fig.update_traces(line_color="#20B875")

            trend_fig.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color=st.get_option("theme.textColor"),
                margin=dict(l=10, r=10, t=20, b=10),
                xaxis_title=None,
                showlegend=False
            )

            st.plotly_chart(trend_fig, use_container_width=True)

        # ------------------------------------------
        # DELETE A SAVED BILL
        # ------------------------------------------

        st.write("")

        with st.expander("Delete a saved bill"):

            delete_options = {
                (
                    f"{row['billing_month']} - "
                    f"{int(row['units']):,} kWh - "
                    f"Rs. {row['total_bill']:,.0f} (#{int(row['id'])})"
                ): int(row["id"])
                for _, row in df.iterrows()
            }

            delete_choice = st.selectbox(
                "Choose a bill to delete",
                list(delete_options),
                key="delete_bill_choice"
            )

            delete_id = delete_options[delete_choice]

            confirm_delete = st.checkbox(
                "Yes, delete this bill permanently",
                key=f"delete_bill_confirm_{delete_id}"
            )

            if st.button(
                "Delete Bill",
                disabled=not confirm_delete,
                key="delete_bill_button"
            ):
                delete_bill(delete_id)
                st.rerun()

    else:
        st.info(
            "No bill history found. Analyze a bill to start building your history."
        )

        if st.button("Analyze a Bill", type="primary"):
            navigate_to("Analyze Bill")


# ==================================================
# ABOUT WATTWISE
# ==================================================

elif selected_page == "About WattWise":

    st.markdown(
        '<div class="main-title">About WattWise AI</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Smarter electricity usage through data and artificial intelligence.</div>',
        unsafe_allow_html=True
    )

    st.write("""
    **WattWise AI** is an electricity bill analysis and energy-saving
    advisory application designed to help users understand their
    electricity consumption.

    The application combines bill calculations, historical usage
    tracking and Gemini-powered recommendations.
    """)

    st.divider()

    section_heading("Our Features")

    features = [
        (
            "⚡ Bill Analysis",
            "Calculate average cost and compare electricity usage."
        ),
        (
            "🤖 AI Energy Advisor",
            "Receive practical energy-saving recommendations."
        ),
        (
            "📊 Usage Dashboard",
            "View recorded electricity consumption."
        ),
        (
            "📁 Bill History",
            "Review and download previously saved bill records."
        ),
        (
            "📄 PDF Upload",
            "Upload electricity bills and extract readable PDF text."
        )
    ]

    for title, description in features:

        st.markdown(f"### {title}")
        st.write(description)

    st.divider()

    section_heading("Our Mission")

    st.write(
        "Our mission is to encourage smarter electricity consumption "
        "through accessible technology, useful insights and practical advice."
    )


# ==================================================
# FOOTER
# ==================================================

st.markdown("""
<div class="footer">
    ⚡ WattWise AI | Electricity Bill Analyzer & Energy Saving Advisor
    <br>
    Smart Energy. Better Decisions.
</div>
""", unsafe_allow_html=True)



# import streamlit as st
# import plotly.express as px
# import pandas as pd

# from calculations import analyze_bill
# from ai_advisor import generate_advice
# from database import create_database, save_bill, get_all_bills
# from bill_reader import read_pdf_bill


# # --------------------------------------------------
# # PAGE CONFIGURATION
# # --------------------------------------------------

# st.set_page_config(
#     page_title="WattWise AI | Energy Management",
#     page_icon="⚡",
#     layout="wide",
#     initial_sidebar_state="expanded"
# )

# create_database()


# # --------------------------------------------------
# # THEME-AWARE CUSTOM CSS
# # --------------------------------------------------

# st.markdown("""
# <style>
# @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

# .stApp {
#     font-family: 'Inter', sans-serif;
# }

# .block-container {
#     padding-top: 2rem;
#     padding-bottom: 2rem;
#     max-width: 1450px;
# }

# /* Sidebar */

# section[data-testid="stSidebar"] {
#     border-right: 1px solid rgba(128,128,128,0.2);
# }

# .sidebar-brand {
#     color: #20B875;
#     font-size: 25px;
#     font-weight: 800;
#     margin-bottom: 2px;
# }

# .sidebar-caption {
#     color: var(--text-color);
#     opacity: 0.7;
#     font-size: 12px;
#     margin-bottom: 25px;
# }

# /* Headings */

# .main-title {
#     color: var(--text-color);
#     font-size: 30px;
#     font-weight: 800;
#     margin-bottom: 5px;
# }

# .subtitle {
#     color: var(--text-color);
#     opacity: 0.7;
#     font-size: 14px;
#     margin-bottom: 25px;
# }

# .section-title {
#     color: var(--text-color);
#     font-size: 21px;
#     font-weight: 700;
#     margin-top: 15px;
#     margin-bottom: 15px;
# }

# /* Metric cards */

# .metric-card {
#     background: var(--secondary-background-color);
#     border: 1px solid rgba(128,128,128,0.25);
#     border-radius: 14px;
#     padding: 22px;
#     min-height: 125px;
# }

# .metric-label {
#     color: var(--text-color);
#     opacity: 0.75;
#     font-size: 13px;
#     font-weight: 600;
# }

# .metric-value {
#     color: #20B875 !important;
#     font-size: 27px;
#     font-weight: 800;
#     margin-top: 8px;
# }

# .metric-note {
#     color: var(--text-color);
#     opacity: 0.7;
#     font-size: 12px;
#     margin-top: 5px;
# }

# /* Forms */

# div[data-testid="stForm"] {
#     background: var(--secondary-background-color);
#     border: 1px solid rgba(128,128,128,0.25);
#     border-radius: 14px;
#     padding: 24px;
# }

# /* Buttons */

# .stButton > button,
# .stDownloadButton > button {
#     border-radius: 9px;
#     font-weight: 600;
#     min-height: 42px;
# }

# /* Tables */

# div[data-testid="stDataFrame"] {
#     border: 1px solid rgba(128,128,128,0.2);
#     border-radius: 10px;
# }

# /* Recommendation cards */

# .advice-card {
#     background: var(--secondary-background-color);
#     color: var(--text-color);
#     border: 1px solid rgba(128,128,128,0.25);
#     border-left: 4px solid #20B875;
#     border-radius: 10px;
#     padding: 16px;
#     margin-bottom: 12px;
# }

# /* Footer */

# .footer {
#     color: var(--text-color);
#     opacity: 0.65;
#     text-align: center;
#     font-size: 12px;
#     padding: 25px 0 10px 0;
# }

# </style>
# """, unsafe_allow_html=True)


# # --------------------------------------------------
# # SESSION STATE
# # --------------------------------------------------

# if "bill_result" not in st.session_state:
#     st.session_state.bill_result = None

# if "bill_advice" not in st.session_state:
#     st.session_state.bill_advice = []

# if "selected_page" not in st.session_state:
#     st.session_state.selected_page = "Dashboard"


# # --------------------------------------------------
# # HELPER FUNCTIONS
# # --------------------------------------------------

# def get_records():
#     records = get_all_bills()

#     if not records:
#         return pd.DataFrame(
#             columns=[
#                 "id",
#                 "billing_month",
#                 "units",
#                 "total_bill",
#                 "previous_units"
#             ]
#         )

#     return pd.DataFrame(
#         records,
#         columns=[
#             "id",
#             "billing_month",
#             "units",
#             "total_bill",
#             "previous_units"
#         ]
#     )


# def section_heading(title, subtitle=None):
#     st.markdown(
#         f'<div class="section-title">{title}</div>',
#         unsafe_allow_html=True
#     )

#     if subtitle:
#         st.caption(subtitle)


# def metric_card(label, value, note=""):
#     st.markdown(
#         f"""
#         <div class="metric-card">
#             <div class="metric-label">{label}</div>
#             <div class="metric-value">{value}</div>
#             <div class="metric-note">{note}</div>
#         </div>
#         """,
#         unsafe_allow_html=True
#     )


# def show_advice(advice_list):
#     if not advice_list:
#         st.info("No recommendations available yet.")
#         return

#     for advice in advice_list:
#         st.markdown(
#             f"""
#             <div class="advice-card">
#                 {advice}
#             </div>
#             """,
#             unsafe_allow_html=True
#         )


# def navigate_to(page):
#     st.session_state.selected_page = page
#     st.rerun()


# # --------------------------------------------------
# # SIDEBAR NAVIGATION
# # --------------------------------------------------

# with st.sidebar:

#     st.markdown(
#         '<div class="sidebar-brand">⚡ WattWise AI</div>',
#         unsafe_allow_html=True
#     )

#     st.markdown(
#         '<div class="sidebar-caption">Smart Electricity Management</div>',
#         unsafe_allow_html=True
#     )

#     pages = [
#         "Dashboard",
#         "Analyze Bill",
#         "AI Energy Advisor",
#         "Bill History",
#         "About WattWise"
#     ]

#     selected_page = st.radio(
#         "NAVIGATION",
#         pages,
#         key="selected_page"
#     )

#     st.divider()

#     st.caption("AI-powered electricity insights")

#     st.caption("Made for smarter energy usage")


# # --------------------------------------------------
# # LOAD DATA
# # --------------------------------------------------

# df = get_records()


# # ==================================================
# # DASHBOARD
# # ==================================================

# if selected_page == "Dashboard":

#     st.markdown(
#         '<div class="main-title">Dashboard</div>',
#         unsafe_allow_html=True
#     )

#     st.markdown(
#         '<div class="subtitle">Your electricity usage overview and insights.</div>',
#         unsafe_allow_html=True
#     )

#     if not df.empty:

#         total_bills = len(df)
#         total_units = int(df["units"].sum())
#         total_amount = float(df["total_bill"].sum())

#         latest_bill = df.iloc[-1]

#         col1, col2, col3, col4 = st.columns(4)

#         with col1:
#             metric_card(
#                 "TOTAL BILLS",
#                 total_bills,
#                 "Bills analyzed"
#             )

#         with col2:
#             metric_card(
#                 "TOTAL UNITS",
#                 f"{total_units:,}",
#                 "Units recorded"
#             )

#         with col3:
#             metric_card(
#                 "TOTAL BILL AMOUNT",
#                 f"Rs. {total_amount:,.0f}",
#                 "Combined bill amounts"
#             )

#         with col4:
#             metric_card(
#                 "LATEST USAGE",
#                 f"{int(latest_bill['units']):,} kWh",
#                 str(latest_bill["billing_month"])
#             )

#         st.write("")

#         section_heading(
#             "Electricity Consumption",
#             "Your recorded monthly electricity usage."
#         )

#         chart_df = df.copy()

#         fig = px.bar(
#             chart_df,
#             x="billing_month",
#             y="units",
#             labels={
#                 "billing_month": "Billing Month",
#                 "units": "Units Consumed"
#             },
#             text="units"
#         )

#         fig.update_traces(
#             marker_color="#20B875",
#             textposition="outside"
#         )

#         fig.update_layout(
#             plot_bgcolor="rgba(0,0,0,0)",
#             paper_bgcolor="rgba(0,0,0,0)",
#             font_color=st.get_option("theme.textColor"),
#             margin=dict(l=10, r=10, t=20, b=10),
#             xaxis_title=None,
#             yaxis_title="Units",
#             showlegend=False
#         )

#         st.plotly_chart(fig, use_container_width=True)

#         section_heading("Recent Bill History")

#         recent_df = df.tail(5).iloc[::-1]

#         st.dataframe(
#             recent_df[
#                 ["billing_month", "units", "total_bill"]
#             ].rename(
#                 columns={
#                     "billing_month": "Billing Month",
#                     "units": "Units",
#                     "total_bill": "Bill Amount (Rs.)"
#                 }
#             ),
#             use_container_width=True,
#             hide_index=True
#         )

#     else:

#         st.info(
#             "Welcome to WattWise AI! You have not analyzed any electricity bills yet."
#         )

#         st.markdown("### Get started")

#         st.write(
#             "Analyze your first electricity bill to see your usage, "
#             "bill amount and AI-powered energy-saving recommendations."
#         )

#         if st.button("Analyze Your First Bill", type="primary"):
#             navigate_to("Analyze Bill")

#     st.write("")

#     section_heading("Quick Actions")

#     q1, q2 = st.columns(2)

#     with q1:
#         if st.button("⚡ Analyze Electricity Bill", use_container_width=True):
#             navigate_to("Analyze Bill")

#     with q2:
#         if st.button("🤖 Get AI Energy Advice", use_container_width=True):
#             navigate_to("AI Energy Advisor")


# # ==================================================
# # ANALYZE BILL
# # ==================================================

# elif selected_page == "Analyze Bill":

#     st.markdown(
#         '<div class="main-title">Analyze Your Electricity Bill</div>',
#         unsafe_allow_html=True
#     )

#     st.markdown(
#         '<div class="subtitle">Enter your bill details to calculate usage and receive AI recommendations.</div>',
#         unsafe_allow_html=True
#     )

#     section_heading("Bill Information")
#     section_heading("Upload Your Electricity Bill")

# uploaded_file = st.file_uploader(
#     "Drag and drop your electricity bill here",
#     type=["pdf"],
#     help="Upload your electricity bill in PDF format."
# )

# if uploaded_file is not None:
#     st.success(f"Uploaded successfully: {uploaded_file.name}")

#     months = [
#         "January", "February", "March", "April",
#         "May", "June", "July", "August",
#         "September", "October", "November", "December"
#     ]

#     with st.form("bill_analysis_form"):

#         col1, col2 = st.columns(2)

#         with col1:
#             billing_month = st.selectbox(
#                 "Billing Month",
#                 months
#             )

#             units = st.number_input(
#                 "Electricity Units Consumed (kWh)",
#                 min_value=0,
#                 step=1,
#                 value=0
#             )

#         with col2:
#             total_bill = st.number_input(
#                 "Total Bill Amount (Rs.)",
#                 min_value=0.0,
#                 step=100.0,
#                 value=0.0
#             )

#             previous_units = st.number_input(
#                 "Previous Month Units",
#                 min_value=0,
#                 step=1,
#                 value=0
#             )

#         submitted = st.form_submit_button(
#             "Analyze My Bill",
#             type="primary",
#             use_container_width=True
#         )

#     if submitted:

#         if units <= 0:
#             st.error("Please enter electricity units greater than zero.")

#         elif total_bill <= 0:
#             st.error("Please enter a valid bill amount.")

#         else:

#             try:

#                 result = analyze_bill(
#                     units,
#                     total_bill,
#                     previous_units
#                 )

#                 st.session_state.bill_result = result

#                 with st.spinner("Generating AI energy-saving advice..."):

#                     advice = generate_advice(
#                         units,
#                         total_bill,
#                         previous_units
#                     )

#                 st.session_state.bill_advice = advice

#                 save_bill(
#                     billing_month,
#                     units,
#                     total_bill,
#                     previous_units
#                 )

#                 st.success("Your electricity bill has been analyzed successfully!")

#             except Exception as error:
#                 st.error(f"Something went wrong: {error}")

#     # Show latest analysis

#     if st.session_state.bill_result:

#         result = st.session_state.bill_result

#         st.divider()

#         section_heading("Bill Analysis Results")

#         c1, c2, c3 = st.columns(3)

#         with c1:
#             metric_card(
#                 "UNITS CONSUMED",
#                 f"{result['units']:,} kWh"
#             )

#         with c2:
#             metric_card(
#                 "TOTAL BILL",
#                 f"Rs. {result['total_bill']:,.0f}"
#             )

#         with c3:
#             metric_card(
#                 "AVERAGE COST PER UNIT",
#                 f"Rs. {result['average_cost']:.2f}",
#                 "Calculated from total bill ÷ units; not an official tariff."
#             )

#         if result["usage_change"] is not None:

#             change = result["usage_change"]

#             if change > 0:
#                 st.warning(
#                     f"Your electricity usage increased by {change}% compared with the previous month."
#                 )

#             elif change < 0:
#                 st.success(
#                     f"Your electricity usage decreased by {abs(change)}% compared with the previous month."
#                 )

#             else:
#                 st.info("Your electricity usage is unchanged.")

#         st.write("")

#         section_heading("AI Energy-Saving Recommendations")

#         show_advice(st.session_state.bill_advice)


# # ==================================================
# # AI ENERGY ADVISOR
# # ==================================================

# elif selected_page == "AI Energy Advisor":

#     st.markdown(
#         '<div class="main-title">AI Energy Advisor</div>',
#         unsafe_allow_html=True
#     )

#     st.markdown(
#         '<div class="subtitle">Get practical electricity-saving recommendations powered by Gemini AI.</div>',
#         unsafe_allow_html=True
#     )

#     section_heading("Your Latest AI Recommendations")

#     if st.session_state.bill_advice:

#         show_advice(st.session_state.bill_advice)

#     else:

#         st.info(
#             "No AI recommendations available yet. Analyze an electricity bill first."
#         )

#         if st.button("Analyze a Bill", type="primary"):
#             navigate_to("Analyze Bill")

#     st.divider()

#     section_heading("Everyday Energy-Saving Tips")

#     tips = [
#         (
#             "💡 Lighting",
#             "Switch off lights when leaving a room and use LED bulbs."
#         ),
#         (
#             "❄️ Air Conditioning",
#             "Set your AC to a moderate temperature and clean its filters regularly."
#         ),
#         (
#             "🔌 Standby Power",
#             "Unplug devices and chargers when they are not in use."
#         ),
#         (
#             "🧺 Appliances",
#             "Use washing machines and other appliances with full loads when practical."
#         ),
#         (
#             "☀️ Daylight",
#             "Use natural daylight whenever possible."
#         )
#     ]

#     for title, description in tips:

#         with st.expander(title):
#             st.write(description)


# # ==================================================
# # BILL HISTORY
# # ==================================================

# elif selected_page == "Bill History":

#     st.markdown(
#         '<div class="main-title">Bill History</div>',
#         unsafe_allow_html=True
#     )

#     st.markdown(
#         '<div class="subtitle">Review your previously analyzed electricity bills.</div>',
#         unsafe_allow_html=True
#     )

#     section_heading("Saved Electricity Bills")

#     if not df.empty:

#         display_df = df[
#             [
#                 "billing_month",
#                 "units",
#                 "total_bill",
#                 "previous_units"
#             ]
#         ].copy()

#         display_df.columns = [
#             "Billing Month",
#             "Units Consumed",
#             "Bill Amount (Rs.)",
#             "Previous Units"
#         ]

#         st.dataframe(
#             display_df,
#             use_container_width=True,
#             hide_index=True
#         )

#         csv = display_df.to_csv(index=False).encode("utf-8")

#         st.download_button(
#             "Download Bill History (CSV)",
#             data=csv,
#             file_name="wattwise_bill_history.csv",
#             mime="text/csv"
#         )

#     else:

#         st.info("No bill history found. Analyze a bill to start building your history.")

#         if st.button("Analyze a Bill", type="primary"):
#             navigate_to("Analyze Bill")


# # ==================================================
# # ABOUT WATTWISE
# # ==================================================

# elif selected_page == "About WattWise":

#     st.markdown(
#         '<div class="main-title">About WattWise AI</div>',
#         unsafe_allow_html=True
#     )

#     st.markdown(
#         '<div class="subtitle">Smarter electricity usage through data and artificial intelligence.</div>',
#         unsafe_allow_html=True
#     )

#     st.write(
#         """
#         **WattWise AI** is an electricity bill analysis and energy-saving
#         advisory application designed to help users understand their
#         electricity consumption.

#         The application combines bill calculations, historical usage
#         tracking and Gemini-powered recommendations.
#         """
#     )

#     st.divider()

#     section_heading("Our Features")

#     features = [
#         ("⚡ Bill Analysis", "Calculate average cost and compare electricity usage."),
#         ("🤖 AI Energy Advisor", "Receive practical energy-saving recommendations."),
#         ("📊 Usage Dashboard", "View recorded electricity consumption."),
#         ("📁 Bill History", "Review and download previously saved bill records.")
#     ]

#     for title, description in features:

#         st.markdown(f"### {title}")
#         st.write(description)

#     st.divider()

#     section_heading("Our Mission")

#     st.write(
#         "Our mission is to encourage smarter electricity consumption "
#         "through accessible technology, useful insights and practical advice."
#     )


# # --------------------------------------------------
# # FOOTER
# # --------------------------------------------------

# st.markdown(
#     """
#     <div class="footer">
#         ⚡ WattWise AI | Electricity Bill Analyzer & Energy Saving Advisor
#         <br>
#         Smart Energy. Better Decisions.
#     </div>
#     """,
#     unsafe_allow_html=True
# )


# import streamlit as st
# import plotly.express as px

# from calculations import analyze_bill
# from ai_advisor import generate_advice
# from database import create_database, save_bill, get_all_bills

# # Page configuration
# st.set_page_config(
#     page_title="WattWise AI",
#     page_icon="⚡",
#     layout="wide"
# )

# # Create database
# create_database()

# # Dashboard heading
# st.title("⚡ WattWise AI")
# st.subheader("Electricity Bill Analyzer & Energy Saving Advisor")

# st.write(
#     "Understand your electricity bills and discover "
#     "ways to reduce your electricity expenses."
# )

# st.divider()

# # Bill input
# st.header("📝 Enter Your Electricity Bill")

# billing_month = st.text_input(
#     "Billing Month",
#     placeholder="e.g. December 2026"
# )

# units = st.number_input(
#     "Electricity Units Consumed",
#     min_value=1,
#     value=400
# )

# total_bill = st.number_input(
#     "Total Bill Amount (Rs.)",
#     min_value=0.0,
#     value=16000.0
# )

# previous_units = st.number_input(
#     "Previous Month Units",
#     min_value=0,
#     value=350
# )

# # Analyze bill
# if st.button("⚡ Analyze My Electricity Bill", type="primary"):

#     if not billing_month.strip():
#         st.error("Please enter the billing month.")

#     else:
#         result = analyze_bill(
#             units,
#             total_bill,
#             previous_units
#         )

#         advice = generate_advice(
#             units,
#             total_bill,
#             previous_units
#         )

#         st.session_state["bill_result"] = result
#         st.session_state["bill_advice"] = advice
#         st.session_state["previous_units"] = previous_units

#         save_bill(
#             billing_month,
#             units,
#             total_bill,
#             previous_units
#         )

#         st.success("Your bill has been analyzed successfully!")

# # Display analysis
# if "bill_result" in st.session_state:

#     result = st.session_state["bill_result"]
#     previous_units_saved = st.session_state["previous_units"]

#     st.divider()
#     st.header("📊 Electricity Bill Analysis")

#     col1, col2, col3 = st.columns(3)

#     col1.metric(
#         "Units Consumed",
#         result["units"]
#     )

#     col2.metric(
#         "Total Bill",
#         f"Rs. {result['total_bill']:,.0f}"
#     )

#     col3.metric(
#         "Average Cost Per Unit",
#         f"Rs. {result['average_cost']}"
#     )

#     if result["usage_change"] is not None:
#         st.metric(
#             "Usage Change",
#             f"{result['usage_change']}%",
#             delta=f"{result['usage_change']}%"
#         )

#     # Energy saving advice
#     st.divider()
#     st.header("💡 Energy Saving Recommendations")

#     for item in st.session_state["bill_advice"]:
#         st.write("• " + item)

#     # Consumption chart
#     st.divider()
#     st.header("📈 Electricity Consumption Comparison")

#     chart_data = {
#         "Month": ["Previous Month", "Current Month"],
#         "Units": [
#             previous_units_saved,
#             result["units"]
#         ]
#     }

#     fig = px.bar(
#         chart_data,
#         x="Month",
#         y="Units",
#         text="Units",
#         color="Month",
#         title="Monthly Electricity Consumption"
#     )

#     fig.update_layout(
#         yaxis_title="Units Consumed",
#         xaxis_title="Billing Period",
#         showlegend=False
#     )

#     st.plotly_chart(fig, use_container_width=True)

#     # Estimated bill comparison
#     st.divider()
#     st.header("💰 Monthly Bill Comparison")

#     previous_bill_estimate = (
#         result["total_bill"]
#         * previous_units_saved
#         / result["units"]
#     )

#     bill_chart_data = {
#         "Month": ["Previous Month", "Current Month"],
#         "Bill Amount": [
#             round(previous_bill_estimate, 2),
#             result["total_bill"]
#         ]
#     }

#     bill_fig = px.bar(
#         bill_chart_data,
#         x="Month",
#         y="Bill Amount",
#         text="Bill Amount",
#         color="Month",
#         title="Estimated Monthly Electricity Bill"
#     )

#     bill_fig.update_layout(
#         yaxis_title="Bill Amount (Rs.)",
#         xaxis_title="Billing Period",
#         showlegend=False
#     )

#     st.plotly_chart(
#         bill_fig,
#         use_container_width=True
#     )

#     st.caption(
#         "Previous month's bill is an estimate based on current "
#         "average cost per unit, not an actual historical bill."
#     )

# # Bill history
# st.divider()
# st.header("📚 Previous Bill Records")

# records = get_all_bills()

# if records:

#     st.dataframe(
#         [
#             {
#                 "Month": row[1],
#                 "Units": row[2],
#                 "Total Bill (Rs.)": row[3],
#                 "Previous Units": row[4]
#             }
#             for row in records
#         ],
#         use_container_width=True
#     )

# else:
#     st.info("No bill records available yet.")

# st.divider()

# st.caption(
#     "⚡ WattWise AI | Smarter Electricity Usage, Lower Energy Costs"
# )