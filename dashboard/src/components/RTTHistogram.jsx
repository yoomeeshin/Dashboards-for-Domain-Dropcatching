import { useState, useEffect, useMemo } from "react";
import { Bar } from "react-chartjs-2";
import { Chart as ChartJS, BarElement, CategoryScale, LinearScale, Tooltip, Legend } from "chart.js";
import ChartContainer from "./ui/ChartContainer";
import { COLORS } from "../constants/design";
import { fetchData } from '../utils/fetch.jsx';
import Loading from "./Loading";

ChartJS.register(BarElement, CategoryScale, LinearScale, Tooltip, Legend);

// /**
//  * Bins RTT values into equally spaced buckets.
//  * @param {number[]} rtts - RTT values in ms
//  * @param {number} binSize - width of each bin (ms)
//  * @param {number} maxValue - optional max; if not provided uses max(rtts)
//  */

function binRtts(rtts, binSize = 50, maxValue) {
  if (!rtts?.length) return { labels: [], counts: [] };

  const maxRtt = rtts.reduce((a, b) => Math.max(a, b), 0);
  const max = Math.max(maxValue ?? 0, maxRtt);
  const binCount = Math.max(1, Math.ceil(max / binSize));

  const counts = Array(binCount).fill(0);
  rtts.forEach((v) => {
    const idx = Math.min(Math.floor(v / binSize), binCount - 1);
    counts[idx] += 1;
  });

  const labels = counts.map((_, i) => {
    const start = i * binSize;
    const end = start + binSize;
    return `${start}–${end}`;
  });

  return { labels, counts };
}

export default function RttHistogramCard({ bot, start_date, end_date, title = "Distribution of Command RTT", binSize = 50, maxValue }) {
  const [rtts, setRTTs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);


  useEffect(() => {
      const loadData = async () => {
        const attemptsAPI = `http://localhost:5000/api/attempts/${bot}/${start_date}/${end_date}`;
        const { data, error } = await fetchData(attemptsAPI);
        
        if (error) {
          setError(error);
        } else {
          setRTTs(data.map(row => row.rtt));
        }
  
        setLoading(false);
      };
  
      loadData();
    }, [bot, start_date, end_date]);

  const { labels, counts } = useMemo(
    () => binRtts(rtts, binSize, maxValue),
    [rtts, binSize, maxValue]
  );

  const data = {
    labels,
    datasets: [
      {
        label: "Count of Commands",
        data: counts,
        backgroundColor: COLORS.success,
        borderColor: COLORS.primary,
        borderWidth: 1,
        borderRadius: 0,
        barThickness: "flex",
        maxBarThickness: 36,
      },
    ],
  };

  const options = {
    maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: (ctx) => labels[ctx[0].dataIndex],
          label: (ctx) => `Count: ${ctx.parsed.y}`,
        },
      },
    },
    scales: {
      x: {
        grid: { color: "rgba(0,0,0,0.1)"  },
        ticks: { maxRotation: 0 },
        title: { display: true, text: "RTT (ms)" }, 
      },
      y: {
        beginAtZero: true,
        grid: { color: "rgba(0,0,0,0.06)" },
        title: { display: true, text: "Count of Commands" },
      },
    },
  };

  if (loading) return <div><Loading></Loading></div>;
  if (error) return <div>Error: {error}</div>;

  return (
    <ChartContainer title={title} height="h-64">
      <Bar data={data} options={options} />
    </ChartContainer>
  );
}
