import { useEffect } from "react";
import { fetchCapabilities } from "@/store/authSlice";
import { useAppDispatch, useAppSelector } from "@/store/hooks";

export default function useAuthCapabilities() {
  const dispatch = useAppDispatch();
  const { capabilities, capabilityStatus, capabilityError } = useAppSelector((state) => state.auth);

  useEffect(() => {
    if (capabilityStatus === "idle") void dispatch(fetchCapabilities());
  }, [dispatch, capabilityStatus]);

  return {
    capabilities,
    loading: capabilityStatus === "idle" || capabilityStatus === "loading",
    error: capabilityError,
    retry: () => { void dispatch(fetchCapabilities()); },
  };
}
