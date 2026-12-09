// Where the API key is kept between page loads: the tab's session by default, the device only
// if the user asks. Storage can be unavailable (private windows, blocked site data), and then
// the key simply lives as long as the page.
const STORAGE_KEY = "postinglens.apiKey";

function tryStorage(get: () => Storage): Storage | null {
  try {
    return get();
  } catch {
    return null;
  }
}

const session = () => tryStorage(() => window.sessionStorage);
const local = () => tryStorage(() => window.localStorage);

export function loadKey(): string | null {
  try {
    return session()?.getItem(STORAGE_KEY) ?? local()?.getItem(STORAGE_KEY) ?? null;
  } catch {
    return null;
  }
}

export function saveKey(key: string, remember: boolean): void {
  clearKey();
  try {
    (remember ? local() : session())?.setItem(STORAGE_KEY, key);
  } catch {
    // Not saved: the key still works until the page is closed.
  }
}

export function clearKey(): void {
  for (const storage of [session(), local()]) {
    try {
      storage?.removeItem(STORAGE_KEY);
    } catch {
      // Nothing to remove.
    }
  }
}
