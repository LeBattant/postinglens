import { useQuery } from "@tanstack/react-query";
import { NavLink, Outlet } from "react-router";
import { fetchMe, keys } from "../api/queries";
import { useApiKey } from "../auth/context";

export function Layout() {
  const { key, signOut } = useApiKey();
  const me = useQuery({
    queryKey: keys.me(key ?? ""),
    queryFn: () => fetchMe(key ?? ""),
    enabled: key !== null,
    staleTime: Infinity,
  });
  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <NavLink to="/postings" className="brand">
            PostingLens
          </NavLink>
          <nav aria-label="Main">
            <NavLink to="/postings">Postings</NavLink>
            <NavLink to="/profiles">Profiles</NavLink>
          </nav>
          <div className="account">
            {me.data && <span className="muted small">{me.data.name}</span>}
            <button
              type="button"
              className="link"
              onClick={() => {
                signOut();
              }}
            >
              Sign out
            </button>
          </div>
        </div>
      </header>
      <main className="page">
        <Outlet />
      </main>
    </>
  );
}
