# Components Module

## Overview

The **Components** module is responsible for managing all product components used within the CMMS application. It provides functionality for managing component categories, individual components, and component-related documents. The module is designed using Django and Django REST Framework with complete CRUD operations.

---

# Features

- Component Category Management
- Component Management
- Component Document Management
- Automatic Code Generation
- File Upload Support
- Model Validations
- Pagination Support
- RESTful APIs
- Django Admin Integration

---

# Database Models

## 1. ComponentCategory

Stores categories of components.

### Fields

| Field | Type | Description |
|---------|------|-------------|
| company | ForeignKey | Organization/Company |
| name | CharField | Category Name |
| code | CharField | Auto Generated Category Code |
| description | TextField | Category Description |
| is_active | Boolean | Active Status |
| created_at | DateTime | Created Timestamp |
| updated_at | DateTime | Updated Timestamp |

### Auto Generated Code

Example:

```
ELEC-001
ELEC-002
MECH-001
SENS-001
```

---

## 2. Component

Stores individual components.

### Fields

| Field | Type |
|---------|------|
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

### Auto Generated Code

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

## 3. ComponentDocument

Stores documents related to components.

### Fields

| Field | Type |
|---------|------|
| company | ForeignKey |
| component | ForeignKey |
| document_name | CharField |
| document_type | Choice |
| file | FileField |
| version | CharField |
| description | TextField |
| is_active | Boolean |
| uploaded_at | DateTime |
| updated_at | DateTime |

### Supported Document Types

- Datasheet
- Drawing
- Manual
- Certificate
- Image
- Other

Uploaded files are stored in

```
media/components/documents/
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
          │
          │
 ComponentDocument
```

---

# API Endpoints

## Component Categories

| Method | Endpoint |
|----------|--------------------------------|
| POST | `/components/category/create/` |
| GET | `/components/category/list/` |
| GET | `/components/category/<id>/` |
| PUT | `/components/category/update/<id>/` |
| DELETE | `/components/category/delete/<id>/` |

---

## Components

| Method | Endpoint |
|----------|----------------------------|
| POST | `/components/create/` |
| GET | `/components/list/` |
| GET | `/components/<id>/` |
| PUT | `/components/update/<id>/` |
| DELETE | `/components/delete/<id>/` |

---

## Component Documents

| Method | Endpoint |
|----------|----------------------------------|
| POST | `/components/document/create/` |
| GET | `/components/document/list/` |
| GET | `/components/document/<id>/` |
| PUT | `/components/document/update/<id>/` |
| DELETE | `/components/document/delete/<id>/` |

---

# Validations

### Component Category

- Category name must be unique within a company.
- Category code is generated automatically.
- Company is required.

### Component

- Component code is generated automatically.
- Component name must be unique within the same Product and Category.
- Product must exist.
- Company must exist.
- Category must exist.
- Quantity must be greater than zero.

### Component Document

- Component is required.
- File upload is mandatory.
- Document type must be valid.

---

# Pagination

List APIs support pagination using Django REST Framework pagination settings.

Example Response

```json
{
    "count": 45,
    "next": "http://localhost:8000/components/list/?page=2",
    "previous": null,
    "results": []
}
```

---

# Django Admin Features

- Search
- Filters
- Ordering
- Read-only Fields
- Fieldsets
- File Upload Support
- Related Model Navigation

---

# Technologies Used

- Python
- Django
- Django REST Framework
- SQLite / PostgreSQL
- Django Admin
- REST APIs

---

# Future Enhancements

- Soft Delete
- Audit Logs
- Version History
- Bulk Upload Components
- Bulk Import using Excel
- Component Image Preview
- Advanced Filtering and Search
- Component Document Versioning
- Approval Workflow
- Download APIs

---

# Author

**Rashmi Ranjan Pradhan**

Backend Developer

Bariflo Labs Cybernatics Pvt. Ltd.