
import React, { useState } from "react";

const API_URL = "https://smart-xerox-system-s1td.onrender.com";

function App() {
  const [activeTab, setActiveTab] = useState("order");

  const [form, setForm] = useState({
    customer_name: "",
    mobile: "",
    copies: 1,
    color_mode: "Black & White",
    print_side: "Single Side",
  });

  const [document, setDocument] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [analysisError, setAnalysisError] = useState("");
  const [success, setSuccess] = useState(false);

  // Order tracking states
  const [trackingId, setTrackingId] = useState("");
  const [trackingOrder, setTrackingOrder] = useState(null);
  const [trackingLoading, setTrackingLoading] = useState(false);
  const [trackingError, setTrackingError] = useState("");

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value,
    });
  };

  // Analyse uploaded document
  const handleDocumentSelect = async (e) => {
    const selectedFile = e.target.files[0] || null;

    setDocument(selectedFile);
    setAnalysis(null);
    setAnalysisError("");
    setMessage("");
    setSuccess(false);

    if (!selectedFile) return;

    const data = new FormData();
    data.append("document", selectedFile);

    try {
      setAnalysisLoading(true);

      const response = await fetch(`${API_URL}/orders/analyze`, {
        method: "POST",
        body: data,
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Document analysis failed");
      }

      setAnalysis(result);
    } catch (error) {
      console.error("Document analysis error:", error);

      setAnalysisError(
        error.message === "Failed to fetch"
          ? "Cannot connect to the backend. Please try again later."
          : error.message
      );
    } finally {
      setAnalysisLoading(false);
    }
  };

  // Calculate printing price
  const calculatePrice = () => {
    if (!analysis) return 0;

    const pages = analysis.information_pages;
    const copies = Number(form.copies);

    if (pages === 0 || copies < 1) return 0;

    let pricePerCopy = 0;

    if (form.print_side === "Single Side") {
      if (form.color_mode === "Black & White") {
        pricePerCopy = pages <= 4 ? 10 : pages * 2;
      } else {
        if (pages === 1) pricePerCopy = 10;
        else if (pages === 2) pricePerCopy = 15;
        else if (pages === 3 || pages === 4) pricePerCopy = 20;
        else pricePerCopy = pages * 5;
      }
    } else {
      const sheets = Math.ceil(pages / 2);

      if (form.color_mode === "Black & White") {
        pricePerCopy = sheets * 3;
      } else {
        pricePerCopy = sheets * 10;
      }
    }

    if (form.color_mode === "Black & White" && pricePerCopy < 10) {
      pricePerCopy = 10;
    }

    return pricePerCopy * copies;
  };

  const estimatedPrice = calculatePrice();

  // Submit print order
  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!document) {
      setSuccess(false);
      setMessage("Please upload a document.");
      return;
    }

    if (!analysis) {
      setSuccess(false);
      setMessage("Please wait for document analysis to complete.");
      return;
    }

    if (analysis.information_pages === 0) {
      setSuccess(false);
      setMessage("Your document contains no printable information.");
      return;
    }

    if (Number(form.copies) < 1 || Number(form.copies) > 500) {
      setSuccess(false);
      setMessage("Copies must be between 1 and 500.");
      return;
    }

    const data = new FormData();

    data.append("customer_name", form.customer_name.trim());
    data.append("mobile", form.mobile.trim());
    data.append("copies", String(form.copies));
    data.append("color_mode", form.color_mode);
    data.append("print_side", form.print_side);
    data.append("document", document);

    try {
      setLoading(true);
      setMessage("");
      setSuccess(false);

      const response = await fetch(`${API_URL}/orders/create`, {
        method: "POST",
        body: data,
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Order submission failed");
      }

      setSuccess(true);
      setMessage(
        `Order submitted successfully! Your Order ID: ${result.order_id}. Estimated price: ₹${Number(result.estimated_price).toFixed(2)}`
      );

      setForm({
        customer_name: "",
        mobile: "",
        copies: 1,
        color_mode: "Black & White",
        print_side: "Single Side",
      });

      setDocument(null);
      setAnalysis(null);
      e.target.reset();
    } catch (error) {
      console.error("Order submission error:", error);

      setSuccess(false);
      setMessage(
        error.message === "Failed to fetch"
          ? "Cannot connect to the Render backend. Check the backend and CORS configuration."
          : "Error: " + error.message
      );
    } finally {
      setLoading(false);
    }
  };

  // Track customer order
  const handleTrackOrder = async (e) => {
    e.preventDefault();

    if (!trackingId.trim()) {
      setTrackingError("Please enter your Order ID.");
      setTrackingOrder(null);
      return;
    }

    try {
      setTrackingLoading(true);
      setTrackingError("");
      setTrackingOrder(null);

      const response = await fetch(
        `${API_URL}/orders/track/${encodeURIComponent(trackingId.trim())}`
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.detail || "Unable to find order.");
      }

      setTrackingOrder(result);
    } catch (error) {
      console.error("Order tracking error:", error);

      setTrackingError(
        error.message === "Failed to fetch"
          ? "Cannot connect to the server. Please try again."
          : error.message
      );
    } finally {
      setTrackingLoading(false);
    }
  };

  const getStatusClass = (status) => {
    switch (status?.toLowerCase()) {
      case "approved":
        return "approved";
      case "rejected":
        return "rejected";
      default:
        return "pending";
    }
  };

  return (
    <div className="container">
      <div className="brand-header">
        <div className="brand-icon">S</div>
        <div>
          <h1>Smart Xerox</h1>
          <p>Fast, Easy & Reliable Printing</p>
        </div>
      </div>

      {/* Navigation */}
      <div className="customer-navigation">
        <button
          type="button"
          className={activeTab === "order" ? "active" : ""}
          onClick={() => setActiveTab("order")}
        >
          Place Order
        </button>

        <button
          type="button"
          className={activeTab === "track" ? "active" : ""}
          onClick={() => setActiveTab("track")}
        >
          Track Order
        </button>
      </div>

      {/* PLACE ORDER SECTION */}
      {activeTab === "order" && (
        <>
          <div className="form-heading">
            <h2>Place Your Print Order</h2>
            <p>
              Upload your document and customize your printing requirements.
            </p>
          </div>

          <form onSubmit={handleSubmit}>
            <label>Customer Name</label>
            <input
              type="text"
              name="customer_name"
              placeholder="Enter your full name"
              value={form.customer_name}
              onChange={handleChange}
              required
            />

            <label>Mobile Number</label>
            <input
              type="tel"
              name="mobile"
              placeholder="Enter your mobile number"
              value={form.mobile}
              onChange={handleChange}
              pattern="[0-9]{10}"
              maxLength="10"
              required
            />

            <label>Upload Document</label>
            <input
              type="file"
              accept=".pdf,.jpg,.jpeg,.png"
              onChange={handleDocumentSelect}
              required
            />

            {document && (
              <p className="file-selected">
                Selected: {document.name}
              </p>
            )}

            {analysisLoading && (
              <div className="message">
                Analysing document and checking blank pages...
              </div>
            )}

            {analysisError && (
              <div className="message error">
                {analysisError}
              </div>
            )}

            {analysis && (
              <div className="message success">
                <h3>Document Analysis Completed</h3>
                <p>Total PDF pages: {analysis.total_pages}</p>
                <p>
                  Pages containing information: {analysis.information_pages}
                </p>
                <p>Blank pages excluded: {analysis.blank_pages}</p>
              </div>
            )}

            <label>Number of Copies</label>
            <input
              type="number"
              name="copies"
              min="1"
              max="500"
              value={form.copies}
              onChange={handleChange}
              required
            />

            <label>Print Colour</label>
            <select
              name="color_mode"
              value={form.color_mode}
              onChange={handleChange}
            >
              <option value="Black & White">Black & White</option>
              <option value="Colour">Colour</option>
            </select>

            <label>Print Side</label>
            <select
              name="print_side"
              value={form.print_side}
              onChange={handleChange}
            >
              <option value="Single Side">Single Side</option>
              <option value="Double Side">Front & Back</option>
            </select>

            {analysis && analysis.information_pages > 0 && (
              <div className="message success">
                <h3>Estimated Printing Price</h3>
                <p>Information pages: {analysis.information_pages}</p>
                <p>Copies: {form.copies}</p>
                <p>Colour: {form.color_mode}</p>
                <p>Printing: {form.print_side}</p>
                <h2>₹{estimatedPrice}</h2>
                <small>
                  Blank pages are excluded. Final price is subject to document
                  verification.
                </small>
              </div>
            )}

            <button
              type="submit"
              disabled={loading || analysisLoading || !analysis}
            >
              {loading
                ? "Submitting Order..."
                : analysisLoading
                  ? "Analysing Document..."
                  : "Submit Print Order →"}
            </button>
          </form>

          {message && (
            <div className={`message ${success ? "success" : "error"}`}>
              {message}
            </div>
          )}
        </>
      )}

      {/* TRACK ORDER SECTION */}
      {activeTab === "track" && (
        <div className="form-heading">
          <h2>Track Your Order</h2>
          <p>Enter your Order ID to check your printing order status.</p>

          <form onSubmit={handleTrackOrder}>
            <label>Order ID</label>
            <input
              type="text"
              placeholder="Example: SX-964DABBE09"
              value={trackingId}
              onChange={(e) => setTrackingId(e.target.value)}
              required
            />

            <button type="submit" disabled={trackingLoading}>
              {trackingLoading ? "Checking Order..." : "Track Order →"}
            </button>
          </form>

          {trackingError && (
            <div className="message error">
              {trackingError}
            </div>
          )}

          {trackingOrder && (
            <div className="message success tracking-result">
              <h3>Order Details</h3>

              <p>
                <strong>Order ID:</strong> {trackingOrder.order_id}
              </p>

              <p>
                <strong>Status:</strong>{" "}
                <span className={`order-status ${getStatusClass(trackingOrder.status)}`}>
                  {trackingOrder.status}
                </span>
              </p>

              <p>
                <strong>Estimated Price:</strong> ₹
                {Number(trackingOrder.estimated_price).toFixed(2)}
              </p>

              <p>
                <strong>Copies:</strong> {trackingOrder.copies}
              </p>

              <p>
                <strong>Colour:</strong> {trackingOrder.color_mode}
              </p>

              <p>
                <strong>Printing:</strong> {trackingOrder.print_side}
              </p>

              <p>
                <strong>Order Date:</strong>{" "}
                {trackingOrder.created_at
                  ? new Date(trackingOrder.created_at).toLocaleString("en-IN")
                  : "Not available"}
              </p>
            </div>
          )}
        </div>
      )}

      <div className="footer">
        <p>© 2026 Smart Xerox. All rights reserved.</p>
        <p>Simple. Smart. Reliable Printing.</p>
      </div>
    </div>
  );
}

export default App;
