import { Button } from "@/components/ui/button";
import { useCurrentUser } from "@/hooks/useCurrentUser";
import { useLogout } from "@/hooks/useLogout";
import { useMyComments } from "@/hooks/useMyComments";
import { useMyIssues } from "@/hooks/useMyIssues";
import { useMyProjects } from "@/hooks/useMyProjects";
import { duration, ease, fadeUp, staggerContainer, staggerItem } from "@/lib/motion";
import { motion } from "framer-motion";
import { ArrowLeft, LogOut } from "lucide-react";
import { useNavigate } from "react-router-dom";

const getInitials = (
  displayName: string | null | undefined,
  username: string | undefined
): string => {
  const name = displayName || username || "?";
  return name
    .split(" ")
    .map((part) => part[0])
    .join("")
    .toUpperCase()
    .slice(0, 2);
};

const getRelativeTime = (dateStr: string): string => {
  const diff = Date.now() - new Date(dateStr).getTime();
  const seconds = Math.floor(diff / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);
  const days = Math.floor(hours / 24);
  const weeks = Math.floor(days / 7);
  const months = Math.floor(days / 30);

  if (months > 0) return `${months} month${months > 1 ? "s" : ""} ago`;
  if (weeks > 0) return `${weeks} week${weeks > 1 ? "s" : ""} ago`;
  if (days > 0) return `${days} day${days > 1 ? "s" : ""} ago`;
  if (hours > 0) return `${hours} hour${hours > 1 ? "s" : ""} ago`;
  if (minutes > 0) return `${minutes} minute${minutes > 1 ? "s" : ""} ago`;
  return "just now";
};

const ProfilePage = () => {
  const { mutate: logout, isPending } = useLogout();
  const navigate = useNavigate();

  const { data: currentUser, isLoading: userLoading } = useCurrentUser();
  const { data: userProjects, isLoading: projectsLoading } = useMyProjects();
  const { data: issues, isLoading: issuesLoading } = useMyIssues();
  const { data: comments, isLoading: commentsLoading, totalCount } = useMyComments();

  const isLoading = userLoading || projectsLoading || issuesLoading || commentsLoading;

  const totalProjects =
    (userProjects?.pm_projects.length ?? 0) + (userProjects?.member_projects.length ?? 0);

  const issueMap = new Map((issues ?? []).map((issue) => [issue.id, issue]));

  const recentComments = comments.slice(0, 10);

  return (
    <div className="container mx-auto p-6">
      <motion.div
        className="max-w-2xl mx-auto space-y-6"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: duration.slow, ease: ease.out }}
      >
        <Button
          variant="ghost"
          size="sm"
          onClick={() => navigate(-1)}
          className="flex items-center gap-1 -ml-2 text-zinc-500 hover:text-zinc-900 dark:hover:text-white"
        >
          <ArrowLeft className="h-4 w-4" />
          Back
        </Button>

        {/* User Header */}
        <motion.div
          className="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 overflow-hidden"
          {...fadeUp}
        >
          {/* Amber accent line */}
          <div className="h-1 w-full bg-gradient-to-r from-amber-500 via-amber-400 to-amber-600" />
          <div className="p-6">
            {isLoading ? (
              <div className="flex items-center gap-4 animate-pulse">
                <div className="h-16 w-16 rounded-full bg-zinc-200 dark:bg-zinc-800" />
                <div className="space-y-2">
                  <div className="h-6 w-40 rounded bg-zinc-200 dark:bg-zinc-800" />
                  <div className="h-4 w-28 rounded bg-zinc-200 dark:bg-zinc-800" />
                  <div className="h-4 w-36 rounded bg-zinc-200 dark:bg-zinc-800" />
                </div>
              </div>
            ) : (
              <div className="flex items-center gap-4">
                <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-amber-600 text-white text-xl font-bold ring-2 ring-amber-500/30 ring-offset-2 ring-offset-white dark:ring-offset-zinc-950">
                  {getInitials(currentUser?.display_name, currentUser?.username)}
                </div>
                <div>
                  <h1 className="font-display text-2xl font-bold text-zinc-900 dark:text-white">
                    {currentUser?.display_name || currentUser?.username}
                  </h1>
                  <p className="text-sm text-zinc-500 dark:text-zinc-400">
                    @{currentUser?.username}
                  </p>
                  <p className="text-sm text-zinc-500 dark:text-zinc-400">{currentUser?.email}</p>
                </div>
              </div>
            )}
          </div>
        </motion.div>

        {/* Stats Row */}
        <motion.div
          className="grid grid-cols-3 gap-4"
          variants={staggerContainer}
          initial="initial"
          animate="animate"
        >
          {isLoading ? (
            <>
              <div className="h-20 rounded-lg bg-zinc-100 dark:bg-zinc-800 animate-pulse" />
              <div className="h-20 rounded-lg bg-zinc-100 dark:bg-zinc-800 animate-pulse" />
              <div className="h-20 rounded-lg bg-zinc-100 dark:bg-zinc-800 animate-pulse" />
            </>
          ) : (
            <>
              <motion.div
                className="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 p-4 text-center cursor-default"
                variants={staggerItem}
                transition={{ duration: duration.base, ease: ease.out }}
                whileHover={{
                  scale: 1.03,
                  transition: { duration: duration.fast, ease: ease.out },
                }}
              >
                <p className="text-3xl font-bold text-zinc-900 dark:text-white">{totalProjects}</p>
                <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-1">Projects</p>
              </motion.div>
              <motion.div
                className="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 p-4 text-center cursor-default"
                variants={staggerItem}
                transition={{ duration: duration.base, ease: ease.out }}
                whileHover={{
                  scale: 1.03,
                  transition: { duration: duration.fast, ease: ease.out },
                }}
              >
                <p className="text-3xl font-bold text-zinc-900 dark:text-white">
                  {issues?.length ?? 0}
                </p>
                <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-1">Assigned Issues</p>
              </motion.div>
              <motion.div
                className="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 p-4 text-center cursor-default"
                variants={staggerItem}
                transition={{ duration: duration.base, ease: ease.out }}
                whileHover={{
                  scale: 1.03,
                  transition: { duration: duration.fast, ease: ease.out },
                }}
              >
                <p className="text-3xl font-bold text-zinc-900 dark:text-white">{totalCount}</p>
                <p className="text-xs text-zinc-500 dark:text-zinc-400 mt-1">Comments</p>
              </motion.div>
            </>
          )}
        </motion.div>

        {/* Recent Comments */}
        <div className="rounded-lg border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 p-6">
          <h2 className="text-lg font-semibold text-zinc-900 dark:text-white mb-4">
            Recent Comments
          </h2>
          {commentsLoading ? (
            <div className="space-y-3 animate-pulse">
              {[0, 1, 2].map((i) => (
                <div key={i} className="h-14 w-full rounded-md bg-zinc-100 dark:bg-zinc-800" />
              ))}
            </div>
          ) : recentComments.length === 0 ? (
            <p className="text-sm text-zinc-500 dark:text-zinc-400">No comments yet</p>
          ) : (
            <ul className="divide-y divide-zinc-100 dark:divide-zinc-800">
              {recentComments.map((comment) => {
                const issue = issueMap.get(comment.issue_id);
                return (
                  <li key={comment.id} className="flex flex-col gap-1 py-3 first:pt-0 last:pb-0">
                    <div className="flex items-center gap-2">
                      {issue && (
                        <span className="inline-flex items-center rounded-sm bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-700/40 px-2 py-0.5 text-xs font-medium text-amber-700 dark:text-amber-400">
                          {issue.issue_key ?? issue.title}
                        </span>
                      )}
                      <span className="ml-auto text-xs text-zinc-400 dark:text-zinc-500 shrink-0">
                        {getRelativeTime(comment.created_at)}
                      </span>
                    </div>
                    <p className="text-sm text-zinc-700 dark:text-zinc-300 line-clamp-2">
                      {comment.content.length > 100
                        ? `${comment.content.slice(0, 100)}\u2026`
                        : comment.content}
                    </p>
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        {/* Logout */}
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
      </motion.div>
    </div>
  );
};

export default ProfilePage;
