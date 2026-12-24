export type Palette = { id: string; name: string; swatch: string };

export const DEFAULT_PALETTE = "neutral";

export const PALETTES: Palette[] = [
  { id: "neutral", name: "Black", swatch: "#171717" },
  { id: "blue", name: "Blue", swatch: "#2563eb" },
  { id: "violet", name: "Violet", swatch: "#7c3aed" },
  { id: "rose", name: "Rose", swatch: "#e11d48" },
  { id: "red", name: "Red", swatch: "#dc2626" },
  { id: "orange", name: "Orange", swatch: "#ea580c" },
  { id: "green", name: "Green", swatch: "#16a34a" },
  { id: "teal", name: "Teal", swatch: "#0f766e" },
];

export type ThemeConfig = {
  palette?: string;
  customPrimary?: string;
  defaultMode?: "light" | "dark" | "system";
  layout?: "linear" | "pages";
};
