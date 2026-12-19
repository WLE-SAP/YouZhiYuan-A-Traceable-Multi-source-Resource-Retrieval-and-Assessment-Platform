import { Suspense } from "react";

import { SearchExperience } from "@/components/search-experience";

export default function HomePage() {
  return (
    <Suspense
      fallback={
        <div className="container-page py-16">
          <div className="skeleton h-8 w-48 rounded-full" />
          <div className="skeleton mt-5 h-14 w-2/3 rounded-lg" />
          <div className="skeleton mt-8 h-14 w-full max-w-3xl rounded-2xl" />
        </div>
      }
    >
      <SearchExperience />
    </Suspense>
  );
}

