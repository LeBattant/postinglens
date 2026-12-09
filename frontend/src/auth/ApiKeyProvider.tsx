import { useCallback, useMemo, useState, type ReactNode } from "react";
import { setApiKey } from "../api/client";
import { ApiKeyContext, type ApiKeyState } from "./context";
import { clearKey, loadKey, saveKey } from "./storage";

export function ApiKeyProvider({ children }: { children: ReactNode }) {
  const [key, setKey] = useState<string | null>(() => {
    const saved = loadKey();
    setApiKey(saved);
    return saved;
  });
  const [notice, setNotice] = useState<string | null>(null);

  const signIn = useCallback((newKey: string, remember: boolean) => {
    saveKey(newKey, remember);
    setApiKey(newKey);
    setKey(newKey);
    setNotice(null);
  }, []);

  const signOut = useCallback((reason?: string) => {
    clearKey();
    setApiKey(null);
    setKey(null);
    setNotice(reason ?? null);
  }, []);

  const value = useMemo<ApiKeyState>(
    () => ({ key, notice, signIn, signOut }),
    [key, notice, signIn, signOut],
  );
  return <ApiKeyContext value={value}>{children}</ApiKeyContext>;
}
