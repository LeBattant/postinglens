import { createContext, useContext } from "react";

export interface ApiKeyState {
  key: string | null;
  /** Why the user is signed out, when it was not their choice (a key the API refused). */
  notice: string | null;
  signIn: (key: string, remember: boolean) => void;
  signOut: (notice?: string) => void;
}

export const ApiKeyContext = createContext<ApiKeyState | null>(null);

export function useApiKey(): ApiKeyState {
  const state = useContext(ApiKeyContext);
  if (!state) {
    throw new Error("useApiKey must be used inside ApiKeyProvider");
  }
  return state;
}
