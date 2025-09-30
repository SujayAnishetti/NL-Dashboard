from flask import Flask, request, jsonify
from flask_cors import CORS
import google.generativeai as genai
import msal
import requests
import json
from pymongo import MongoClient

# --- Configuration ---
# Replace with your actual credentials and IDs.
# It's recommended to use environment variables for sensitive data in production.

# Gemini API Configuration
GEMINI_API_KEY = "AIzaSyBQQueUHknJUjM61noyWdySykKrmypYX3k"

# MongoDB Configuration
MONGO_URI = "mongodb+srv://clofast:4yGdDilByRg48xYW@cluster0.fslscxb.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"
DB_NAME = "salesDB"
COLLECTION_NAME = "transactions"

# Power BI / Azure AD Configuration
TENANT_ID = 'YOUR_AZURE_TENANT_ID'
CLIENT_ID = 'YOUR_AZURE_CLIENT_ID'
CLIENT_SECRET = 'YOUR_AZURE_CLIENT_SECRET'
WORKSPACE_ID = 'YOUR_POWER_BI_WORKSPACE_ID'
REPORT_ID = 'YOUR_POWER_BI_REPORT_ID' # The 'template' report

# Power BI API details
AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
SCOPE = ["https://analysis.windows.net/powerbi/api/.default"]
POWERBI_API_BASE = "https://api.powerbi.com/v1.0/myorg"

# --- Initialization ---
app = Flask(__name__)
CORS(app)  # Enable Cross-Origin Resource Sharing

# Configure Gemini
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.5-pro')

# MongoDB Client
mongo_client = MongoClient(MONGO_URI)
db = mongo_client[DB_NAME]
collection = db[COLLECTION_NAME]

# --- Helper Functions ---

def get_powerbi_access_token():
    """Authenticates with Azure AD to get an access token for Power BI API."""
    msal_app = msal.ConfidentialClientApplication(CLIENT_ID, authority=AUTHORITY, client_credential=CLIENT_SECRET)
    result = msal_app.acquire_token_for_client(scopes=SCOPE)
    if "access_token" in result:
        return result['access_token']
    else:
        print(result.get("error"))
        print(result.get("error_description"))
        return None

def get_gemini_analysis(query):
    """
    Sends the natural language query to Gemini and gets a structured JSON response.
    This is where the core NLP to structured query translation happens.
    """
    prompt = f"""
    Analyze the following user query about sales data and convert it into a JSON object.
    The database collection has the following fields: `transaction_id`, `product_name`, `category`, `quantity`, `price_per_item`, `total_sale`, `transaction_date`, `region`, `customer_id`.
    
    The JSON object should have the following structure:
    {{
      "visualizationType": "One of: 'barChart', 'pieChart', 'lineChart', 'table'",
      "description": "A brief, user-friendly description of what the chart will show.",
      "aggregation": {{
        "field": "The numeric field to aggregate (e.g., 'total_sale', 'quantity').",
        "operation": "One of: '$sum', '$avg', '$count'."
      }},
      "groupBy": "The categorical field to group the data by (e.g., 'region', 'category')."
    }}

    Example Query: "Show total sales by region as a pie chart"
    Example Output:
    {{
      "visualizationType": "pieChart",
      "description": "Total sales for each region.",
      "aggregation": {{
        "field": "total_sale",
        "operation": "$sum"
      }},
      "groupBy": "region"
    }}

    User Query: "{query}"

    JSON Output:
    """
    
    try:
        response = model.generate_content(prompt)
        # Clean up Gemini's response to get only the JSON part
        json_str = response.text.strip().replace("```json", "").replace("```", "").strip()
        return json.loads(json_str)
    except Exception as e:
        print(f"Error calling Gemini API or parsing JSON: {e}")
        return None

def fetch_data_from_mongo(analysis):
    """
    Uses the analysis from Gemini to query MongoDB.
    This is a simplified example. More complex logic would be needed for date filters, etc.
    """
    if not analysis or "aggregation" not in analysis or "groupBy" not in analysis:
        return []
        
    pipeline = [
        {
            "$group": {
                "_id": f"${analysis['groupBy']}",
                "value": {
                    analysis['aggregation']['operation']: f"${analysis['aggregation']['field']}"
                }
            }
        },
        {
            "$project": {
                analysis['groupBy']: "$_id",
                "value": 1,
                "_id": 0
            }
        },
        { "$sort": { "value": -1 } }, # Sort descending
        { "$limit": 10 } # Limit to top 10 results for clarity
    ]
    
    results = list(collection.aggregate(pipeline))
    return results

# --- API Endpoints ---
@app.route("/")
def index():
    return "Flash Visualization Backend is running!"

@app.route("/query", methods=["POST"])
def handle_query():
    """Main endpoint to process a natural language query."""
    user_query = request.json.get("query")
    if not user_query:
        return jsonify({"error": "No query provided"}), 400

    print(f"Received query: {user_query}")
    
    # This is a placeholder for a more complex flow. In a real application, you would:
    # 1. get_gemini_analysis(user_query)
    # 2. fetch_data_from_mongo(analysis)
    # 3. Use Power BI API to push this new data to a streaming dataset or update a dataset.
    # For this example, we'll skip directly to embedding a pre-existing 'template' report.
    # The filtering of the report would happen on the client-side for simplicity here.

    access_token = get_powerbi_access_token()
    if not access_token:
        return jsonify({"error": "Failed to authenticate with Power BI"}), 500

    embed_url_base = f"{POWERBI_API_BASE}/groups/{WORKSPACE_ID}/reports/{REPORT_ID}"
    
    # Generate Embed Token
    embed_token_url = f"{embed_url_base}/GenerateToken"
    headers = {'Authorization': f'Bearer {access_token}', 'Content-Type': 'application/json'}
    body = {"accessLevel": "View"}
    
    response = requests.post(embed_token_url, headers=headers, json=body)
    
    if response.status_code == 200:
        embed_data = response.json()
        
        # Prepare the response for the frontend client
        config = {
            "type": 'report',
            "tokenType": 1, # 1 for Embed, 0 for AAD
            "accessToken": embed_data['token'],
            "embedUrl": embed_data['embedUrl'],
            "id": REPORT_ID
        }
        return jsonify(config)
    else:
        return jsonify({"error": "Failed to generate Power BI embed token", "details": response.text}), response.status_code

if __name__ == "__main__":
    # In production, use a proper WSGI server like Gunicorn or Waitress
    app.run(port=5001, debug=True)
