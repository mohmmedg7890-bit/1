import { Sidebar } from "@/components/Sidebar";
import { TenantSwitcher } from "@/components/TenantSwitcher";

export default function WorkspaceLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="workspace-shell">
      <Sidebar />
      <div>
        <header style={{ padding: "0.75rem 1.5rem", display: "flex", justifyContent: "flex-end" }}>
          <TenantSwitcher tenants={[{ id: "demo", name: "منشأة تجريبية", locale: "ar" }]} />
        </header>
        <main id="main">{children}</main>
      </div>
    </div>
  );
}
