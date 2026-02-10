import { useEffect, useState } from "react";

function Logs() {
    const [logs, setLogs] = useState([]);

    useEffect(() => {
        fetch("http://localhost:5000/api/read")
        .then((res) => res.json())
        .then((data) => setLogs(data))
        .catch((err) => console.error("Error fetching logs:", err));
    }, []);

    return (
        <div>
        <h2>Latest Logs</h2>
        <ul>
            {logs.map((log, idx) => (
            <li key={idx}>
                {JSON.stringify(log)}
            </li>
            ))}
        </ul>
        </div>
    );
}

export default Logs;