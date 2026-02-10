import { useState, useEffect } from "react";
import Plot from "react-plotly.js";
import { fetchData } from '../utils/fetch.jsx';
import Loading from "./Loading";

export default function LastSuccessfulCreateOfDay({ className = "", title = "Last Successful Create of the Day" }) {
  // Sample data points for each month in hours (0-24)
  const [lastSuccessfulCreate, setFirstSuccessfulCreate] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const API = `http://localhost:5000/api/create/${bot}/${start_date}/${end_date}`;

  useEffect(() => {
        const loadData = async () => {
          const { data, error} = await fetchData(API);
    
          if (error) {
            setError(error);
          } else {
            const trimmedData = data.map(row => ({
              date: row.date,
              delta: row.last_create_delta,
            }));
            setFirstSuccessfulCreate(trimmedData);
          }
    
          setLoading(false);
        };
    
        loadData();
    }, []);

  if (loading) return <div><Loading></Loading></div>;
  if (error) return <div>Error: {error}</div>;

  return (
    <div className={`rounded-2xl border bg-white p-5 xl:p-6 ${className}`}>
      <h3 className="text-lg font-semibold text-slate-800 mb-4">
        {title}
      </h3>
      <Plot
        data={[
          {
            type: 'box',
            x: lastSuccessfulCreate.map(d => new Date(d.date).toLocaleString('default', { month: 'short', year: 'numeric' })),
            y: lastSuccessfulCreate.map(d => d.delta),
            boxmean: false,
            marker: {
              color: 'rgba(59, 130, 246, 0.6)',
              outliercolor: 'rgba(59, 130, 246, 1)',
            },
            line: { color: 'rgba(59, 130, 246, 1)' },
          },
        ]}
        layout={{
          yaxis: { 
            title: { 
              text: "Hours After Registry Opens",
              font: { size: 12 }
            },
            gridcolor: "rgba(0, 0, 0, 0.05)",
            range: [0, 24],
            zeroline: false,
          },
          xaxis: { 
            title: { 
              text: "Month",
              font: { size: 12 }
            },
          },
          height: 400,
          margin: { t: 20, b: 60, l: 60, r: 20 },
          hovermode: "closest",
          showlegend: false,
          plot_bgcolor: "white",
          paper_bgcolor: "white",
        }}
        config={{ responsive: true }}
        style={{ width: "100%", height: "400px" }}
      />
    </div>
  );
}
