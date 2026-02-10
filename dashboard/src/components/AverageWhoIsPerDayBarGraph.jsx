import { useState, useEffect } from "react";
import { Bar } from "react-chartjs-2";
import { fetchData } from '../utils/fetch.jsx';
import { PlotlyChartContainer } from "./ui/ChartContainer";
import Loading from "./Loading";

export default function AverageWhoIsPerDayBarGraph({ bot, start_date, end_date }) {
    const title = "Average WhoIs Gap Per Day";
    const [dateTableData, setDateTableData] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const dateTableAPI = `http://localhost:5000/api/date/table/${bot}/${start_date}/${end_date}`;

    useEffect(() => {
        const loadData = async () => {
            const { data: dateTableData, error: dateTableError } = await fetchData(dateTableAPI);

            if (dateTableError) {
                setError(dateTableError);
            } else {
                setDateTableData(dateTableData);
            }

            setLoading(false);
        };

        loadData();
    }, [dateTableAPI]);

    const data = {
        labels: dateTableData.map(item => {
            const date = new Date(item.date); 
            return date.toLocaleDateString();
        }),
        datasets: [
            {
                label: 'Average WhoIs Gap (ms)',
                data: dateTableData.map(item => item.average_whois), 
                backgroundColor: "rgba(158,202,225,0.7)",
                borderColor: "rgba(158,202,225,1)",
                borderWidth: 1,
            },
            {
                label: 'Success Rate (%)',
                data: dateTableData.map(item => item.success_rate * 100),
                backgroundColor: "rgba(255,159,64,0.6)",
                borderColor: "rgba(255,159,64,1)",
                borderWidth: 1,
                yAxisID: 'y1', 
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
                    text: "Date",
                    padding: { top: 10 },
                },
                ticks: {
                    autoSkip: true,
                    maxRotation: 45,
                    minRotation: 30,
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
                    text: "Average WhoIs Gap (ms)",
                },
            },
            y1: {
            beginAtZero: true,
            position: 'right',
            title: {
                display: true,
                text: "Success Rate (%)",
            },
            grid: {
                drawOnChartArea: false
            },
   },
        },
        plugins: {
            legend: {
                position: "top",
            },
            tooltip: {
                callbacks: {
                    label: (ctx) => {
                        const item = dateTableData[ctx.dataIndex];
                        return `Avg WhoIs Gap: ${item.average_whois.toFixed(2)} ms, Success Rate: ${item.success_rate.toFixed(2) * 100}%`;
                    }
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
