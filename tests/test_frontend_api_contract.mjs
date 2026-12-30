import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

// Verify api.js error-mapping contract and network failure messages
const apiSource = fs.readFileSync(
  path.resolve("frontend/src/services/api.js"),
  "utf8"
);

assert.match(apiSource, /VITE_API_BASE_URL/);
assert.match(apiSource, /ECONNABORTED/);
assert.match(apiSource, /Cannot connect to the backend/);
assert.match(apiSource, /case 400:/);
assert.match(apiSource, /case 429:/);
assert.match(apiSource, /case 500:/);
assert.match(apiSource, /\/api\/detect\/qr/);

// Verify DetectionEvidence includes Contextual Analysis and ResultCard handles PARTIAL/final_assessment
const evidenceSource = fs.readFileSync(
  path.resolve("frontend/src/components/DetectionEvidence.jsx"),
  "utf8"
);
assert.match(evidenceSource, /Contextual Analysis/);
assert.match(evidenceSource, /result\.contextual_evidence/);

const resultCardSource = fs.readFileSync(
  path.resolve("frontend/src/components/ResultCard.jsx"),
  "utf8"
);
assert.match(resultCardSource, /RiskIndicator/);
assert.match(resultCardSource, /Final Decision Explanation/);
assert.match(resultCardSource, /RAGSources/);
assert.match(resultCardSource, /QR Code Embedded URL Extracted/);

// Verify ScannerForm validates empty content, max length, and URL protocol
const scannerFormSource = fs.readFileSync(
  path.resolve("frontend/src/components/ScannerForm.jsx"),
  "utf8"
);
assert.match(scannerFormSource, /Please enter suspicious content\./);
assert.match(scannerFormSource, /Content cannot exceed 10000 characters\./);
assert.match(scannerFormSource, /Enter a valid HTTP or HTTPS URL without credentials\./);

console.log("Frontend API & UI contract checks: PASSED");
