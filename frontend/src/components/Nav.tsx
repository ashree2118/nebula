"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { logout } from "@/lib/api";

const links = [
  { href: "/campaigns", label: "Campaigns" },
  { href: "/approvals", label: "Approvals" },
  { href: "/activity", label: "Activity" },
];

export function Nav() {
  const path = usePathname();
  if (path.startsWith("/login")) return null;
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl items-center gap-6 px-4 py-3">
        <Link href="/campaigns" className="text-lg font-semibold text-indigo-700">
          Nebula
        </Link>
        <nav className="flex gap-4 text-sm">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className={path.startsWith(l.href) ? "font-medium text-indigo-700" : "text-slate-600 hover:text-slate-900"}
            >
              {l.label}
            </Link>
          ))}
        </nav>
        <button onClick={logout} className="ml-auto text-sm text-slate-500 hover:text-slate-800">
          Log out
        </button>
      </div>
    </header>
  );
}
