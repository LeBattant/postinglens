import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, unwrap, withKey } from "./client";

/** Lists show the newest 50; the API pages, and a demo account has fewer. */
const PAGE = { limit: 50 } as const;

export const keys = {
  me: (key: string) => ["me", key] as const,
  postings: ["postings"] as const,
  posting: (id: string) => ["postings", id] as const,
  extractions: (id: string) => ["postings", id, "extractions"] as const,
  matches: (id: string) => ["postings", id, "matches"] as const,
  profiles: ["profiles"] as const,
  profile: (id: string) => ["profiles", id] as const,
};

/** Checks a key by asking the API who it belongs to. */
export function fetchMe(key: string) {
  return unwrap(api.GET("/me", withKey(key)));
}

export function usePostings() {
  return useQuery({
    queryKey: keys.postings,
    queryFn: () => unwrap(api.GET("/postings", { params: { query: PAGE } })),
  });
}

export function usePosting(id: string) {
  return useQuery({
    queryKey: keys.posting(id),
    queryFn: () =>
      unwrap(api.GET("/postings/{posting_id}", { params: { path: { posting_id: id } } })),
  });
}

export function useExtractions(postingId: string) {
  return useQuery({
    queryKey: keys.extractions(postingId),
    queryFn: () =>
      unwrap(
        api.GET("/postings/{posting_id}/extractions", {
          params: { path: { posting_id: postingId }, query: PAGE },
        }),
      ),
  });
}

export function useMatches(postingId: string) {
  return useQuery({
    queryKey: keys.matches(postingId),
    queryFn: () =>
      unwrap(
        api.GET("/postings/{posting_id}/matches", {
          params: { path: { posting_id: postingId }, query: PAGE },
        }),
      ),
  });
}

export function useProfiles() {
  return useQuery({
    queryKey: keys.profiles,
    queryFn: () => unwrap(api.GET("/profiles", { params: { query: PAGE } })),
  });
}

export function useProfile(id: string) {
  return useQuery({
    queryKey: keys.profile(id),
    queryFn: () =>
      unwrap(api.GET("/profiles/{profile_id}", { params: { path: { profile_id: id } } })),
  });
}

export function useCreatePosting() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (text: string) => unwrap(api.POST("/postings", { body: { text } })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.postings }),
  });
}

export function useUploadPosting() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (file: File) =>
      unwrap(
        api.POST("/postings/upload", {
          // The schema types the file as a string; the request needs the File in a FormData.
          body: { file: "" },
          bodySerializer: () => {
            const form = new FormData();
            form.append("file", file);
            return form;
          },
        }),
      ),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.postings }),
  });
}

/** One extraction attempt. A failed attempt is stored too, so the list is refreshed either way. */
export function useExtract(postingId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: () =>
      unwrap(
        api.POST("/postings/{posting_id}/extractions", {
          params: { path: { posting_id: postingId } },
        }),
      ),
    onSettled: () => client.invalidateQueries({ queryKey: keys.extractions(postingId) }),
  });
}

export function useCreateProfileFromText() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (input: { name: string; text: string }) =>
      unwrap(api.POST("/profiles/from-text", { body: input })),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.profiles }),
  });
}

export function useCreateMatch(postingId: string) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (profileId: string) =>
      unwrap(
        api.POST("/postings/{posting_id}/matches", {
          params: { path: { posting_id: postingId }, query: { profile_id: profileId } },
        }),
      ),
    onSuccess: () => client.invalidateQueries({ queryKey: keys.matches(postingId) }),
  });
}
