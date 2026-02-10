import { useMemo, useState, useEffect } from "react";
import Card, { CardTitle } from "./ui/Card";
import { COMPONENT_STYLES, TYPOGRAPHY } from "../constants/design";
import { fetchData } from '../utils/fetch.jsx';
import Loading from "./Loading";


export default function DomainEventLog({ bot, start_date, end_date, className = "" }) {
  const title = "Domain Event Log"
  const [query, setQuery] = useState("");
  const [DOMAIN_EVENTS, setDomainEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  

  useEffect(() => {
    const loadData = async () => {
      const domainAPI = `http://localhost:5000/api/domain/${bot}/${start_date}/${end_date}`;
      const { data, error} = await fetchData(domainAPI);

      if (error) {
        setError(error);
      } else {
        setDomainEvents(data);
      }

      setLoading(false);
    };

    loadData();
  }, [bot, start_date, end_date]);

    const latestDomain = useMemo(() => {
      if (DOMAIN_EVENTS.length === 0) return null;
      // Copy and sort the array to find the latest
      const sorted = [...DOMAIN_EVENTS].sort((a, b) => {
      const dateA = new Date(a.date);
      const dateB = new Date(b.date);

      // Sort primarily by date (descending)
      if (dateB - dateA !== 0) {
        return dateB - dateA;
      }

      // If same date, sort by domain name alphabetically
      return a.domain.localeCompare(b.domain);
    });

    // Return the domain of the latest entry
    return sorted[0].domain;
  }, [DOMAIN_EVENTS]);

  const { rows, shownDomain } = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (q) {
      const filtered = DOMAIN_EVENTS.filter(r =>
        r.domain.toLowerCase().includes(q)
        // r.domain.toLowerCase().includes(q)
      ).sort((a, b) => {
        // const byDomain = a.domain.localeCompare(b.domain);
        const byDomain = (a.domain || "").localeCompare(b.domain || "");
        if (byDomain !== 0) return byDomain;
        const dateA = new Date(a.date);
        const dateB = new Date(b.date);
        return dateB - dateA; 
        // return timeToSeconds(a.time) - timeToSeconds(b.time);
      });
      return { rows: filtered, shownDomain: null };
    }

    const domain = latestDomain;
    if (!domain) return { rows: [], shownDomain: null };

    const subset = DOMAIN_EVENTS
      .filter(r => r.domain === domain)
      .sort((a, b) => {
      const dateA = new Date(a.date);
      const dateB = new Date(b.date);
      return dateB - dateA;
      // .sort((a, b) => timeToSeconds(a.time) - timeToSeconds(b.time));
    });
    return { rows: subset, shownDomain: domain };
  }, [query, latestDomain, DOMAIN_EVENTS]);


  if (loading) return <div><Loading></Loading></div>;
  if (error) return <div>Error: {error}</div>;

  
  return (
    <Card className={className} showTitle={false}>
      <CardTitle>
        {title}
        <div className="flex items-center gap-2">
          <label htmlFor="domain-search" className={TYPOGRAPHY.subtitle}>
            Search domain
          </label>
          <input
            id="domain-search"
            type="text"
            placeholder="Input Domain Name e.g. example.com"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className={COMPONENT_STYLES.inputSmall}
          />
        </div>
      </CardTitle>

      <div className="overflow-hidden rounded-xl border">
        <div className="max-h-[400px] overflow-auto">
          <table className="min-w-full text-sm">
            <thead className={COMPONENT_STYLES.tableHeader}>
              <tr>
                <th className={`${COMPONENT_STYLES.tableCell} text-left w-[30%]`}>Domain</th>
                <th className={`${COMPONENT_STYLES.tableCell} text-left w-[30%]`}>Command</th>
                <th className={`${COMPONENT_STYLES.tableCell} text-left w-[20%] whitespace-nowrap`}>
                  Date 
                </th>
                <th className={`${COMPONENT_STYLES.tableCell} text-left w-[20%]`}>Count</th>
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 ? (
                <tr>
                  <td colSpan={4} className={`${COMPONENT_STYLES.tableCell} py-8 text-slate-500`}>
                    {query.trim()
                      ? "No matching events found."
                      : "No events to display."}
                  </td>
                </tr>
              ) : (
                rows.map((r, i) => {
                  const showDomain = i === 0 || rows[i - 1].domain !== r.domain;
                  return (
                    <tr key={`${r.domain}-${r.command_type}-${i}`} className={i % 2 ? COMPONENT_STYLES.tableRowEven : ""}>
                      <td className={`${COMPONENT_STYLES.tableCell} font-medium text-slate-800`}>
                        {showDomain ? r.domain : ""}
                      </td>
                      <td className={COMPONENT_STYLES.tableCell}>{r.command_type}</td>
                      <td className={`${COMPONENT_STYLES.tableCell} whitespace-nowrap`}>{new Date(r.date).toLocaleDateString()}</td>
                      <td className={`${COMPONENT_STYLES.tableCell} capitalize`}>{r.count}</td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </Card>
  );
}
