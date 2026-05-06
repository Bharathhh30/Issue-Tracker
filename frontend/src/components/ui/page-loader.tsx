import { EncryptedText } from "@/components/ui/encrypted-text";
import { useEffect, useState } from "react";

const PROJECT_MESSAGES = [
  "Loading your projects...",
  "Fetching project details...",
  "Syncing team data...",
  "Almost there...",
];

interface PageLoaderProps {
  text?: string;
  messages?: string[];
}

export function PageLoader({ text, messages = PROJECT_MESSAGES }: PageLoaderProps) {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    if (messages.length <= 1) return;
    const interval = setInterval(() => {
      setIndex((prev) => (prev + 1) % messages.length);
    }, 2500);
    return () => clearInterval(interval);
  }, [messages]);

  const displayText = text ?? messages[index];

  return (
    <div className="flex flex-col items-center justify-center min-h-[60vh] gap-4">
      <div className="w-8 h-8 border-2 border-amber-500 border-t-transparent rounded-full animate-spin" />
      <EncryptedText
        key={index}
        text={displayText}
        className="text-sm text-muted-foreground"
        animateOn="mount"
        speed={40}
      />
    </div>
  );
}
