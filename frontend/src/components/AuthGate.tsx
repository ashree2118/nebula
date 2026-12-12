"use client";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { getToken } from "@/lib/auth";

export function AuthGate({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const isLogin = path.startsWith("/login");

  useEffect(() => {
    if (!isLogin && !getToken()) router.replace("/login");
    else setReady(true);
  }, [isLogin, router, path]);

  if (!ready && !isLogin) return null;
  return <>{children}</>;
}
