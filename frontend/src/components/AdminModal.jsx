import { useState, useEffect, useCallback, useRef } from "react";
import {
  Lock,
  X,
  LogOut,
  RefreshCw,
  ShieldCheck,
  Database,
  Activity,
  AlertCircle,
  Eye,
  EyeOff,
  Upload,
  CheckCircle2,
  Cpu
} from "lucide-react";

import {
  adminLogin,
  getAdminDashboard,
  adminLogout,
  uploadAndTrainDataset,
  getApiError
} from "../services/api";

const ADMIN_TOKEN_KEY = "scamshield_admin_token";

function AdminModal({ isOpen, onClose }) {
  const [token, setToken] = useState(
    () => sessionStorage.getItem(ADMIN_TOKEN_KEY) || ""
  );
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [dashboard, setDashboard] = useState(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [trainMode, setTrainMode] = useState("append");
  const [training, setTraining] = useState(false);
  const [trainingResult, setTrainingResult] = useState(null);
  const fileInputRef = useRef(null);

  const loadDashboard = useCallback(async (activeToken) => {
    if (!activeToken) return;
    setLoading(true);
    setError("");
    try {
      const data = await getAdminDashboard(activeToken);
      setDashboard(data);
    } catch (err) {
      if (err?.response?.status === 401) {
        sessionStorage.removeItem(ADMIN_TOKEN_KEY);
        setToken("");
        setDashboard(null);
      }
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!isOpen || !token) return;
    let active = true;

    getAdminDashboard(token)
      .then((data) => {
        if (active) {
          setDashboard(data);
          setError("");
        }
      })
      .catch((err) => {
        if (!active) return;
        if (err?.response?.status === 401) {
          sessionStorage.removeItem(ADMIN_TOKEN_KEY);
          setToken("");
          setDashboard(null);
        }
        setError(getApiError(err));
      });

    return () => {
      active = false;
    };
  }, [isOpen, token]);

  if (!isOpen) return null;

  async function handleLogin(event) {
    event.preventDefault();
    if (!username.trim() || !password) {
      setError("Please enter both username and password.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const session = await adminLogin({
        username: username.trim(),
        password
      });
      sessionStorage.setItem(ADMIN_TOKEN_KEY, session.access_token);
      setToken(session.access_token);
      setPassword("");
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  }

  async function handleLogout() {
    const activeToken = token;
    sessionStorage.removeItem(ADMIN_TOKEN_KEY);
    setToken("");
    setDashboard(null);
    setSelectedFile(null);
    setTrainingResult(null);
    setError("");
    if (activeToken) {
      try {
        await adminLogout(activeToken);
      } catch {
        // Ignore network errors during sign-out cleanup.
      }
    }
  }

  function handleLoadClick() {
    setError("");
    fileInputRef.current?.click();
  }

  function handleFileSelected(event) {
    const file = event.target.files?.[0] || null;
    setSelectedFile(file);
    setTrainingResult(null);
    setError("");
  }

  async function handleDatasetSubmit(event) {
    event.preventDefault();
    if (!selectedFile) {
      setError("Please click Load to select a dataset file (.csv, .tsv, or .txt) first.");
      return;
    }
    setTraining(true);
    setError("");
    setTrainingResult(null);
    try {
      const res = await uploadAndTrainDataset(token, selectedFile, trainMode);
      setTrainingResult(res);
      setSelectedFile(null);
      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
      await loadDashboard(token);
    } catch (err) {
      if (err?.response?.status === 401) {
        sessionStorage.removeItem(ADMIN_TOKEN_KEY);
        setToken("");
        setDashboard(null);
      }
      setError(getApiError(err));
    } finally {
      setTraining(false);
    }
  }

  const lastTraining =
    trainingResult?.training || dashboard?.model_training?.last_training;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm px-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="admin-modal-title"
    >
      <div className="w-full max-w-2xl bg-slate-900 border border-slate-700 rounded-2xl p-6 md:p-8 max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between gap-4 border-b border-slate-800 pb-4">
          <div className="flex items-center gap-3">
            <div className="bg-sky-500/10 p-2.5 rounded-xl">
              <Lock size={22} className="text-sky-400" />
            </div>
            <div>
              <h2 id="admin-modal-title" className="text-xl font-bold text-white">
                {token ? "Admin Console" : "Admin Sign In"}
              </h2>
              <p className="text-sm text-slate-400">
                {token
                  ? "Load datasets, retrain the scam classifier, and view telemetry"
                  : "Sign in to access administrator tools"}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Close admin dialog"
            className="text-slate-400 hover:text-white p-1"
          >
            <X size={22} />
          </button>
        </div>

        {error && (
          <div
            role="alert"
            className="mt-5 flex items-center gap-3 bg-red-500/10 border border-red-500/30 rounded-xl p-4 text-red-400 text-sm"
          >
            <AlertCircle size={18} className="shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {!token ? (
          <form onSubmit={handleLogin} className="mt-6 space-y-5">
            <div>
              <label htmlFor="admin-username" className="block text-sm text-slate-300 mb-2">
                Admin Username
              </label>
              <input
                id="admin-username"
                type="text"
                autoComplete="username"
                value={username}
                disabled={loading}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="admin"
                className="w-full bg-slate-950 border border-slate-700 rounded-xl px-4 py-3 text-white placeholder:text-slate-500 focus:outline-none focus:border-sky-400"
              />
            </div>

            <div>
              <label htmlFor="admin-password" className="block text-sm text-slate-300 mb-2">
                Password
              </label>
              <div className="relative">
                <input
                  id="admin-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  value={password}
                  disabled={loading}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter admin password"
                  className="w-full bg-slate-950 border border-slate-700 rounded-xl px-4 py-3 pr-11 text-white placeholder:text-slate-500 focus:outline-none focus:border-sky-400"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-sky-600 hover:bg-sky-500 text-white font-semibold py-3 rounded-xl transition disabled:opacity-50"
            >
              {loading ? "Signing In..." : "Sign In"}
            </button>
          </form>
        ) : (
          <div className="mt-6 space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-sm text-green-400">
                <ShieldCheck size={18} />
                <span>Signed in as {dashboard?.admin_user || "admin"}</span>
              </div>

              <div className="flex items-center gap-3">
                <button
                  type="button"
                  disabled={loading || training}
                  onClick={() => loadDashboard(token)}
                  className="flex items-center gap-2 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm transition"
                >
                  <RefreshCw size={15} className={loading ? "animate-spin" : ""} />
                  Refresh
                </button>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="flex items-center gap-2 px-3 py-2 rounded-lg bg-red-500/10 hover:bg-red-500/20 border border-red-500/30 text-red-400 text-sm transition"
                >
                  <LogOut size={15} />
                  Sign Out
                </button>
              </div>
            </div>

            {/* Dataset Load & Model Training */}
            <form
              onSubmit={handleDatasetSubmit}
              className="bg-slate-950 border border-slate-800 rounded-xl p-5 space-y-4"
            >
              <div className="flex items-center justify-between gap-3 flex-wrap">
                <div>
                  <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                    <Cpu size={16} className="text-sky-400" />
                    Update Dataset &amp; Retrain Model
                  </h3>
                  <p className="text-xs text-slate-400 mt-1">
                    Load a CSV, TSV, or TXT dataset from your computer to vectorize into ChromaDB, update the dataset, and retrain the classifier.
                  </p>
                </div>

                <input
                  ref={fileInputRef}
                  type="file"
                  accept=".csv,.tsv,.txt"
                  onChange={handleFileSelected}
                  className="hidden"
                />

                <button
                  type="button"
                  disabled={training}
                  onClick={handleLoadClick}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-500 text-white text-sm font-medium transition disabled:opacity-50"
                >
                  <Upload size={16} />
                  Load
                </button>
              </div>

              {selectedFile && (
                <div className="flex flex-wrap items-center justify-between gap-3 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2.5 text-xs">
                  <span className="text-slate-200 break-all">
                    Selected: <strong className="text-sky-400">{selectedFile.name}</strong> ({Math.max(1, Math.round(selectedFile.size / 1024))} KB)
                  </span>

                  <select
                    aria-label="Dataset update mode"
                    value={trainMode}
                    disabled={training}
                    onChange={(e) => setTrainMode(e.target.value)}
                    className="bg-slate-950 border border-slate-700 rounded-lg px-2.5 py-1.5 text-slate-200"
                  >
                    <option value="append">Append / Update Dataset</option>
                    <option value="replace">Replace Existing Dataset</option>
                  </select>
                </div>
              )}

              <button
                type="submit"
                disabled={training || !selectedFile}
                className="w-full py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold transition disabled:opacity-40 disabled:cursor-not-allowed"
              >
                {training ? "Training Model..." : "Submit & Train Model"}
              </button>

              {trainingResult && (
                <div className="flex items-start gap-2.5 bg-emerald-500/10 border border-emerald-500/30 rounded-lg p-3 text-xs text-emerald-300">
                  <CheckCircle2 size={16} className="shrink-0 mt-0.5" />
                  <span>{trainingResult.message}</span>
                </div>
              )}

              {lastTraining && (
                <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 pt-2 border-t border-slate-800 text-xs">
                  <div>
                    <span className="text-slate-400 block">Dataset Rows</span>
                    <span className="text-white font-semibold">{lastTraining.total_dataset_rows}</span>
                  </div>
                  <div>
                    <span className="text-slate-400 block">ChromaDB Vectors</span>
                    <span className="text-purple-400 font-semibold">
                      {lastTraining.vector_store?.chunks_indexed ?? 0} indexed
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-400 block">Model Accuracy</span>
                    <span className="text-emerald-400 font-semibold">{lastTraining.metrics?.accuracy}%</span>
                  </div>
                  <div>
                    <span className="text-slate-400 block">Precision / Recall</span>
                    <span className="text-sky-400 font-semibold">
                      {lastTraining.metrics?.precision}% / {lastTraining.metrics?.recall}%
                    </span>
                  </div>
                  <div>
                    <span className="text-slate-400 block">F1-Score</span>
                    <span className="text-amber-400 font-semibold">{lastTraining.metrics?.f1_score}%</span>
                  </div>
                </div>
              )}
            </form>

            {dashboard && (
              <>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                  <div className="bg-slate-950 border border-slate-800 rounded-xl p-4">
                    <div className="flex items-center gap-2 text-slate-400 text-xs">
                      <Database size={15} className="text-sky-400" />
                      ChromaDB Vectors
                    </div>
                    <p className="text-2xl font-bold text-white mt-2">
                      {(dashboard.system?.knowledge_base_chunks ?? 0) + (dashboard.system?.uploaded_vector_chunks ?? 0)}
                    </p>
                    <p className="text-xs text-slate-500 mt-1">
                      KB: {dashboard.system?.knowledge_base_chunks ?? 0} | Uploaded: {dashboard.system?.uploaded_vector_chunks ?? 0}
                    </p>
                  </div>

                  <div className="bg-slate-950 border border-slate-800 rounded-xl p-4">
                    <div className="flex items-center gap-2 text-slate-400 text-xs">
                      <Activity size={15} className="text-sky-400" />
                      Dataset Samples
                    </div>
                    <p className="text-2xl font-bold text-white mt-2">
                      {dashboard.model_training?.dataset_rows ?? "N/A"}
                    </p>
                  </div>

                  <div className="bg-slate-950 border border-slate-800 rounded-xl p-4">
                    <div className="flex items-center gap-2 text-slate-400 text-xs">
                      <ShieldCheck size={15} className="text-sky-400" />
                      Environment
                    </div>
                    <p className="text-lg font-bold text-white mt-2 capitalize">
                      {dashboard.system?.environment || "development"}
                    </p>
                  </div>
                </div>

                {dashboard.evaluation_summary && (
                  <div className="bg-slate-950 border border-slate-800 rounded-xl p-4">
                    <h3 className="text-sm font-semibold text-white mb-3">
                      Latest Evaluation Summary
                    </h3>
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-sm">
                      <div>
                        <span className="text-slate-400 block text-xs">Samples</span>
                        <span className="text-white font-semibold">
                          {dashboard.evaluation_summary.total_samples}
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-400 block text-xs">Accuracy</span>
                        <span className="text-green-400 font-semibold">
                          {dashboard.evaluation_summary.accuracy}%
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-400 block text-xs">F1-Score</span>
                        <span className="text-sky-400 font-semibold">
                          {dashboard.evaluation_summary.f1_score}%
                        </span>
                      </div>
                      <div>
                        <span className="text-slate-400 block text-xs">Coverage</span>
                        <span className="text-amber-400 font-semibold">
                          {dashboard.evaluation_summary.coverage}%
                        </span>
                      </div>
                    </div>
                  </div>
                )}

                <div className="bg-slate-950 border border-slate-800 rounded-xl p-4">
                  <h3 className="text-sm font-semibold text-white mb-3">
                    Recent Scan Activity ({dashboard.recent_scans?.length || 0})
                  </h3>
                  {!dashboard.recent_scans?.length ? (
                    <p className="text-sm text-slate-500">
                      No scans recorded in this server session yet.
                    </p>
                  ) : (
                    <div className="space-y-2 max-h-48 overflow-y-auto">
                      {dashboard.recent_scans.map((scan, idx) => (
                        <div
                          key={`${scan.timestamp}-${idx}`}
                          className="flex items-center justify-between gap-3 text-xs border-b border-slate-800/80 pb-2"
                        >
                          <span className="uppercase font-semibold text-sky-400">
                            {scan.input_type}
                          </span>
                          <span className="text-slate-300">
                            {scan.classification} ({scan.risk_level})
                          </span>
                          <span className="text-slate-500">
                            {scan.response_time_ms} ms
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default AdminModal;
