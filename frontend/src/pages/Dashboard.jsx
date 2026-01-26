import React from "react";
import { Card, Col, Row, Tag } from "antd";

const stats = [
  { label: "Total Articles", value: 1240 },
  { label: "New", value: 46 },
  { label: "In Analysis", value: 112 },
  { label: "Reviewed", value: 835 },
  { label: "High Priority", value: 18 }
];

export default function Dashboard() {
  return (
    <div className="page">
      <h1>Operations Dashboard</h1>
      <Row gutter={[16, 16]}>
        {stats.map((stat) => (
          <Col span={4} key={stat.label}>
            <Card bordered style={{ background: "#0b1220", color: "#e5e7eb" }}>
              <div style={{ color: "#94a3b8" }}>{stat.label}</div>
              <div style={{ fontSize: 24, fontWeight: 700 }} className="mono">
                {stat.value}
              </div>
            </Card>
          </Col>
        ))}
      </Row>
      <div style={{ marginTop: 24 }}>
        <Card bordered style={{ background: "#0b1220", color: "#e5e7eb" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div>
              <div style={{ fontWeight: 600 }}>Connector Health</div>
              <div style={{ color: "#94a3b8" }}>Microsoft Defender, XSIAM, Splunk</div>
            </div>
            <Tag color="green">All Connected</Tag>
          </div>
        </Card>
      </div>
    </div>
  );
}
