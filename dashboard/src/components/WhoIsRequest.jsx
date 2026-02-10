import { useMemo, useState, useEffect } from "react";
import Card from "./ui/Card";
import { COMPONENT_STYLES, TYPOGRAPHY } from "../constants/design";
import { fetchData } from '../utils/fetch.jsx';
import Loading from "./Loading";

export default function WhoIsRequest({ className = "", bot, start_date, end_date}) {
  const [whoIsData, setWhoIsRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const loadData = async () => {
      const errorAPI = `http://localhost:5000/api/whois/${bot}/${start_date}/${end_date}`;
      const { data, error } = await fetchData(errorAPI);
    
      if (error) {
        setError(error);
        setWhoIsRows([]); 
      } else if (Array.isArray(data)) {
        setWhoIsRows(data);
        setError(null);
      } else {
        setError(data?.error || "Unknown error occurred");
        setWhoIsRows([]);
      }
    
      setLoading(false);
    };
  
    loadData();
  }, [bot, start_date, end_date]);

  if (loading) return <div><Loading></Loading></div>;
  if (error) return <div>Error: {error}</div>;
  
  return (
    <div className={`rounded-2xl border bg-white p-5 xl:p-6 ${className}`}>
      <div className="flex items-end justify-between gap-4 mb-4">
        <h3 className="text-lg font-semibold text-slate-800">WHOIS Request Tracking</h3>
      </div>

      <div className="overflow-hidden rounded-xl border">
        <table className="min-w-full text-sm">
          <thead className="bg-[#24B5E5]/10 text-slate-700">
            <tr>
              <th className="px-3 py-2 text-left">Domain</th>
              <th className="px-3 py-2 text-left whitespace-nowrap">Drop Time Date</th>
              <th className="px-3 py-2 text-left whitespace-nowrap">Drop Time</th>
              <th className="px-3 py-2 text-left whitespace-nowrap">WHOIS Command Sent Time</th>
              <th className="px-3 py-2 text-left whitespace-nowrap"> Domain Availability</th>
            </tr>
          </thead>
          <tbody>
            {whoIsData.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-3 py-8 text-center text-slate-500">
                  No WHOIS requests to display.
                </td>
              </tr>
            ) : (
              whoIsData.map((row, i) => (
                <tr key={`${row.domain}-${i}`} className={i % 2 ? "bg-slate-50" : ""}>
                  <td className="px-3 py-2 font-medium text-slate-800">{row.domain}</td>
                  <td className="px-3 py-2">{row.drop_time_date}</td>
                  <td className="px-3 py-2">{row.drop_time}</td>
                  <td className="px-3 py-2">{row.whois_sent_time}</td>
                  <td className="px-3 py-2">
                    <span className={`font-semibold ${row.outcome ? 'text-green-600' : 'text-red-600'}`}>
                      {row.outcome ? 'TRUE' : 'FALSE'}
                    </span>
                  </td>
                  {/* <td className="px-3 py-2">
                    <span className={`font-semibold ${row.createCommandSent ? 'text-green-600' : 'text-red-600'}`}>
                      {row.createCommandSent ? 'TRUE' : 'FALSE'}
                    </span>
                  </td> */}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

