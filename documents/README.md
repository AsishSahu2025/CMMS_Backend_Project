# Documents Module

## Overview

The **Documents** module is a reusable document management system for the CMMS Backend. It allows attaching documents to multiple entities such as **Products**, **Components**, **BOMs**, **Manufacturers**, and any future modules using Django's **Generic Foreign Key**.

Instead of creating separate document tables for every module, this module provides a centralized solution for uploading, managing, and retrieving documents.

---

# Features

- Common Document Management
- Upload documents to any CMMS module
- Generic Foreign Key implementation
- CRUD APIs
- Authentication using Custom JWT
- Search
- Filtering
- Ordering
- File size validation (10 MB)
- Multi-company support
- Django Admin support

---

# Technology Stack

- Python
- Django
- Django REST Framework
- PostgreSQL
- GenericForeignKey (ContentTypes Framework)

---

# Database Model

## Document

| Field | Type | Description |
|--------|------|-------------|
| id | AutoField | Primary Key |
| company | ForeignKey | Organization |
| content_type | ForeignKey | Django ContentType |
| object_id | PositiveBigIntegerField | Related Object ID |
| content_object | GenericForeignKey | Generic Relation |
| document_name | CharField | Document Name |
| document_type | CharField | Type of Document |
| file | FileField | Uploaded File |
| version | CharField | Document Version |
| description | TextField | Description |
| is_active | BooleanField | Active Status |
| uploaded_at | DateTime | Upload Time |
| updated_at | DateTime | Last Updated |

---

# Supported Document Types

| Value | Description |
|---------|-------------|
| DATASHEET | Datasheet |
| DRAWING | Engineering Drawing |
| MANUAL | User Manual |
| CERTIFICATE | Certificate |
| IMAGE | Image |
| REPORT | Report |
| SPECIFICATION | Technical Specification |
| INVOICE | Invoice |
| OTHER | Other Documents |

---

# Generic Foreign Key

The module uses Django Generic Relations.

```
content_type
object_id
content_object
```

Example

| Module | Content Type | Object ID |
|----------|--------------|-----------|
| Product | Product | 10 |
| Component | Component | 5 |
| BOM | BOM | 3 |
| Manufacturer | Manufacturer | 2 |

---

# API Endpoints

## Create Document

```
POST /documents/create/
```

### Request Body

```
multipart/form-data
```

| Field | Required |
|--------|----------|
| content_type | Yes |
| object_id | Yes |
| document_name | Yes |
| document_type | Yes |
| file | Yes |
| version | No |
| description | No |
| is_active | No |

---

## List Documents

```
GET /documents/list/
```

### Supports

- Search
- Filter
- Ordering

---

## Retrieve Document

```
GET /documents/<id>/
```

---

## Update Document

```
PUT /documents/update/<id>/
```

---

## Delete Document

```
DELETE /documents/delete/<id>/
```

---

# Search Fields

- document_name
- version
- description

Example

```
GET /documents/list/?search=manual
```

---

# Filter Fields

- content_type
- object_id
- document_type
- is_active

Example

```
GET /documents/list/?document_type=MANUAL
```

---

# Ordering Fields

- document_name
- version
- uploaded_at

Example

```
GET /documents/list/?ordering=-uploaded_at
```

---

# Validation

## Duplicate Validation

The serializer prevents duplicate document names for the same object.

Duplicate check is performed on

- Company
- Content Type
- Object ID
- Document Name

---

## File Validation

Maximum file size allowed

```
10 MB
```

If exceeded

```
File size cannot exceed 10 MB.
```

---

# Authentication

All APIs require JWT Authentication.

```
Authorization: Bearer <access_token>
```

---

# Sample Request

```
POST /documents/create/
```

Form Data

```
content_type = 15
object_id = 5
document_name = Power Supply Datasheet
document_type = DATASHEET
version = V1.0
description = Official Datasheet
file = datasheet.pdf
is_active = true
```

---

# Sample Response

```json
{
    "id": 1,
    "company": 1,
    "content_type": 15,
    "object_id": 5,
    "document_name": "Power Supply Datasheet",
    "document_type": "DATASHEET",
    "file": "/media/documents/datasheet.pdf",
    "version": "V1.0",
    "description": "Official Datasheet",
    "is_active": true,
    "uploaded_at": "2026-07-21T10:15:20Z",
    "updated_at": "2026-07-21T10:15:20Z"
}
```

---

# Serializer Validation

The serializer validates:

- Duplicate document names
- Company ownership
- Maximum file size
- Generic object association

---

# Folder Structure

```
documents/
│
├── migrations/
├── admin.py
├── apps.py
├── models.py
├── serializers.py
├── urls.py
├── views.py
└── tests.py
```

---

# Advantages of Generic Document Module

- Single reusable document table
- No duplicate document models
- Easy integration with new modules
- Scalable architecture
- Reduced code duplication
- Simplified maintenance
- Better database design
- Supports unlimited CMMS entities

---

# Future Enhancements

- Document version history
- Soft delete
- File preview
- Download API
- Document approval workflow
- Access permissions
- Audit logs
- Document categories
- Document tagging
- Bulk upload
- Cloud storage integration (AWS S3 / Azure Blob / MinIO)

---

# Developed By

**Rashmi Ranjan Pradhan**  
Backend Developer