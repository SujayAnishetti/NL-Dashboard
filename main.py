 import json
from flask import Flask, render_template_string, request, jsonify
import requests
from pymongo import MongoClient
import os

# Initialize the Flask application
app = Flask(__name__)

# --- MongoDB Connection ---
# It's recommended to use environment variables for connection strings in production.
# For local development, this default is fine.
MONGO_URI = "mongodb+srv://<db_username>:<db_password>@cluster0.fslscxb.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"
client = MongoClient(MONGO_URI)
db = client['powerbi_data'] # Use the database we created

# --- Data Fetching from MongoDB ---
def get_data_from_mongo(metric, dimension):
    """
    Connects to MongoDB and runs an aggregation query to fetch data.
    """
    # This dictionary maps the user's query (metric) to the correct
    # collection, the field to sum, and the field to group by (dimension).
    query_map = {
        'sales': {'collection': 'sales_transactions', 'field_to_sum': 'amount'},
        'revenue': {'collection': 'revenue_by_month', 'field_to_sum': 'revenue'},
        'signups': {'collection': 'user_signups', 'field_to_sum': 'signups'}
    }

    if metric not in query_map:
        return {'labels': [], 'values': []}

    config = query_map[metric]
    collection = db[config['collection']]
    field_to_sum = config['field_to_sum']
    
    # We use an aggregation pipeline to group the data and sum the values.
    # This is powerful because it works even with large, non-aggregated datasets.
    pipeline = [
        {
            '$group': {
                '_id': f'${dimension}',
                'total_value': {'$sum': f'${field_to_sum}'}
            }
        },
        {
            '$sort': {'_id': 1} # Sort by the dimension label (e.g., A-Z for months/regions)
        }
    ]

    try:
        results = list(collection.aggregate(pipeline))

        # The frontend expects separate lists for labels and values,
        # so we format the data from the aggregation result.
        labels = [str(doc['_id']) for doc in results]
        values = [doc['total_value'] for doc in results]
        
        print(f"Fetched from MongoDB: {len(labels)} records for metric='{metric}'")
        return {'labels': labels, 'values': values}

    except Exception as e:
        print(f"Error querying MongoDB: {e}")
        return {'labels': [], 'values': []}


# --- Natural Language Processing with Gemini API ---
# ... (This function remains unchanged from the previous version)
def parse_nl_query_with_gemini(query):
    """
    Uses the Gemini API to parse the user's query and extract structured intent.
    """
    api_key = "" # This will be handled by the execution environment.
    api_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-05-20:generateContent?key={api_key}"

    # System instruction to guide the AI model
    system_instruction = """
    You are an expert at analyzing natural language requests for data visualization.
    Your task is to extract three key pieces of information from the user's query:
    1.  'metric': The primary data point the user wants to measure (e.g., 'sales', 'revenue', 'users', 'signups').
    2.  'dimension': How the metric should be grouped or categorized (e.g., 'region', 'month', 'quarter').
    3.  'chart_type': The desired type of visualization (e.g., 'bar', 'line', 'pie'). If not specified, default to 'bar'.

    Provide the output in a clean JSON format.
    """

    # Define the desired JSON output structure for the model
    schema = {
        "type": "OBJECT",
        "properties": {
            "metric": {"type": "STRING"},
            "dimension": {"type": "STRING"},
            "chart_type": {"type": "STRING"}
        },
        "required": ["metric", "dimension", "chart_type"]
    }

    # Construct the payload for the Gemini API
    payload = {
        "contents": [{"parts": [{"text": query}]}],
        "systemInstruction": {"parts": [{"text": system_instruction}]},
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": schema
        }
    }

    try:
        response = requests.post(api_url, json=payload)
        response.raise_for_status() 
        result_json = response.json()
        
        if result_json.get("candidates"):
            json_string = result_json["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(json_string)
        else:
            print("Gemini API Error: No candidates found in response.")
            return None

    except requests.exceptions.RequestException as e:
        print(f"Error calling Gemini API: {e}")
        return None
    except (json.JSONDecodeError, KeyError) as e:
        print(f"Error parsing Gemini API response: {e}")
        return None


# --- Flask Routes ---
@app.route('/')
def index():
    """Renders the main HTML page."""
    return render_template_string(HTML_TEMPLATE)

@app.route('/visualize', methods=['POST'])
def visualize():
    try:
        data = request.get_json()
        query = data.get('query')
        
        if not query:
            return jsonify({'error': 'Query cannot be empty.'}), 400

        # 1. Parse the natural language query using Gemini
        parsed_intent = parse_nl_query_with_gemini(query)
        
        if not parsed_intent or 'metric' not in parsed_intent or 'dimension' not in parsed_intent:
            return jsonify({'error': "Sorry, I couldn't understand that. Please specify a metric and dimension (e.g., 'sales by region')."}), 400

        # 2. Fetch data from MongoDB based on the parsed intent
        chart_data = get_data_from_mongo(parsed_intent['metric'], parsed_intent['dimension'])
        
        if not chart_data or not chart_data.get('values'):
            return jsonify({'error': f"Sorry, I don't have data for {parsed_intent['metric']} by {parsed_intent['dimension']}."}), 404

        # 3. Return the data and chart type to the frontend
        return jsonify({
            'chartData': chart_data,
            'chartType': parsed_intent.get('chart_type', 'bar'),
            'title': f"{parsed_intent['metric'].title()} by {parsed_intent['dimension'].title()}"
        })

    except Exception as e:
        print(f"An error occurred: {e}")
        return jsonify({'error': 'An internal server error occurred.'}), 500

# --- HTML Template ---
# This remains completely unchanged from the previous version.
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>NL to Power BI Visualizer</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {
            font-family: 'Inter', sans-serif;
        }
        @import url('https://rsms.me/inter/inter.css');
    </style>
</head>
<body class="bg-gray-100 flex items-center justify-center min-h-screen">

    <div class="w-full max-w-4xl bg-white rounded-xl shadow-lg p-8 m-4">
        
        <!-- Header -->
        <div class="text-center mb-8">
            <h1 class="text-3xl font-bold text-gray-800">Natural Language Data Visualizer</h1>
            <p class="text-gray-500 mt-2">Ask a question about your data and see it visualized. Powered by Flask & MongoDB.</p>
        </div>

        <!-- Input Form -->
        <div class="mb-6">
            <form id="nl-form" class="flex flex-col sm:flex-row gap-3">
                <input type="text" id="nl-query" class="flex-grow p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:outline-none transition" placeholder="e.g., 'Show me total sales by region as a bar chart'">
                <button type="submit" class="bg-blue-600 text-white font-semibold py-3 px-6 rounded-lg hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition shadow">
                    Visualize
                </button>
            </form>
             <div class="text-sm text-gray-500 mt-3 pl-1">
                Try: 'revenue by month', 'signups per quarter', or 'sales by region'.
            </div>
        </div>

        <!-- Chart Area -->
        <div id="chart-container" class="bg-gray-50 p-6 rounded-lg relative min-h-[400px] flex items-center justify-center">
            <div id="loading-spinner" class="hidden absolute">
                <svg class="animate-spin h-10 w-10 text-blue-600" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
            </div>
            <p id="placeholder-text" class="text-gray-400">Your chart will appear here...</p>
            <div id="error-message" class="hidden text-red-600 bg-red-100 p-4 rounded-lg"></div>
            <canvas id="data-chart" class="hidden"></canvas>
        </div>
    </div>

    <script>
        const form = document.getElementById('nl-form');
        const queryInput = document.getElementById('nl-query');
        const chartContainer = document.getElementById('chart-container');
        const chartCanvas = document.getElementById('data-chart');
        const loadingSpinner = document.getElementById('loading-spinner');
        const placeholderText = document.getElementById('placeholder-text');
        const errorMessage = document.getElementById('error-message');

        let myChart = null; // Variable to hold the chart instance

        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const query = queryInput.value.trim();
            if (!query) return;

            // Reset UI
            if (myChart) {
                myChart.destroy();
            }
            chartCanvas.classList.add('hidden');
            placeholderText.classList.add('hidden');
            errorMessage.classList.add('hidden');
            loadingSpinner.classList.remove('hidden');

            try {
                const response = await fetch('/visualize', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ query: query })
                });

                const result = await response.json();
                
                if (!response.ok) {
                    throw new Error(result.error || 'Something went wrong');
                }
                
                displayChart(result);

            } catch (error) {
                errorMessage.textContent = error.message;
                errorMessage.classList.remove('hidden');
            } finally {
                loadingSpinner.classList.add('hidden');
            }
        });

        function displayChart({ chartData, chartType, title }) {
            const ctx = chartCanvas.getContext('2d');
            chartCanvas.classList.remove('hidden');
            
            myChart = new Chart(ctx, {
                type: chartType, // 'bar', 'line', etc.
                data: {
                    labels: chartData.labels,
                    datasets: [{
                        label: title,
                        data: chartData.values,
                        backgroundColor: [
                            'rgba(54, 162, 235, 0.6)',
                            'rgba(255, 99, 132, 0.6)',
                            'rgba(75, 192, 192, 0.6)',
                            'rgba(255, 206, 86, 0.6)',
                            'rgba(153, 102, 255, 0.6)',
                            'rgba(255, 159, 64, 0.6)'
                        ],
                        borderColor: [
                            'rgba(54, 162, 235, 1)',
                            'rgba(255, 99, 132, 1)',
                            'rgba(75, 192, 192, 1)',
                            'rgba(255, 206, 86, 1)',
                            'rgba(153, 102, 255, 1)',
                            'rgba(255, 159, 64, 1)'
                        ],
                        borderWidth: 1,
                        tension: chartType === 'line' ? 0.1 : 0 // Makes line charts slightly curved
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true,
                            position: 'top',
                        },
                        title: {
                            display: true,
                            text: title,
                            font: {
                                size: 18
                            }
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });
        }
    </script>
</body>
</html>
"""

if __name__ == '__main__':
    app.run(debug=True, port=8080)

