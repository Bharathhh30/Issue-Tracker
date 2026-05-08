import { TextFlippingBoard } from "@/components/ui/text-flipping-board";
import { useCallback, useEffect, useState } from "react";

// Board is 22 cols × 6 rows. Each string is exactly 22 chars (space-padded)
// so text is centered on every row. Blank rows act as vertical padding.
const MESSAGES: string[][] = [
  [
    "                      ",
    "     TRACK ISSUES     ",
    "     SHIP  FASTER     ",
    "     STAY FOCUSED     ",
    "                      ",
    "                      ",
  ],
  [
    "                      ",
    "     ASSIGN TASKS     ",
    "    SET PRIORITIES    ",
    "    MEET DEADLINES    ",
    "                      ",
    "                      ",
  ],
  [
    "                      ",
    "      COLLABORATE     ",
    "     STAY ALIGNED     ",
    "    BUILD TOGETHER    ",
    "                      ",
    "                      ",
  ],
  [
    "                      ",
    "     OPEN  ISSUES     ",
    "      IN PROGRESS     ",
    "     ALL RESOLVED     ",
    "                      ",
    "                      ",
  ],
  [
    "                      ",
    "     YOUR BACKLOG     ",
    "     YOUR SPRINTS     ",
    "    YOUR VELOCITY     ",
    "                      ",
    "                      ",
  ],
];

const DashboardPage = () => {
  const [msgIdx, setMsgIdx] = useState(0);

  const next = useCallback(() => setMsgIdx((i) => (i + 1) % MESSAGES.length), []);

  useEffect(() => {
    const id = setInterval(next, 6000);
    return () => clearInterval(id);
  }, [next]);

  return (
    <div className="flex items-center justify-center h-full min-h-[60vh]">
      <TextFlippingBoard rows={MESSAGES[msgIdx]} />
    </div>
  );
};

export default DashboardPage;
