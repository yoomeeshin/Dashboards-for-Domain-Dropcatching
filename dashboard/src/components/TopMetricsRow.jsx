import { useState, useEffect } from "react";
import { Calendar, Timer, Percent, Repeat } from "lucide-react";
import { fetchData } from '../utils/fetch.jsx';
import { getDaysBeforeDate, getToday, getOneMonthAgo } from "../utils/date.jsx";

export default function TopMetricsRow({ onDateChange,  botLabel = "" }) {
  const bot = botLabel;
  const today = getToday();
  const [start_date, setStart] = useState(today);
  const [end_date, setEnd] = useState(today);
  const [medianRttMs, setMedianRttMs] = useState(0)
  const [winRate, setWinRate] = useState(0)
  const [attemptsPerSuccess, setAttemptsPerSuccess] = useState(0)
  const [isLoadingDates, setIsLoadingDates] = useState(true);

  //Fetch the most recent date with data for this bot and set smart defaults
  useEffect(() => {
    const fetchRecentDate = async () => {
      const recentDateAPI = `http://localhost:5000/api/recent/date/${bot}`;
      const { data, error } = await fetchData(recentDateAPI);
      
      if (!error && data && data.latest_date) {
        //Set end_date to the most recent date with data
        const latestDate = data.latest_date;
        setEnd(latestDate);
        //Set start_date to 30 days before the most recent date
        setStart(getDaysBeforeDate(latestDate, 30));
      } else {
        // Fallback to today if no data found
        setEnd(today);
        setStart(getOneMonthAgo(today));
      }
      setIsLoadingDates(false);
    };

    if (bot) {
      fetchRecentDate();
    }
  }, [bot]);

  useEffect(() => {
    if (start_date && end_date && !isLoadingDates) {
      onDateChange({ start_date, end_date });
    }
  }, [start_date, end_date, isLoadingDates]);


  useEffect(() => {
    if (isLoadingDates) {
      return;
    }

    const loadData = async () => {
      const medianRttAPI = `http://localhost:5000/api/median/RTT/${bot}/${start_date}/${end_date}`;
      const winRateAPI = `http://localhost:5000/api/success/rate/${bot}/${start_date}/${end_date}`;
      const attemptsPerSuccessAPI = `http://localhost:5000/api/attempts/per/success/${bot}/${start_date}/${end_date}`;

      const { data: medianRttData, error: medianRttError } = await fetchData(medianRttAPI);
      const { data: winRateData, error: winRateError } = await fetchData(winRateAPI);
      const { data: attemptsPerSuccessData, error: attemptsPerSuccessAPIError } = await fetchData(attemptsPerSuccessAPI);

      // Safely update state using Number() and default to 0 if null/undefined, rather than not displaying anything
      setMedianRttMs(Number(medianRttData?.result) || 0);
      setWinRate(Number(winRateData?.result) || 0);
      setAttemptsPerSuccess(Number(attemptsPerSuccessData?.result) || 0);
    };

    loadData();
  }, [bot, start_date, end_date, isLoadingDates]);
  
  return (
    <div className="grid grid-cols-4 gap-4">
      <div className="rounded-2xl border bg-white p-4 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-slate-100">
            <Calendar className="h-5 w-5 text-slate-700" />
          </div>
          <h3 className="text-lg font-semibold text-slate-800">{botLabel}</h3>
        </div>

        <div className="mt-3 grid grid-cols-2 gap-3">
          <label className="text-xs font-medium text-slate-500">
            Start date
            <input
              type="date"
              value={start_date}
              onChange={(e) => setStart(e.target.value)}
              className="mt-1 w-full rounded-lg border px-2 py-1.5 text-sm"
            />
          </label>
          <label className="text-xs font-medium text-slate-500">
            End date
            <input
              type="date"
              value={end_date}
              onChange={(e) => setEnd(e.target.value)}
              className="mt-1 w-full rounded-lg border px-2 py-1.5 text-sm"
            />
          </label>
        </div>

        
      </div>

      {/* Median RTT */}
      <div className="rounded-2xl border bg-white p-4 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-slate-100">
            <Timer className="h-5 w-5 text-slate-700" />
          </div>
          <div className="text-base font-semibold text-slate-800">Median RTT Time</div>
        </div>

        <div className="mt-3">
          <div className="text-3xl font-bold text-slate-900">
            {medianRttMs != null ? medianRttMs.toFixed(2) : "-"} <span className="text-slate-400 text-2xl">ms</span>
          </div>
        </div>
      </div>

      {/* Win Rate */}
      <div className="rounded-2xl border bg-white p-4 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-slate-100">
            <Percent className="h-5 w-5 text-slate-700" />
          </div>
          <div className="text-base font-semibold text-slate-800">Success Rate</div>
        </div>

        <div className="mt-3">
          <div className="text-3xl font-bold text-slate-900">
            {winRate.toFixed(2)}%
          </div>

          {/* tiny progress bar */}
          <div className="mt-2 h-2 rounded-full bg-slate-200">
            <div
              className="h-2 rounded-full bg-[#24B5E5]"
              style={{ width: `${Math.max(0, Math.min(100, winRate))}%` }}
            />
          </div>
        </div>
      </div>

      {/* Attempts per Success */}
      <div className="rounded-2xl border bg-white p-4 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="grid h-10 w-10 place-items-center rounded-xl bg-slate-100">
            <Repeat className="h-5 w-5 text-slate-700" />
          </div>
          <div className="text-base font-semibold text-slate-800">Attempts per Success</div>
        </div>

        <div className="mt-3">
          <div className="text-3xl font-bold text-slate-900">
            {attemptsPerSuccess.toFixed(2)}
          </div>
        </div>
      </div>
    </div>
  );
}
