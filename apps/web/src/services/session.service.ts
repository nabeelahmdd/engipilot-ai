import { z } from "zod";

import { apiClient } from "@/services/apiClient";
import type { LoginResult } from "@/services/auth.service";

const refreshResponse = z.object({
  user_uuid: z.uuid(), session_uuid: z.uuid(), access_token: z.string().min(1),
  token_type: z.literal("bearer"), expires_in: z.number().int().positive(),
});

let accessToken: string | null = null;
let csrfToken: string | null = null;
let expiresAt = 0;
let generation = 0;
let inFlightRefresh: Promise<string> | null = null;
const listeners = new Set<() => void>();

function notify() { listeners.forEach((listener) => listener()); }

function setAccess(token: string, expiresIn: number) {
  accessToken = token;
  expiresAt = Date.now() + Math.max(0, expiresIn - 30) * 1000;
  notify();
}

export const sessionService = {
  subscribe(listener: () => void) {
    listeners.add(listener);
    return () => { listeners.delete(listener); };
  },
  hasSession() { return accessToken !== null && csrfToken !== null; },
  version() { return generation; },
  acceptLogin(result: LoginResult) {
    generation += 1;
    if (!result.csrf_token) {
      sessionService.clear();
      throw new Error("Browser session could not be established.");
    }
    csrfToken = result.csrf_token;
    setAccess(result.access_token, result.expires_in);
  },
  clear() {
    generation += 1;
    accessToken = null;
    csrfToken = null;
    expiresAt = 0;
    inFlightRefresh = null;
    notify();
  },
  async getValidAccessToken(): Promise<string> {
    if (!accessToken || !csrfToken) throw new Error("Sign in is required.");
    if (Date.now() < expiresAt) return accessToken;
    if (inFlightRefresh) return inFlightRefresh;
    const startedAt = generation;
    const csrf = csrfToken;
    let request: Promise<string> | null = null;
    request = (async () => {
      try {
        const { data } = await apiClient.post<unknown>("/auth/refresh", {}, {
          headers: { "X-CSRF-Token": csrf },
        });
        const result = refreshResponse.parse(data);
        if (generation !== startedAt) throw new Error("Session changed while refreshing.");
        setAccess(result.access_token, result.expires_in);
        return result.access_token;
      } catch (issue) {
        if (generation === startedAt) sessionService.clear();
        throw issue;
      } finally {
        if (inFlightRefresh === request) inFlightRefresh = null;
      }
    })();
    inFlightRefresh = request;
    return request;
  },
  async logout(): Promise<boolean> {
    const csrf = csrfToken;
    sessionService.clear();
    if (!csrf) return false;
    try {
      await apiClient.post("/auth/logout", {}, { headers: { "X-CSRF-Token": csrf } });
      return true;
    } catch {
      return false;
    }
  },
};
