import React from "react";
import { Card } from "antd";

export default function Unauthorized() {
  return (
    <div className="page" style={{ maxWidth: 520 }}>
      <h1>Unauthorized</h1>
      <Card className="panel">
        You do not have permission to view this page.
      </Card>
    </div>
  );
}
