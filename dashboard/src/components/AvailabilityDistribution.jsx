import { PlotlyChartContainer } from "./ui/ChartContainer";
import { Bar } from "react-chartjs-2";
import { useState, useEffect } from "react";
import { fetchData } from '../utils/fetch.jsx';
import Loading from "./Loading";

export default function AvalabilityDistribution({ bot, start_date, end_date }) {
    const title = "Distribution of Domain Availability";
    const [domainData, setDomainData] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const domainAPI = `http://localhost:5000/api/domain/type/3/${bot}/${start_date}/${end_date}`;

    useEffect(() => {
        const loadData = async () => {
            const { data: domainData, error: domainTableError } = await fetchData(domainAPI);

            if (domainTableError) {
                setError(domainTableError);
            } else {
                const hours = domainData.map(row => new Date(row.available_timestamp * 1000).getHours());
                setDomainData(hours);
            }

            setLoading(false);
        };

        loadData();
    }, [bot, start_date, end_date]);

    const hourCounts = Array(24).fill(0);
    domainData.forEach(hour => {
        hourCounts[hour] += 1;
    });

    const data = {
        labels: Array.from({ length: 24 }, (_, i) => `${i}:00`),
        datasets: [
            {
                label: 'Availability Count per Hour',
                data: hourCounts,
                backgroundColor: "rgba(158,202,225,0.7)",
                borderColor: "rgba(158,202,225,1)",
                borderWidth: 1,
            },
        ],
    };

    const options = {
        responsive: true,
        maintainAspectRatio: false,
        scales: {
            x: {
                grid: {
                    color: "rgba(0,0,0,0.08)",
                },
                title: {
                    display: true,
                    text: "Time of Day (Hour)",
                    padding: { top: 10 },
                },
                ticks: {
                    autoSkip: true,
                    maxRotation: 0,
                },
            },
            y: {
                beginAtZero: true,
                ticks: { precision: 0 },
                grid: {
                    color: "rgba(0,0,0,0.08)",
                },
                title: {
                    display: true,
                    text: "Count of available domains",
                },
            },
        },
        plugins: {
            legend: {
                position: "top",
            },
            tooltip: {
                callbacks: {
                    title: (ctx) => `${ctx[0].label} - ${ctx[0].raw} commands`,
                },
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
