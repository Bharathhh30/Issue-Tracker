"use client";

import { AnimatedThemeToggler } from "@/components/ui/animated-theme-toggler";

const Topbar = () => {
  return (
    <header className="sticky top-0 z-30 flex h-14 items-center justify-end border-b border-zinc-200 dark:border-zinc-800 bg-white/80 dark:bg-zinc-950/80 backdrop-blur-sm px-6">
      <div className="flex items-center gap-2">
        <AnimatedThemeToggler />
      </div>
    </header>
  );
};

export default Topbar;
