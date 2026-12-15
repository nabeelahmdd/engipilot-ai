import { useEffect, useState } from "react";

import { API_BASE_URL } from "@/constants/app.constants";

import type { AuthCapabilities } from "@/types/auth.types";

export default function useAuthCapabilities() {
  const [capabilities, setCapabilities] = useState<AuthCapabilities | null>(
    null,
  );

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    async function loadCapabilities() {
      try {
        const response = await fetch(`${API_BASE_URL}/auth/capabilities`, {
          signal: controller.signal,
          cache: "no-store",
        });

        if (!response.ok) {
          throw new Error("Unable to load authentication methods.");
        }

        const data: AuthCapabilities = await response.json();

        if (!controller.signal.aborted) {
          setCapabilities(data);
        }
      } catch (issue) {
        if (!controller.signal.aborted) {
          setError(
            issue instanceof Error
              ? issue.message
              : "Unable to connect to the server.",
          );
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    void loadCapabilities();

    return () => controller.abort();
  }, []);

  return {
    capabilities,
    loading,
    error,
  };
}
