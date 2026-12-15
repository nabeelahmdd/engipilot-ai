import { useSyncExternalStore } from "react";
import { STORAGE_KEYS } from "@/constants/app.constants";

type ThemePreference = "system" | "light" | "dark";

const STORAGE_KEY = STORAGE_KEYS.THEME;
const media = window.matchMedia("(prefers-color-scheme: dark)");
const listeners = new Set<() => void>();

function readPreference(): ThemePreference {
  try {
    const stored = window.localStorage.getItem(STORAGE_KEY);
    return stored === "light" || stored === "dark" ? stored : "system";
  } catch {
    return "system";
  }
}

let preference = readPreference();

function applyTheme() {
  const resolved = preference === "system"
    ? (media.matches ? "dark" : "light") : preference;
  document.documentElement.dataset.theme = resolved;
  document.documentElement.dataset.bsTheme = resolved;
}

function notify() {
  applyTheme();
  listeners.forEach((listener) => listener());
}

media.addEventListener("change", notify);
window.addEventListener("storage", (event) => {
  if (event.key === STORAGE_KEY) {
    preference = readPreference();
    notify();
  }
});
applyTheme();

function subscribe(listener: () => void) {
  listeners.add(listener);
  return () => { listeners.delete(listener); };
}

function setPreference(next: ThemePreference) {
  preference = next;
  try {
    if (next === "system") window.localStorage.removeItem(STORAGE_KEY);
    else window.localStorage.setItem(STORAGE_KEY, next);
  } catch {
    // Preference still applies for this tab when storage is unavailable.
  }
  notify();
}

export default function useTheme() {
  const theme = useSyncExternalStore(subscribe, () => preference);
  return { theme, setTheme: setPreference };
}
