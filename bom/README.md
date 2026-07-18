# Bill of Materials (BOM) Module

## Overview

The **Bill of Materials (BOM)** module is used to define all the components required to manufacture or assemble a product. Each BOM belongs to a product and contains multiple BOM Items (components) with their quantity, cost, supplier, and other details.

This module helps maintain a structured list of materials required for production and simplifies manufacturing, inventory planning, procurement, and costing.

---

# Features

- Create BOM for a Product
- Update BOM Details
- Delete BOM
- List BOMs
- Retrieve Single BOM
- Add Components to BOM
- Update BOM Items
- Delete BOM Items
- Search, Filter and Ordering Support
- JWT Authentication
- Company-wise Data Isolation
- Automatic BOM Code Generation
- Automatic Total Cost Calculation

---

# Module Structure

```
bom/
│── admin.py
│── apps.py
│── models.py
│── serializers.py
│── views.py
│── urls.py
│── migrations/
```

---

# Database Models

## 1. BOM

Stores the master record of a Bill of Materials.

### Fields

| Field | Type |
|--------|------|
| company | ForeignKey (Company) |
| product | ForeignKey (Product) |
| bom_code | Auto Generated |
| bom_name | CharField |
| version | CharField |
| description | TextField |
| status | Draft / Active / Inactive |
| is_active | Boolean |
| created_at | DateTime |
| updated_at | DateTime |

---

## Status Values

- DRAFT
- ACTIVE
- INACTIVE

---

## Auto Generated BOM Code

Example

```
BOM0001
BOM0002
BOM0003
```

---

# 2. BOM Item

Stores every component used inside a BOM.

### Fields

| Field | Type |
|--------|------|
| bom | ForeignKey |
| component | ForeignKey |
| sequence | Integer |
| part_number | CharField |
| manufacturer | CharField |
| description | Text |
| quantity | Decimal |
| unit | CharField |
| unit_cost | Decimal |
| supplier | CharField |
| lead_time | CharField |
| remarks | Text |

---

## Unit Types

- NOS
- PCS
- SET
- M
- CM
- MM
- KG
- GM
- LTR

---

# Total Cost Calculation

Each BOM Item calculates its total cost automatically.

```
Total Cost = Quantity × Unit Cost
```

Example

```
Quantity : 10

Unit Cost : 125

Total Cost : 1250
```

---

# Relationships

```
Company
    │
    │
    ├────────────── BOM
    │                  │
    │                  │
    │                  ├──────── BOM Item
    │                               │
    │                               │
    │                               └──── Component
    │
    └────────────── Product
```

---

# API Endpoints

## BOM APIs

### Create BOM

```
POST /bom/create/
```

---

### List BOM

```
GET /bom/list/
```

Supports

- Search
- Filter
- Ordering

---

### Retrieve BOM

```
GET /bom/<id>/
```

---

### Update BOM

```
PUT /bom/update/<id>/
```

or

```
PATCH /bom/update/<id>/
```

---

### Delete BOM

```
DELETE /bom/delete/<id>/
```

---

# BOM Item APIs

### Create BOM Item

```
POST /bom/item/create/
```

---

### List BOM Items

```
GET /bom/item/list/
```

Supports

- Search
- Filter
- Ordering

---

### Retrieve BOM Item

```
GET /bom/item/<id>/
```

---

### Update BOM Item

```
PUT /bom/item/update/<id>/
```

or

```
PATCH /bom/item/update/<id>/
```

---

### Delete BOM Item

```
DELETE /bom/item/delete/<id>/
```

---

# Authentication

All APIs require JWT Authentication.

Example Header

```
Authorization: Bearer <access_token>
```

---

# Filters

## BOM

Available Filters

- product
- status
- is_active

Example

```
/bom/list/?status=ACTIVE
```

---

## BOM Item

Available Filters

- bom
- component
- unit

Example

```
/bom/item/list/?bom=1
```

---

# Search

## BOM

Search Fields

- bom_code
- bom_name
- description
- product_name

Example

```
/bom/list/?search=Motor
```

---

## BOM Item

Search Fields

- component_name
- component_code
- manufacturer
- supplier
- remarks
- part_number

Example

```
/bom/item/list/?search=Relay
```

---

# Ordering

## BOM

```
?ordering=bom_name

?ordering=-created_at
```

---

## BOM Item

```
?ordering=sequence

?ordering=-unit_cost
```

---

# Validation

## BOM

- Product Version must be unique.
- BOM Code is generated automatically.
- Company is assigned automatically from the logged-in user.

---

## BOM Item

- Same component cannot be added twice in one BOM.
- Quantity must be greater than zero.
- Sequence must be greater than zero.

---

# Security

- JWT Authentication
- Company-wise Data Isolation
- Users can only access their own company's BOM data.
- Company is automatically assigned during creation.

---

# Example Workflow

```
Create Company
        │
        ▼
Create Product
        │
        ▼
Create Component Categories
        │
        ▼
Create Components
        │
        ▼
Create BOM
        │
        ▼
Add BOM Items
        │
        ▼
Manufacturing Ready
```

---

# Future Enhancements

- BOM Approval Workflow
- Multi-Level BOM
- BOM Revision History
- Material Cost Summary
- Import BOM from Excel
- Export BOM to Excel/PDF
- Inventory Availability Check
- Vendor Management Integration
- Production Planning Integration
- Purchase Requisition Generation

---

# Developed By

**Rashmi Ranjan Pradhan**

Backend Developer

CMMS Project