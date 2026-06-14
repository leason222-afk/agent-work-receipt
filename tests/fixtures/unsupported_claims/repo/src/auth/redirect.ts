export function getRedirectTarget(input?: string): string {
  if (!input) {
    return "/home";
  }
  try {
    const parsed = new URL(input, "https://example.invalid");
    return parsed.origin === "https://example.invalid" ? parsed.pathname : "/home";
  } catch {
    return "/home";
  }
}
