/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** The API's base URL for a production build (3.7); unset in development. */
  readonly VITE_API_URL?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
