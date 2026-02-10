import { useState, useEffect } from "react";
import Plot from "react-plotly.js";
import { fetchData } from '../utils/fetch.jsx';
import Loading from "./Loading";

export default function LastSuccessfulCreate({ bot, start_date, end_date, className = "", title = "Last Successful Create vs Registry Open Time" }) {
  const [lastSuccessfulCreate, setFirstSuccessfulCreate] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  useEffect(() => {
        const loadData = async () => {
          const API = `http://localhost:5000/api/create/${bot}/${start_date}/${end_date}`;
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
    }, [bot, start_date, end_date]);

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
              text: "Time after registry open (s)",
              font: { size: 12 }
            },
            gridcolor: "rgba(0, 0, 0, 0.05)",
            zeroline: false,
          },
          xaxis: { 
            title: { 
              text: "Month",
              font: { size: 12 }
            },
          },
          height: 400,
          margin: { t: 20, b: 60, l: 80, r: 20 },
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
