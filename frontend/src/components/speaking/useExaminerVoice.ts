"use client";

import { useCallback, useEffect } from "react";

/** AI examiner voice using the browser's built-in speech synthesis (no API key needed). */
export function useExaminerVoice() {
  const supported = typeof window !== "undefined" && "speechSynthesis" in window;

  const speak = useCallback(
    (text: string) => {
      if (!supported) return;
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = "en-GB";
      utterance.rate = 0.95;
      window.speechSynthesis.speak(utterance);
    },
    [supported],
  );

  const cancel = useCallback(() => {
    if (supported) window.speechSynthesis.cancel();
  }, [supported]);

  useEffect(() => cancel, [cancel]);

  return { speak, cancel, supported };
}
