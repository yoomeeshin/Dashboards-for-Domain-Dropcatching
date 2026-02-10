import { useState } from "react";
import TopMetricsRow from "../components/TopMetricsRow";
import ErrorTable from "../components/ErrorTable";
import WorkerLatencyChart from "../components/WorkerLatencyChart";
import SuccessfulCreationsAfterDropWindow from "../components/SuccessfulCreationsAfterDropWindow";
import DomainEventLog from "../components/DomainEventLog";
import FirstSuccessfulCreate from "../components/FirstSuccessfulCreate";
import LastSuccessfulCreate from "../components/LastSuccessfulCreate";
import FirstSuccessfulCreatePerDayPerWorker from "../components/FirstSuccessfulCreatePerDayPerWorker";

export default function PIR() {
  const [start_date, setStartDate] = useState(null);
  const [end_date, setEndDate] = useState(null);

  const handleDateChange = ({ start_date, end_date }) => {
    setStartDate(start_date);
    setEndDate(end_date);
  };

  const hasValidDates = start_date && end_date;

  return (
    <div className="px-6 pb-10 space-y-6 mt-3">
      <TopMetricsRow botLabel="PIR" onDateChange={handleDateChange} />

      {hasValidDates && (
        <>
          <SuccessfulCreationsAfterDropWindow bot = "PIR" start_date = {start_date} end_date = {end_date} />

          <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
            <WorkerLatencyChart bot = "PIR" start_date = {start_date} end_date = {end_date} />
            <FirstSuccessfulCreatePerDayPerWorker bot = "PIR" start_date = {start_date} end_date = {end_date} />
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
            <FirstSuccessfulCreate bot = "PIR" start_date = {start_date} end_date = {end_date} />
            <LastSuccessfulCreate bot = "PIR" start_date = {start_date} end_date = {end_date} />
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
            <DomainEventLog bot = "PIR" start_date = {start_date} end_date = {end_date} />
            <ErrorTable bot = "PIR" start_date = {start_date} end_date = {end_date} />
          </div>
        </>
      )}
    </div>
  );
}
