import { Crosshair, LayoutDashboard, ScanSearch, Settings, SlidersHorizontal } from "lucide-react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useSettings, useStatus } from "../hooks/useData";
import { StateDot } from "./ui";

const PAGES = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/library", label: "Weapon Library", icon: Crosshair },
  { to: "/editor", label: "Profile Editor", icon: SlidersHorizontal },
  { to: "/analyzer", label: "Visual Analyzer", icon: ScanSearch },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Shell() {
  const status = useStatus();
  const still = useSettings().data?.animations === false;
  const section = useLocation().pathname.split("/")[1];
  return (
    <div className={`flex h-full ${still ? "still" : ""}`}>
      <aside className="flex w-15 shrink-0 flex-col border-r border-line bg-panel lg:w-56">
        <div className="flex h-17 items-center gap-3 px-3.5 lg:px-5">
          <img src="./icon.svg" alt="" className="size-8" />
          <span className="wide hidden text-[17px] lg:block">NEXUS R6</span>
        </div>
        <nav aria-label="Páginas" className="flex flex-col gap-1 px-2 lg:px-3">
          {PAGES.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === "/"} title={label}
              className={({ isActive }) =>
                `flex h-10 items-center gap-3 rounded-md px-3 text-sm transition-colors ${
                  isActive ? "bg-volt/18 font-medium text-ink [&>svg]:text-volt-soft" : "text-muted hover:bg-raised hover:text-ink"}`}>
              <Icon className="size-4.5 shrink-0" strokeWidth={1.75} />
              <span className="sr-only lg:not-sr-only">{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto hidden p-5 text-muted lg:block">
          {status.isError
            ? <StateDot state="error" label="Servidor sem resposta" />
            : status.data && <StateDot state={status.data.database.state} label={status.data.database.state === "ready" ? "Banco conectado" : "Banco com erro"} />}
          {status.data && <p className="mt-1.5 text-xs">Versão {status.data.version}</p>}
        </div>
      </aside>
      <main className="min-w-0 flex-1 overflow-y-auto">
        <div key={section} className="page mx-auto max-w-[1440px] p-6 lg:px-8 lg:py-7">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
