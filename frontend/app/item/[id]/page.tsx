import type { Metadata } from "next";

import { ItemDetail } from "@/components/item-detail";

export const metadata: Metadata = {
  title: "资料详情",
};

export default function ItemPage({ params }: { params: { id: string } }) {
  return <ItemDetail id={params.id} />;
}

