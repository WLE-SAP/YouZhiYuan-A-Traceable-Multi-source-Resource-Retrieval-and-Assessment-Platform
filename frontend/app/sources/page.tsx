import type { Metadata } from "next";

import { SourcesView } from "@/components/sources-view";

export const metadata: Metadata = {
  title: "数据源",
  description: "邮知源接入的 9 个公开数据源及其授权、频率限制、字段与失效预案。",
};

export default function SourcesPage() {
  return <SourcesView />;
}

