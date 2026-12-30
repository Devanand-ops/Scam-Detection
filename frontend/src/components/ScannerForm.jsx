
import { useRef, useState } from "react";
import {
  ScanSearch,
  Trash2,
  AlertCircle,
  ShieldCheck,
  LoaderCircle,
  Upload,
  QrCode
} from "lucide-react";

const MAX_QR_IMAGE_BYTES = 5 * 1024 * 1024;
const ALLOWED_IMAGE_TYPES = new Set([
  "image/png",
  "image/jpeg",
  "image/webp",
  "image/gif",
  "image/bmp"
]);
const ALLOWED_IMAGE_EXT_RE = /\.(png|jpe?g|webp|gif|bmp)$/i;

const inputClass = `w-full bg-slate-950
  border border-slate-700 rounded-xl
  px-4 py-3 text-white
  placeholder:text-slate-500
  focus:outline-none focus:border-sky-400
  transition`;

function ScannerForm({
  activeTab,
  onAnalyse,
  onFormChange,
  loading = false
}) {

  const [content, setContent] = useState("");
  const [sender, setSender] = useState("");
  const [subject, setSubject] = useState("");
  const [qrFile, setQrFile] = useState(null);
  const [qrPreview, setQrPreview] = useState("");
  const [qrTargetType, setQrTargetType] = useState("auto");
  const [error, setError] = useState("");
  const fileInputRef = useRef(null);

  const placeholders = {
    url: "https://example.com",
    sms: "Paste your suspicious SMS here...",
    email: "Paste the email body here...",
    text: "Paste your suspicious message here...",
    qr: "Upload a QR code image"
  };

  const labels = {
    url: "Suspicious URL",
    sms: "SMS Message",
    email: "Email Body",
    text: "Suspicious Message",
    qr: "QR Code Image"
  };

  function handleQrFileSelect(file) {
    if (!file) return;

    const isValidType =
      ALLOWED_IMAGE_TYPES.has(file.type)
      || ALLOWED_IMAGE_EXT_RE.test(file.name || "");

    if (!isValidType) {
      setError("Please upload a PNG, JPG, JPEG, WEBP, GIF, or BMP QR code image.");
      return;
    }

    if (file.size > MAX_QR_IMAGE_BYTES) {
      setError("QR code image size must not exceed 5 MB.");
      return;
    }

    if (qrPreview) {
      URL.revokeObjectURL(qrPreview);
    }

    setQrFile(file);
    setQrPreview(URL.createObjectURL(file));
    setError("");
    onFormChange?.();
  }

  function validateForm() {

    if (activeTab === "qr") {
      if (!qrFile) {
        return "Please upload a QR code image.";
      }
      return "";
    }

    if (!content.trim()) {
      return "Please enter suspicious content.";
    }

    if (content.length > 10000) {
      return "Content cannot exceed 10000 characters.";
    }

    if (activeTab === "url") {

      try {

        const url = new URL(content.trim());
        const host = url.hostname.toLowerCase().replace(/\.$/, "");
        const isIpv4 = /^\d{1,3}(?:\.\d{1,3}){3}$/.test(host);
        const isIpv6 = host.startsWith("[") || host.includes(":");
        const labels = host.split(".");
        const labelPattern = /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/;
        const tld = labels[labels.length - 1] || "";

        if (
          !["http:", "https:"].includes(url.protocol)
          || !host
          || url.username
          || url.password
        ) {
          return "Enter a valid HTTP or HTTPS URL without credentials.";
        }

        if (
          !isIpv4
          && !isIpv6
          && (
            host.includes("..")
            || !host.includes(".")
            || labels.some((label) => !labelPattern.test(label))
            || /^\d+$/.test(tld)
            || tld.length < 2
          )
        ) {
          return "Incorrect URL: enter a valid domain name (e.g., https://example.com).";
        }

      } catch {
        return "Please enter a valid URL (e.g., https://example.com).";
      }

    }

    return "";
  }

  function handleSubmit(event) {

    event.preventDefault();

    if (loading) return;

    const validationError = validateForm();

    if (validationError) {
      setError(validationError);
      return;
    }

    setError("");

    const requestData = activeTab === "qr"
      ? {
          input_type: "qr",
          file: qrFile,
          target_type: qrTargetType
        }
      : {
          input_type: activeTab,
          content: content.trim(),
          sender: activeTab === "email"
            ? sender.trim() || null
            : null,
          subject: activeTab === "email"
            ? subject.trim() || null
            : null
        };

    onAnalyse(requestData);
  }

  function handleClear() {

    if (loading) return;

    setContent("");
    setSender("");
    setSubject("");
    if (qrPreview) {
      URL.revokeObjectURL(qrPreview);
    }
    setQrFile(null);
    setQrPreview("");
    setQrTargetType("auto");
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
    setError("");

    onFormChange?.();

  }

  return (

    <form
      onSubmit={handleSubmit}
      className="space-y-6 mt-6"
    >

      {/* Email-specific fields */}

      {activeTab === "email" && (

        <div className="space-y-5">

          <div>

            <label
              htmlFor="sender"
              className="block text-slate-300 mb-2"
            >
              Sender Email (Optional)
            </label>

            <input
              id="sender"
              type="email"
              value={sender}
              disabled={loading}
              maxLength={320}
              onChange={(e) => {
                setSender(e.target.value);
                onFormChange?.();
              }}
              placeholder="sender@example.com"
              className={inputClass}
            />

          </div>

          <div>

            <label
              htmlFor="subject"
              className="block text-slate-300 mb-2"
            >
              Email Subject (Optional)
            </label>

            <input
              id="subject"
              type="text"
              value={subject}
              disabled={loading}
              maxLength={500}
              onChange={(e) => {
                setSubject(e.target.value);
                onFormChange?.();
              }}
              placeholder="Enter email subject"
              className={inputClass}
            />

          </div>

        </div>

      )}

      {/* Main content input */}

      <div>

        <label
          htmlFor="content"
          className="block text-slate-300 mb-2"
        >
          {labels[activeTab]}
        </label>

        {activeTab === "qr" ? (

          <div>

            <input
              ref={fileInputRef}
              id="qr-upload"
              type="file"
              accept=".png,.jpg,.jpeg,.webp,.gif,.bmp,image/png,image/jpeg,image/webp,image/gif,image/bmp"
              disabled={loading}
              onChange={(e) => handleQrFileSelect(e.target.files?.[0])}
              className="hidden"
            />

            <label
              htmlFor="qr-upload"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                if (!loading) {
                  handleQrFileSelect(e.dataTransfer.files?.[0]);
                }
              }}
              className={`flex flex-col items-center justify-center gap-3
                          rounded-xl border-2 border-dashed p-6 text-center
                          cursor-pointer transition
                          ${loading
                            ? "opacity-50 cursor-not-allowed border-slate-800 bg-slate-950"
                            : "border-slate-700 bg-slate-950 hover:border-sky-400"
                          }`}
            >

              {qrPreview ? (
                <div className="flex flex-col items-center gap-3">
                  <img
                    src={qrPreview}
                    alt="Uploaded QR code preview"
                    className="max-h-48 rounded-lg border border-slate-700 bg-white p-2"
                  />
                  <div className="flex items-center gap-2 text-sm text-sky-400">
                    <QrCode size={16} />
                    <span>{qrFile?.name}</span>
                  </div>
                  <span className="text-xs text-slate-400">
                    Click or drop another image to replace
                  </span>
                </div>
              ) : (
                <>
                  <Upload size={32} className="text-sky-400" />
                  <p className="text-slate-200 font-medium">
                    Click to upload or drag & drop a QR code image
                  </p>
                  <p className="text-xs text-slate-400">
                    PNG, JPG, JPEG, WEBP, GIF, or BMP (max 5 MB). Supports URL, SMS, Email, and Plain Text QR codes.
                  </p>
                </>
              )}

            </label>

            <div className="mt-4">

              <label
                htmlFor="qr-target-type"
                className="block text-sm text-slate-300 mb-2"
              >
                QR Content Detection Mode
              </label>

              <select
                id="qr-target-type"
                value={qrTargetType}
                disabled={loading}
                onChange={(e) => {
                  setQrTargetType(e.target.value);
                  setError("");
                  onFormChange?.();
                }}
                className={inputClass}
              >
                <option value="auto">Auto-detect (URL, SMS, Email, or Text)</option>
                <option value="url">Force URL Scanner</option>
                <option value="sms">Force SMS Scanner</option>
                <option value="email">Force Email Scanner</option>
                <option value="text">Force Plain Text Scanner</option>
              </select>

            </div>

          </div>

        ) : activeTab === "url" ? (

          <input
            id="content"
            type="text"
            inputMode="url"
            value={content}
            disabled={loading}
            maxLength={10000}
            placeholder={placeholders[activeTab]}
            onChange={(e) => {
              setContent(e.target.value);
              setError("");
              onFormChange?.();
            }}
            className={inputClass}
          />

        ) : (

          <textarea
            id="content"
            rows={6}
            value={content}
            disabled={loading}
            maxLength={10000}
            placeholder={placeholders[activeTab]}
            onChange={(e) => {
              setContent(e.target.value);
              setError("");
              onFormChange?.();
            }}
            className={`${inputClass} resize-y`}
          />

        )}

        <div className="flex justify-between mt-3">

          <button
            type="button"
            disabled={loading}
            onClick={handleClear}
            className="flex items-center gap-2
                       text-sm text-slate-400
                       hover:text-red-400 transition"
          >

            <Trash2 size={16} />
            Clear

          </button>

          <span className="text-sm text-slate-500">

            {activeTab === "qr"
              ? (qrFile ? `${(qrFile.size / 1024).toFixed(1)} KB` : "No QR image selected")
              : `${content.length}/10000 characters`
            }

          </span>

        </div>

      </div>

      {/* Error message */}

      {error && (

        <div
          role="alert"
          className="flex items-center gap-3
                     bg-red-500/10 border
                     border-red-500/30
                     rounded-xl p-4 text-red-400"
        >

          <AlertCircle size={20} />

          <span>{error}</span>

        </div>

      )}

      {/* Submit button */}

      
<button
  type="submit"
  disabled={loading}
  className="w-full flex items-center
             justify-center gap-3
             bg-sky-600 hover:bg-sky-500
             rounded-xl py-4 text-white
             font-semibold transition
             disabled:opacity-50
             disabled:cursor-not-allowed"
>

  {loading ? (

    <>
      <LoaderCircle
        size={22}
        className="animate-spin"
      />

      Analysing...

    </>

  ) : (

    <>
      <ScanSearch size={22} />

      Analyse for Scams
    </>

  )}

</button>


      {/* Privacy warning */}

      <div className="flex items-start gap-3
                      text-sm text-slate-500">

        <ShieldCheck size={20} className="shrink-0" />

        <p>
          Do not submit passwords, OTPs, banking
          credentials or confidential information.
          Future AI analysis may send submitted
          content to external AI services.
        </p>

      </div>

    </form>

  );
}

export default ScannerForm;
