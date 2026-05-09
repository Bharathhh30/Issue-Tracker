import { Layout } from "lucide-react";
import type React from "react";

interface AuthLayoutProps {
  children: React.ReactNode;
  title: string;
  subtitle?: string;
}

const AuthLayout = ({ children, title, subtitle }: AuthLayoutProps) => {
  return (
    <div className="flex min-h-screen bg-zinc-950 text-white font-sans">
      {/* LEFT HALF: Branding & Visuals */}
      <div className="hidden lg:flex lg:w-1/2 flex-col justify-between p-12 bg-zinc-900 border-r border-zinc-800 relative overflow-hidden">
        <div className="absolute top-0 right-0 w-full h-full bg-[radial-gradient(circle_at_top_right,_var(--tw-gradient-stops))] from-amber-500/10 via-transparent to-transparent opacity-50" />

        <div className="relative z-10">
          <div className="flex items-center gap-3 mb-12">
            <div className="h-10 w-10 rounded-xl bg-amber-600 flex items-center justify-center">
              <Layout className="h-6 w-6 text-white" />
            </div>
            <span className="text-xl font-bold tracking-tight uppercase">E-Shoe Tracker</span>
          </div>

          <h2 className="text-4xl font-black font-display mb-6 leading-tight">
            Streamline your <br />
            <span className="text-amber-500">development workflow</span> <br />
            with precision.
          </h2>
          <p className="text-zinc-400 max-w-md text-lg">
            The all-in-one platform for tracking bugs, managing tasks, and collaborating with your
            team in real-time.
          </p>
        </div>

        <div className="relative z-10">
          <p className="text-sm text-zinc-500 font-medium">
            &copy; 2026 IssueTracker. All rights reserved.
          </p>
        </div>
      </div>

      {/* RIGHT HALF: The Form */}
      <div className="w-full lg:w-1/2 flex items-center justify-center p-8 bg-zinc-950 relative">
        <div className="absolute top-0 left-0 w-full h-full bg-[radial-gradient(circle_at_bottom_left,_var(--tw-gradient-stops))] from-zinc-900 via-transparent to-transparent opacity-50" />

        <div className="w-full max-w-[400px] relative z-10">
          <div className="mb-8">
            <h1 className="text-3xl font-bold mb-2">{title}</h1>
            {subtitle && <p className="text-zinc-400">{subtitle}</p>}
          </div>

          <div className="bg-zinc-900/40 border border-zinc-800/50 p-8 rounded-2xl backdrop-blur-xl shadow-2xl">
            {children}
          </div>
        </div>
      </div>
    </div>
  );
};

export default AuthLayout;
