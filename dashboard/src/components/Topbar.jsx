import { useEffect, useState } from "react";
import { PanelLeftClose, PanelLeftOpen, User } from "lucide-react";

export default function TopBar({ collapsed, onToggleCollapse }) {
  const [time, setTime] = useState(new Date());
  useEffect(() => {
    const id = setInterval(() => setTime(new Date()), 1000);
    return () => clearInterval(id);
  }, []);

  return (
    <header className="sticky top-0 z-10 bg-white border-b">
      <div className="h-14 flex items-center justify-between px-6">
        <div className="flex items-center gap-3">
          <button
            onClick={onToggleCollapse}
            className="p-2 rounded-md hover:bg-gray-100"
            aria-label="Collapse/expand sidebar"
          >
            {collapsed ? (
              <PanelLeftOpen className="h-6 w-6 text-slate-600" />
            ) : (
              <PanelLeftClose className="h-6 w-6 text-slate-600" />
            )}
          </button>

          <div className="text-sm font-medium text-slate-600">
            {time.toISOString().slice(0, 19).replace("T", " ")} UTC
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="w-9 h-9 rounded-full bg-[#24B5E5] text-white grid place-items-center border border-slate-200">
  <User className="h-5 w-5" />
</div>

          <span className="text-sm font-semibold text-slate-800">Marvin Choo</span>
        </div>
      </div>
    </header>
  );
}
