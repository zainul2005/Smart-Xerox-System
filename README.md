# Smart Xerox System 🖨️

### QR-Based Digital Xerox Ordering and Management Platform

Smart Xerox System is a full-stack web application designed to modernize traditional Xerox and printing shops. It allows customers to upload documents, calculate estimated printing costs and submit orders online using a QR code.

Shop owners can manage customer orders through a dedicated admin dashboard.

## 🌐 Live Application

- **Customer Website:** https://smart-xerox-system1.vercel.app/
- **Admin Dashboard:** https://smart-xerox-system1.vercel.app/admin
- **Backend API Documentation:** https://smart-xerox-system-s1td.onrender.com/docs

## 🎯 Project Objectives

- Simplify document submission for customers.
- Reduce manual order-taking activities.
- Automate estimated printing price calculations.
- Provide online order management for shop owners.
- Improve customer convenience through QR-based ordering.

## ✨ Features

### Customer Module
- Access the website by scanning a QR code.
- Enter customer details.
- Upload PDF and supported image documents.
- Select black-and-white or colour printing.
- Choose single-side or double-side printing.
- Automatically estimate printing costs.
- Exclude blank PDF pages from information-page counting.
- Submit printing orders.
- Receive a unique Order ID.
- Track order status.

### Admin Module
- Secure admin login.
- View incoming customer orders.
- View customer and document information.
- Download uploaded documents.
- View estimated printing prices.
- Approve or reject orders.
- Manage order status.

## 💰 Smart Price Estimation

The application analyses uploaded documents and calculates estimated printing prices based on configured pricing rules.

The pricing logic supports:
- Black-and-white printing.
- Colour printing.
- Single-side printing.
- Double-side printing.
- Multiple copies.
- Blank-page exclusion during PDF information-page counting.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| React.js | Frontend development |
| Python | Backend programming |
| FastAPI | REST API development |
| MySQL | Database management |
| Cloudinary | Document storage |
| PyMuPDF | PDF document analysis |
| Pillow | Image processing |
| Vercel | Frontend deployment |
| Render | Backend deployment |
| Git & GitHub | Version control |

## 🔄 Application Workflow

### Customer Workflow

1. Scan the shop QR code.
2. Open the customer website.
3. Enter customer information.
4. Upload documents.
5. Select printing preferences.
6. View estimated price.
7. Submit the order.
8. Receive an Order ID.
9. Track the order.

### Admin Workflow

1. Log in to the admin dashboard.
2. View submitted orders.
3. Review uploaded documents.
4. Download documents.
5. Approve or reject orders.
6. Manage the order status.

## 🏗️ System Architecture

```text
             Customer
                |
                v
           QR Code Scan
                |
                v
        React Customer Website
                |
                v
          FastAPI Backend
           /          \
          v            v
       MySQL        Cloudinary
       Database     File Storage
          |
          v
     Admin Dashboard
          |
          v
   Approve / Reject Orders
```

## 🚀 Deployment

The application is deployed using:

- Frontend: Vercel
- Backend: Render
- Database: MySQL
- Document storage: Cloudinary

## 🤖 AI-Assisted Development

This project was developed using an AI-assisted development approach, including a technique commonly referred to as vibe coding.

AI tools were used to assist with:
- Code generation and implementation guidance.
- Understanding programming concepts.
- Debugging and troubleshooting.
- Frontend and backend integration.
- Resolving deployment issues.

The development process also involved project planning, feature decisions, configuration, integration, testing and deployment.

AI assistance was used as a development tool, with continuous learning and understanding of the technologies involved.

## 📌 Future Enhancements

- WhatsApp order notifications.
- Online payment integration.
- Advanced sales reports.
- Multiple shop support.
- Improved order notifications.
- Enhanced security and automated backups.

## 👨‍💻 Project Developer

**Smart Xerox System**

A practical full-stack software development project focused on digitizing traditional Xerox shop operations.

## 📄 License

This project is developed as a software product prototype. Commercial usage and redistribution should be agreed upon with the project owner.
