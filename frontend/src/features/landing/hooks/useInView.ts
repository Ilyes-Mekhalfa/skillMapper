import { useEffect, useRef, useState } from 'react';

export function useInView() {
  const ref = useRef<HTMLElement | null>(null);
  const [isInView, setIsInView] = useState(false);
  const [observerReady, setObserverReady] = useState(false);

  useEffect(() => {
    const element = ref.current;
    const reducedMotion =
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    if (!element || typeof IntersectionObserver === 'undefined' || reducedMotion) {
      return;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.length > 0) {
          setObserverReady(true);
        }
        if (entries.some((entry) => entry.isIntersecting)) {
          setIsInView(true);
          observer.disconnect();
        }
      },
      { threshold: 0.12 },
    );

    observer.observe(element);

    return () => observer.disconnect();
  }, []);

  return { ref, isInView, observerReady };
}
