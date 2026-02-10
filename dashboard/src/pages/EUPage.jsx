import { useState } from "react";
import TopMetricsRow from "../components/TopMetricsRow";
import ErrorTable from "../components/ErrorTable";
import DomainEventLog from "../components/DomainEventLog";
import SuccessfulCreationsThroughoutDay from "../components/SuccessfulCreationsThroughoutDay";
import AverageWhoIsPerDayBarGraph from "../components/AverageWhoIsPerDayBarGraph";
import AvailabilityDistribution from "../components/AvailabilityDistribution"

export default function EU() {
  const [start_date, setStartDate] = useState(null);
  const [end_date, setEndDate] = useState(null);
  
  const handleDateChange = ({ start_date, end_date }) => {
      setStartDate(start_date);
      setEndDate(end_date);
  };

  const hasValidDates = start_date && end_date;



  return (
    <div className="px-6 pb-10 space-y-6 mt-3">
      <TopMetricsRow botLabel="EURid" onDateChange={handleDateChange} />

      

      {hasValidDates && (
        <>
          <SuccessfulCreationsThroughoutDay bot = "EURid" start_date = {start_date} end_date = {end_date} />

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <AverageWhoIsPerDayBarGraph bot = "EURid" start_date = {start_date} end_date = {end_date} />
        <AvailabilityDistribution bot = "EURid" start_date = {start_date} end_date = {end_date} />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <DomainEventLog bot = "EURid" start_date = {start_date} end_date = {end_date} />
        <ErrorTable bot = "EURid" start_date = {start_date} end_date = {end_date} />
      </div>
        </>
      )}
    
    </div>
  );
}
