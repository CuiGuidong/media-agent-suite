import { useState } from "react";
import { Layout } from "./components/Layout";
import type { WorkspaceView } from "./components/Layout";
import { CreatorsDashboard } from "./pages/CreatorsDashboard";
import { Dashboard } from "./pages/Dashboard";
import { TrendingDiscovery } from "./pages/TrendingDiscovery";
import { Workspace } from "./pages/Workspace";

export default function App() {
  const [activeView, setActiveView] = useState<WorkspaceView>("overview");
  return (
    <Layout activeView={activeView} onViewChange={setActiveView}>
      {activeView === "overview" ? (
        <Dashboard />
      ) : activeView === "creators" ? (
        <CreatorsDashboard />
      ) : activeView === "trending" ? (
        <TrendingDiscovery />
      ) : (
        <Workspace view={activeView} />
      )}
    </Layout>
  );
}
