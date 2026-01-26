import React from "react";
import { Button, Card, Input } from "antd";

export default function Login() {
  return (
    <div className="page" style={{ maxWidth: 420 }}>
      <h1>Login</h1>
      <Card bordered style={{ background: "#0b1220", color: "#e5e7eb" }}>
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <Input placeholder="Email" />
          <Input.Password placeholder="Password" />
          <Button type="primary">Sign In</Button>
        </div>
      </Card>
    </div>
  );
}
