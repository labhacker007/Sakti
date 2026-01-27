import React from "react";
import { Button, Card, Form, Input, message } from "antd";
import { useNavigate } from "react-router-dom";
import { login as loginApi } from "../api/auth";
import { useAuthStore } from "../store/auth";

export default function Login() {
  const navigate = useNavigate();
  const setAuth = useAuthStore((s) => s.setAuth);

  const onFinish = async (values) => {
    try {
      const data = await loginApi(values.email, values.password, values.otp || null);
      setAuth(data.user, data.access_token, data.refresh_token);
      message.success("Signed in");
      navigate("/dashboard");
    } catch (err) {
      message.error(err?.response?.data?.detail || "Login failed");
    }
  };

  return (
    <div className="page" style={{ maxWidth: 420 }}>
      <h1>Login</h1>
      <Card bordered className="panel">
        <Form layout="vertical" onFinish={onFinish}>
          <Form.Item
            label="Email"
            name="email"
            rules={[{ required: true, message: "Email required" }]}
          >
            <Input placeholder="admin@sakti.local" />
          </Form.Item>
          <Form.Item
            label="Password"
            name="password"
            rules={[{ required: true, message: "Password required" }]}
          >
            <Input.Password placeholder="Password" />
          </Form.Item>
          <Form.Item label="OTP (if enabled)" name="otp">
            <Input placeholder="123456" />
          </Form.Item>
          <Button type="primary" htmlType="submit" block>
            Sign In
          </Button>
        </Form>
      </Card>
    </div>
  );
}
