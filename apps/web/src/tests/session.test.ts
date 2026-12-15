import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("@/services/apiClient", () => ({
  apiClient: { post: vi.fn() },
}));

import { apiClient } from "@/services/apiClient";
import { sessionService } from "@/services/session.service";

const post = vi.mocked(apiClient.post);
const login = {
  user_uuid: "00000000-0000-4000-8000-000000000001",
  session_uuid: "00000000-0000-4000-8000-000000000002",
  access_token: "test-access",
  token_type: "bearer" as const,
  expires_in: 1,
  csrf_token: "test-csrf",
};

afterEach(() => { sessionService.clear(); post.mockReset(); });

describe("in-memory session", () => {
  it("requires CSRF proof before accepting browser credentials", () => {
    expect(() => sessionService.acceptLogin({ ...login, csrf_token: null })).toThrow();
    expect(sessionService.hasSession()).toBe(false);
  });

  it("shares one refresh for concurrent requests", async () => {
    sessionService.acceptLogin(login);
    post.mockResolvedValue({ data: {
      user_uuid: login.user_uuid, session_uuid: login.session_uuid,
      access_token: "next-access", token_type: "bearer", expires_in: 600,
    } });
    const [one, two] = await Promise.all([
      sessionService.getValidAccessToken(), sessionService.getValidAccessToken(),
    ]);
    expect([one, two]).toEqual(["next-access", "next-access"]);
    expect(post).toHaveBeenCalledTimes(1);
  });

  it("cannot restore an old refresh after local logout", async () => {
    sessionService.acceptLogin(login);
    let finish!: (value: unknown) => void;
    post.mockImplementationOnce(() => new Promise((resolve) => { finish = resolve; }));
    const pending = sessionService.getValidAccessToken();
    sessionService.clear();
    finish({ data: {
      user_uuid: login.user_uuid, session_uuid: login.session_uuid,
      access_token: "stale-access", token_type: "bearer", expires_in: 600,
    } });
    await expect(pending).rejects.toThrow("Session changed");
    expect(sessionService.hasSession()).toBe(false);
  });
});
