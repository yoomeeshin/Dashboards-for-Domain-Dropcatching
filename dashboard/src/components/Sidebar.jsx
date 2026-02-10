import { NavLink, useLocation } from "react-router-dom";
import {
  ChevronRight,
  Clock3,
  Hourglass,
  CalendarDays,
  LayoutDashboard,
} from "lucide-react";
import { useMemo, useState, useEffect } from "react";
import logo from "../assets/name_rider_logo.png";
import logoCollapsed from "../assets/LOGO.png";

const base = "flex items-center gap-3 px-3 py-2 rounded-md transition-colors";
const active = "bg-[#24B5E5]/10 text-[#24B5E5] font-semibold";
const idle = "text-slate-700 hover:bg-slate-50";

function Item({ to, icon: Icon, label, collapsed }) {
  return (
    <NavLink
      to={to}
      end
      className={({ isActive }) =>
        `${base} ${isActive ? active : idle} ${collapsed ? "justify-center" : ""}`
      }
      title={collapsed ? label : undefined}
    >
      {Icon && <Icon className="h-5 w-5" />}
      {!collapsed && <span>{label}</span>}
    </NavLink>
  );
}

function Group({ title, icon: Icon, open, setOpen, collapsed, items, groupBasePath }) {
  return (
    <div>
      <button
        type="button"
        onClick={() => !collapsed && setOpen(v => !v)}
        className={`${base} ${open ? active : idle} ${collapsed ? "justify-center" : "w-full"}`}
        title={collapsed ? title : undefined}
        aria-expanded={open}
      >
        {Icon && <Icon className="h-5 w-5" />}
        {!collapsed && (
          <>
            <span className="flex-1">{title}</span>
            <ChevronRight
              className={`h-4 w-4 text-slate-400 transition-transform ${open ? "rotate-90" : ""}`}
            />
          </>
        )}
      </button>

      {!collapsed && open && (
        <div className="ml-7 mt-1 space-y-1">
          {items.map(it => (
            <NavLink
              key={it.slug}
              to={`${groupBasePath}/${it.slug}`}
              className={({ isActive }) =>
                `block px-3 py-2 rounded-md text-sm transition-colors ${
                  isActive
                    ? "bg-[#24B5E5]/10 text-[#24B5E5] font-medium"
                    : "text-slate-600 hover:bg-slate-50"
                }`
              }
            >
              {it.label}
            </NavLink>
          ))}
        </div>
      )}
    </div>
  );
}

export default function Sidebar({ collapsed }) {
  const { pathname } = useLocation();

  const timeKnown = useMemo(
    () => [
      { slug: "centralnic", label: "CentralNIC" },
      { slug: "sidn", label: "SIDN" },
      { slug: "nominet", label: "Nominet" },
      { slug: "openprovider", label: "OpenProvider" },
    ],
    []
  );

  const periodKnown = useMemo(
    () => [
      { slug: "identity-digital", label: "Identity Digital" },
      { slug: "pir", label: "PIR" },
      { slug: "denic", label: "DENIC" },
      { slug: "zdns", label: "ZDNS" },
      { slug: "godaddy", label: "GoDaddy" },
      { slug: "rotld", label: "RoTLD" },
      { slug: "verisign", label: "Verisign" },
    ],
    []
  );

  const dateKnown = useMemo(() => [{ slug: "eu", label: "EU" }], []);

  const [openTime, setOpenTime] = useState(false);
  const [openPeriod, setOpenPeriod] = useState(false);
  const [openDate, setOpenDate] = useState(false);

  useEffect(() => {
    setOpenTime(pathname.startsWith("/time-known/"));
    setOpenPeriod(pathname.startsWith("/period-known/"));
    setOpenDate(pathname.startsWith("/date-known/"));
  }, [pathname]);

  const width = collapsed ? "w-16" : "w-64";

  return (
    <aside
      className={`fixed left-0 top-0 z-20 h-screen bg-white border-r flex flex-col ${width} transition-[width] duration-300 overflow-hidden`}
    >
      {/* LOGO ROW — fixed height, never stretches */}
      <div className="h-20 flex items-center justify-center">
        <img
          src={collapsed ? logoCollapsed : logo}
          alt="NameRider"
          className={`${collapsed ? "h-12" : "h-50"} w-auto object-contain shrink-0 select-none`}
          // h-8 when collapsed, h-12 when expanded. Adjust if you want smaller/bigger.
        />
      </div>

      {!collapsed && (
        <div className="text-xs font-semibold text-slate-400 px-4 mt-2 mb-2">MENU</div>
      )}

      <nav className={`space-y-2 ${collapsed ? "px-2 mt-2" : "px-2"}`}>
        <Item to="/" icon={LayoutDashboard} label="Dashboard" collapsed={collapsed} />

        <Group
          title="Drop Time Known"
          icon={Clock3}
          open={openTime}
          setOpen={setOpenTime}
          collapsed={collapsed}
          items={timeKnown}
          groupBasePath="/time-known"
        />

        <Group
          title="Drop Period Known"
          icon={Hourglass}
          open={openPeriod}
          setOpen={setOpenPeriod}
          collapsed={collapsed}
          items={periodKnown}
          groupBasePath="/period-known"
        />

        <Group
          title="Drop Date Known"
          icon={CalendarDays}
          open={openDate}
          setOpen={setOpenDate}
          collapsed={collapsed}
          items={dateKnown}
          groupBasePath="/date-known"
        />
      </nav>

      <div className="flex-1" />
    </aside>
  );
}

