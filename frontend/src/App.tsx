import { QueryClientProvider } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { RouterProvider, type createBrowserRouter } from "react-router";
import { makeQueryClient } from "./api/queryClient";
import { ApiKeyProvider } from "./auth/ApiKeyProvider";
import { useApiKey } from "./auth/context";

type Router = ReturnType<typeof createBrowserRouter>;

export function App({ router, retry }: { router: Router; retry?: false }) {
  return (
    <ApiKeyProvider>
      <Queries router={router} retry={retry} />
    </ApiKeyProvider>
  );
}

function Queries({ router, retry }: { router: Router; retry: false | undefined }) {
  const { key, signOut } = useApiKey();
  // signOut never changes (ApiKeyProvider), so the client made once can keep it.
  const [client] = useState(() =>
    makeQueryClient(
      () => {
        signOut("Your API key is no longer accepted. Sign in again.");
      },
      retry === false ? { retry } : undefined,
    ),
  );

  // Another key is another user: nothing cached for the previous one may show.
  useEffect(() => {
    if (key === null) client.clear();
  }, [key, client]);

  return (
    <QueryClientProvider client={client}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  );
}
