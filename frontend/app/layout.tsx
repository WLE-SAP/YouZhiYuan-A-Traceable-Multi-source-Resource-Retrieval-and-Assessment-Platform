import type { Metadata, Viewport } from "next";

import "./globals.css";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";

export const metadata: Metadata = {
  title: {
    default: "邮知源 · 可溯源的多源资源检索与评估",
    template: "%s · 邮知源",
  },
  description:
    "邮知源是一个面向学习与科研的可溯源多源资源检索与评估平台：统一检索公开学习、竞赛与文献资源，合并版本族，给出可解释的来源与时效说明，并始终回到原始出处。",
  keywords: ["资源检索", "可信度评估", "学习资源", "文献检索", "竞赛资源", "可溯源"],
  icons: [{ rel: "icon", url: "/mark.svg" }],
  openGraph: {
    title: "邮知源 · 可溯源的多源资源检索与评估",
    description: "把散落在各处的资料，收进一个可核查的答案里。",
    type: "website",
  },
};

export const viewport: Viewport = {
  themeColor: "#f5f1e8",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="zh-CN">
      <body className="flex min-h-screen flex-col font-sans antialiased">
        <SiteHeader />
        <main className="flex-1">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}

