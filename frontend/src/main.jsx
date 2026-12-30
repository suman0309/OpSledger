
import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

const navigation = [
  ["overview", "Overview"],
  ["support", "AI Support"],
  ["orders", "Orders"],
  ["approvals", "Refund approvals"],
  ["system", "System controls"],
];

function App() {
  const [page, setPage] = useState("overview");
  const [orders, setOrders] = useState([]);
  const [conversationId] = useState(() => crypto.randomUUID());
  const [messages, setMessages] = useState([]);
  const [message, setMessage] = useState("");
  const [orderId, setOrderId] = useState("ORD-1001");
  const [eligibility, setEligibility] = useState(null);
  const [approval, setApproval] = useState(null);
  const [chaos, setChaos] = useState(false);
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState("");
  const [recovery, setRecovery] = useState(null);

  async function request(path, options = {}) {
    const response = await fetch(`${API}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(data.detail || `Request failed (${response.status})`);
    }

    return data;
  }

  async function refreshOrders() {
    try {
      const data = await request("/api/orders");
      setOrders(Array.isArray(data) ? data : data.orders || []);
    } catch (error) {
      setNotice(`Orders: ${error.message}`);
    }
  }

  async function refreshChaos() {
    try {
      const data = await request("/api/agent/chaos");
      setChaos(data.chaos_mode);
    } catch (error) {
      setNotice(`Chaos status: ${error.message}`);
    }
  }

  useEffect(() => {
    refreshOrders();
    refreshChaos();
  }, []);

  async function checkEligibility() {
    setLoading(true);
    setNotice("");
    try {
      const data = await request("/api/eligibility", {
        method: "POST",
        body: JSON.stringify({ order_id: orderId }),
      });
      setEligibility(data);
    } catch (error) {
      setNotice(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function sendMessage(text = message) {
    if (!text.trim() || loading) return;

    const userMessage = text.trim();
    setMessages((old) => [...old, { role: "user", content: userMessage }]);
    setMessage("");
    setLoading(true);

    try {
      const data = await request("/api/agent/chat", {
        method: "POST",
        body: JSON.stringify({
          conversation_id: conversationId,
          message: userMessage,
        }),
      });

      setMessages((old) => [
        ...old,
        { role: "assistant", content: data.reply },
      ]);
    } catch (error) {
      setMessages((old) => [
        ...old,
        { role: "assistant", content: `Error: ${error.message}` },
      ]);
    } finally {
      setLoading(false);
    }
  }

  async function prepareRefund() {
    setLoading(true);
    setNotice("");

    try {
      const data = await request("/api/agent/refunds/prepare", {
        method: "POST",
        body: JSON.stringify({ order_id: orderId }),
      });
      setApproval(data);
    } catch (error) {
      setNotice(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function confirmRefund() {
    if (!approval) return;

    setLoading(true);
    try {
      const data = await request("/api/agent/refunds/confirm", {
        method: "POST",
        body: JSON.stringify({
          order_id: approval.order_id,
          approval_id: approval.approval_id,
          idempotency_key: approval.idempotency_key,
          confirmed: true,
        }),
      });

      setNotice(
        `Refund ${data.refund_id} completed. Amount: ₹${(
          data.amount_paise / 100
        ).toFixed(2)}`
      );
      setApproval(null);
      await refreshOrders();
    } catch (error) {
      setNotice(error.message);
    } finally {
      setLoading(false);
    }
  }

  async function toggleChaos() {
    try {
      const data = await request("/api/agent/chaos", {
        method: "POST",
        body: JSON.stringify({ enabled: !chaos }),
      });
      setChaos(data.chaos_mode);
    } catch (error) {
      setNotice(error.message);
    }
  }

  async function runRecovery() {
    setLoading(true);
    try {
      const data = await request(
        "/api/agent/chaos/recover/ORD-1003",
        { method: "POST" }
      );
      setRecovery(data);
      await refreshOrders();
    } catch (error) {
      setNotice(error.message);
    } finally {
      setLoading(false);
    }
  }

  const totalValue = orders.reduce(
    (sum, order) => sum + (order.amount_paise || 0),
    0
  );

  function money(value) {
    return `₹${(Number(value || 0) / 100).toLocaleString("en-IN", {
      minimumFractionDigits: 2,
    })}`;
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">O</div>
          <div>
            <strong>OpsLedger</strong>
            <small>OPERATIONS PLATFORM</small>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav>
          {navigation.map(([id, label]) => (
            <button
              key={id}
              className={`nav-item ${page === id ? "active" : ""}`}
              onClick={() => setPage(id)}
            >
              {label}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <span className={`status-dot ${chaos ? "warning" : ""}`} />
          {chaos ? "Chaos Mode enabled" : "System operational"}
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <div className="eyebrow">OPERATIONS / WORKSPACE</div>
            <h1>
              {navigation.find(([id]) => id === page)?.[1]}
            </h1>
          </div>
          <div className="topbar-right">
            <span className="environment">DEVELOPMENT</span>
            <span className="user-avatar">OL</span>
          </div>
        </header>

        {notice && (
          <div className="notice" role="status">
            {notice}
            <button className="dismiss" onClick={() => setNotice("")}>
              ×
            </button>
          </div>
        )}

        {page === "overview" && (
          <>
            <section className="welcome">
              <div>
                <h2>Operations overview</h2>
                <p>
                  Monitor customer orders, refund operations and support
                  activity from one workspace.
                </p>
              </div>
              <button onClick={refreshOrders} className="button secondary">
                Refresh data
              </button>
            </section>

            <section className="metrics">
              <Metric label="Total orders" value={orders.length} />
              <Metric
                label="Total order value"
                value={money(totalValue)}
              />
              <Metric
                label="Delivered orders"
                value={orders.filter((o) => o.delivered).length}
              />
              <Metric
                label="System mode"
                value={chaos ? "Chaos" : "Normal"}
              />
            </section>

            <section className="panel">
              <div className="section-heading">
                <div>
                  <h2>Recent orders</h2>
                  <p>Latest records from the operations database.</p>
                </div>
                <button
                  className="button secondary"
                  onClick={() => setPage("orders")}
                >
                  View all orders
                </button>
              </div>
              <OrderTable orders={orders.slice(0, 6)} money={money} />
            </section>
          </>
        )}

        {page === "support" && (
          <section className="panel support-panel">
            <div className="section-heading">
              <div>
                <h2>AI customer support</h2>
                <p>
                  Ask about orders, policies and refund eligibility.
                </p>
              </div>
              <span className="environment">GROQ AGENT</span>
            </div>

            <div className="presets">
              {[
                "Look up order ORD-1002",
                "Explain the refund policy",
                "Check eligibility for ORD-1001",
              ].map((text) => (
                <button
                  className="preset"
                  key={text}
                  onClick={() => sendMessage(text)}
                  disabled={loading}
                >
                  {text}
                </button>
              ))}
            </div>

            <div className="chat-history">
              {messages.length === 0 && (
                <div className="empty-chat">
                  <h3>How can I help?</h3>
                  <p>
                    Ask a question about an order or an operational policy.
                  </p>
                </div>
              )}

              {messages.map((item, index) => (
                <div
                  key={index}
                  className={`message ${item.role}`}
                >
                  <span className="message-label">
                    {item.role === "user" ? "YOU" : "OPSLEDGER"}
                  </span>
                  <p>{item.content}</p>
                </div>
              ))}

              {loading && <p className="loading-text">Agent is working…</p>}
            </div>

            <form
              className="chat-input"
              onSubmit={(e) => {
                e.preventDefault();
                sendMessage();
              }}
            >
              <input
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                placeholder="Ask OpsLedger something..."
              />
              <button className="button primary" disabled={loading}>
                Send
              </button>
            </form>
          </section>
        )}

        {page === "orders" && (
          <section className="panel">
            <div className="section-heading">
              <div>
                <h2>Order register</h2>
                <p>Read-only order records.</p>
              </div>
              <button className="button secondary" onClick={refreshOrders}>
                Refresh
              </button>
            </div>

            <OrderTable orders={orders} money={money} />
          </section>
        )}

        {page === "approvals" && (
          <>
            <section className="panel">
              <h2>Refund eligibility and approval</h2>
              <p className="muted">
                Check eligibility before preparing a refund request.
              </p>

              <div className="form-row">
                <input
                  value={orderId}
                  onChange={(e) => setOrderId(e.target.value)}
                  placeholder="Enter order ID"
                />
                <button
                  className="button secondary"
                  onClick={checkEligibility}
                  disabled={loading}
                >
                  Check eligibility
                </button>
                <button
                  className="button primary"
                  onClick={prepareRefund}
                  disabled={loading}
                >
                  Prepare refund
                </button>
              </div>

              {eligibility && (
                <pre className="result">
                  {JSON.stringify(eligibility, null, 2)}
                </pre>
              )}
            </section>

            {approval && (
              <section className="approval-card">
                <div className="approval-heading">
                  <h2>Confirm refund</h2>
                  <span className="pending-tag">PENDING</span>
                </div>
                <p>
                  Review this refund request before confirming the operation.
                </p>
                <dl>
                  <div>
                    <dt>Order</dt>
                    <dd>{approval.order_id}</dd>
                  </div>
                  <div>
                    <dt>Refund amount</dt>
                    <dd>{money(approval.amount_paise)}</dd>
                  </div>
                  <div>
                    <dt>Approval ID</dt>
                    <dd>{approval.approval_id}</dd>
                  </div>
                </dl>
                <div className="approval-actions">
                  <button
                    className="button secondary"
                    onClick={() => setApproval(null)}
                  >
                    Cancel
                  </button>
                  <button
                    className="button primary"
                    onClick={confirmRefund}
                    disabled={loading}
                  >
                    Confirm refund
                  </button>
                </div>
              </section>
            )}
          </>
        )}

        {page === "system" && (
          <>
            <section className="panel">
              <div className="section-heading">
                <div>
                  <h2>Chaos engineering controls</h2>
                  <p>
                    Enable deterministic failure simulations for testing.
                  </p>
                </div>
                <span className={`mode-tag ${chaos ? "enabled" : ""}`}>
                  {chaos ? "ENABLED" : "DISABLED"}
                </span>
              </div>

              <div className="control-row">
                <div>
                  <strong>Chaos Mode</strong>
                  <p className="muted">
                    Controls simulated service failures.
                  </p>
                </div>
                <button
                  className={`button ${chaos ? "secondary" : "primary"}`}
                  onClick={toggleChaos}
                >
                  {chaos ? "Disable Chaos" : "Enable Chaos"}
                </button>
              </div>
            </section>

            <section className="panel">
              <h2>Recovery scenario</h2>
              <p className="muted">
                Test the simulated shipment cancellation and refund timeout
                for ORD-1003.
              </p>
              <button
                className="button primary"
                onClick={runRecovery}
                disabled={loading || !chaos}
              >
                Run recovery test
              </button>

              {!chaos && (
                <p className="muted">
                  Enable Chaos Mode before running this scenario.
                </p>
              )}

              {recovery && (
                <pre className="result">
                  {JSON.stringify(recovery, null, 2)}
                </pre>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  );
}

function Metric({ label, value }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

function OrderTable({ orders, money }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Order ID</th>
            <th>Item</th>
            <th>Amount</th>
            <th>Delivery</th>
            <th>Refund</th>
          </tr>
        </thead>
        <tbody>
          {orders.map((order) => (
            <tr key={order.id}>
              <td className="order-id">{order.id}</td>
              <td>{order.item}</td>
              <td>{money(order.amount_paise)}</td>
              <td>
                <span className="table-status">
                  {order.delivered ? "Delivered" : "In transit"}
                </span>
              </td>
              <td>{order.refund_status || "—"}</td>
            </tr>
          ))}
          {orders.length === 0 && (
            <tr>
              <td colSpan="5" className="empty-cell">
                No order records available.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
