"use client";

import { useCurrentUser } from "@/hooks/useCurrentUser";
import { SIDEBAR_COLLAPSED_KEY } from "@/lib/constants";
import { ease } from "@/lib/motion";
import { cn } from "@/lib/utils";
import { motion } from "framer-motion";
import { CircleDot, FolderKanban, LayoutDashboard, Settings } from "lucide-react";
import { useState } from "react";
import { Link, useLocation } from "react-router-dom";

interface NavItem {
  label: string;
  icon: React.ElementType;
  href: string;
}

const navItems: NavItem[] = [
  { label: "Projects", icon: FolderKanban, href: "/" },
  { label: "Issues", icon: CircleDot, href: "/issues" },
  { label: "Dashboard", icon: LayoutDashboard, href: "/dashboard" },
  { label: "Settings", icon: Settings, href: "/settings" },
];

const Sidebar = () => {
  const [collapsed] = useState(() => {
    return localStorage.getItem(SIDEBAR_COLLAPSED_KEY) === "true";
  });
  const location = useLocation();
  const { data: user } = useCurrentUser();

  return (
    <aside
      className={cn(
        "fixed inset-y-0 left-0 z-40 flex flex-col border-r border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 transition-all duration-200",
        collapsed ? "w-[68px]" : "w-64"
      )}
    >
      {/* Logo */}
      <div className="flex h-14 items-center gap-2 px-4 border-b border-zinc-200 dark:border-zinc-800">
        <div className="flex size-8 items-center justify-center rounded-lg bg-amber-600 text-white font-semibold text-sm">
          IT
        </div>
        {!collapsed && (
          <span className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
            E-Shoe Tracker
          </span>
        )}
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {navItems.map((item) => {
          const isActive = location.pathname === item.href;
          return (
            <Link
              key={item.href}
              to={item.href}
              className={cn(
                "relative flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition-colors",
                isActive
                  ? "text-amber-700 dark:text-amber-400"
                  : "text-zinc-600 dark:text-zinc-400 hover:text-zinc-900 dark:hover:text-zinc-100 hover:bg-zinc-100 dark:hover:bg-zinc-800/50"
              )}
            >
              {isActive && (
                <motion.div
                  layoutId="nav-active-bg"
                  className="absolute inset-0 bg-amber-50 dark:bg-amber-950/30 rounded-xl border border-amber-100 dark:border-amber-900/50"
                  transition={ease.springGentle}
                />
              )}
              <item.icon className="relative size-4 shrink-0" />
              {!collapsed && <span className="relative">{item.label}</span>}
            </Link>
          );
        })}
      </nav>

      {/* Profile Section */}
      {user && (
        <div className="border-t border-zinc-200 dark:border-zinc-800 p-3">
          <Link
            to="/profile"
            className="flex items-center gap-3 hover:bg-zinc-100 dark:hover:bg-zinc-800/50 rounded-xl transition-colors p-2"
          >
            <div className="size-8 rounded-full bg-amber-600 text-white text-xs font-semibold flex items-center justify-center shrink-0">
              {(user.display_name?.[0] ?? user.username?.[0] ?? "U").toUpperCase()}
            </div>
            {!collapsed && (
              <div className="flex-1 min-w-0">
                <div className="text-sm font-medium text-zinc-900 dark:text-zinc-100 truncate">
                  {user.display_name || user.username}
                </div>
                <div className="text-xs text-zinc-500 dark:text-zinc-400 truncate">
                  {user.email}
                </div>
              </div>
            )}
          </Link>
        </div>
      )}
    </aside>
  );
};

export default Sidebar;
