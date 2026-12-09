// Form checks made before anything is sent, with the API's own limits (api/limits.ts).
import { MAX_CV_CHARS, MAX_NAME_CHARS, MAX_POSTING_CHARS, MAX_UPLOAD_BYTES } from "../api/limits";

export function validatePostingText(text: string): string | null {
  if (text.trim() === "") return "Paste the posting's text.";
  if (text.length > MAX_POSTING_CHARS)
    return `The text is too long: ${text.length.toLocaleString()} characters, at most ${MAX_POSTING_CHARS.toLocaleString()}.`;
  return null;
}

export function validatePostingFile(file: File | null): string | null {
  if (!file) return "Choose a PDF or text file.";
  if (!/\.(pdf|txt)$/i.test(file.name)) return "Only PDF and .txt files can be read.";
  if (file.size === 0) return "The file is empty.";
  if (file.size > MAX_UPLOAD_BYTES) return "The file is larger than 4 MB.";
  return null;
}

export function validateProfile(name: string, text: string): { name?: string; text?: string } {
  const problems: { name?: string; text?: string } = {};
  if (name.trim() === "") problems.name = "Give the profile a name.";
  else if (name.length > MAX_NAME_CHARS) problems.name = `At most ${MAX_NAME_CHARS} characters.`;
  if (text.trim() === "") problems.text = "Paste a CV or describe the candidate.";
  else if (text.length > MAX_CV_CHARS)
    problems.text = `The text is too long: ${text.length.toLocaleString()} characters, at most ${MAX_CV_CHARS.toLocaleString()}.`;
  return problems;
}
