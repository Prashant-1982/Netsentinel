import { Outlet } from "react-router-dom";
import { Sidebar } from "../components/Sidebar";
import { Header } from "../components/Header";

export function AppShell() {
  return (
    <div
      className="flex h-screen bg-base-950 bg-grid-pattern bg-grid"
      style={{ animation: "ns-page-enter 400ms ease-out" }}
    >
      <Sidebar />
      <div className="flex flex-1 flex-col min-w-0">
        <Header />
        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
