import { Link } from "react-router-dom";

interface AuthLayoutProps {
  children: React.ReactNode;
  title: string;
  subtitle?: string;
}

const AuthLayout = ({ children, title, subtitle }: AuthLayoutProps) => {
  return (
    <main className="flex min-h-screen bg-zinc-50 dark:bg-zinc-950">
      {/* Left panel — branding (hidden on mobile) */}
      <section className="hidden lg:flex lg:w-1/2 flex-col justify-between bg-zinc-900 p-12 text-white">
        <div>
          <Link to="/" className="text-2xl font-display font-bold tracking-tight text-amber-500">
            Issue Tracker
          </Link>
        </div>

        <div className="space-y-4">
          <h1 className="text-display-lg font-display text-white">
            Track issues,
            <br />
            ship faster.
          </h1>
          <p className="text-body-lg text-zinc-400 max-w-md">
            A modern project management tool built for teams who care about clarity and speed.
          </p>
        </div>

        <p className="text-caption text-zinc-500">
          &copy; {new Date().getFullYear()} Issue Tracker. All rights reserved.
        </p>
      </section>

      {/* Right panel — form area */}
      <section className="flex w-full lg:w-1/2 items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md space-y-8">
          {/* Mobile logo (hidden on desktop since left panel shows it) */}
          <div className="lg:hidden">
            <Link to="/" className="text-xl font-display font-bold text-amber-500">
              Issue Tracker
            </Link>
          </div>

          {/* Page heading */}
          <div className="space-y-2">
            <h2 className="text-display-sm font-display text-zinc-900 dark:text-white">{title}</h2>
            {subtitle && (
              <p className="text-body-sm text-zinc-500 dark:text-zinc-400">{subtitle}</p>
            )}
          </div>

          {/* Form slot */}
          {children}
        </div>
      </section>
    </main>
  );
};

export default AuthLayout;
