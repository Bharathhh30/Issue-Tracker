import { EncryptedText } from "@/components/ui/encrypted-text";
import { Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

const PROJECT_MESSAGES = [
  "Fetching your projects...",
  "Organizing your workspace...",
  "Almost there...",
  "Loading team data...",
  "Preparing your dashboard...",
];

interface PageLoaderProps {
  text?: string;
  messages?: string[];
}

export const PageLoader = ({ text, messages }: PageLoaderProps) => {
  const list = messages ?? (text ? [text] : PROJECT_MESSAGES);
  const [index, setIndex] = useState(0);
  const [key, setKey] = useState(0);

  useEffect(() => {
    if (list.length <= 1) return;
    const interval = setInterval(() => {
      setIndex((prev) => (prev + 1) % list.length);
      setKey((prev) => prev + 1);
    }, 2500);
    return () => clearInterval(interval);
  }, [list.length]);

  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] gap-6">
      <Loader2 className="size-8 animate-spin text-amber-600" />
      <EncryptedText
        key={key}
        text={list[index]}
        className="text-sm text-muted-foreground font-mono tracking-wide"
        revealDelayMs={60}
        flipDelayMs={25}
        encryptedClassName="text-muted-foreground/30"
        revealedClassName="text-muted-foreground"
      />
    </div>
  );
};
