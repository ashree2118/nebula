import type { Metadata } from "next";
import { Suspense } from "react";
import "./globals.css";
import { AuthGate } from "@/components/AuthGate";
import { Nav } from "@/components/Nav";

export const metadata: Metadata = {
  title: "Nebula — prospect intelligence & outreach",
  description: "Research-first outreach preparation with human approval on every message.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        <Suspense fallback={null}>
          <Nav />
        </Suspense>
        <main className="mx-auto max-w-6xl px-4 py-6">
          <Suspense fallback={null}>
            <AuthGate>{children}</AuthGate>
          </Suspense>
        </main>
      </body>
    </html>
  );
}
