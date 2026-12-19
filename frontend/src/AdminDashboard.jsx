
import React, { useEffect, useState } from "react";
import "./Admin.css";

const API_URL = "https://smart-xerox-system-s1td.onrender.com";

function AdminDashboard({ token, onLogout }) {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [downloadingOrder, setDownloadingOrder] = useState(null);

  // FETCH ALL ORDERS
  const fetchOrders = async () => {
    try {
      setLoading(true);
      setError("");

      const response = await fetch(`${API_URL}/admin/orders`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (response.status === 401) {
        onLogout();
        return;
      }

      if (!response.ok) {
        throw new Error("Unable to load orders");
      }

      const data = await response.json();
      setOrders(data);

    } catch (err) {
      setError(err.message);

    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOrders();
  }, []);

  // UPDATE ORDER STATUS
  const updateStatus = async (orderId, status) => {
    try {
      const response = await fetch(
        `${API_URL}/admin/orders/${orderId}/status?new_status=${status}`,
        {
          method: "PUT",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      const result = await response.json();

      if (response.status === 401) {
        onLogout();
        return;
      }

      if (!response.ok) {
        throw new Error(result.detail || "Status update failed");
      }

      await fetchOrders();

    } catch (err) {
      alert(err.message);
    }
  };

  // DOWNLOAD CUSTOMER DOCUMENT
  const downloadDocument = async (orderId, originalFilename) => {
    try {
      setDownloadingOrder(orderId);

      const response = await fetch(
        `${API_URL}/admin/orders/${orderId}/document`,
        {
          method: "GET",
          headers: {
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (response.status === 401) {
        onLogout();
        return;
      }

      if (!response.ok) {
        let message = "Document download failed";

        try {
          const result = await response.json();
          message = result.detail || message;
        } catch {
          // Keep default error message
        }

        throw new Error(message);
      }

      const blob = await response.blob();

      if (!blob.size) {
        throw new Error("Downloaded document is empty");
      }

      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = url;
      link.download = originalFilename || `Smart-Xerox-${orderId}`;

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(url);

    } catch (err) {
      alert(err.message);

    } finally {
      setDownloadingOrder(null);
    }
  };

  const pending = orders.filter(
    (order) => order.status === "Pending"
  ).length;

  const approved = orders.filter(
    (order) => order.status === "Approved"
  ).length;

  const rejected = orders.filter(
    (order) => order.status === "Rejected"
  ).length;

  // TOTAL APPROVED ORDER VALUE
  const totalApprovedAmount = orders
    .filter((order) => order.status === "Approved")
    .reduce(
      (total, order) => total + Number(order.estimated_price || 0),
      0
    );

  return (
    <div className="dashboard-page">

      <header className="dashboard-header">
        <div>
          <h1>Smart Xerox</h1>
          <p>Admin Management Panel</p>
        </div>

        <button onClick={onLogout} className="logout-button">
          Logout
        </button>
      </header>

      <main className="dashboard-content">

        <div className="dashboard-title">
          <div>
            <h2>Dashboard Overview</h2>
            <p>Manage customer printing orders.</p>
          </div>

          <button onClick={fetchOrders} className="refresh-button">
            Refresh Orders
          </button>
        </div>

        {/* ORDER STATISTICS */}
        <div className="stats-grid">

          <div className="stat-card">
            <p>Total Orders</p>
            <h2>{orders.length}</h2>
          </div>

          <div className="stat-card">
            <p>Pending Orders</p>
            <h2>{pending}</h2>
          </div>

          <div className="stat-card">
            <p>Approved Orders</p>
            <h2>{approved}</h2>
          </div>

          <div className="stat-card">
            <p>Rejected Orders</p>
            <h2>{rejected}</h2>
          </div>

          <div className="stat-card">
            <p>Approved Order Value</p>
            <h2>₹{totalApprovedAmount.toFixed(2)}</h2>
          </div>

        </div>

        {/* CUSTOMER ORDERS */}
        <section className="orders-section">

          <h2>Customer Orders</h2>

          {loading && <p>Loading orders...</p>}

          {error && (
            <p className="admin-error">{error}</p>
          )}

          {!loading && !error && orders.length === 0 && (
            <p>No customer orders found.</p>
          )}

          {!loading && orders.length > 0 && (
            <div className="orders-table-wrapper">

              <table className="orders-table">

                <thead>
                  <tr>
                    <th>Order ID</th>
                    <th>Customer</th>
                    <th>Mobile</th>
                    <th>Copies</th>
                    <th>Colour</th>
                    <th>Print Side</th>
                    <th>Estimated Price</th>
                    <th>Document</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>

                <tbody>

                  {orders.map((order) => (
                    <tr key={order.order_id}>

                      <td>{order.order_id}</td>

                      <td>{order.customer_name}</td>

                      <td>{order.mobile}</td>

                      <td>{order.copies}</td>

                      <td>{order.color_mode}</td>

                      <td>{order.print_side}</td>

                      <td>
                        <strong>
                          ₹{Number(order.estimated_price || 0).toFixed(2)}
                        </strong>
                      </td>

                      <td>
                        <button
                          className="download-button"
                          disabled={downloadingOrder === order.order_id}
                          onClick={() =>
                            downloadDocument(
                              order.order_id,
                              order.original_filename
                            )
                          }
                        >
                          {downloadingOrder === order.order_id
                            ? "Downloading..."
                            : "Download"}
                        </button>
                      </td>

                      <td>
                        <span
                          className={`status ${order.status.toLowerCase()}`}
                        >
                          {order.status}
                        </span>
                      </td>

                      <td>
                        {order.status === "Pending" ? (

                          <div className="action-buttons">

                            <button
                              className="approve-button"
                              onClick={() =>
                                updateStatus(order.order_id, "Approved")
                              }
                            >
                              Approve
                            </button>

                            <button
                              className="reject-button"
                              onClick={() =>
                                updateStatus(order.order_id, "Rejected")
                              }
                            >
                              Reject
                            </button>

                          </div>

                        ) : (
                          <span>Completed</span>
                        )}
                      </td>

                    </tr>
                  ))}

                </tbody>

              </table>

            </div>
          )}

        </section>

      </main>

    </div>
  );
}

export default AdminDashboard;
