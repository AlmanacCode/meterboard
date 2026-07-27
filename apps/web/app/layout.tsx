import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Meterboard — Your software runway",
  description: "Open-source command center for SaaS spend, credits, quotas, and runway.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
