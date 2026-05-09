import type React from "react";
import { useEffect, useState } from "react";

const CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789@#$%&";

function useEncryptedText(finalText: string, duration = 1200) {
  const [displayText, setDisplayText] = useState(finalText);

  useEffect(() => {
    let frame = 0;
    const totalFrames = Math.floor(duration / 40);
    const interval = setInterval(() => {
      frame++;
      if (frame >= totalFrames) {
        setDisplayText(finalText);
        clearInterval(interval);
        return;
      }
      const progress = frame / totalFrames;
      setDisplayText(
        finalText
          .split("")
          .map((char, i) => {
            if (char === " ") return " ";
            if (i / finalText.length < progress) return char;
            return CHARS[Math.floor(Math.random() * CHARS.length)];
          })
          .join("")
      );
    }, 40);
    return () => clearInterval(interval);
  }, [finalText, duration]);

  return displayText;
}

interface LoadingSpinnerProps {
  size?: "sm" | "md" | "lg";
  className?: string;
  text?: string;
}

const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({
  size = "md",
  className = "",
  text = "Loading...",
}) => {
  const sizeClasses = {
    sm: "w-4 h-4",
    md: "w-8 h-8",
    lg: "w-12 h-12",
  };
  const encryptedText = useEncryptedText(text);

  return (
    <div className={`flex flex-col items-center justify-center gap-3 ${className}`}>
      <div
        className={`${sizeClasses[size]} animate-spin rounded-full border-2 border-zinc-200 dark:border-zinc-700 border-t-amber-600`}
      />
      <span className="text-sm font-mono text-zinc-500 dark:text-zinc-400 tracking-widest select-none">
        {encryptedText}
      </span>
    </div>
  );
};

export default LoadingSpinner;
