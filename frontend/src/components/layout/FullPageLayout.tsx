import { AnimatedThemeToggler } from "@/components/ui/animated-theme-toggler";
import { Outlet } from "react-router-dom";

const FullPageLayout = () => {
  return (
    <div className="min-h-screen bg-zinc-50 dark:bg-zinc-950">
      <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-zinc-200 dark:border-zinc-800 bg-white/80 dark:bg-zinc-950/80 backdrop-blur-sm px-6">
        <div className="flex items-center gap-2">
          <div className="flex size-8 items-center justify-center rounded-lg bg-amber-600 text-white font-semibold text-sm">
            IT
          </div>
          <span className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
            E-Shoe Tracker
          </span>
        </div>
        <AnimatedThemeToggler />
      </header>
      <main className="px-8 py-6">
        <Outlet />
      </main>
    </div>
  );
};

export default FullPageLayout;
