"use client";

import { AnimatedThemeToggler } from "@/components/ui/animated-theme-toggler";
import { Button } from "@/components/ui/button";
import { User } from "lucide-react";
import { Link } from "react-router-dom";

const Topbar = () => {
  return (
    <header className="sticky top-0 z-30 flex h-14 items-center justify-end border-b border-zinc-200 dark:border-zinc-800 bg-white/80 dark:bg-zinc-950/80 backdrop-blur-sm px-6">
      <div className="flex items-center gap-2">
        <Button variant="ghost" size="sm" asChild>
          <Link to="/profile">
            <User className="h-4 w-4" />
          </Link>
        </Button>
        <AnimatedThemeToggler />
      </div>
    </header>
  );
};

export default Topbar;
