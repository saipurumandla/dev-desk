"use client";

import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";

interface Props {
  streamUrl: string;
  onComplete?: (answer: string) => void;
}

export function StreamingAnswerPanel({ streamUrl, onComplete }: Props) {
  const [tokens, setTokens] = useState<string[]>([]);
  const [done, setDone] = useState(false);
  const answerRef = useRef("");

  useEffect(() => {
    setTokens([]);
    setDone(false);
    answerRef.current = "";

    const es = new EventSource(streamUrl);

    es.onmessage = (e) => {
      if (e.data === "[DONE]") {
        setDone(true);
        es.close();
        onComplete?.(answerRef.current);
        return;
      }
      try {
        const { token } = JSON.parse(e.data) as { token: string };
        answerRef.current += token;
        setTokens((prev) => [...prev, token]);
      } catch {}
    };

    es.onerror = () => {
      setDone(true);
      es.close();
    };

    return () => es.close();
  }, [streamUrl]);

  const text = tokens.join("");

  return (
    <div className="rounded-xl border border-zinc-800 bg-zinc-900 p-5">
      <AnimatePresence mode="wait">
        {text.length === 0 && !done ? (
          <motion.div
            key="skeleton"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="space-y-2"
          >
            {[100, 80, 60].map((w, i) => (
              <div
                key={i}
                className="h-3 animate-pulse rounded bg-zinc-800"
                style={{ width: `${w}%` }}
              />
            ))}
          </motion.div>
        ) : (
          <motion.div
            key="answer"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
          >
            <p className="font-mono text-sm leading-relaxed text-zinc-100">
              {text}
              <AnimatePresence>
                {!done && (
                  <motion.span
                    key="cursor"
                    animate={{ opacity: [1, 0] }}
                    transition={{ repeat: Infinity, duration: 0.8, ease: [0, 0, 1, 1], times: [0, 0.5] }}
                    exit={{ opacity: 0 }}
                    className="inline-block w-[2px] h-4 ml-0.5 bg-indigo-400 align-middle"
                  />
                )}
              </AnimatePresence>
            </p>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
