# Organizations Module

## Overview

The **Organizations** module is responsible for company registration, authentication, profile management, and logout functionality in the CMMS Backend.

It uses **JWT (JSON Web Token)** authentication to secure protected APIs. A company can register, log in using either an email address or phone number, access its profile, and log out securely.

---

# Features

* Company Registration
* Company Login
* JWT Authentication
* Company Profile
* Company Logout
* Login using Email or Phone
* Multi-company Support
* Secure Protected APIs
* Django REST Framework

---

# Technology Stack

* Python
* Django
* Django REST Framework
* Simple JWT
* PostgreSQL

---

# Database Model

## Company

| Field        | Type          | Description         |
| ------------ | ------------- | ------------------- |
| id           | AutoField     | Primary Key         |
| company_name | CharField     | Company Name        |
| email        | EmailField    | Unique Email        |
| phone        | CharField     | Unique Phone Number |
| password     | CharField     | Company Password    |
| created_at   | DateTimeField | Created Time        |
| updated_at   | DateTimeField | Last Updated        |

---

# API Endpoints

Base URL

```
/organization/
```

---

# 1. Company Registration

### Endpoint

```
POST /organization/registration/
```

### Request Body

```json
{
    "company_name": "ABC Technologies",
    "email": "abc@gmail.com",
    "phone": "9876543210",
    "password": "Admin@123"
}
```

### Success Response

**Status : 201 Created**

```json
{
    "success": true,
    "message": "Company registered successfully.",
    "data": {
        "id": 1,
        "company_name": "ABC Technologies",
        "email": "abc@gmail.com",
        "phone": "9876543210",
        "password": "Admin@123",
        "created_at": "2026-07-27T10:20:15Z",
        "updated_at": "2026-07-27T10:20:15Z"
    }
}
```

---

# 2. Company Login

A company can log in using either:

* Email + Password
* Phone + Password

Do not provide both email and phone in the same request.

### Endpoint

```
POST /organization/login/
```

### Login Using Email

```json
{
    "email": "abc@gmail.com",
    "password": "Admin@123"
}
```

### Login Using Phone

```json
{
    "phone": "9876543210",
    "password": "Admin@123"
}
```

### Success Response

**Status : 200 OK**

```json
{
    "success": true,
    "message": "Login successful.",
    "token": {
        "refresh": "<refresh_token>",
        "access": "<access_token>"
    }
}
```

### Error Response

```json
{
    "success": false,
    "message": "Company not found."
}
```

or

```json
{
    "success": false,
    "message": "Invalid password."
}
```

---

# 3. Company Profile

Returns the logged-in company's details.

### Endpoint

```
GET /organization/profile/
```

### Headers

```
Authorization: Bearer <access_token>
```

### Success Response

```json
{
    "success": true,
    "data": {
        "id": 1,
        "company_name": "ABC Technologies",
        "email": "abc@gmail.com",
        "phone": "9876543210",
        "password": "Admin@123",
        "created_at": "2026-07-27T10:20:15Z",
        "updated_at": "2026-07-27T10:20:15Z"
    }
}
```

---

# 4. Company Logout

Invalidates the refresh token.

### Endpoint

```
POST /organization/logout/
```

### Headers

```
Authorization: Bearer <access_token>
```

### Request Body

```json
{
    "refresh": "<refresh_token>"
}
```

### Success Response

```json
{
    "success": true,
    "message": "Logout successful."
}
```

### Error Response

```json
{
    "success": false,
    "message": "Invalid refresh token."
}
```

---

# Authentication

Protected APIs require JWT Authentication.

```
Authorization: Bearer <access_token>
```

---

# Authentication Flow

```
Company Registration
        │
        ▼
Company Login
        │
        ▼
Receive Access & Refresh Token
        │
        ▼
Use Access Token
        │
        ▼
Access Protected APIs
        │
        ▼
Company Logout
```

---

# API Summary

| Method | Endpoint                    | Description      |
| ------ | --------------------------- | ---------------- |
| POST   | /organization/registration/ | Register Company |
| POST   | /organization/login/        | Login Company    |
| GET    | /organization/profile/      | Company Profile  |
| POST   | /organization/logout/       | Logout Company   |

---

# Folder Structure

```
organizations/
│
├── admin.py
├── apps.py
├── authentication.py
├── migrations/
├── models.py
├── serializers.py
├── urls.py
├── views.py
└── tests.py
```

---

# Notes

* Company email must be unique.
* Company phone number must be unique.
* Login supports either email or phone.
* JWT is used for authentication.
* All protected APIs require a valid access token.
* Logout requires a valid refresh token.

---

# Future Enhancements

* Forgot Password
* Reset Password
* Email Verification
* OTP Verification
* Change Password
* Refresh Token API
* Company Logo Upload
* Soft Delete
* Audit Logs

---

# Developed By

**Rashmi Ranjan Pradhan**
Backend Developer
