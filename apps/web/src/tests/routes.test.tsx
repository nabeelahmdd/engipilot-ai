// @vitest-environment jsdom
import { configureStore } from "@reduxjs/toolkit";
import { render, screen } from "@testing-library/react";
import { Provider } from "react-redux";
import { MemoryRouter, Route, Routes } from "react-router";
import { describe, expect, it } from "vitest";

import authReducer from "@/store/authSlice";
import ProtectedRoute from "@/routes/ProtectedRoute";

describe("protected navigation", () => {
  it("redirects a guest from an account route", async () => {
    const store = configureStore({ reducer: { auth: authReducer } });
    render(
      <Provider store={store}>
        <MemoryRouter initialEntries={["/account/profile"]}>
          <Routes>
            <Route path="/sign-in" element={<p>Sign in required</p>} />
            <Route element={<ProtectedRoute />}>
              <Route path="/account/profile" element={<p>Private profile</p>} />
            </Route>
          </Routes>
        </MemoryRouter>
      </Provider>,
    );
    expect(await screen.findByText("Sign in required")).toBeTruthy();
    expect(screen.queryByText("Private profile")).toBeNull();
  });
});
