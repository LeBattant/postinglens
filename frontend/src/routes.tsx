import { Navigate, type RouteObject } from "react-router";
import { KeyGate } from "./auth/KeyGate";
import { Layout } from "./components/Layout";
import { NotFound } from "./pages/NotFound";
import { PostingPage } from "./pages/PostingPage";
import { PostingsPage } from "./pages/PostingsPage";
import { ProfilePage } from "./pages/ProfilePage";
import { ProfilesPage } from "./pages/ProfilesPage";

export const routes: RouteObject[] = [
  {
    element: (
      <KeyGate>
        <Layout />
      </KeyGate>
    ),
    children: [
      { index: true, element: <Navigate to="/postings" replace /> },
      { path: "postings", element: <PostingsPage /> },
      { path: "postings/:postingId", element: <PostingPage /> },
      { path: "profiles", element: <ProfilesPage /> },
      { path: "profiles/:profileId", element: <ProfilePage /> },
      { path: "*", element: <NotFound /> },
    ],
  },
];
