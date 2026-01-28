import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Alert,
  Button,
  Card,
  Form,
  Input,
  Modal,
  Select,
  Space,
  Table,
  Tabs,
  Tag,
  Typography,
  message
} from "antd";
import { PlusOutlined, ReloadOutlined, SafetyCertificateOutlined, ToolOutlined } from "@ant-design/icons";

import { fetchAdminSettings, fetchAdminStats, fetchGenaiStatus, fetchRbacMatrix } from "../api/admin";
import { createConnector, listConnectors, testConnector } from "../api/connectors";
import { createUser, listUsers, updateUser } from "../api/users";

const { Text } = Typography;

const ROLE_OPTIONS = ["ADMIN", "EXECUTIVE", "MANAGER", "TI", "TH", "IR", "VIEWER"].map((r) => ({
  value: r,
  label: r
}));

export default function Admin() {
  const [activeTab, setActiveTab] = useState("overview");

  const [stats, setStats] = useState(null);
  const [settings, setSettings] = useState(null);
  const [genai, setGenai] = useState(null);
  const [rbac, setRbac] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Users
  const [users, setUsers] = useState([]);
  const [usersLoading, setUsersLoading] = useState(false);
  const [createUserOpen, setCreateUserOpen] = useState(false);
  const [createUserForm] = Form.useForm();

  // Connectors
  const [connectors, setConnectors] = useState([]);
  const [connectorsLoading, setConnectorsLoading] = useState(false);
  const [createConnectorOpen, setCreateConnectorOpen] = useState(false);
  const [createConnectorForm] = Form.useForm();

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, cfg, g, r] = await Promise.all([
        fetchAdminStats(),
        fetchAdminSettings(),
        fetchGenaiStatus(),
        fetchRbacMatrix()
      ]);
      setStats(s);
      setSettings(cfg);
      setGenai(g);
      setRbac(r);
    } catch (e) {
      setError(e?.response?.data?.detail || "Failed to load admin data");
    } finally {
      setLoading(false);
    }
  }, []);

  const loadUsers = useCallback(async () => {
    setUsersLoading(true);
    try {
      const data = await listUsers();
      setUsers(data.users || []);
    } finally {
      setUsersLoading(false);
    }
  }, []);

  const loadConnectors = useCallback(async () => {
    setConnectorsLoading(true);
    try {
      const data = await listConnectors({ include_inactive: true, limit: 200, offset: 0 });
      setConnectors(data.items || []);
    } finally {
      setConnectorsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  useEffect(() => {
    if (activeTab === "users") loadUsers();
    if (activeTab === "connectors") loadConnectors();
  }, [activeTab, loadUsers, loadConnectors]);

  const statTiles = useMemo(() => {
    if (!stats) return [];
    return [
      { key: "users", label: "Users", value: stats.users ?? 0 },
      { key: "feed_sources", label: "Feed Sources", value: stats.feed_sources ?? 0 },
      { key: "articles", label: "Articles", value: stats.articles ?? 0 },
      { key: "hunts", label: "Hunts", value: stats.hunts ?? 0 },
      { key: "connectors", label: "Active Connectors", value: stats.active_connectors ?? 0 },
      { key: "reports", label: "Reports", value: stats.reports ?? 0 }
    ];
  }, [stats]);

  const usersColumns = [
    { title: "ID", dataIndex: "id", width: 70, render: (v) => <Tag>#{v}</Tag> },
    { title: "Username", dataIndex: "username", width: 160 },
    { title: "Email", dataIndex: "email" },
    {
      title: "Role",
      dataIndex: "role",
      width: 140,
      render: (v, r) => (
        <Select
          value={v}
          style={{ width: 120 }}
          options={ROLE_OPTIONS}
          onChange={async (role) => {
            await updateUser(r.id, { role });
            message.success("Role updated");
            await loadUsers();
          }}
        />
      )
    },
    {
      title: "Active",
      dataIndex: "is_active",
      width: 120,
      render: (v, r) => (
        <Button
          size="small"
          onClick={async () => {
            await updateUser(r.id, { is_active: !v });
            message.success("Updated");
            await loadUsers();
          }}
        >
          {v ? "Disable" : "Enable"}
        </Button>
      )
    }
  ];

  const connectorsColumns = [
    { title: "ID", dataIndex: "id", width: 70, render: (v) => <Tag>#{v}</Tag> },
    { title: "Name", dataIndex: "name" },
    { title: "Type", dataIndex: "connector_type", width: 160, render: (v) => <Tag>{v}</Tag> },
    {
      title: "Status",
      width: 140,
      render: (_, r) => (
        <Tag color={!r.is_active ? "default" : r.last_test_status === "CONNECTED" ? "green" : r.last_test_status === "ERROR" ? "red" : "gold"}>
          {!r.is_active ? "DISABLED" : r.last_test_status || "UNKNOWN"}
        </Tag>
      )
    },
    {
      title: "Actions",
      width: 140,
      render: (_, r) => (
        <Space>
          <Button
            size="small"
            onClick={async () => {
              const res = await testConnector(r.id);
              message.info(res.message);
              await loadConnectors();
            }}
          >
            Test
          </Button>
        </Space>
      )
    }
  ];

  return (
    <div className="page">
      <div className="page-header">
        <div>
          <h1>Admin</h1>
          <div className="page-subtitle">System administration, RBAC, connectors, and AI configuration.</div>
        </div>
        <Space>
          <Button icon={<ReloadOutlined />} loading={loading} onClick={loadOverview}>
            Refresh
          </Button>
        </Space>
      </div>

      {error ? (
        <Alert type="error" showIcon message="Failed to load" description={error} style={{ marginBottom: 12 }} />
      ) : null}

      <Tabs
        activeKey={activeTab}
        onChange={setActiveTab}
        items={[
          {
            key: "overview",
            label: "Overview",
            children: (
              <>
                <div className="tile-row">
                  {statTiles.map((t) => (
                    <Card key={t.key} className="tile">
                      <div className="tile-label">{t.label}</div>
                      <div className="tile-value">{t.value}</div>
                    </Card>
                  ))}
                </div>

                <div className="panel" style={{ marginTop: 12 }}>
                  <Space size={20} wrap>
                    <Space>
                      <SafetyCertificateOutlined />
                      <Text strong>Auth</Text>
                      <Tag>{settings?.authentication?.saml_sso || "DISABLED"}</Tag>
                      <Tag>{settings?.authentication?.mfa_otp || "DISABLED"}</Tag>
                    </Space>
                    <Space>
                      <ToolOutlined />
                      <Text strong>GenAI</Text>
                      <Tag>{genai?.provider || "-"}</Tag>
                      <Tag color={genai?.ollama?.configured ? "green" : "default"}>Ollama</Tag>
                    </Space>
                  </Space>
                </div>
              </>
            )
          },
          {
            key: "users",
            label: "Users",
            children: (
              <div className="panel">
                <div className="table-toolbar" style={{ justifyContent: "space-between" }}>
                  <Text type="secondary">Manage users and roles.</Text>
                  <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateUserOpen(true)}>
                    Create User
                  </Button>
                </div>
                <Table rowKey="id" columns={usersColumns} dataSource={users} loading={usersLoading} pagination={false} />

                <Modal
                  title="Create User"
                  open={createUserOpen}
                  onCancel={() => {
                    setCreateUserOpen(false);
                    createUserForm.resetFields();
                  }}
                  onOk={async () => {
                    const values = await createUserForm.validateFields();
                    await createUser(values);
                    message.success("User created");
                    setCreateUserOpen(false);
                    createUserForm.resetFields();
                    await loadUsers();
                    await loadOverview();
                  }}
                >
                  <Form form={createUserForm} layout="vertical" initialValues={{ role: "VIEWER", is_active: true }}>
                    <Form.Item name="email" label="Email" rules={[{ required: true }]}>
                      <Input />
                    </Form.Item>
                    <Form.Item name="username" label="Username" rules={[{ required: true }]}>
                      <Input />
                    </Form.Item>
                    <Form.Item name="full_name" label="Full Name" rules={[{ required: true }]}>
                      <Input />
                    </Form.Item>
                    <Form.Item name="role" label="Role" rules={[{ required: true }]}>
                      <Select options={ROLE_OPTIONS} />
                    </Form.Item>
                    <Form.Item
                      name="password"
                      label="Password (min 12 chars)"
                      rules={[{ required: true, min: 12 }]}
                    >
                      <Input.Password />
                    </Form.Item>
                  </Form>
                </Modal>
              </div>
            )
          },
          {
            key: "connectors",
            label: "Connectors",
            children: (
              <div className="panel">
                <div className="table-toolbar" style={{ justifyContent: "space-between" }}>
                  <Text type="secondary">Configure platform connectors (credentials are masked in UI).</Text>
                  <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateConnectorOpen(true)}>
                    Add Connector
                  </Button>
                </div>
                <Table
                  rowKey="id"
                  columns={connectorsColumns}
                  dataSource={connectors}
                  loading={connectorsLoading}
                  pagination={false}
                />

                <Modal
                  title="Create Connector"
                  open={createConnectorOpen}
                  onCancel={() => {
                    setCreateConnectorOpen(false);
                    createConnectorForm.resetFields();
                  }}
                  onOk={async () => {
                    const values = await createConnectorForm.validateFields();
                    const cfg = values.config_json ? JSON.parse(values.config_json) : {};
                    await createConnector({
                      name: values.name,
                      connector_type: values.connector_type,
                      config: cfg,
                      is_active: true
                    });
                    message.success("Connector created");
                    setCreateConnectorOpen(false);
                    createConnectorForm.resetFields();
                    await Promise.all([loadConnectors(), loadOverview()]);
                  }}
                >
                  <Form form={createConnectorForm} layout="vertical" initialValues={{ connector_type: "defender" }}>
                    <Form.Item name="name" label="Name" rules={[{ required: true }]}>
                      <Input placeholder="Microsoft Defender" />
                    </Form.Item>
                    <Form.Item name="connector_type" label="Type" rules={[{ required: true }]}>
                      <Select options={PLATFORM_OPTIONS.map((p) => ({ value: p.value, label: p.label }))} />
                    </Form.Item>
                    <Form.Item
                      name="config_json"
                      label="Config JSON"
                      tooltip="Paste connector config as JSON. Secrets are stored as-is; UI masks common keys."
                    >
                      <Input.TextArea autoSize={{ minRows: 6, maxRows: 12 }} placeholder='{"tenant_id":"...","client_id":"...","client_secret":"..."}' />
                    </Form.Item>
                  </Form>
                </Modal>
              </div>
            )
          },
          {
            key: "rbac",
            label: "RBAC",
            children: (
              <div className="panel">
                <Alert
                  type="info"
                  showIcon
                  message="RBAC is currently static"
                  description="This view shows the effective role->page and role->API permission mappings used by Sakti."
                  style={{ marginBottom: 12 }}
                />
                <Card size="small" title="Role Pages" style={{ marginBottom: 12 }}>
                  <pre style={{ margin: 0, whiteSpace: "pre-wrap" }}>
                    {JSON.stringify(rbac?.role_pages || {}, null, 2)}
                  </pre>
                </Card>
                <Card size="small" title="Role API Permissions">
                  <pre style={{ margin: 0, whiteSpace: "pre-wrap" }}>
                    {JSON.stringify(rbac?.role_api_permissions || {}, null, 2)}
                  </pre>
                </Card>
              </div>
            )
          }
        ]}
      />

      <Drawer
        open={false}
        onClose={() => {}}
        width={600}
        title="(Reserved)"
      />
    </div>
  );
}

const PLATFORM_OPTIONS = [
  { value: "defender", label: "Defender" },
  { value: "sentinel", label: "Sentinel" },
  { value: "splunk", label: "Splunk" },
  { value: "xsiam", label: "XSIAM" },
  { value: "wiz", label: "Wiz" }
];

