import { Button } from "@/components/ui/button";
import { useLogout } from "@/hooks/useLogout";
import { LogOut, User } from "lucide-react";

const ProfilePage = () => {
  const { mutate: logout, isPending } = useLogout();

  return (
    <div className="container mx-auto p-6">
      <div className="max-w-2xl mx-auto space-y-6">
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-zinc-100 dark:bg-zinc-800">
            <User className="h-6 w-6 text-zinc-600 dark:text-zinc-400" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-zinc-900 dark:text-white">Profile</h1>
            <p className="text-sm text-zinc-500 dark:text-zinc-400">Manage your account settings</p>
          </div>
        </div>

        <div className="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 p-6">
          <div className="space-y-4">
            <div>
              <h2 className="text-lg font-semibold text-zinc-900 dark:text-white">
                Account Actions
              </h2>
              <p className="text-sm text-zinc-500 dark:text-zinc-400">
                Manage your account settings and preferences
              </p>
            </div>

            <div className="pt-4 border-t border-zinc-200 dark:border-zinc-800">
              <Button
                variant="destructive"
                size="sm"
                onClick={() => logout()}
                disabled={isPending}
                className="flex items-center gap-2"
              >
                <LogOut className="h-4 w-4" />
                {isPending ? "Logging out..." : "Logout"}
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProfilePage;
