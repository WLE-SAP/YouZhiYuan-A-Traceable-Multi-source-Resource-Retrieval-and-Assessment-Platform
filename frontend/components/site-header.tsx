"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Menu, X } from "lucide-react";

const NAV_ITEMS = [
  { href: "/", label: "检索", match: (path: string) => path === "/" || path.startsWith("/item/") },
  { href: "/sources", label: "数据源", match: (path: string) => path.startsWith("/sources") },
  { href: "/about", label: "方法与边界", match: (path: string) => path.startsWith("/about") },
];

export function SiteHeader() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-40 border-b border-line/70 bg-paper/85 backdrop-blur-md">
      <div className="container-page flex h-[68px] items-center justify-between gap-4">
        <Link
          href="/"
          className="group flex items-center gap-3"
          aria-label="邮知源首页"
          onClick={() => setOpen(false)}
        >
          <span className="brand-seal transition group-hover:-rotate-2">邮</span>
          <span className="leading-none">
            <span className="block font-serif text-[23px] font-bold tracking-[0.08em] text-ink">
              邮知源
            </span>
            <span className="mt-1 block text-[9px] font-semibold uppercase tracking-[0.24em] text-muted">
              YouZhiYuan
            </span>
          </span>
        </Link>

        <nav className="hidden items-center gap-1 sm:flex" aria-label="主导航">
          {NAV_ITEMS.map((item) => {
            const active = item.match(pathname || "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`rounded-full px-4 py-2 text-sm font-medium transition ${
                  active
                    ? "bg-mosslight text-moss-dark"
                    : "text-ink/65 hover:bg-paper-deep hover:text-ink"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden items-center gap-2 text-[11px] font-medium text-muted lg:flex">
          <span className="inline-block h-1.5 w-1.5 rounded-full bg-moss" />
          公开元数据 · 可溯源 · 可核查
        </div>

        <button
          type="button"
          className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-line text-ink sm:hidden"
          onClick={() => setOpen((value) => !value)}
          aria-expanded={open}
          aria-controls="mobile-navigation"
          aria-label={open ? "关闭导航" : "打开导航"}
        >
          {open ? <X size={18} /> : <Menu size={19} />}
        </button>
      </div>

      {open ? (
        <nav
          id="mobile-navigation"
          className="border-t border-line/70 bg-paper/95 px-5 py-3 backdrop-blur sm:hidden"
          aria-label="移动端导航"
        >
          {NAV_ITEMS.map((item) => {
            const active = item.match(pathname || "/");
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setOpen(false)}
                className={`block rounded-xl px-4 py-3 text-sm font-medium ${
                  active ? "bg-mosslight text-moss-dark" : "text-ink/70"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
          <p className="px-4 pb-2 pt-3 text-[11px] text-muted">公开元数据 · 可溯源 · 可核查</p>
        </nav>
      ) : null}
    </header>
  );
}

