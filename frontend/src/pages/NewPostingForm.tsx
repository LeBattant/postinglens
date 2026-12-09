import { useState, type SubmitEvent } from "react";
import { useNavigate } from "react-router";
import { MAX_POSTING_CHARS, UPLOAD_ACCEPT } from "../api/limits";
import { useCreatePosting, useUploadPosting } from "../api/queries";
import { ErrorMessage } from "../components/states";
import { validatePostingFile, validatePostingText } from "./validation";

type Mode = "text" | "file";

export function NewPostingForm() {
  const navigate = useNavigate();
  const [mode, setMode] = useState<Mode>("text");
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const createText = useCreatePosting();
  const upload = useUploadPosting();
  const mutation = mode === "text" ? createText : upload;

  function submit(event: SubmitEvent) {
    event.preventDefault();
    const invalid = mode === "text" ? validatePostingText(text) : validatePostingFile(file);
    setProblem(invalid);
    if (invalid) return;
    const onSuccess = (posting: { id: string }) => {
      void navigate(`/postings/${posting.id}`);
    };
    if (mode === "text") {
      createText.mutate(text, { onSuccess });
    } else if (file) {
      upload.mutate(file, { onSuccess });
    }
  }

  function switchTo(next: Mode) {
    setMode(next);
    setProblem(null);
    createText.reset();
    upload.reset();
  }

  return (
    <form className="card" onSubmit={submit} noValidate aria-labelledby="new-posting">
      <h2 id="new-posting">New posting</h2>
      <div className="tabs" role="radiogroup" aria-label="Posting source">
        {(["text", "file"] as const).map((m) => (
          <label key={m} className={mode === m ? "tab active" : "tab"}>
            <input
              type="radio"
              name="source"
              value={m}
              checked={mode === m}
              onChange={() => {
                switchTo(m);
              }}
            />
            {m === "text" ? "Paste text" : "Upload a file"}
          </label>
        ))}
      </div>

      {mode === "text" ? (
        <>
          <label htmlFor="posting-text">Posting text</label>
          <textarea
            id="posting-text"
            rows={10}
            value={text}
            onChange={(e) => {
              setText(e.target.value);
            }}
            aria-invalid={problem !== null}
            aria-describedby="posting-text-help"
            placeholder="Paste the whole job posting here."
          />
          <p id="posting-text-help" className={problem ? "field-error" : "muted small"}>
            {problem ??
              `${text.length.toLocaleString()} / ${MAX_POSTING_CHARS.toLocaleString()} characters`}
          </p>
        </>
      ) : (
        <>
          <label htmlFor="posting-file">PDF or text file, up to 4 MB</label>
          <input
            id="posting-file"
            type="file"
            accept={UPLOAD_ACCEPT}
            onChange={(e) => {
              setFile(e.target.files?.[0] ?? null);
            }}
            aria-invalid={problem !== null}
            aria-describedby="posting-file-help"
          />
          <p id="posting-file-help" className={problem ? "field-error" : "muted small"}>
            {problem ?? "The text is read from the file; scanned PDFs without text cannot be used."}
          </p>
        </>
      )}

      {mutation.error && <ErrorMessage error={mutation.error} />}
      <button type="submit" disabled={mutation.isPending}>
        {mutation.isPending ? "Saving…" : "Save posting"}
      </button>
    </form>
  );
}
