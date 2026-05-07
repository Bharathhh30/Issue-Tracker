// Updated CommentSection.tsx UI
import { useComments } from "@/hooks/useComments";
import { useCreateComment } from "@/hooks/useCreateComment";
import { format, parseISO } from "date-fns";
import { Loader2, MessageSquare, Send, User } from "lucide-react";
import { useState } from "react";

const CommentSection = ({ issueId }: { issueId: string }) => {
  const [newComment, setNewComment] = useState("");
  const { data, isLoading } = useComments(issueId);
  const createComment = useCreateComment(issueId, {
    onSuccess: () => setNewComment(""),
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newComment.trim()) return;
    createComment.mutate({ content: newComment });
  };

  // Helper to get initials for the avatar
  const getInitials = (name: string | null) => (name ? name.charAt(0).toUpperCase() : "?");

  return (
    <div className="mt-10 space-y-8 max-w-4xl">
      <div className="flex items-center gap-3 border-b border-zinc-200 dark:border-zinc-800 pb-3">
        <MessageSquare className="size-5 text-amber-500" />
        <h3 className="text-sm font-bold uppercase tracking-wider text-zinc-500">
          Comments ({data?.total ?? 0})
        </h3>
      </div>

      {/* Comment List */}
      <div className="space-y-6">
        {isLoading ? (
          <div className="flex items-center gap-2 text-zinc-500 py-4">
            <Loader2 className="animate-spin size-4" /> Loading comments...
          </div>
        ) : data?.comments.length === 0 ? (
          <p className="text-sm text-zinc-500 italic">No discussion yet. Start the conversation!</p>
        ) : (
          data?.comments.map((c) => (
            <div key={c.id} className="flex gap-4 group">
              {/* Avatar Circle */}
              <div className="size-9 rounded-full bg-amber-100 dark:bg-amber-900/30 flex items-center justify-center text-amber-700 dark:text-amber-400 font-bold text-sm shrink-0 border border-amber-200 dark:border-amber-800">
                {getInitials(c.author_username)}
              </div>

              <div className="flex-1 space-y-1">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
                    {c.author_username ?? "Unknown User"}
                  </span>
                  <span className="text-[11px] text-zinc-400 font-medium">
                    {format(parseISO(c.created_at), "MMM d, yyyy • h:mm a")}
                  </span>
                </div>
                <div className="text-sm text-zinc-700 dark:text-zinc-300 leading-relaxed bg-zinc-50 dark:bg-zinc-900/50 p-3 rounded-lg rounded-tl-none border border-zinc-100 dark:border-zinc-800">
                  {c.content}
                </div>
              </div>
            </div>
          ))
        )}
      </div>

      {/* Enhanced Input Area */}
      <form onSubmit={handleSubmit} className="pt-4">
        <div className="flex gap-4">
          {/* User's own Avatar placeholder */}
          <div className="size-9 rounded-full bg-zinc-200 dark:bg-zinc-800 flex items-center justify-center text-zinc-500 shrink-0">
            <User className="size-5" />
          </div>

          <div className="flex-1 space-y-3">
            <div className="relative">
              <textarea
                value={newComment}
                onChange={(e) => setNewComment(e.target.value)}
                placeholder="Write a message... (Ctrl+Enter to post)"
                className="w-full min-h-[100px] p-4 text-sm rounded-xl border border-zinc-200 dark:border-zinc-800 bg-white dark:bg-zinc-950 focus:ring-2 focus:ring-amber-500/20 focus:border-amber-500 outline-none transition-all resize-none shadow-sm"
                onKeyDown={(e) => {
                  if ((e.ctrlKey || e.metaKey) && e.key === "Enter") handleSubmit(e);
                }}
              />
              <div className="absolute bottom-3 right-3 flex items-center gap-3">
                <span className="text-[10px] text-zinc-400 font-mono">
                  {newComment.length} / 10000
                </span>
                <button
                  type="submit"
                  disabled={createComment.isPending || !newComment.trim()}
                  className="flex items-center gap-2 px-4 py-2 bg-amber-500 hover:bg-amber-600 text-white text-xs font-bold rounded-lg disabled:opacity-40 transition-all shadow-md shadow-amber-500/10"
                >
                  {createComment.isPending ? (
                    <Loader2 className="size-4 animate-spin" />
                  ) : (
                    <Send className="size-4" />
                  )}
                  POST
                </button>
              </div>
            </div>
          </div>
        </div>
      </form>
    </div>
  );
};

export default CommentSection;
