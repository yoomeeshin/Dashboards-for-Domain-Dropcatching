import { useState, useEffect } from "react";
import Plot from "react-plotly.js";
import { fetchData } from '../utils/fetch.jsx';
import Loading from "./Loading";

export default function FirstSuccessfulCreatePerDayPerWorker({ bot, start_date, end_date, className = "", title = "First Successful Create Per Day Per Worker" }) {

  const [firstSuccessfulCreatePerWorkerData, setFirstSuccessfulCreatePerWorkerData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const API = `http://localhost:5000/api/successful/creations/by/worker/${bot}/${start_date}/${end_date}`;

  useEffect(() => {
      const loadData = async () => {
        const { data, error} = await fetchData(API);
  
        if (error) {
          setError(error);
        } else {
          setFirstSuccessfulCreatePerWorkerData(data);
        }
  
        setLoading(false);
      };
  
      loadData();
    }, []);

  if (loading) return <div><Loading></Loading></div>;
  if (error) return <div>Error: {error}</div>;

  const grouped = {};

  firstSuccessfulCreatePerWorkerData.forEach(item => {
    if (!grouped[item.worker]) grouped[item.worker] = { x: [], y: [] };
    grouped[item.worker].x.push(item.date);
    grouped[item.worker].y.push(item.first_success_rank);
  });

  const plotData = Object.keys(grouped).map(worker => ({
    x: grouped[worker].x,
    y: grouped[worker].y,
    type: "scatter",
    mode: "lines+markers",
    name: `Worker ${worker}`
  }));

  return (
    <div className={`rounded-2xl border bg-white p-5 xl:p-6 ${className}`}>
      <h3 className="text-lg font-semibold text-slate-800 mb-4">{title}</h3>
      <Plot
        data={plotData}
        layout={{
          xaxis: { 
            title: { 
              text: "Date",
              font: { size: 12 }
            },
            gridcolor: "rgba(0, 0, 0, 0.05)",
          },
          yaxis: { 
            title: { 
              text: "First Successful Create Attempt",
              font: { size: 12 }
            },
            tickvals: [1, 2, 3, 4],
            ticktext: ['1st', '2nd', '3rd', '4th'],
            autorange: "reversed",
            gridcolor: "rgba(0, 0, 0, 0.05)",
          },
          height: 400,
          margin: { t: 20, b: 60, l: 60, r: 20 },
          hovermode: "closest",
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
