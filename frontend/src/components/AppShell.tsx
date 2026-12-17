"use client";
import { usePathname } from "next/navigation";
import { isPublicPath } from "./AuthGate";
import { MobileNav, Sidebar } from "./Sidebar";

/** Full-bleed app layout: sidebar flush left, content on the page background. Login is a bare centered canvas. */
export function AppShell({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  if (isPublicPath(path)) {
    return <main className="min-h-screen">{children}</main>;
  }
  return (
    <div className="flex min-h-screen flex-col md:flex-row">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <MobileNav />
        <main className="flex-1 px-4 py-6 sm:px-10 sm:py-10">
          <div className="mx-auto max-w-5xl">{children}</div>
        </main>
      </div>
    </div>
  );
}
