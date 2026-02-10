import { useState } from "react";
import TopMetricsRow from "../components/TopMetricsRow";
import RttHistogram from "../components/RTTHistogram";
import TimingHistogram from "../components/CommandTimingHistogram";
import ErrorTable from "../components/ErrorTable";
import DomainEventLog from "../components/DomainEventLog"; 

export default function Nominet() {
    const [start_date, setStartDate] = useState(null);
    const [end_date, setEndDate] = useState(null);
    
    const handleDateChange = ({ start_date, end_date }) => {
      setStartDate(start_date);
      setEndDate(end_date);
    };

    // Only render child components once we have valid dates
    const hasValidDates = start_date && end_date;

  return (
    <div className="px-6 pb-10 space-y-6 mt-3">
      <TopMetricsRow botLabel="Nominet" onDateChange={handleDateChange} />

      

      {hasValidDates && (
        <>
          {/* First Row: RTT Time Distribution and Command Timing */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <RttHistogram bot = "Nominet" start_date = {start_date} end_date = {end_date} binSize={0.01} />
        <TimingHistogram bot = "Nominet" start_date = {start_date} end_date = {end_date} binSize={0.1} range={[-16, 0]} />
      </div>

      {/* Second Row: Domain Event Log and Error Table */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <DomainEventLog bot = "Nominet" start_date = {start_date} end_date = {end_date}/>
        <ErrorTable bot = "Nominet" start_date = {start_date} end_date = {end_date} />
      </div>
        </>
      )}
    
    </div>
  );
}
