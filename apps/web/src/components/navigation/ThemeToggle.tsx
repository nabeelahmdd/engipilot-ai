import useTheme from "@/hooks/useTheme";

const NEXT = { system: "light", light: "dark", dark: "system" } as const;

export default function ThemeToggle() {
  const { theme, setTheme } = useTheme();
  return (
    <button
      type="button"
      className="cp-theme-toggle"
      aria-label={`Appearance: ${theme}. Switch to ${NEXT[theme]}.`}
      title={`Appearance: ${theme}`}
      onClick={() => setTheme(NEXT[theme])}
    >
      <i className={`bi ${theme === "dark" ? "bi-moon-stars" : theme === "light" ? "bi-sun" : "bi-circle-half"}`} aria-hidden="true" />
    </button>
  );
}
