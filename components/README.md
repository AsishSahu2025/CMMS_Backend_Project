# Components Module

## Overview

The **Components** module is a core part of the CMMS Backend responsible for managing product components and their categories. It enables organizations to organize components, maintain technical specifications, and efficiently manage the complete component inventory through REST APIs.

The module is developed using **Django** and **Django REST Framework** following RESTful API principles and includes complete CRUD operations, validations, pagination, searching, filtering, ordering, and Django Admin integration.

---

# Features

- Component Category Management
- Component Management
- Automatic Category Code Generation
- Automatic Component Code Generation
- Model-Level Validations
- Serializer-Level Validations
- Duplicate Entry Prevention
- Pagination Support
- Search Support
- Filtering Support
- Ordering Support
- Django Admin Integration
- Optimized Database Indexing
- RESTful APIs

---

# Technologies Used

- Python 3.x
- Django
- Django REST Framework
- SQLite / PostgreSQL
- Django Filter
- Django Admin

---

# Database Models

## 1. ComponentCategory

Stores different categories of components.

### Fields

| Field | Type | Description |
|--------|------|-------------|
| company | ForeignKey | Company |
| name | CharField | Category Name |
| code | CharField | Auto Generated Category Code |
| description | TextField | Description |
| is_active | Boolean | Active Status |
| created_at | DateTime | Created Timestamp |
| updated_at | DateTime | Updated Timestamp |

### Auto Generated Code

Examples

```
ELEC-001
ELEC-002
MECH-001
SENS-001
```

---

## 2. Component

Stores product components.

### Fields

| Field | Type |
|--------|------|
| company | ForeignKey |
| product | ForeignKey |
| category | ForeignKey |
| component_name | CharField |
| component_code | Auto Generated |
| component_type | Choice |
| description | TextField |
| target_spec_rating | CharField |
| manufacturer | CharField |
| part_number | CharField |
| quantity | PositiveInteger |
| priority | Choice |
| status | Choice |
| remarks | TextField |
| is_active | Boolean |
| created_at | DateTime |
| updated_at | DateTime |

### Component Types

- Electronic
- Mechanical

### Priority

- Low
- Medium
- High
- Critical

### Status

- Planned
- In Design
- In Progress
- Under Testing
- Completed

### Auto Generated Component Codes

Electronic

```
ELEC001
ELEC002
ELEC003
```

Mechanical

```
MECH001
MECH002
MECH003
```

---

# Database Relationships

```
Company
   │
   ├──────────────┐
   │              │
Product      ComponentCategory
   │              │
   └──────┬───────┘
          │
      Component
```

---

# API Endpoints

## Component Categories

| Method | Endpoint |
|--------|----------|
| POST | `/components/category/create/` |
| GET | `/components/category/list/` |
| GET | `/components/category/<id>/` |
| PUT | `/components/category/update/<id>/` |
| DELETE | `/components/category/delete/<id>/` |

---

## Components

| Method | Endpoint |
|--------|----------|
| POST | `/components/create/` |
| GET | `/components/list/` |
| GET | `/components/<id>/` |
| PUT | `/components/update/<id>/` |
| DELETE | `/components/delete/<id>/` |

---

# Pagination

Pagination is enabled for all List APIs.

Example

```
GET /components/list/?page=2
```

Example Response

```json
{
  "count": 48,
  "next": "http://localhost:8000/components/list/?page=3",
  "previous": "http://localhost:8000/components/list/?page=1",
  "results": []
}
```

---

# Search

Search is available for all list APIs.

## Component Category

```
GET /components/category/list/?search=electronic
```

### Search Fields

- name
- code
- description

---

## Component

```
GET /components/list/?search=sensor
```

### Search Fields

- component_name
- component_code
- manufacturer
- part_number
- remarks

---

# Filtering

## Component Category

```
GET /components/category/list/?company=1

GET /components/category/list/?is_active=true
```

---

## Component

```
GET /components/list/?company=1

GET /components/list/?product=5

GET /components/list/?category=2

GET /components/list/?component_type=ELECTRONIC

GET /components/list/?priority=HIGH

GET /components/list/?status=COMPLETED

GET /components/list/?is_active=true
```

---

# Ordering

## Component

Ascending

```
GET /components/list/?ordering=component_name
```

Descending

```
GET /components/list/?ordering=-created_at
```

```
GET /components/list/?ordering=-quantity
```

---

## Component Category

```
GET /components/category/list/?ordering=name
```

---

# Model Validations

## Component Category

- Category name must be unique within a company.
- Company is mandatory.
- Category code is generated automatically.

---

## Component

- Product is mandatory.
- Category is mandatory.
- Company is mandatory.
- Component code is generated automatically.
- Component name must be unique within the selected Product and Category.
- Quantity must be greater than zero.

---

# Database Constraints

## Component Category

```
UniqueConstraint(
    company,
    name
)
```

Ensures duplicate category names cannot exist within the same company.

---

## Component

```
UniqueConstraint(
    product,
    category,
    component_name
)
```

Ensures duplicate component names cannot exist for the same Product and Category.

---

# Database Indexes

Indexes have been created on frequently searched fields.

## Component Category

- company
- name
- code
- is_active

## Component

- company
- product
- category
- component_name
- component_code
- component_type
- priority
- status

---

# Django Admin Features

- Search
- List Filters
- Ordering
- Read-only Fields
- Fieldsets
- Related Object Navigation

---

# Future Enhancements

- Soft Delete
- Audit Logs
- Component Versioning
- Bulk Import using Excel
- Bulk Export
- QR Code Generation
- Barcode Generation
- Approval Workflow
- Role-Based Permissions
- Activity History

---

# Author

**Rashmi Ranjan Pradhan**

Backend Developer

Bariflo Labs Cybernatics Pvt. Ltd.