import { useMemo, useState, useEffect } from "react";
import Card from "./ui/Card";
import { COMPONENT_STYLES, TYPOGRAPHY } from "../constants/design";
import { fetchData } from '../utils/fetch.jsx';
import Loading from "./Loading";

export default function ErrorTable({bot, start_date, end_date, className = "", title = "Error Log" }) {
  const [sortKey, setSortKey] = useState("latest_timestamp");
  const [dir, setDir] = useState("desc"); 
  const [errorRows, setErrorRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  
  useEffect(() => {
    const loadData = async () => {
      const errorAPI = `http://localhost:5000/api/error/${bot}/${start_date}/${end_date}`;
      const { data, error } = await fetchData(errorAPI);
    
      if (error) {
        setError(error);
      } else {
        setErrorRows(data);
      }
    
      setLoading(false);
    };
  
    loadData();
  }, [bot, start_date, end_date]);

  const sorted = useMemo(() => {
    const copy = [...errorRows];
    copy.sort((a, b) => {
      const valA = a[sortKey];
      const valB = b[sortKey];
      if (sortKey === "latest_timestamp") {
        const toDate = (s) => {
          const [date, time = "00:00"] = s.split(" ");
          const [d, m, y] = date.split("/").map(Number);
          const [hh, mm] = time.split(":").map(Number);
          return new Date(y, (m || 1) - 1, d || 1, hh || 0, mm || 0).getTime();
        };
        return (toDate(valA) - toDate(valB)) * (dir === "asc" ? 1 : -1);
      }
      if (typeof valA === "number" && typeof valB === "number") {
        return (valA - valB) * (dir === "asc" ? 1 : -1);
      }
      return String(valA).localeCompare(String(valB)) * (dir === "asc" ? 1 : -1);
    });
    return copy;
  }, [errorRows, sortKey, dir]);

  const setSort = (key) => {
    if (key === sortKey) setDir((d) => (d === "asc" ? "desc" : "asc"));
    else {
      setSortKey(key);
      setDir("asc");
    }
  };

  const Arrow = ({ active }) => (
    <span className="ml-1 text-xs select-none">{active ? (dir === "asc" ? "▲" : "▼") : " "}</span>
  );

  if (loading) return <div><Loading></Loading></div>;
  if (error) return <div>Error: {error}</div>;

  return (
    <Card className={className} title={title}>

      <div className="overflow-auto rounded-xl border">
        <table className="min-w-full text-sm">
          <thead className="bg-[#24B5E5]/10 text-slate-700">
            <tr>
              <th
                className="px-3 py-2 text-left cursor-pointer whitespace-nowrap"
                onClick={() => setSort("id")}
              >
                Error ID <Arrow active={sortKey === "id"} />
              </th>
              <th
                className="px-3 py-2 text-left cursor-pointer"
                onClick={() => setSort("description")}
              >
                Error Description <Arrow active={sortKey === "description"} />
              </th>
              <th
                className="px-3 py-2 text-left cursor-pointer whitespace-nowrap"
                onClick={() => setSort("count")}
              >
                Count <Arrow active={sortKey === "count"} />
              </th>
              <th
                className="px-3 py-2 text-left cursor-pointer whitespace-nowrap"
                onClick={() => setSort("latest_timestamp")}
              >
                Last Seen <Arrow active={sortKey === "latest_timestamp"} />
              </th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((r) => (
              <tr key={r.id} className="even:bg-slate-50">
                <td className="px-3 py-2 font-medium text-slate-800">{r.error_id}</td>
                <td className="px-3 py-2">{r.description}</td>
                <td className="px-3 py-2">{r.count}</td>
                <td className="px-3 py-2">{r.latest_timestamp}</td>
              </tr>
            ))}
            {sorted.length === 0 && (
              <tr>
                <td className="px-3 py-6 text-center text-slate-500" colSpan={4}>
                  No errors to show
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
