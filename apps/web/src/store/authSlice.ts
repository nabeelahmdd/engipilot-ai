import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";

import { authService } from "@/services/auth.service";
import { normalizeApiError } from "@/services/apiClient";
import type { AuthCapabilities } from "@/types/auth.types";
import type { Profile } from "@/types/user.types";

interface AuthState {
  capabilities: AuthCapabilities | null;
  capabilityStatus: "idle" | "loading" | "succeeded" | "failed";
  capabilityError: string | null;
  user: Profile | null;
}

const initialState: AuthState = {
  capabilities: null, capabilityStatus: "idle", capabilityError: null, user: null,
};

export const fetchCapabilities = createAsyncThunk<
  AuthCapabilities, void, { state: { auth: AuthState } }
>("auth/fetchCapabilities", async (_, { signal }) => {
  try { return await authService.capabilities(signal); }
  catch (issue) { throw new Error(normalizeApiError(issue).message); }
}, {
  condition: (_, { getState }) => {
    const status = getState().auth.capabilityStatus;
    return status !== "loading" && status !== "succeeded";
  },
});

const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    setUser(state, action: { payload: Profile }) { state.user = action.payload; },
    clearUser(state) { state.user = null; },
  },
  extraReducers(builder) {
    builder.addCase(fetchCapabilities.pending, (state) => {
      state.capabilityStatus = "loading";
      state.capabilityError = null;
      state.capabilities = null;
    });
    builder.addCase(fetchCapabilities.fulfilled, (state, action) => {
      state.capabilityStatus = "succeeded";
      state.capabilities = action.payload;
    });
    builder.addCase(fetchCapabilities.rejected, (state, action) => {
      state.capabilityStatus = "failed";
      state.capabilityError = action.error.message ?? "Unable to load authentication options.";
    });
  },
});

export const { setUser, clearUser } = authSlice.actions;
export default authSlice.reducer;
