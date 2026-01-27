import React, { useEffect, useState } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { Spin } from "antd";
import { useAuthStore } from "../store/auth";
import { getMyPermissions } from "../api/users";

export default function ProtectedRoute({ children, requiredPage }) {
  const location = useLocation();
  const accessToken = useAuthStore((s) => s.accessToken);
  const permissions = useAuthStore((s) => s.permissions);
  const setPermissions = useAuthStore((s) => s.setPermissions);

  const [loading, setLoading] = useState(true);
  const [hasAccess, setHasAccess] = useState(false);

  useEffect(() => {
    const run = async () => {
      if (!accessToken) {
        setHasAccess(false);
        setLoading(false);
        return;
      }

      try {
        const perms = permissions || (await getMyPermissions());
        if (!permissions) setPermissions(perms);
        setHasAccess(!requiredPage || perms.accessible_pages.includes(requiredPage));
      } catch (err) {
        setHasAccess(false);
      } finally {
        setLoading(false);
      }
    };

    run();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [accessToken, requiredPage]);

  if (!accessToken) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (loading) {
    return (
      <div className="page" style={{ display: "grid", placeItems: "center", minHeight: "60vh" }}>
        <Spin />
      </div>
    );
  }

  if (!hasAccess) {
    return <Navigate to="/unauthorized" replace />;
  }

  return children;
}
