from dotenv import load_dotenv
import streamlit as st
import os
import google.generativeai as genai
from PIL import Image
import sqlite3
from datetime import datetime
import json
import pyodbc
import re


# Load environment variables
load_dotenv()
genai.configure(api_key=os.getenv('GOOGLE_API_KEY'))

# Initialize Gemini model
model = genai.GenerativeModel("gemini-2.5-flash")

# Function to get Gemini response
def get_gemini_response(prompt_input, image_data, system_prompt):
    response = model.generate_content([system_prompt, image_data, prompt_input])
    return response.text

# Function to prepare image data
def input_image_details(uploaded_file):
    if uploaded_file is not None:
        bytes_data = uploaded_file.getvalue()
        image_parts = {
            'mime_type': uploaded_file.type,
            'data': bytes_data
        }
        return image_parts
    else:
        raise FileNotFoundError("No file uploaded.")

# App UI Configuration
st.set_page_config(page_title="🧾 Multi-Language Invoice Extractor",layout="wide" )
import base64

#  Function to convert local image to base64
def set_background_image(image_file_path):
    with open(image_file_path, "rb") as img_file:
        encoded = base64.b64encode(img_file.read()).decode()
    css = f"""
    <style>
    .stApp {{
        background-image: url("data:image/png;base64,{encoded}");
        background-size: cover;
        background-position: center;
        background-repeat: no-repeat;
        background-attachment: fixed;
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)

# Call this with your image file path
set_background_image("assets/bg.jpg")  # Change path as needed


#  Custom CSS Styling
st.markdown("""
    <style>
    /* Change background color */
    .stApp {
        #background-color: #f0f2f6;
        #font-family: 'Segoe UI', sans-serif;
        #background-image: url("https://yourimageurl.com/bg.jpg");
        #background-size: cover;
        #background-repeat: no-repeat;
        #background-attachment: fixed;
    }

    /* Header Style */
    h1 {
        color: #004c8c;
        font-size: 36px;
    }

    /* Textarea and button */
    .stTextArea textarea {
        background-color: #ffffff;
        border: 1px solid #ccc;
        padding: 10px;
    }

    button[kind="primary"] {
        background-color: #004c8c;
        color: white;
        border-radius: 8px;
        padding: 8px 16px;
        border: none;
    }

    /* File uploader styling */
    .stFileUploader {
        background-color: #ffffff;
        padding: 10px;
        border-radius: 10px;
        border: 1px dashed #aaa;
    }

    /* Custom spinner */
    .stSpinner > div > div {
        color: #004c8c;
    }

    </style>
""", unsafe_allow_html=True)
st.title("🧾 From Image to SQL: Invoice Extraction Using Gemini + Streamlit + SQL Server 💡")

# Layout in two columns
left_col, right_col = st.columns(2)

with left_col:
    user_prompt = st.text_area(
        "✍️ Enter your custom prompt:",
        height=150,
        key="prompt_input",
        placeholder="e.g., Extract total amount, due date, invoice number…"
    )
    
    # Add button and store its state
    submit = st.button("🔍 Tell me about the invoice")
    #  Function to insert invoice data into SQL Server
    
def clean_json_response(response):
        try:
            # Remove everything before the first '{' and after the last '}'
            cleaned = re.search(r'{.*}', response, re.DOTALL).group()
            return json.loads(cleaned)
        except Exception as e:
            st.error(f"❌ Couldn't extract valid JSON from response: {e}")
            return None

def insert_invoice_data_to_sql_server(response):
        try:
            with left_col:
                st.subheader("🔍 Raw Gemini Response:")
                st.code(response)

            data = clean_json_response(response)
            if not data:
                return  # Stop if JSON is not valid

            conn = get_sql_server_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO InvoiceMaster (invoice_id, customer, invoice_date, total)
                VALUES (?, ?, ?, ?)
            """, data['invoice_id'], data['customer'], data['invoice_date'], data['total'])

            for item in data['items']:
                cursor.execute("""
                    INSERT INTO InvoiceItems (invoice_id, description, quantity, price)
                    VALUES (?, ?, ?, ?)
                """, data['invoice_id'], item['description'], item['quantity'], item['price'])

            conn.commit()
            with left_col:
                st.success("✅ Invoice data inserted successfully into SQL Server!")
        except Exception as e:
            with left_col:
                st.error(f"❌ Error while inserting data: {e}")

with right_col:
    uploaded_file = st.file_uploader("📤 Upload Invoice Image", type=["jpg", "jpeg", "png"])
    if uploaded_file:
        image_preview = Image.open(uploaded_file)
        st.image(image_preview, caption="🖼️ Uploaded Invoice", use_column_width=True)

# System prompt
system_prompt = prompt =  """
You are a professional invoice extractor.

Read the uploaded image carefully and return **ONLY** the extracted structured information in **strict JSON format**, no extra text or explanation.

Your response must look like this (with sample values):

{
  "invoice_id": "INV-001",
  "customer": "John Doe",
  "invoice_date": "2024-06-15",
  "total": 250.75,
  "items": [
    {
      "description": "Product A",
      "quantity": 2,
      "price": 100.00
    },
    {
      "description": "Service Fee",
      "quantity": 1,
      "price": 50.75
    }
  ]
}

⚠️ Notes:
- Return only valid, strict JSON.
- Use double quotes for all keys and string values.
- No trailing commas.
- No extra formatting or Markdown.
- All values must be filled or null (avoid empty strings).
"""

#  Connect to SQL Server
def get_sql_server_connection():
    conn = pyodbc.connect(
        "Driver={ODBC Driver 17 for SQL Server};"
        "Server=DESKTOP-LM2ET8D\SQLEXPRESS;"   # Change to your SQL Server name
        "Database=InvoiceDB;"             # Change to your database
        "Trusted_Connection=yes;"         # Or use UID and PWD
    )
    return conn


# Show response immediately below button
if submit:
    image_data = input_image_details(uploaded_file)
    response = get_gemini_response(user_prompt, image_data, system_prompt)
    #st.subheader('The Response is:')
    #st.write(response)
    insert_invoice_data_to_sql_server(response)

    


        


