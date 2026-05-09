import type { Comment } from "@/types/comment";
// frontend/src/components/comments/CommentItem.tsx
import { format, parseISO } from "date-fns";

interface CommentItemProps {
  comment: Comment;
}

export const CommentItem = ({ comment }: CommentItemProps) => {
  // Logic for display: initials, formatting, etc.
  const initials = comment.author_username ? comment.author_username.charAt(0).toUpperCase() : "?";

  return (
    <div className="flex gap-4 group">
      {/* Avatar column */}
      <div className="size-9 rounded-full bg-amber-100 dark:bg-amber-900/30 flex items-center justify-center text-amber-700 dark:text-amber-400 font-bold text-sm shrink-0 border border-amber-200 dark:border-amber-800">
        {initials}
      </div>

      {/* Text column */}
      <div className="flex-1 space-y-1">
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
            {comment.author_username ?? "Unknown User"}
          </span>
          <span className="text-[11px] text-zinc-400 font-medium">
            {format(parseISO(comment.created_at), "MMM d, yyyy • h:mm a")}
          </span>
        </div>
        <div className="text-sm text-zinc-700 dark:text-zinc-300 leading-relaxed bg-zinc-50 dark:bg-zinc-900/50 p-3 rounded-lg rounded-tl-none border border-zinc-100 dark:border-zinc-800">
          {comment.content}
        </div>
      </div>
    </div>
  );
};
