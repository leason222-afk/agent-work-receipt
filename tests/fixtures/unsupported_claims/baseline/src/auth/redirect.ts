export function getRedirectTarget(input?: string): string {
  if (!input) {
    return "/dashboard";
  }
  return input.startsWith("/") ? input : "/dashboard";
}
