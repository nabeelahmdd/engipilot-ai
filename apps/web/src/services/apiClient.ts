import axios from "axios";

import { API_BASE_URL } from "@/constants/app.constants";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  withCredentials: true,
  headers: { Accept: "application/json" },
});

export interface ApiError {
  status: number | null;
  message: string;
  requestId: string | null;
}

export function normalizeApiError(issue: unknown): ApiError {
  if (!axios.isAxiosError(issue)) {
    return { status: null, message: "An unexpected error occurred.", requestId: null };
  }
  const status = issue.response?.status ?? null;
  const requestId = issue.response?.headers?.["x-request-id"] ?? null;
  let message = "The request could not be completed. Please try again.";
  if (status === null) message = "Unable to reach the server. Check your connection and retry.";
  else if (status === 401) message = "The credentials or code were not accepted.";
  else if (status === 403) message = "This action is unavailable for this account.";
  else if (status === 404) message = "This feature is currently unavailable.";
  else if (status === 409) message = "This account may already exist. Try signing in or recovering access.";
  else if (status === 422) message = "Please review the entered details.";
  else if (status === 429) message = "Too many attempts. Wait before trying again.";
  else if (status >= 500) message = "The service is unavailable. Please try again later.";
  return { status, message, requestId: typeof requestId === "string" ? requestId : null };
}
