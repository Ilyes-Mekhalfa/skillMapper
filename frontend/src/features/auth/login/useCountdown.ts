/**
 * useCountdown — deadline-based 1-second countdown hook.
 * Computes remaining seconds from a target timestamp so background-tab
 * timer throttling cannot drift. Cleans up interval on unmount.
 */
import { useCallback, useEffect, useState } from 'react';

export interface CountdownState {
  remainingSeconds: number;
  isActive: boolean;
  justEnded: boolean;
  start: (seconds: number) => void;
  dismissEnded: () => void;
}

export function useCountdown(): CountdownState {
  const [deadline, setDeadline] = useState<number | null>(null);
  const [remainingSeconds, setRemainingSeconds] = useState<number>(0);
  const [justEnded, setJustEnded] = useState<boolean>(false);

  const start = useCallback((seconds: number) => {
    const safeSeconds = Math.max(1, Math.ceil(seconds));
    const target = Date.now() + safeSeconds * 1000;
    setDeadline(target);
    setRemainingSeconds(safeSeconds);
    setJustEnded(false);
  }, []);

  const dismissEnded = useCallback(() => {
    setJustEnded(false);
  }, []);

  useEffect(() => {
    if (deadline === null) {
      return;
    }

    const tick = () => {
      const left = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
      setRemainingSeconds(left);
      if (left <= 0) {
        setDeadline(null);
        setJustEnded(true);
      }
    };

    const intervalId = window.setInterval(tick, 1000);
    return () => {
      window.clearInterval(intervalId);
    };
  }, [deadline]);

  return {
    remainingSeconds,
    isActive: remainingSeconds > 0,
    justEnded,
    start,
    dismissEnded,
  };
}
