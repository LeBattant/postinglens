export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

export function scoreTone(score: number): "good" | "fair" | "poor" {
  if (score >= 70) return "good";
  if (score >= 40) return "fair";
  return "poor";
}
