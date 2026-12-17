"use client";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { getToken } from "@/lib/auth";

/** Signed-in visitors skip the landing page. */
export function RedirectIfSignedIn() {
  const router = useRouter();
  useEffect(() => {
    if (getToken()) router.replace("/campaigns");
  }, [router]);
  return null;
}
