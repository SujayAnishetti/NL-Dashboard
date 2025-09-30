import React, { useState } from 'react';
import axios from 'axios';
import ChartComponent from './ChartComponent';
import './App.css';

function App() {
  const [prompt, setPrompt] = useState('');
  const [chartData, setChartData] = useState(null);
  const [chartType, setChartType] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!prompt) return;

    setLoading(true);
    setError('');
    setChartData(null);

    try {
      const response = await axios.post('http://localhost:5001/generate_chart', { prompt });
      setChartData(response.data.chartData);
      setChartType(response.data.chartType);
    } catch (err) {
      const errorMessage = err.response?.data?.error || 'An unexpected error occurred.';
      setError(`Error: ${errorMessage}`);
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>Dynamic AI Visualizations 📊</h1>
        <p>Ask questions about your sales data. Gemini will generate the visualization.</p>
      </header>
      <main>
        <form onSubmit={handleSubmit} className="prompt-form">
          <input
            type="text"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="e.g., 'Total sales by category' or 'Top 5 products by quantity sold'"
            disabled={loading}
          />
          <button type="submit" disabled={loading}>
            {loading ? 'Generating...' : 'Visualize'}
          </button>
        </form>

        <div className="result-container">
          {error && <div className="error-message">{error}</div>}
          {loading && <div className="loader"></div>}
          {chartData && chartData.length > 0 && (
            <div className="chart-wrapper">
              <h3>Query: "{prompt}"</h3>
              <ChartComponent type={chartType} data={chartData} />
            </div>
          )}
          {chartData && chartData.length === 0 && !loading && (
             <div className="no-data">No data found for this query.</div>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;