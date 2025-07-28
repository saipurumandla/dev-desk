"use client";

import { motion } from "framer-motion";

interface Props {
  progress: number; // 0–1
  size?: number;
  strokeWidth?: number;
}

export function IngestionProgressRing({ progress, size = 40, strokeWidth = 3 }: Props) {
  const r = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * r;
  const offset = circumference * (1 - Math.min(Math.max(progress, 0), 1));

  return (
    <svg width={size} height={size} className="-rotate-90">
      <circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke="#27272a"
        strokeWidth={strokeWidth}
      />
      <motion.circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke="#6366f1"
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeDasharray={circumference}
        animate={{ strokeDashoffset: offset }}
        transition={{ type: "spring", stiffness: 80, damping: 18 }}
        style={{ strokeDashoffset: circumference }}
      />
    </svg>
  );
}
