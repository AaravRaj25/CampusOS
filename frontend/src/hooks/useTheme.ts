import { useContext } from "react";
import { ThemeContext } from "@/context/ThemeContext";

/** Access and control the current color theme (light/dark/system). */
export function useTheme() {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error("useTheme must be used within a ThemeProvider");
  return ctx;
}
