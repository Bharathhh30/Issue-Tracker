"use client";

import { TextFlippingBoard } from "@/components/ui/text-flipping-board";
import { cn } from "@/lib/utils";
import { useCallback, useEffect, useState } from "react";

const MESSAGES: string[] = [
  "NO PROJECTS YET\nLETS BUILD\nSOMETHING GREAT",
  "TRACK ISSUES\nSHIP FASTER\nSTAY ORGANIZED",
  "CREATE YOUR\nFIRST PROJECT\nTO GET STARTED",
  "COLLABORATE\nWITH YOUR TEAM\nIN ONE PLACE",
];

interface EmptyProjectsStateProps {
  className?: string;
}

const EmptyProjectsState = ({ className }: EmptyProjectsStateProps) => {
  const [msgIdx, setMsgIdx] = useState(0);

  const next = useCallback(() => setMsgIdx((i) => (i + 1) % MESSAGES.length), []);

  useEffect(() => {
    const id = setInterval(next, 5000);
    return () => clearInterval(id);
  }, [next]);

  return (
    <div className={cn("flex flex-col items-center justify-center py-12", className)}>
      <div className="w-full max-w-4xl">
        <TextFlippingBoard text={MESSAGES[msgIdx]} />
      </div>

      <p className="text-sm text-zinc-500 dark:text-zinc-400 max-w-sm text-center mt-8">
        Create your first project to organize issues, collaborate with your team, and track
        progress.
      </p>
    </div>
  );
};

export default EmptyProjectsState;
