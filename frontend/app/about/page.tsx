import type { Metadata } from "next";

import { AboutView } from "@/components/about-view";

export const metadata: Metadata = {
  title: "方法与边界",
  description: "邮知源的四维可信度、融合排序、版本族去重方法与能力边界。",
};

export default function AboutPage() {
  return <AboutView />;
}

