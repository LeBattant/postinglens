import type { Schemas } from "../api/client";

export const POSTING_ID = "11111111-1111-4111-8111-111111111111";
export const PROFILE_ID = "22222222-2222-4222-8222-222222222222";
const NOW = "2026-12-09T12:00:00Z";

export const me: Schemas["MeResponse"] = {
  id: "33333333-3333-4333-8333-333333333333",
  name: "Demo user",
};

export function page<T>(items: T[]) {
  return { items, total: items.length, limit: 50, offset: 0 };
}

export const posting: Schemas["PostingRead"] = {
  id: POSTING_ID,
  source: "text",
  original_filename: null,
  content_type: null,
  created_at: NOW,
  raw_text: "Backend engineer at Acme. Python and PostgreSQL required.",
};

export const requirements: Schemas["PostingRequirements"] = {
  title: "Backend Engineer",
  company: "Acme",
  location: "Vancouver, BC",
  work_mode: "hybrid",
  seniority: "mid",
  required_skills: ["Python", "PostgreSQL"],
  nice_to_have_skills: ["AWS"],
  years_of_experience: { min: 3, max: null },
  education: null,
  languages: [{ language: "English", level: null, required: true }],
  deadline: null,
};

export const succeeded: Schemas["ExtractionRead"] = {
  id: "44444444-4444-4444-8444-444444444444",
  posting_id: POSTING_ID,
  status: "succeeded",
  data: requirements,
  error: null,
  prompt_version: "extract_v3",
  model: "gpt-5-mini",
  created_at: NOW,
};

export const failed: Schemas["ExtractionRead"] = {
  ...succeeded,
  id: "55555555-5555-4555-8555-555555555555",
  status: "failed",
  data: null,
  error: "The model's answer did not match the schema.",
};

export const profileSummary: Schemas["ProfileSummary"] = {
  id: PROFILE_ID,
  name: "Backend CV",
  skills: 12,
  created_at: NOW,
  updated_at: NOW,
};

export const match: Schemas["MatchRead"] = {
  id: "66666666-6666-4666-8666-666666666666",
  posting_id: POSTING_ID,
  profile_id: PROFILE_ID,
  extraction_id: succeeded.id,
  overall: 78,
  scores: {
    overall: 78,
    dimensions: [
      { dimension: "required_skills", score: 1, weight: 0.4, detail: "2 of 2 required skills." },
      { dimension: "location", score: null, weight: 0.05, detail: "No location preference." },
    ],
    matched_required: [
      { skill: "Python", via: null },
      { skill: "PostgreSQL", via: null },
    ],
    missing_required: [],
    matched_nice_to_have: [],
    missing_nice_to_have: ["AWS"],
    candidate_years: 4,
    matched_languages: ["English"],
    missing_languages: [],
  },
  explanation: "A strong fit: every required skill is there; AWS is the gap.",
  explanation_error: null,
  prompt_version: "explain_v2",
  model: "gpt-5-mini",
  created_at: NOW,
};
