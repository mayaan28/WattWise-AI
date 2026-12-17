
import streamlit as st
import plotly.express as px

from calculations import analyze_bill
from ai_advisor import generate_advice
from database import create_database, save_bill, get_all_bills

# Page configuration
st.set_page_config(
    page_title="WattWise AI",
    page_icon="⚡",
    layout="wide"
)

# Create database
create_database()

# Dashboard heading
st.title("⚡ WattWise AI")
st.subheader("Electricity Bill Analyzer & Energy Saving Advisor")

st.write(
    "Understand your electricity bills and discover "
    "ways to reduce your electricity expenses."
)

st.divider()

# Bill input
st.header("📝 Enter Your Electricity Bill")

billing_month = st.text_input(
    "Billing Month",
    placeholder="e.g. December 2026"
)

units = st.number_input(
    "Electricity Units Consumed",
    min_value=1,
    value=400
)

total_bill = st.number_input(
    "Total Bill Amount (Rs.)",
    min_value=0.0,
    value=16000.0
)

previous_units = st.number_input(
    "Previous Month Units",
    min_value=0,
    value=350
)

# Analyze bill
if st.button("⚡ Analyze My Electricity Bill", type="primary"):

    if not billing_month.strip():
        st.error("Please enter the billing month.")

    else:
        result = analyze_bill(
            units,
            total_bill,
            previous_units
        )

        advice = generate_advice(
            units,
            total_bill,
            previous_units
        )

        st.session_state["bill_result"] = result
        st.session_state["bill_advice"] = advice
        st.session_state["previous_units"] = previous_units

        save_bill(
            billing_month,
            units,
            total_bill,
            previous_units
        )

        st.success("Your bill has been analyzed successfully!")

# Display analysis
if "bill_result" in st.session_state:

    result = st.session_state["bill_result"]
    previous_units_saved = st.session_state["previous_units"]

    st.divider()
    st.header("📊 Electricity Bill Analysis")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Units Consumed",
        result["units"]
    )

    col2.metric(
        "Total Bill",
        f"Rs. {result['total_bill']:,.0f}"
    )

    col3.metric(
        "Average Cost Per Unit",
        f"Rs. {result['average_cost']}"
    )

    if result["usage_change"] is not None:
        st.metric(
            "Usage Change",
            f"{result['usage_change']}%",
            delta=f"{result['usage_change']}%"
        )

    # Energy saving advice
    st.divider()
    st.header("💡 Energy Saving Recommendations")

    for item in st.session_state["bill_advice"]:
        st.write("• " + item)

    # Consumption chart
    st.divider()
    st.header("📈 Electricity Consumption Comparison")

    chart_data = {
        "Month": ["Previous Month", "Current Month"],
        "Units": [
            previous_units_saved,
            result["units"]
        ]
    }

    fig = px.bar(
        chart_data,
        x="Month",
        y="Units",
        text="Units",
        color="Month",
        title="Monthly Electricity Consumption"
    )

    fig.update_layout(
        yaxis_title="Units Consumed",
        xaxis_title="Billing Period",
        showlegend=False
    )

    st.plotly_chart(fig, use_container_width=True)

    # Estimated bill comparison
    st.divider()
    st.header("💰 Monthly Bill Comparison")

    previous_bill_estimate = (
        result["total_bill"]
        * previous_units_saved
        / result["units"]
    )

    bill_chart_data = {
        "Month": ["Previous Month", "Current Month"],
        "Bill Amount": [
            round(previous_bill_estimate, 2),
            result["total_bill"]
        ]
    }

    bill_fig = px.bar(
        bill_chart_data,
        x="Month",
        y="Bill Amount",
        text="Bill Amount",
        color="Month",
        title="Estimated Monthly Electricity Bill"
    )

    bill_fig.update_layout(
        yaxis_title="Bill Amount (Rs.)",
        xaxis_title="Billing Period",
        showlegend=False
    )

    st.plotly_chart(
        bill_fig,
        use_container_width=True
    )

    st.caption(
        "Previous month's bill is an estimate based on current "
        "average cost per unit, not an actual historical bill."
    )

# Bill history
st.divider()
st.header("📚 Previous Bill Records")

records = get_all_bills()

if records:

    st.dataframe(
        [
            {
                "Month": row[1],
                "Units": row[2],
                "Total Bill (Rs.)": row[3],
                "Previous Units": row[4]
            }
            for row in records
        ],
        use_container_width=True
    )

else:
    st.info("No bill records available yet.")

st.divider()

st.caption(
    "⚡ WattWise AI | Smarter Electricity Usage, Lower Energy Costs"
)
