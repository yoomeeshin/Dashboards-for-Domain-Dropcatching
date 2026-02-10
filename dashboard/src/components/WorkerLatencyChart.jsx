import React, { useState, useEffect } from "react";
import Plot from "react-plotly.js";
import { fetchData } from '../utils/fetch.jsx';
import Loading from "./Loading";

export default function WorkerLatencyChart({bot, start_date, end_date, className = "", title = "RTT Distribution per Worker ('Hello' Command)" }) {
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const loadData = async () => {
      const workerAPI = `http://localhost:5000/api/workers/${bot}/${start_date}/${end_date}`;
      const { data: workerData, error: workerError } = await fetchData(workerAPI);

      if (workerError) {
        setError(workerError);
      } else {
        setData(workerData);
      }

      setLoading(false);
    };

    loadData();
  }, [bot, start_date, end_date]);
  
  if (loading) return <div><Loading></Loading></div>;
  if (error) return <div>Error: {error}</div>;

  const dates = [...new Set(data.map(d => new Date(d.date).toLocaleDateString()))].sort();
  const workers = [...new Set(data.map(d => d.worker))].sort((a, b) => a - b);

  const colors = [
    '#24B5E5', '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0',
    '#9966FF', '#FF9F40', '#FF6384', '#C9CBCF', '#4BC0C0',
    '#FF9F40', '#36A2EB', '#FFCE56', '#9966FF', '#C9CBCF'
  ];

  const traces = workers.map((worker, idx) => {
    const workerData = dates.map(date => {
      const entry = data.find(d => new Date(d.date).toLocaleDateString() === date && d.worker === worker);
      return entry ? entry.mean_rtt : null;
    });

    return {
      x: dates,
      y: workerData,
      type: "scatter",
      mode: "lines+markers",
      name: `Worker ${worker}`,
      line: { 
        color: colors[idx % colors.length],
        width: 2,
      },
      marker: { 
        size: 6,
        color: colors[idx % colors.length],
      },
      connectgaps: false,
      hovertemplate: "<b>Worker " + worker + "</b><br>" +
                    "Date: %{x}<br>" +
                    "RTT: %{y:.2f} ms<br>" +
                    "<extra></extra>",
    };
  });

  return (
    <div className={`rounded-2xl border bg-white p-5 xl:p-6 ${className}`}>
      <h3 className="text-lg font-semibold text-slate-800 mb-4">{title}</h3>
      <Plot
        data={traces}
        layout={{
          xaxis: { 
            title: { 
              text: "Date",
              font: { size: 12 }
            },
            gridcolor: "rgba(0, 0, 0, 0.05)",
            autorange: true // I added this. Fix the scales. Its totally off
          },
          yaxis: { 
            title: { 
              text: "RTT (ms)",
              font: { size: 12 }
            },
            gridcolor: "rgba(0, 0, 0, 0.05)",
            autorange: true // I added this
          },
          height: 400,
          margin: { t: 20, b: 60, l: 60, r: 20 },
          hovermode: "x unified",
          legend: { 
            orientation: "h",
            y: 1.15,
            x: 0.5,
            xanchor: "center",
          },
          plot_bgcolor: "white",
          paper_bgcolor: "white",
        }}
        config={{ responsive: true }}
        style={{ width: "100%", height: "400px" }}
      />
    </div>
  );
}
