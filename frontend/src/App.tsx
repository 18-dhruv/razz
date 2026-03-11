import { useState, useRef, type FormEvent, type ChangeEvent } from "react";
import axios from "axios";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";
const API_KEY = import.meta.env.VITE_API_KEY || "";

type Status = "idle" | "loading" | "success" | "error";

export default function App() {
  const [email, setEmail] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState<Status>("idle");
  const [message, setMessage] = useState("");
  const [preview, setPreview] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  const ALLOWED = [".csv", ".xlsx"];

  const handleFileChange = (e: ChangeEvent<HTMLInputElement>) => {
    const selected = e.target.files?.[0];
    if (!selected) return;
    const ext = selected.name.substring(selected.name.lastIndexOf(".")).toLowerCase();
    if (!ALLOWED.includes(ext)) {
      setMessage("Please upload a .csv or .xlsx file");
      setStatus("error");
      return;
    }
    setFile(selected);
    setStatus("idle");
    setMessage("");
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!file || !email) return;

    setStatus("loading");
    setMessage("");
    setPreview("");

    const formData = new FormData();
    formData.append("file", file);
    formData.append("email", email);

    try {
      const res = await axios.post(`${API_URL}/api/analyze`, formData, {
        headers: {
          "X-API-Key": API_KEY,
        },
        timeout: 120000,
      });
      setStatus("success");
      setMessage(res.data.message);
      setPreview(res.data.summary_preview || "");
    } catch (err: unknown) {
      setStatus("error");
      if (axios.isAxiosError(err) && err.response?.data?.detail) {
        setMessage(err.response.data.detail);
      } else {
        setMessage("Something went wrong. Please try again.");
      }
    }
  };

  const reset = () => {
    setFile(null);
    setEmail("");
    setStatus("idle");
    setMessage("");
    setPreview("");
    if (fileRef.current) fileRef.current.value = "";
  };

  return (
    <div className="container">
      <header>
        <h1>📊 Sales Insight Automator</h1>
        <p className="subtitle">Upload your sales data and get an AI-generated executive brief delivered to your inbox.</p>
      </header>

      <form onSubmit={handleSubmit} className="card">
        <div className="field">
          <label htmlFor="file-upload">Sales Data File</label>
          <div className="file-drop" onClick={() => fileRef.current?.click()}>
            <input
              ref={fileRef}
              id="file-upload"
              type="file"
              accept=".csv,.xlsx"
              onChange={handleFileChange}
              hidden
              aria-label="Upload sales data file"
            />
            {file ? (
              <span className="file-name">📄 {file.name}</span>
            ) : (
              <span className="file-placeholder">Click to select a .csv or .xlsx file</span>
            )}
          </div>
        </div>

        <div className="field">
          <label htmlFor="email-input">Recipient Email</label>
          <input
            id="email-input"
            type="email"
            placeholder="team-lead@company.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            aria-label="Recipient email address"
          />
        </div>

        <button type="submit" disabled={!file || !email || status === "loading"} className="btn-primary">
          {status === "loading" ? (
            <span className="spinner-wrap"><span className="spinner" /> Analyzing...</span>
          ) : (
            "Generate & Send Summary"
          )}
        </button>
      </form>

      {status === "success" && (
        <div className="alert alert-success" role="alert">
          <strong>✅ {message}</strong>
          {preview && <pre className="preview">{preview}</pre>}
          <button onClick={reset} className="btn-secondary">Upload Another File</button>
        </div>
      )}

      {status === "error" && message && (
        <div className="alert alert-error" role="alert">
          <strong>❌ {message}</strong>
        </div>
      )}

      {status === "loading" && (
        <div className="alert alert-info" role="status">
          <span className="spinner" /> Parsing data, generating AI summary, and sending email... This may take a moment.
        </div>
      )}
    </div>
  );
}
