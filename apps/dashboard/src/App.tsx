import { useState } from "react";
import { Layout } from "./components/Layout";
import type { WorkspaceView } from "./components/Layout";
import { Dashboard } from "./pages/Dashboard";
import { Workspace } from "./pages/Workspace";

export default function App() {
  const [activeView, setActiveView] = useState<WorkspaceView>("overview");
  return (
    <Layout activeView={activeView} onViewChange={setActiveView}>
      {activeView === "overview" ? <Dashboard /> : <Workspace view={activeView} />}
    </Layout>
  );
}
