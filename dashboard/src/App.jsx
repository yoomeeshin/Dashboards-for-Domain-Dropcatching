import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { useState } from "react";
import Sidebar from "./components/Sidebar";
import TopBar from "./components/TopBar";

import NominetPage from "./pages/NominetPage";
import IdentityDigitalPage from "./pages/IdentityDigitalPage";
import CentralNicPage from "./pages/CentralNicPage";
import DENIC from "./pages/DENICPage";
import EUPage from "./pages/EUPage";
import GoDaddyPage from "./pages/GoDaddyPage";
import OpenProvider from "./pages/OpenProviderPage";
import PIRPage from "./pages/PIRPage";
import RoTLDPage from "./pages/RoTLDPage";
import SIDNPage from "./pages/SIDNPage";
import VerisignPage from "./pages/VerisignPage";
import ZDNSPage from "./pages/ZDNSPage";

function Page({ title }) {
  return (
    <div className="p-6">
      <h1 className="text-2xl font-semibold">{title}</h1>
      <p className="text-gray-500 mt-2">Placeholder content for {title}</p>
    </div>
  );
}

export default function App() {
  const [collapsed, setCollapsed] = useState(false);
  const contentPad = collapsed ? "pl-16" : "pl-64"; // 4rem vs 16rem

  return (
    <BrowserRouter>
      <Sidebar collapsed={collapsed} />

      <div className={`min-h-screen bg-gray-50 transition-all duration-300 ${contentPad}`}>
        <TopBar
          collapsed={collapsed}
          onToggleCollapse={() => setCollapsed((v) => !v)}
        />

        <Routes>
          {/* Dashboard */}
          <Route path="/" element={<Page title="Dashboard" />} />

          {/* Drop Time Known */}
          <Route path="/time-known/nominet" element={<NominetPage />} />
          <Route path="/time-known/centralnic" element={<CentralNicPage />} />
          <Route path="/time-known/sidn" element={<SIDNPage />} />
          <Route path="/time-known/openprovider" element={<OpenProvider />} />

          {/* Drop Period Known */}
          <Route path="/period-known/identity-digital" element={<IdentityDigitalPage />} />
          <Route path="/period-known/pir" element={<PIRPage />} />
          <Route path="/period-known/denic" element={<DENIC />} />
          <Route path="/period-known/zdns" element={<ZDNSPage />} />
          <Route path="/period-known/godaddy" element={<GoDaddyPage />} />
          <Route path="/period-known/rotld" element={<RoTLDPage />} />
          <Route path="/period-known/verisign" element={<VerisignPage />} />

          {/* ========= Drop Date Known ========= */}
          <Route path="/date-known/eu" element={<EUPage />} />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}
