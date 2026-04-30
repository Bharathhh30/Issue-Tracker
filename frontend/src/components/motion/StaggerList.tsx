"use client";

import { staggerContainer } from "@/lib/motion";
import { cn } from "@/lib/utils";
import { motion } from "framer-motion";

interface StaggerListProps {
  children: React.ReactNode;
  className?: string;
}

const StaggerList = ({ children, className }: StaggerListProps) => {
  return (
    <motion.div
      variants={staggerContainer}
      initial="initial"
      animate="animate"
      className={cn(className)}
    >
      {children}
    </motion.div>
  );
};

export default StaggerList;
