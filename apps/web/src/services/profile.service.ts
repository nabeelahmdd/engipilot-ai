import { z } from "zod";
import axios from "axios";

import { apiClient } from "@/services/apiClient";
import { sessionService } from "@/services/session.service";
import type { Profile } from "@/types/user.types";

const profileResponse = z.object({
  user_uuid: z.uuid(), email: z.email().nullable(), mobile: z.string().nullable(),
  first_name: z.string().nullable(), last_name: z.string().nullable(),
  is_email_verified: z.boolean(), is_mobile_verified: z.boolean(), is_staff: z.boolean(),
});

function rejectExpiredSession(issue: unknown): never {
  if (axios.isAxiosError(issue) && issue.response?.status === 401) sessionService.clear();
  throw issue;
}

export const profileService = {
  async me(signal?: AbortSignal): Promise<Profile> {
    const token = await sessionService.getValidAccessToken();
    try {
      const { data } = await apiClient.get<unknown>("/auth/me", {
        signal, headers: { Authorization: `Bearer ${token}` },
      });
      return profileResponse.parse(data);
    } catch (issue) { return rejectExpiredSession(issue); }
  },
  async update(values: { first_name: string | null; last_name: string | null }): Promise<Profile> {
    const token = await sessionService.getValidAccessToken();
    try {
      const { data } = await apiClient.patch<unknown>("/auth/me", values, {
        headers: { Authorization: `Bearer ${token}` },
      });
      return profileResponse.parse(data);
    } catch (issue) { return rejectExpiredSession(issue); }
  },
  async changePassword(values: { current_password: string; new_password: string; confirm_password: string }): Promise<void> {
    const token = await sessionService.getValidAccessToken();
    try {
      await apiClient.post("/auth/change-password", values, {
        headers: { Authorization: `Bearer ${token}` },
      });
      sessionService.clear();
    } catch (issue) { return rejectExpiredSession(issue); }
  },
};
