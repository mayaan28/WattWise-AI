
import os
import streamlit as st
from dotenv import load_dotenv
from google import genai

load_dotenv()


def get_api_key():
    api_key = os.getenv("GEMINI_API_KEY")

    if api_key:
        return api_key

    try:
        return st.secrets.get("GEMINI_API_KEY")
    except Exception:
        return None


def generate_advice(units, total_bill, previous_units=None):

    if units <= 0:
        return ["Please enter electricity units greater than zero."]

    if total_bill < 0:
        return ["Please enter a valid bill amount."]

    api_key = get_api_key()

    if not api_key:
        return [
            "Gemini API key not found. Please check your .env file or Streamlit secrets."
        ]

    try:
        client = genai.Client(api_key=api_key)

        average_cost = total_bill / units

        prompt = f"""
You are WattWise AI, an electricity bill analysis
and energy-saving advisor for households in Pakistan.

Analyze these electricity bill details:

Units consumed: {units}
Total bill: Rs. {total_bill}
Average total bill cost per unit: Rs. {average_cost:.2f}
Previous month units: {previous_units}

Please provide:
1. A simple explanation of electricity consumption.
2. Whether consumption increased or decreased, if previous units exist.
3. Five practical electricity-saving recommendations.
4. Suggestions suitable for Pakistani households.

Use simple English and clear bullet points.

Important:
The average total bill cost per unit includes possible taxes
and other charges. Do not present it as the official electricity tariff.
Do not invent exact savings amounts.
"""

        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt
        )

        if response.text:
            return [response.text]

        return ["Gemini did not return a response. Please try again."]

    except Exception as error:
        return [f"Gemini AI error: {error}"]

    finally:
        try:
            client.close()
        except Exception:
            pass



# import os
# from dotenv import load_dotenv
# from google import genai


# # Load API key from .env file
# load_dotenv()

# API_KEY = os.getenv("GEMINI_API_KEY")


# def generate_advice(units, total_bill, previous_units=None):

#     # Basic validation
#     if units <= 0:
#         return ["Please enter electricity units greater than zero."]

#     if total_bill < 0:
#         return ["Please enter a valid bill amount."]

#     # Check API key
#     if not API_KEY:
#         return ["Gemini API key not found. Please check your .env file."]

#     try:
#         client = genai.Client(api_key=API_KEY)

#         average_cost = total_bill / units

#         prompt = f"""
# You are WattWise AI, an electricity bill analysis
# and energy-saving advisor for households in Pakistan.

# Analyze these electricity bill details:

# Units consumed: {units}
# Total bill: Rs. {total_bill}
# Average total bill cost per unit: Rs. {average_cost:.2f}
# Previous month units: {previous_units}

# Please provide:
# 1. A simple explanation of electricity consumption.
# 2. Whether consumption increased or decreased, if previous units exist.
# 3. Five practical electricity-saving recommendations.
# 4. Suggestions suitable for Pakistani households.

# Use simple English and clear bullet points.

# Important:
# The average total bill cost per unit includes possible taxes
# and other charges. Do not present it as the official electricity tariff.
# Do not invent exact savings amounts.
# """

#         response = client.models.generate_content(
#             model="gemini-3.8-flash",
#             contents=prompt
#         )

#         if response.text:
#             return [response.text]

#         return ["Gemini did not return a response. Please try again."]

#     except Exception as error:
#         return [f"Gemini AI error: {error}"]



# def generate_advice(units, total_bill, previous_units=None):

#     advice = []

#     if previous_units is not None and previous_units > 0:
#         change = ((units - previous_units) / previous_units) * 100

#         if change > 0:
#             advice.append(
#                 f"Your electricity consumption increased by {change:.2f}%."
#             )
#         elif change < 0:
#             advice.append(
#                 f"Your electricity consumption decreased by {abs(change):.2f}%."
#             )
#         else:
#             advice.append("Your electricity consumption remained unchanged.")

#     average_cost = total_bill / units if units > 0 else 0

#     advice.append(
#         f"Your average total bill cost per unit is Rs. {average_cost:.2f}."
#     )

#     advice.append(
#         "Consider using energy-efficient appliances and switching off unused lights and fans."
#     )

#     advice.append(
#         "Avoid running high-power appliances unnecessarily during peak hours."
#     )

#     return advice
