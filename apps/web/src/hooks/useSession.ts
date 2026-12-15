import { useAppDispatch } from "@/store/hooks";
import { clearUser, setUser } from "@/store/authSlice";
import { profileService } from "@/services/profile.service";
import { sessionService } from "@/services/session.service";
import type { LoginResult } from "@/services/auth.service";

export default function useSession() {
  const dispatch = useAppDispatch();
  return {
    async acceptLogin(result: LoginResult) {
      dispatch(clearUser());
      sessionService.acceptLogin(result);
      const version = sessionService.version();
      try {
        const profile = await profileService.me();
        if (sessionService.version() !== version) throw new Error("Session changed while signing in.");
        dispatch(setUser(profile));
        return profile;
      } catch (issue) {
        if (sessionService.version() === version) {
          sessionService.clear();
          dispatch(clearUser());
        }
        throw issue;
      }
    },
    async logout() {
      dispatch(clearUser());
      return sessionService.logout();
    },
  };
}
