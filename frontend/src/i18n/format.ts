/**
 * Formatting helpers for durations, rate-limit messages, and file sizes.
 * Rules mirror the backend:
 *   < 120 s          → seconds ("1 seconde", "45 secondes")
 *   120 s .. < 120 m → minutes rounded up ("2 minutes", "12 minutes")
 *   >= 120 m         → hours rounded up ("6 heures")
 */

export function formatRetryDelay(seconds: number): string {
  if (seconds >= 7200) {
    const hours = Math.ceil(seconds / 3600);
    return `${hours} heures`;
  }
  if (seconds >= 120) {
    const minutes = Math.ceil(seconds / 60);
    return `${minutes} minutes`;
  }
  return seconds === 1 ? '1 seconde' : `${seconds} secondes`;
}

/** Build the standard rate-limit user message. */
export function rateLimitMessage(retryAfterSeconds: number): string {
  const delay = formatRetryDelay(retryAfterSeconds);
  return `Trop de requêtes. Réessayez dans ${delay}.`;
}

/** Format a file size in bytes using French units (o, Ko, Mo). */
export function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} o`;
  }
  if (bytes < 1024 * 1024) {
    const kb = (bytes / 1024).toFixed(1).replace('.', ',');
    return `${kb} Ko`;
  }
  const mb = (bytes / (1024 * 1024)).toFixed(1).replace('.', ',');
  return `${mb} Mo`;
}
