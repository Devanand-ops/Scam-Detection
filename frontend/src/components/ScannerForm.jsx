
import { useState, useRef } from "react";
import {
  ScanSearch,
  Trash2,
  AlertCircle,
  ShieldCheck,
  LoaderCircle,
  Upload,
  Image as ImageIcon
} from "lucide-react";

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
  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState("");
  const [ocrMode, setOcrMode] = useState("sms");
  const [error, setError] = useState("");
  const fileInputRef = useRef(null);

  const placeholders = {
    url: "https://example.com",
    sms: "Paste your suspicious SMS here...",
    email: "Paste the email body here...",
    text: "Paste your suspicious message here..."
  };

  const labels = {
    url: "Suspicious URL",
    sms: "SMS Message",
    email: "Email Body",
    text: "Suspicious Message"
  };

  function validateForm() {

    if (activeTab === "image") {
      if (!imageFile) {
        return "Please upload a screenshot image (PNG, JPG, WEBP, or BMP).";
      }
      if (imageFile.size > 10 * 1024 * 1024) {
        return "Image file cannot exceed 10 MB.";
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

    if (activeTab === "image") {
      onAnalyse({
        input_type: "image",
        file: imageFile,
        ocrMode
      });
      return;
    }

    const requestData = {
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

  function handleImageSelected(file) {
    if (!file) return;
    if (imagePreview) {
      URL.revokeObjectURL(imagePreview);
    }
    setImageFile(file);
    setImagePreview(URL.createObjectURL(file));
    setError("");
    onFormChange?.();
  }

  function handleClear() {

    if (loading) return;

    setContent("");
    setSender("");
    setSubject("");
    setImageFile(null);
    if (imagePreview) {
      URL.revokeObjectURL(imagePreview);
    }
    setImagePreview("");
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

      {activeTab === "image" ? (

        <div className="space-y-4">

          <div>

            <label
              htmlFor="ocr-mode"
              className="block text-slate-300 mb-2"
            >
              Screenshot Content Type
            </label>

            <select
              id="ocr-mode"
              value={ocrMode}
              disabled={loading}
              onChange={(e) => {
                setOcrMode(e.target.value);
                onFormChange?.();
              }}
              className={inputClass}
            >
              <option value="sms">SMS / Chat Screenshot</option>
              <option value="email">Email Screenshot</option>
              <option value="text">General Text / Notice Screenshot</option>
            </select>

          </div>

          <div>

            <span className="block text-slate-300 mb-2">
              Upload Screenshot Image
            </span>

            <input
              ref={fileInputRef}
              id="screenshot-file"
              type="file"
              accept="image/png,image/jpeg,image/webp,image/bmp"
              disabled={loading}
              onChange={(e) => handleImageSelected(e.target.files?.[0] || null)}
              className="hidden"
            />

            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                if (!loading) {
                  handleImageSelected(e.dataTransfer.files?.[0] || null);
                }
              }}
              onClick={() => {
                if (!loading) fileInputRef.current?.click();
              }}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => {
                if ((e.key === "Enter" || e.key === " ") && !loading) {
                  e.preventDefault();
                  fileInputRef.current?.click();
                }
              }}
              className="cursor-pointer bg-slate-950 border-2 border-dashed border-slate-700 hover:border-sky-400 rounded-2xl p-6 text-center transition"
            >
              {imagePreview ? (
                <div className="space-y-3">
                  <img
                    src={imagePreview}
                    alt="Uploaded screenshot preview"
                    className="max-h-64 mx-auto rounded-xl border border-slate-800 object-contain"
                  />
                  <p className="text-sm text-sky-400 font-medium break-all">
                    {imageFile?.name} ({Math.max(1, Math.round((imageFile?.size || 0) / 1024))} KB)
                  </p>
                  <p className="text-xs text-slate-400">
                    Click or drop another screenshot to replace
                  </p>
                </div>
              ) : (
                <div className="space-y-3 py-4">
                  <div className="bg-sky-500/10 w-14 h-14 rounded-2xl flex items-center justify-center mx-auto">
                    <ImageIcon size={28} className="text-sky-400" />
                  </div>
                  <p className="text-white font-medium">
                    Click to upload or drag &amp; drop a screenshot
                  </p>
                  <p className="text-xs text-slate-400">
                    Supports PNG, JPG, WEBP, or BMP up to 10 MB (OCR extracts the text automatically)
                  </p>
                  <span className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-800 text-sky-400 text-xs font-medium">
                    <Upload size={14} />
                    Choose Screenshot
                  </span>
                </div>
              )}
            </div>

          </div>

          <div className="flex justify-start mt-2">
            <button
              type="button"
              disabled={loading}
              onClick={handleClear}
              className="flex items-center gap-2 text-sm text-slate-400 hover:text-red-400 transition"
            >
              <Trash2 size={16} />
              Clear
            </button>
          </div>

        </div>

      ) : (

      <div>

        <label
          htmlFor="content"
          className="block text-slate-300 mb-2"
        >
          {labels[activeTab]}
        </label>

        {activeTab === "url" ? (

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

            {content.length}/10000 characters

          </span>

        </div>

      </div>

      )}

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
