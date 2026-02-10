import { useState, useEffect } from "react";
import Plot from "react-plotly.js";
import { fetchData } from '../utils/fetch.jsx';
import Loading from "./Loading";

export default function SuccessfulCreationsThroughoutDay({ bot, start_date, end_date, className = "", title = "Count of Successful Creates Throughout the Day" }) {
  const hourLabels = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24];
  const [successfulData, setSuccessData] = useState([]);
  const [failedData, setFailedData] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const successAPI = `http://localhost:5000/api/success/${bot}/${start_date}/${end_date}`;
  const attemptsAPI = `http://localhost:5000/api/attempts/${bot}/${start_date}/${end_date}`;

  useEffect(() => {
    const loadData = async () => {
      const { data: successData, error: successError } = await fetchData(successAPI);
      const { data: attemptsData, error: attemptsError } = await fetchData(attemptsAPI);

      

      if (successError || attemptsError) {
        setError(error);
      } else {
        setSuccessData(successData.map(row => row.hours_from_opening));
        setFailedData(attemptsData.map(row => row.hours_from_opening));
      }

      setLoading(false);
    };

    loadData();
  }, []);

  if (loading) return <div><Loading></Loading></div>;
  if (error) return <div>Error: {error}</div>;

  return (
    <div className={`rounded-2xl border bg-white p-5 xl:p-6 ${className}`}>
      <h3 className="text-lg font-semibold text-slate-800 mb-4">{title}</h3>
      <Plot
        data={[
          {
            x: hourLabels,
            y: successfulData,
            type: "bar",
            name: "Successful Creates",
            marker: { 
              color: "rgba(59, 130, 246, 0.8)",
              line: {
                color: "rgba(59, 130, 246, 1)",
                width: 1,
              }
            },
            hovertemplate: "<b>Successful Creations</b><br>" +
                          "Hour: %{x}<br>" +
                          "Count: %{y:.2f}<br>" +
                          "<extra></extra>",
          },
          {
            x: hourLabels,
            y: failedData,
            type: "bar",
            name: "Failed Attempts",
            marker: { 
              color: "rgba(239, 68, 68, 0.8)",
              line: {
                color: "rgba(239, 68, 68, 1)",
                width: 1,
              }
            },
            hovertemplate: "<b>Failed Attempts</b><br>" +
                          "Hour: %{x}<br>" +
                          "Count: %{y:.2f}<br>" +
                          "<extra></extra>",
          },
        ]}
        layout={{
          barmode: "group",
          xaxis: { 
            title: { 
              text: "Time of Day (25 hours)",
              font: { size: 12 }
            },
            gridcolor: "rgba(0, 0, 0, 0.05)",
          },
          yaxis: { 
            title: { 
              text: "Average Count per Day",
              font: { size: 12 }
            },
            gridcolor: "rgba(0, 0, 0, 0.05)",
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
