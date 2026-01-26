import React, { useState } from "react";
import { Button, Drawer, Input, Space } from "antd";

export default function Chatbot() {
  const [open, setOpen] = useState(false);
  const [message, setMessage] = useState("");

  return (
    <>
      <Button
        type="primary"
        style={{
          position: "fixed",
          bottom: 24,
          right: 24,
          background: "#22d3ee",
          color: "#0f172a",
          fontWeight: 600
        }}
        onClick={() => setOpen(true)}
      >
        Ask Sakti
      </Button>
      <Drawer
        title="Sakti Assistant"
        placement="right"
        open={open}
        onClose={() => setOpen(false)}
        width={420}
      >
        <Space direction="vertical" style={{ width: "100%" }}>
          <div style={{ color: "#94a3b8" }}>
            Ask about IOCs, TTPs, or generate a hunt query.
          </div>
          <Input.TextArea
            rows={4}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Summarize recent RDP brute force campaigns..."
          />
          <Button type="primary" onClick={() => setMessage("")}>Send</Button>
        </Space>
      </Drawer>
    </>
  );
}
