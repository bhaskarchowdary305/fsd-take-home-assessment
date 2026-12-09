import type { Metadata } from "next";
import type { ReactNode } from "react";

import { appConfig } from "@/config/env";

import "./globals.css";

export const metadata: Metadata = {
  title: appConfig.appName,
  description: "Unified view of CRM and calendar meetings with source provenance and conflicts.",
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
