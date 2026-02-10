import { useState } from "react";
import TopMetricsRow from "../components/TopMetricsRow";
import RttHistogram from "../components/RTTHistogram";
import ErrorTable from "../components/ErrorTable";
import TimingHistogram from "../components/CommandTimingHistogram";
import DomainEventLog from "../components/DomainEventLog";

export default function CentralNic() {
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
      <TopMetricsRow botLabel = "CentralNIC" onDateChange={handleDateChange} />

      

      {hasValidDates && (
        <>
          {/* First Row: RTT Time Distribution and Command Timing */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <RttHistogram bot = "CentralNIC" start_date = {start_date} end_date = {end_date}  binSize={50} />
        <TimingHistogram bot = "CentralNIC" start_date = {start_date} end_date = {end_date} binSize={2000} range={[-10000, 100000]} />
      </div>

      {/* Second Row: Domain Event Log and Error Table */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <DomainEventLog  bot = "CentralNIC" start_date = {start_date} end_date = {end_date}/>
        <ErrorTable bot = "CentralNIC" start_date = {start_date} end_date = {end_date} />
      </div>
        </>
      )}
    
    </div>
  );
}
