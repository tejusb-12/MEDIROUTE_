import { useCallback, useEffect, useRef, useState } from 'react';

/**
 * Manages transient toast notifications and clears pending dismissal timers
 * on unmount so background page transitions never trigger stale state updates.
 */
export function useToast(defaultDurationMs = 4500) {
  const [toasts, setToasts] = useState([]);
  const timersRef = useRef(new Set());

  useEffect(() => {
    return () => {
      timersRef.current.forEach((timerId) => clearTimeout(timerId));
      timersRef.current.clear();
    };
  }, []);

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const showToast = useCallback(
    (title, message, type = 'info', durationMs = defaultDurationMs) => {
      const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
      setToasts((prev) => [...prev, { id, title, message, type }]);

      const timerId = setTimeout(() => {
        timersRef.current.delete(timerId);
        dismissToast(id);
      }, durationMs);
      timersRef.current.add(timerId);
    },
    [defaultDurationMs, dismissToast]
  );

  return { toasts, showToast, dismissToast };
}
