"use client";

import { fadeUp } from "@/lib/motion";
import { motion } from "framer-motion";

interface PageWrapperProps {
  children: React.ReactNode;
  className?: string;
}

const PageWrapper = ({ children, className }: PageWrapperProps) => {
  return (
    <motion.div {...fadeUp} className={className}>
      {children}
    </motion.div>
  );
};

export default PageWrapper;
