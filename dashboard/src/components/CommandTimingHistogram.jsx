import { useMemo, useState, useEffect } from "react";
import { Chart as ChartJS, BarElement, CategoryScale, LinearScale, Tooltip, Legend } from "chart.js";
import { Bar } from "react-chartjs-2";
import { PlotlyChartContainer } from "./ui/ChartContainer";
import { COLORS } from "../constants/design";
import { fetchData } from '../utils/fetch.jsx';
import Loading from "./Loading";


ChartJS.register(BarElement, CategoryScale, LinearScale, Tooltip, Legend);

function buildBins( dataPoints, { binSize = 50, range = [-1000, 1000] }) { // dataPoints used to be success, failure, 
  const [minUser, maxUser] = range;

  // Rounding
  const min = Math.floor(minUser / binSize) * binSize;
  const max = Math.ceil(maxUser / binSize) * binSize;

  const binCount = Math.max(1, Math.ceil((max - min) / binSize));
  const labels = Array.from({ length: binCount }, (_, i) => {
    const start = min + i * binSize;
    const end = start + binSize;
    return `${start}–${end}`;
  });

  const counts = new Array(binCount).fill(0);
  dataPoints.forEach((v) => {
    if (v.ts_diff_drop_time < min || v.ts_diff_drop_time >= max) return;
    const idx = Math.min(Math.floor((v.ts_diff_drop_time - min) / binSize), binCount - 1);
    counts[idx] += 1;
  });

  return counts;
}


// Layered histogram: Success vs Failure
export default function TimingHistogram({ bot, start_date, end_date, binSize = 50, range = [-1000, 1000]}) {
  const title = "Successful vs. Failed Creates Around Drop Time";
  const [dataPoints, setDataPoints] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const loadData = async () => {
      const droptimesAPI = `http://localhost:5000/api/drop_times/${bot}/${start_date}/${end_date}`;
      const { data, error } = await fetchData(droptimesAPI);
      if (error) {
        setError(error);
      } else {
        setDataPoints(data);
      }
      setLoading(false);
    };

    loadData();
  }, [bot, start_date, end_date]);

    // Split into success vs all creates
  const { labels, countsAll, countsSuccess, datasetLabels } = useMemo(() => {
    let all, success, datasetLabels;
    if (bot === "OpenProvider") {
    // For OpenProvider, use available/not available for WhoIs
    all = dataPoints.filter(d => d.is_success === false);
    success = dataPoints.filter(d => d.is_success === true);
    datasetLabels = ["Available", "Not Available"];
  } else {
    // Default behavior for other bots
    all = dataPoints.filter(d => d.is_success === false);
    success = dataPoints.filter(d => d.is_success === true);
    datasetLabels = ["Successful Creates", "Failed Attempts"];
  }

    const countsAll = buildBins(all, { binSize, range });
    const countsSuccess = buildBins(success, { binSize, range });

    // Use same labels as bins
    const [minUser, maxUser] = range;
    const min = Math.floor(minUser / binSize) * binSize;
    const max = Math.ceil(maxUser / binSize) * binSize;
    const binCount = Math.max(1, Math.ceil((max - min) / binSize));
    const labels = Array.from({ length: binCount }, (_, i) => {
      const start = min + i * binSize;
      const end = start + binSize;
      return `${start}–${end}`;
    });

    return { labels, countsAll, countsSuccess, datasetLabels };
  }, [dataPoints, binSize, range]);

  const data = {
    labels,
    datasets: [
      {
        label: datasetLabels[0],
        data: countsSuccess,
        backgroundColor: COLORS.successLight,
        borderColor: COLORS.success,
        borderWidth: 1,
        borderRadius: 0,
        barPercentage: 1.0,
        categoryPercentage: 1.0,
        grouped: false,
        order: 1,
      },
      {
        label: datasetLabels[1],
        data: countsAll,
        backgroundColor: COLORS.failureLight,
        borderColor: COLORS.failure,
        borderWidth: 1,
        borderRadius: 0,
        barPercentage: 1.0,
        categoryPercentage: 1.0,
        grouped: false,
        order: 2,
      },
    ],
  };


const options = {
  responsive: true,
  maintainAspectRatio: false,
  layout: {
    padding: {
      bottom: 20,   
      top: 10,
      left: 10,
      right: 10,
    },
  },
    plugins: {
      legend: { position: "top" },
      tooltip: {
        callbacks: {
          title: (ctx) => `${labels[ctx[0].dataIndex]} ms`,
        },
      },
    },
  scales: {
    x: {
      grid: { color: "rgba(0,0,0,0.08)" },
      ticks: { maxRotation: 0 },
      title: { 
        display: true, 
        text: "Time (ms) from Drop Time",
        padding: { top: 10 },   
      },
    },
    y: {
      beginAtZero: true,
      ticks: { precision: 0 },
      grid: { color: "rgba(0,0,0,0.08)" },
      title: { display: true, text: "Count of Commands" },
    },
  },
};

  if (loading) return <div><Loading></Loading></div>;
  if (error) return <div>Error: {error}</div>;
  
  return (
    <PlotlyChartContainer title={title} height={420}>
      <Bar data={data} options={options} />
    </PlotlyChartContainer>
  );
}