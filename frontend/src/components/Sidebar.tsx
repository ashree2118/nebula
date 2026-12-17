"use client";
import { History, LogOut, Megaphone, ShieldCheck, Sparkles } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { logout } from "@/lib/api";
import { cn } from "@/lib/utils";

const links = [
  { href: "/campaigns", label: "Campaigns", icon: Megaphone },
  { href: "/approvals", label: "Approvals", icon: ShieldCheck },
  { href: "/activity", label: "Activity", icon: History },
];

export function Sidebar() {
  const path = usePathname();
  return (
    <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-border bg-white/70 p-4 backdrop-blur md:flex">
      <Link href="/campaigns" className="mb-6 flex items-center gap-2 px-2 pt-1">
        <span className="grid size-8 place-items-center rounded-xl bg-primary text-primary-foreground">
          <Sparkles className="size-4" />
        </span>
        <span className="text-lg font-semibold tracking-tight">Nebula</span>
      </Link>

      <nav className="space-y-1" aria-label="Main">
        {links.map(({ href, label, icon: Icon }) => {
          const active = path.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              aria-current={active ? "page" : undefined}
              className={cn(
                "flex items-center gap-3 rounded-full px-3.5 py-2 text-sm font-medium transition-colors",
                active
                  ? "bg-primary text-primary-foreground shadow-card"
                  : "text-muted-foreground hover:bg-white hover:text-foreground",
              )}
            >
              <Icon className="size-4" />
              {label}
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto space-y-2">
        <div className="rounded-2xl border border-border bg-white p-3.5 text-xs leading-relaxed text-muted-foreground shadow-card">
          <p className="mb-1 flex items-center gap-1.5 font-semibold text-foreground">
            <ShieldCheck className="size-3.5 text-success" /> You stay in control
          </p>
          Nebula researches and drafts. It never sends. Every message waits for your approval.
        </div>
        <button
          onClick={logout}
          className="flex w-full items-center gap-3 rounded-full px-3.5 py-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-white hover:text-foreground"
        >
          <LogOut className="size-4" /> Log out
        </button>
      </div>
    </aside>
  );
}

/** Compact top bar shown below the md breakpoint, where the sidebar is hidden. */
export function MobileNav() {
  const path = usePathname();
  return (
    <header className="flex items-center gap-2 border-b border-border bg-white/80 px-3 py-2.5 md:hidden">
      <Link href="/campaigns" className="mr-1 flex items-center gap-1.5" aria-label="Nebula home">
        <span className="grid size-7 place-items-center rounded-lg bg-primary text-primary-foreground">
          <Sparkles className="size-3.5" />
        </span>
      </Link>
      <nav className="flex min-w-0 flex-1 gap-1 overflow-x-auto" aria-label="Main">
        {links.map(({ href, label, icon: Icon }) => {
          const active = path.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              aria-current={active ? "page" : undefined}
              className={cn(
                "flex items-center gap-1.5 whitespace-nowrap rounded-full px-3 py-1.5 text-sm font-medium",
                active ? "bg-primary text-primary-foreground" : "text-muted-foreground",
              )}
            >
              <Icon className="size-4" />
              {label}
            </Link>
          );
        })}
      </nav>
      <button onClick={logout} aria-label="Log out" className="rounded-full p-2 text-muted-foreground">
        <LogOut className="size-4" />
      </button>
    </header>
  );
}
