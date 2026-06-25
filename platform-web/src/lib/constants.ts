export const BRAND = {
  green: "#354b32",
  greenDark: "#2a3d28",
  yellow: "#fee367",
  brown: "#4B3232",
  bg: "#f6f6f6",
  white: "#ffffff",
} as const;

export const REACTION_TYPES = [
  { key: "like", emoji: "👍", label: "Like" },
  { key: "love", emoji: "❤️", label: "Love" },
  { key: "haha", emoji: "😂", label: "Haha" },
  { key: "wow", emoji: "😮", label: "Wow" },
  { key: "sad", emoji: "😢", label: "Sad" },
  { key: "angry", emoji: "😠", label: "Angry" },
] as const;
