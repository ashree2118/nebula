"use client";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { getToken } from "@/lib/auth";

/** The landing page ("/") and login are public; everything else needs a token. */
export const isPublicPath = (path: string) => path === "/" || path.startsWith("/login");

export function AuthGate({ children }: { children: React.ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const isPublic = isPublicPath(path);

  useEffect(() => {
    if (!isPublic && !getToken()) router.replace("/login");
    else setReady(true);
  }, [isPublic, router, path]);

  if (!ready && !isPublic) return null;
  return <>{children}</>;
}
