import { useState, useEffect } from "react";
import Plot from "react-plotly.js";
import { fetchData } from "../utils/fetch.jsx";
import Loading from "./Loading";

//Helper function to group data into time bins for histogram visualization
function buildBins(successData, failedData, binSize = 1) {
  const allValues = [...successData, ...failedData];
  
  if (allValues.length === 0) {
    return { labels: [], successCounts: [], failedCounts: [] };
  }

  const min = Math.floor(Math.min(...allValues));
  const max = Math.ceil(Math.max(...allValues));

  const bins = [];
  for (let b = min; b <= max; b += binSize) {
    bins.push(b);
  }

  const successCounts = new Array(bins.length).fill(0);
  const failedCounts = new Array(bins.length).fill(0);

  successData.forEach((value) => {
    const binIndex = Math.floor((value - bins[0]) / binSize);
    if (binIndex >= 0 && binIndex < bins.length) {
      successCounts[binIndex]++;
    }
  });

  failedData.forEach((value) => {
    const binIndex = Math.floor((value - bins[0]) / binSize);
    if (binIndex >= 0 && binIndex < bins.length) {
      failedCounts[binIndex]++;
    }
  });

  return {
    labels: bins,
    successCounts,
    failedCounts,
  };
}
 
export default function SuccessfulCreationsAfterDropWindow({
  bot,
  start_date,
  end_date,
  className = "",
  title = "Count of Successful and Failed Creates After Registry Opens",
}) {
  const [successfulData, setSuccessData] = useState([]);
  const [failedData, setFailedData] = useState([]);
  const [timeBins, setTimeBins] = useState([]);
  const [registryHours, setRegistryHours] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Bots that need seconds precision
  const secondsPrecisionBots = ["PIR", "GoDaddy", "RoTLD", "Verisign", "Identity Digital", "DENIC"];
  const useSeconds = secondsPrecisionBots.includes(bot);

  useEffect(() => {
    const successAPI = `http://localhost:5000/api/success/${bot}/${start_date}/${end_date}`;
    const attemptsAPI = `http://localhost:5000/api/attempts/${bot}/${start_date}/${end_date}`;
    const registryHoursAPI = `http://localhost:5000/api/registry/hours/${bot}`;

    const loadData = async () => {
      setLoading(true);
      setError(null);

      const [successRes, attemptsRes, hoursRes] = await Promise.all([
        fetchData(successAPI),
        fetchData(attemptsAPI),
        fetchData(registryHoursAPI),
      ]);

      if (successRes.error || attemptsRes.error) {
        setError(successRes.error || attemptsRes.error);
        setLoading(false);
        return;
      }

      if (!hoursRes.error && hoursRes.data) {
        setRegistryHours(hoursRes.data);
      }

      // Convert to seconds or minutes based on bot type
      const timeMultiplier = useSeconds ? 3600 : 60; // hours to seconds or hours to minutes
      const binSize = useSeconds ? 1 : 1; // 1 second or 1 minute bins

      const successValues = successRes.data.map((row) => row.hours_from_opening * timeMultiplier);
      const failedValues = attemptsRes.data.map((row) => row.hours_from_opening * timeMultiplier);

      //Build bins and count occurrences
      const { labels, successCounts, failedCounts } = buildBins(
        successValues,
        failedValues,
        binSize 
      );

      setSuccessData(successCounts);
      setFailedData(failedCounts);
      setTimeBins(labels);
      setLoading(false);
    };

    loadData();
  }, [bot, start_date, end_date, useSeconds]);

  if (loading) return <div><Loading></Loading></div>;
  if (error) return <div>Error: {error}</div>;

//vertical line for registry opening/closing times
  const shapes = [];
  const timeUnitMultiplier = useSeconds ? 60 : 1; // Convert minutes to seconds if needed
  
  if (registryHours && timeBins.length > 0) {
    const lineStyle = {
      color: '#1e3a8a',  // Dark navy blue
      width: 2,
      dash: 'dash',
    };

    if (registryHours.windows) {
      //Multi-window bot (e.g., ZDNS with 2 separate registry windows)
      registryHours.windows.forEach((window) => {
        shapes.push({
          type: 'line',
          x0: window.opening_minute * timeUnitMultiplier,
          x1: window.opening_minute * timeUnitMultiplier,
          y0: 0,
          y1: 1,
          yref: 'paper',
          line: lineStyle,
        });
        
        // Closing line for this window
        shapes.push({
          type: 'line',
          x0: window.closing_minute * timeUnitMultiplier,
          x1: window.closing_minute * timeUnitMultiplier,
          y0: 0,
          y1: 1,
          yref: 'paper',
          line: lineStyle,
        });
      });
    } else {
      //Single-window bot (most bots)
      const openingTime = 0;
      const closingTime = registryHours.duration_hours * (useSeconds ? 3600 : 60);

      //Opening line at time 0
      shapes.push({
        type: 'line',
        x0: openingTime,
        x1: openingTime,
        y0: 0,
        y1: 1,
        yref: 'paper',
        line: lineStyle,
      });

      //Closing line at the registry close time
      shapes.push({
        type: 'line',
        x0: closingTime,
        x1: closingTime,
        y0: 0,
        y1: 1,
        yref: 'paper',
        line: lineStyle,
      });
    }
  }

  return (
    <div className={`rounded-2xl border bg-white p-5 xl:p-6 ${className}`}>
      <h3 className="text-lg font-semibold text-slate-800 mb-4">{title}</h3>
      
      <Plot
        data={[
          {
            x: timeBins,
            y: successfulData,
            type: "bar",
            name: "Successful Creates",
            marker: {
              color: "rgba(59, 130, 246, 0.8)",
              line: { color: "rgba(59, 130, 246, 1)", width: 1 },
            },
            hovertemplate:
              "<b>Successful Creations</b><br>" +
              `Time: %{x} ${useSeconds ? 's' : 'min'}<br>` +
              "Count: %{y}<br>" +
              "<extra></extra>",
          },
          {
            x: timeBins,
            y: failedData,
            type: "bar",
            name: "Failed Attempts",
            marker: {
              color: "rgba(239, 68, 68, 0.8)",
              line: { color: "rgba(239, 68, 68, 1)", width: 1 },
            },
            hovertemplate:
              "<b>Failed Attempts</b><br>" +
              `Time: %{x} ${useSeconds ? 's' : 'min'}<br>` +
              "Count: %{y}<br>" +
              "<extra></extra>",
          },
        ]}
        layout={{
          barmode: "group",
          shapes: shapes, 
          xaxis: {
            title: { 
              text: useSeconds 
                ? "Time (seconds) After Registry Opens" 
                : "Time (minutes) After Registry Opens", 
              font: { size: 12 } 
            },
            gridcolor: "rgba(0, 0, 0, 0.05)",
            type: 'linear',
            dtick: useSeconds ? 10 : 5,
            // Limit X-axis range for specific bots
            ...(useSeconds
              ? bot === "DENIC" 
                ? { range: [-2500, 500] } // DENIC needs wider range to show negative values (creates before opening)
                : { range: [0, 300] } // 300 seconds = 5 minutes for other seconds-precision bots
              : {}  // No range limit for minutes view
            ),
          },
          yaxis: {
            title: { text: "Count", font: { size: 12 } },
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