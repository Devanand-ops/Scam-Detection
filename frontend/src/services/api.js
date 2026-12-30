
import axios from "axios";

const api = axios.create({

  baseURL: import.meta.env.VITE_API_BASE_URL
    || "http://127.0.0.1:8000",

  timeout: 120000,

  headers: {
    "Content-Type": "application/json"
  }

});


export async function checkBackendHealth(signal) {

  const response = await api.get("/health", {
    timeout: 5000,
    signal
  });

  return response.data;

}


export async function detectScam(requestData, signal) {

  const response = await api.post(
    "/api/detect",
    requestData,
    { signal }
  );

  return response.data;

}


export async function detectScamFromQr(file, targetType = "auto", signal) {

  const formData = new FormData();
  formData.append("file", file);
  formData.append("target_type", targetType || "auto");

  const response = await api.post(
    "/api/detect/qr",
    formData,
    {
      signal,
      headers: {
        "Content-Type": "multipart/form-data"
      }
    }
  );

  return response.data;

}


export async function adminLogin(credentials) {

  const response = await api.post(
    "/api/admin/login",
    credentials
  );

  return response.data;

}


export async function getAdminDashboard(token) {

  const response = await api.get(
    "/api/admin/dashboard",
    {
      headers: {
        Authorization: `Bearer ${token}`
      }
    }
  );

  return response.data;

}


export async function adminLogout(token) {

  const response = await api.post(
    "/api/admin/logout",
    {},
    {
      headers: {
        Authorization: `Bearer ${token}`
      }
    }
  );

  return response.data;

}


export async function uploadAndTrainDataset(token, file, mode = "append") {

  const formData = new FormData();
  formData.append("file", file);
  formData.append("mode", mode);

  const response = await api.post(
    "/api/admin/dataset/train",
    formData,
    {
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "multipart/form-data"
      }
    }
  );

  return response.data;

}


export function getApiError(error) {

  if (axios.isCancel(error)) {
    return "Analysis cancelled.";
  }

  if (
    error.code === "ECONNABORTED" ||
    error.code === "ETIMEDOUT"
  ) {
    return "Analysis timed out. Please try again.";
  }

  if (!error.response) {
    return "Cannot connect to the backend. Check whether FastAPI is running.";
  }

  switch (error.response.status) {

    case 400:
      return error.response.data?.detail || "Invalid input. Please check your content.";

    case 401:
      return error.response.data?.detail || "Invalid credentials or session expired.";

    case 404:
      return "Detection API endpoint was not found.";

    case 422:
      return "Input validation failed.";

    case 429:
      return "Too many requests. Please wait before trying again.";

    case 500:
      return "The detection engine encountered an internal error.";

    case 503:
      return error.response.data?.detail || "The detection service is temporarily unavailable.";

    default:
      return "Analysis failed. Please try again.";

  }

}


export default api;
