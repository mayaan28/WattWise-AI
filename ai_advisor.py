
import os
import json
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


# ==================================================
# AUTOMATIC ELECTRICITY BILL EXTRACTION
# ==================================================

def extract_bill_details(extracted_text):

    if not extracted_text or not extracted_text.strip():
        return {"error": "No readable text found in the PDF."}

    api_key = get_api_key()

    if not api_key:
        return {"error": "Gemini API key not found."}

    client = None

    try:
        client = genai.Client(api_key=api_key)

        prompt = f"""
You are an electricity bill information extraction assistant.

Extract information from the following electricity bill text.

BILL TEXT:
{extracted_text}

Return ONLY valid JSON with these exact keys:

{{
    "consumer": "Consumer name or null",
    "billing_month": "Month and year or null",
    "units": 0,
    "previous_units": 0,
    "energy_charges": 0,
    "other_charges": 0,
    "total_bill": 0,
    "due_date": "Due date or null"
}}

Rules:
- Units must be numeric.
- Previous units must be numeric.
- All monetary amounts must be numeric, without Rs. or commas.
- Do not calculate or guess missing values.
- Use null for information that is not available.
- Extract total_bill from the actual total bill amount.
- Return JSON only, without Markdown code fences.
"""

        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt
        )

        if not response.text:
            return {"error": "Gemini returned an empty response."}

        result_text = response.text.strip()

        # Remove Markdown code fences if Gemini adds them.
        if result_text.startswith("```"):
            result_text = result_text.split("\n", 1)[1]
            result_text = result_text.rsplit("```", 1)[0].strip()

        details = json.loads(result_text)

        return details

    except json.JSONDecodeError:
        return {"error": "Gemini returned invalid JSON. Please try again."}

    except Exception as error:
        return {"error": f"Bill extraction error: {error}"}

    finally:
        if client is not None:
            try:
                client.close()
            except Exception:
                pass


# ==================================================
# AI ENERGY-SAVING RECOMMENDATIONS
# ==================================================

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

    client = None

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
        if client is not None:
            try:
                client.close()
            except Exception:
                pass
