"use client";

import { useState, useCallback } from "react";

interface Toast {
  id: string;
  title?: string;
  description?: string;
  variant?: "default" | "destructive";
}

const toastListeners: Array<(toasts: Toast[]) => void> = [];
let toastState: Toast[] = [];

function notifyListeners() {
  toastListeners.forEach((l) => l([...toastState]));
}

export function toast(opts: Omit<Toast, "id">) {
  const id = Math.random().toString(36).slice(2);
  toastState = [...toastState, { ...opts, id }];
  notifyListeners();
  // Auto-dismiss after 5s
  setTimeout(() => {
    toastState = toastState.filter((t) => t.id !== id);
    notifyListeners();
  }, 5000);
}

export function useToast() {
  const [toasts, setToasts] = useState<Toast[]>(toastState);

  const listener = useCallback((t: Toast[]) => setToasts(t), []);

  if (!toastListeners.includes(listener)) {
    toastListeners.push(listener);
  }

  return { toasts, toast };
}
