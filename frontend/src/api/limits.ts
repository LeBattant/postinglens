// The API's input limits, checked in the forms before anything is sent. A test compares them
// with openapi.json, so they cannot drift from the backend's models silently.
export const MAX_POSTING_CHARS = 50_000;
export const MAX_CV_CHARS = 20_000;
export const MAX_NAME_CHARS = 200;

// Not in the schema: the upload limit is a setting (4 MB, so a file fits in a Lambda request,
// ADR-022), and the types are checked from the file's bytes (app/services/uploads.py).
export const MAX_UPLOAD_BYTES = 4 * 1024 * 1024;
export const UPLOAD_ACCEPT = ".pdf,.txt,application/pdf,text/plain";
