import os
import json
from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from dotenv import load_dotenv
import google.generativeai as genai
from bson import json_util

# Load environment variables from the root .env file
load_dotenv(dotenv_path='../.env')

# --- App Initialization ---
app = Flask(__name__)
CORS(app) # Enable Cross-Origin Resource Sharing

# --- Configurations ---
MONGO_URI = os.getenv("MONGO_URI")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# --- Database Connection ---
client = MongoClient(MONGO_URI)
# Use the DB_NAME and COLLECTION_NAME from your script
db = client['salesDB']
collection = db['transactions']

# --- Gemini AI Configuration ---
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.0-flash-exp')


@app.route('/generate_chart', methods=['POST'])
def generate_chart():
    user_prompt = request.json.get('prompt')
    if not user_prompt:
        return jsonify({"error": "Prompt is required"}), 400

    # This is the core prompt engineering part, tailored to YOUR schema.
    system_prompt = f"""
    You are an expert MongoDB data analyst. Your task is to convert a user's natural language query into a valid MongoDB Aggregation Pipeline.

    DATABASE SCHEMA:
    - Collection Name: 'transactions'
    - Fields:
        - transaction_id: String
        - product_name: String
        - category: String (e.g., "Electronics", "Clothing")
        - quantity: Integer
        - price_per_item: Float
        - total_sale: Float
        - transaction_date: ISODate (e.g., "2024-09-26T18:30:00.000Z")
        - region: String ("North", "South", "East", "West")
        - customer_id: String

    USER REQUEST: "{user_prompt}"

    INSTRUCTIONS:
    1.  Analyze the user's request and construct a MongoDB Aggregation Pipeline.
    2.  The final stage of the pipeline MUST project the data into a format with two fields: 'label' (for the x-axis or pie slice name) and 'value' (for the y-axis or numerical value). For example: `$group` with `_id: "$category"` should be projected to `label: "$_id"`.
    3.  Suggest the most appropriate chart type. Supported types are: 'bar', 'pie', 'line'. A 'line' chart is only suitable for time-series data.
    4.  Your final output MUST be a single, valid JSON object with two keys: "pipeline" (the pipeline array) and "chartType" (the chart type string). Do not include any other text, explanations, or markdown.

    EXAMPLE:
    - User Request: "What are the total sales per category?"
    - Expected JSON Output:
      ```json
      {{
        "pipeline": [
          {{
            "$group": {{
              "_id": "$category",
              "totalSales": {{ "$sum": "$total_sale" }}
            }}
          }},
          {{
            "$project": {{
              "_id": 0,
              "label": "$_id",
              "value": "$totalSales"
            }}
          }},
          {{
             "$sort": {{ "value": -1 }}
          }}
        ],
        "chartType": "pie"
      }}
      ```
    """

    try:
        response = model.generate_content(system_prompt)
        cleaned_response = response.text.strip().replace('```json', '').replace('```', '')
        ai_response = json.loads(cleaned_response)
        
        pipeline = ai_response.get("pipeline")
        chart_type = ai_response.get("chartType")

        if not pipeline or not chart_type:
            return jsonify({"error": "AI failed to generate a valid response."}), 500

        chart_data = list(collection.aggregate(pipeline))
        
        # Use json_util to handle MongoDB specific types like ObjectId, ISODate
        return json.loads(json_util.dumps({
            "chartData": chart_data,
            "chartType": chart_type
        }))

    except json.JSONDecodeError:
        return jsonify({"error": "Failed to parse AI response.", "raw_response": response.text}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5001)