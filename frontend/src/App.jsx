
import React, { useState } from "react";

function App() {
  const [form, setForm] = useState({
    customer_name: "",
    mobile: "",
    copies: 1,
    color_mode: "Black & White",
    print_side: "Single Side",
  });

  const [document, setDocument] = useState(null);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [success, setSuccess] = useState(false);

  const handleChange = (e) => {
    setForm({
      ...form,
      [e.target.name]: e.target.value,
    });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!document) {
      setSuccess(false);
      setMessage("Please upload a document.");
      return;
    }

    const data = new FormData();

    data.append("customer_name", form.customer_name);
    data.append("mobile", form.mobile);
    data.append("copies", form.copies);
    data.append("color_mode", form.color_mode);
    data.append("print_side", form.print_side);
    data.append("document", document);

    try {
      setLoading(true);
      setMessage("");
      setSuccess(false);

      const response = await fetch(
        "http://127.0.0.1:8001/orders/create",
        {
          method: "POST",
          body: data,
        }
      );

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result.detail || "Order submission failed"
        );
      }

      setSuccess(true);
      setMessage(
        "Order submitted successfully! Your Order ID: " +
          result.order_id
      );

      setForm({
        customer_name: "",
        mobile: "",
        copies: 1,
        color_mode: "Black & White",
        print_side: "Single Side",
      });

      setDocument(null);
      e.target.reset();

    } catch (error) {
      setSuccess(false);
      setMessage("Error: " + error.message);

    } finally {
      setLoading(false);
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

      <div className="form-heading">
        <h2>Place Your Print Order</h2>
        <p>
          Upload your document and customize your
          printing requirements.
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
          onChange={(e) =>
            setDocument(e.target.files[0] || null)
          }
          required
        />

        {document && (
          <p className="file-selected">
            Selected: {document.name}
          </p>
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
          <option value="Black & White">
            Black & White
          </option>
          <option value="Colour">Colour</option>
        </select>

        <label>Print Side</label>
        <select
          name="print_side"
          value={form.print_side}
          onChange={handleChange}
        >
          <option value="Single Side">Single Side</option>
          <option value="Double Side">Double Side</option>
        </select>

        <button type="submit" disabled={loading}>
          {loading
            ? "Submitting Order..."
            : "Submit Print Order →"}
        </button>

      </form>

      {message && (
        <div className={`message ${success ? "success" : "error"}`}>
          {message}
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
